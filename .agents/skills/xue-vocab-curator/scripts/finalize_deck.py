#!/usr/bin/env python3
"""Refresh deck counts and the content revision after editing cards/decks/audio.

This does not create vocabulary or audio. It:
  * normalizes cards.jsonl line endings and ensures a trailing newline;
  * recomputes each deck's cardCount;
  * computes a deterministic content revision from the UTF-8 card bytes, deck
    metadata and sorted audio names/sizes;
  * updates manifest.json counts, revision and generatedAt (UTC).

Run the validator afterwards. Use --dry-run to print what would change.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys


EXPORT_REVISION = "xue-export-v1"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[4])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
        deck_doc = json.loads((root / "decks.json").read_text(encoding="utf-8"))
        raw = (root / "cards.jsonl").read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        if not raw.endswith(b"\n"):
            raw += b"\n"
        lines = [line for line in raw.decode("utf-8").split("\n") if line != ""]
        cards = [json.loads(line) for line in lines]
    except Exception as exc:
        print(f"finalize_deck: could not read deck data: {exc}", file=sys.stderr)
        return 1
    cards_bytes = ("\n".join(lines) + "\n").encode("utf-8")
    counts = collections.Counter(card.get("deck") for card in cards)
    decks = deck_doc.get("decks", [])
    for deck in decks:
        deck["cardCount"] = counts.get(deck.get("id"), 0)
    audio_dir = root / "audio"
    audio_files = sorted((p for p in audio_dir.iterdir() if p.is_file() and p.suffix == ".mp3"), key=lambda p: p.name) if audio_dir.is_dir() else []
    audio_digest = hashlib.sha256()
    for path in audio_files:
        audio_digest.update(path.name.encode("ascii"))
        audio_digest.update(str(path.stat().st_size).encode("ascii"))
    revision = hashlib.sha256(
        EXPORT_REVISION.encode("ascii")
        + cards_bytes
        + json.dumps(decks, ensure_ascii=False, sort_keys=True).encode("utf-8")
        + audio_digest.digest()
    ).hexdigest()[:16]
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    old_revision = manifest.get("revision")
    manifest.update({
        "schema": "xue-anki-export/v1",
        "revision": revision,
        "generatedAt": now,
        "decks": len(decks),
        "cards": len(cards),
        "audioClips": len(audio_files),
        "dataFiles": ["decks.json", "cards.jsonl"],
        "audioDirectory": "audio",
    })
    mode = "Would update" if args.dry_run else "Updated"
    print(f"{mode}: {len(cards):,} cards · {len(decks)} decks · {len(audio_files):,} MP3 clips")
    print(f"  revision {old_revision} → {revision}")
    if not args.dry_run:
        (root / "cards.jsonl").write_bytes(cards_bytes)
        (root / "decks.json").write_text(json.dumps(deck_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        (root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
