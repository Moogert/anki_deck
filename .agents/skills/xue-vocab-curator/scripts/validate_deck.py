#!/usr/bin/env python3
"""Validate the Xue Cards Git deck without modifying it.

Run from anywhere:
    python .agents/skills/xue-vocab-curator/scripts/validate_deck.py
    python .agents/skills/xue-vocab-curator/scripts/validate_deck.py --strict
    python .agents/skills/xue-vocab-curator/scripts/validate_deck.py --json

Errors make the exit code 1. Style/tone warnings normally keep exit code 0 so
the older auto-exported cards remain usable; --strict treats warnings as errors.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
from pathlib import Path
import re
import sys


SCHEMA = "xue-anki-export/v1"
CARD_KEYS = ("id", "deck", "word", "alt", "syllables", "meanings", "audio")
SYLLABLE_KEYS = {"t", "tone"}
AUDIO_NAME = re.compile(r"^[0-9a-f]{40}\.mp3$")
REVISION = re.compile(r"^[A-Za-z0-9._-]{6,64}$")
HTML_TAG = re.compile(r"</?[A-Za-z][^>]*>")
MARK_TO_TONE = {}
for number, marks in enumerate(("āēīōūǖ", "áéíóúǘ", "ǎěǐǒǔǚ", "àèìòùǜ"), start=1):
    for mark in marks:
        MARK_TO_TONE[mark] = number
ALLOWED_PINYIN = set("abcdefghijklmnopqrstuvwxyzüāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜńňǹḿ'\"’-")


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.stats = collections.Counter()
        self.warning_counts = collections.Counter()

    def error(self, where, code, message):
        self.errors.append({"where": where, "code": code, "message": message})

    def warn(self, where, code, message):
        self.warnings.append({"where": where, "code": code, "message": message})
        self.warning_counts[code] += 1


def is_clean_text(value):
    return isinstance(value, str) and value != "" and value == value.strip() and not any(ord(c) < 32 or ord(c) == 127 for c in value)


def check_tone(where, token, declared, report):
    text = token["t"]
    lower = text.lower()
    marks = [MARK_TO_TONE[ch] for ch in lower if ch in MARK_TO_TONE]
    if len(marks) > 1:
        report.warn(where, "GROUPED_TONES",
                    f"{text!r} contains tone marks {marks} in one token; for exact per-tone colour, use one syllable per token")
        return
    if len(marks) == 1:
        if declared != marks[0]:
            report.warn(where, "TONE_METADATA_MISMATCH",
                        f"{text!r} is written with tone {marks[0]} but its tone number is {declared}")
        return
    if declared != 5:
        report.warn(where, "MISSING_TONE_MARK",
                    f"{text!r} is declared tone {declared} but has no tone mark; use a mark for tones 1–4 or tone 5 for neutral")


def validate(root: Path):
    report = Report()
    manifest_path = root / "manifest.json"
    decks_path = root / "decks.json"
    cards_path = root / "cards.jsonl"
    audio_dir = root / "audio"

    def load_object(path, label):
        if not path.is_file():
            report.error(label, "MISSING_FILE", f"{path.name} is missing")
            return None
        try:
            with path.open("r", encoding="utf-8") as handle:
                value = json.load(handle)
        except Exception as exc:
            report.error(label, "INVALID_JSON", f"{path.name} is not valid UTF-8 JSON: {exc}")
            return None
        if not isinstance(value, dict):
            report.error(label, "NOT_AN_OBJECT", f"{path.name} must contain a JSON object")
            return None
        return value

    manifest = load_object(manifest_path, "manifest.json")
    deck_document = load_object(decks_path, "decks.json")
    if manifest is None or deck_document is None or not cards_path.is_file() or not audio_dir.is_dir():
        if not cards_path.is_file():
            report.error("cards.jsonl", "MISSING_FILE", "cards.jsonl is missing")
        if not audio_dir.is_dir():
            report.error("audio/", "MISSING_DIRECTORY", "audio/ directory is missing")
        return report

    if manifest.get("schema") != SCHEMA:
        report.error("manifest.json", "SCHEMA_MISMATCH", f"schema must be {SCHEMA!r}")
    revision = manifest.get("revision")
    if not isinstance(revision, str) or not REVISION.match(revision):
        report.error("manifest.json", "BAD_REVISION", "revision must be 6–64 safe ASCII characters")
    generated = manifest.get("generatedAt")
    try:
        dt.datetime.fromisoformat(generated.replace("Z", "+00:00"))
        if not generated.endswith("Z"):
            raise ValueError("must end in Z")
    except Exception:
        report.error("manifest.json", "BAD_TIMESTAMP", "generatedAt must be an ISO-8601 UTC timestamp such as 2026-12-17T15:18:17Z")
    if deck_document.get("schema") != SCHEMA:
        report.error("decks.json", "SCHEMA_MISMATCH", f"schema must be {SCHEMA!r}")

    decks = {}
    deck_list = deck_document.get("decks")
    if not isinstance(deck_list, list) or not deck_list:
        report.error("decks.json", "BAD_DECKS", "decks must be a non-empty array")
        deck_list = []
    names = {}
    for index, deck in enumerate(deck_list):
        where = f"decks.json[{index}]"
        if not isinstance(deck, dict):
            report.error(where, "BAD_DECK", "each deck must be an object")
            continue
        deck_id, name, count = deck.get("id"), deck.get("name"), deck.get("cardCount")
        if not isinstance(deck_id, str) or not deck_id or any(ch.isspace() for ch in deck_id):
            report.error(where, "BAD_DECK_ID", "id must be a non-empty string without whitespace")
            continue
        if deck_id in decks:
            report.error(where, "DUPLICATE_DECK_ID", f"deck id {deck_id!r} appears more than once")
        if not isinstance(name, str) or not name.strip() or name != name.strip() or "::" in name[:2]:
            report.error(where, "BAD_DECK_NAME", "name must be a trimmed non-empty string; use Parent::Child for hierarchy")
        elif name in names:
            report.warn(where, "DUPLICATE_DECK_NAME", f"deck name {name!r} is also used by {names[name]}")
        else:
            names[name] = deck_id
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            report.error(where, "BAD_DECLARED_COUNT", "cardCount must be a positive integer")
        decks[deck_id] = {"name": name, "declared": count, "actual": 0}
    report.stats["decks"] = len(decks)

    cards = []
    ids = set()
    try:
        raw_lines = cards_path.read_bytes().decode("utf-8").splitlines()
    except Exception as exc:
        report.error("cards.jsonl", "INVALID_UTF8", f"could not decode cards.jsonl as UTF-8: {exc}")
        raw_lines = []
    if raw_lines and raw_lines[0].startswith("\ufeff"):
        report.error("cards.jsonl", "BOM", "remove the UTF-8 BOM; JSONL must start directly with {")
        raw_lines[0] = raw_lines[0].lstrip("\ufeff")
    for line_no, raw in enumerate(raw_lines, start=1):
        where = f"cards.jsonl:{line_no}"
        if not raw.strip():
            report.error(where, "BLANK_LINE", "remove blank lines from cards.jsonl")
            continue
        try:
            card = json.loads(raw)
        except Exception as exc:
            report.error(where, "INVALID_JSON", f"not valid JSON: {exc}")
            continue
        if not isinstance(card, dict):
            report.error(where, "NOT_AN_OBJECT", "each JSONL line must be one card object")
            continue
        cards.append(card)
        missing = [key for key in CARD_KEYS if key not in card]
        extra = sorted(set(card) - set(CARD_KEYS))
        if missing:
            report.error(where, "MISSING_FIELD", f"missing required field(s): {', '.join(missing)}")
        if extra:
            report.warn(where, "UNKNOWN_FIELD", f"fields ignored by Xue Cards: {', '.join(extra)}")

        card_id = card.get("id")
        if not isinstance(card_id, str) or not card_id or any(ch.isspace() or ord(ch) < 32 for ch in card_id):
            report.error(where, "BAD_CARD_ID", "id must be a non-empty string with no whitespace/control characters")
            label = where
        else:
            label = f"{where} ({card_id})"
            if card_id in ids:
                report.error(label, "DUPLICATE_CARD_ID", "each card id must be unique and stable")
            ids.add(card_id)
        deck_id = card.get("deck")
        if deck_id not in decks:
            report.error(label, "UNKNOWN_DECK", f"deck {deck_id!r} does not exist in decks.json")
        else:
            decks[deck_id]["actual"] += 1

        word = card.get("word")
        if not is_clean_text(word):
            report.error(label, "BAD_WORD", "word must be a trimmed non-empty string without newlines/tabs")
        elif HTML_TAG.search(word) or "\ufffd" in word:
            report.error(label, "MARKUP_IN_WORD", "word must be plain text, not HTML or replacement characters")
        alt = card.get("alt")
        if not isinstance(alt, str) or alt != alt.strip() or any(ord(ch) < 32 for ch in alt):
            report.error(label, "BAD_ALT", "alt must be a trimmed string; use an empty string when there is no alternate script")
        elif alt and alt == word:
            report.warn(label, "REDUNDANT_ALT", "alt equals word; use an empty string to avoid redundancy")
        elif HTML_TAG.search(alt) or "\ufffd" in alt:
            report.error(label, "MARKUP_IN_ALT", "alt must be plain text")

        meanings = card.get("meanings")
        if not isinstance(meanings, list) or not meanings:
            report.error(label, "BAD_MEANINGS", "meanings must be a non-empty array of English glosses")
        else:
            for sense_index, meaning in enumerate(meanings):
                if not is_clean_text(meaning):
                    report.error(label, "BAD_MEANING", f"meanings[{sense_index}] must be trimmed non-empty text on one line")
                elif HTML_TAG.search(meaning) or "\ufffd" in meaning:
                    report.error(label, "MARKUP_IN_MEANING", f"meanings[{sense_index}] must be plain text, not HTML/replacement characters")
            if len(set(meanings)) != len(meanings):
                report.warn(label, "DUPLICATE_MEANING", "the same gloss appears more than once")

        syllables = card.get("syllables")
        if not isinstance(syllables, list) or not syllables:
            report.error(label, "BAD_SYLLABLES", "syllables must be a non-empty array of {t, tone} objects")
        else:
            for syllable_index, token in enumerate(syllables):
                spot = f"{label} syllables[{syllable_index}]"
                if not isinstance(token, dict):
                    report.error(spot, "BAD_SYLLABLE", "each syllable must be an object like {\"t\":\"nǐ\",\"tone\":3}")
                    continue
                extra_syllable = sorted(set(token) - SYLLABLE_KEYS)
                if extra_syllable:
                    report.warn(spot, "UNKNOWN_SYLLABLE_FIELD", f"fields ignored by Xue Cards: {', '.join(extra_syllable)}")
                text, tone = token.get("t"), token.get("tone")
                if not isinstance(text, str) or not text or text != text.strip() or any(ch.isspace() or ord(ch) < 32 for ch in text):
                    report.error(spot, "BAD_PINYIN_TOKEN", "t must be one non-empty trimmed pinyin token without internal whitespace")
                    continue
                if isinstance(tone, bool) or not isinstance(tone, int) or tone not in (1, 2, 3, 4, 5):
                    report.error(spot, "BAD_TONE_NUMBER", "tone must be an integer from 1 to 5 (5 = neutral)")
                    continue
                if any(ch.isdigit() for ch in text):
                    report.error(spot, "NUMBERED_PINYIN", f"{text!r} still contains digits; convert numbered pinyin to tone marks and remove the digit")
                bad_chars = sorted({ch for ch in text.lower() if ch not in ALLOWED_PINYIN})
                if bad_chars:
                    report.warn(spot, "UNUSUAL_PINYIN_CHARACTER", f"{text!r} contains non-pinyin character(s): {' '.join(bad_chars)}")
                if any(ch in "vV" for ch in text):
                    report.warn(spot, "V_FOR_UMLAUT", f"{text!r} uses v; write ü (or ǖ ǘ ǚ ǜ with a tone mark) for learners")
                check_tone(spot, token, tone, report)
            report.stats["syllable_tokens"] += len(syllables)

        audio = card.get("audio")
        if not isinstance(audio, str):
            report.error(label, "BAD_AUDIO_FIELD", "audio must be a filename string or an empty string")
        elif audio == "":
            report.warn(label, "MISSING_AUDIO_REFERENCE", "no recording is linked; the Portal will not offer synced Hear it playback for this card")
        elif not AUDIO_NAME.match(audio):
            report.error(label, "BAD_AUDIO_NAME", f"audio filename {audio!r} must be 40 lowercase hex characters plus .mp3, e.g. 796a3a32ba21e984c595d3bd522321fed5d6316b.mp3")
        elif not (audio_dir / audio).is_file():
            report.error(label, "MISSING_AUDIO_FILE", f"audio/{audio} does not exist")
        else:
            report.stats["audio_references"] += 1

    actual_cards = len(cards)
    report.stats["cards"] = actual_cards
    for deck_id, info in decks.items():
        if info["actual"] == 0:
            report.error(f"decks.json ({deck_id})", "EMPTY_DECK", "deck has no cards")
        elif info["declared"] != info["actual"]:
            report.error(f"decks.json ({deck_id})", "COUNT_MISMATCH",
                         f"declares {info['declared']} cards but cards.jsonl has {info['actual']}")

    referenced = set()
    for card in cards:
        if isinstance(card.get("audio"), str) and card["audio"]:
            referenced.add(card["audio"])
    audio_files = sorted(p for p in audio_dir.iterdir() if p.is_file())
    mp3_names = {p.name for p in audio_files if p.suffix == ".mp3"}
    for path in audio_files:
        if path.suffix != ".mp3":
            report.error(f"audio/{path.name}", "NON_MP3_FILE", "audio/ may only contain referenced .mp3 recordings")
    for name in sorted(mp3_names - referenced):
        report.error(f"audio/{name}", "ORPHAN_AUDIO", "recording is not referenced by any card")
    for name in sorted(referenced - mp3_names):
        # Missing referenced files were already reported against their cards.
        pass
    for path in audio_files:
        if path.suffix != ".mp3":
            continue
        size = path.stat().st_size
        if size < 128:
            report.error(f"audio/{path.name}", "AUDIO_TOO_SMALL", f"{size} bytes is not a usable recording")
            continue
        with path.open("rb") as handle:
            header = handle.read(3)
        is_frame = len(header) >= 2 and header[0] == 0xFF and (header[1] & 0xE0) == 0xE0
        if not (header == b"ID3" or is_frame):
            report.error(f"audio/{path.name}", "NOT_MP3", "file does not begin with an MP3 frame sync or ID3 header")
    report.stats["audio_files"] = len(mp3_names)
    report.stats["audio_bytes"] = sum(p.stat().st_size for p in audio_files if p.suffix == ".mp3")

    for field, actual in (("decks", report.stats["decks"]), ("cards", report.stats["cards"]), ("audioClips", report.stats["audio_files"])):
        declared = manifest.get(field)
        if isinstance(declared, bool) or not isinstance(declared, int) or declared != actual:
            report.error("manifest.json", "MANIFEST_COUNT_MISMATCH", f"{field} declares {declared!r} but repository contains {actual}")
    if manifest.get("dataFiles") != ["decks.json", "cards.jsonl"]:
        report.warn("manifest.json", "UNEXPECTED_DATA_FILES", "dataFiles should list decks.json and cards.jsonl")
    if manifest.get("audioDirectory") != "audio":
        report.error("manifest.json", "BAD_AUDIO_DIRECTORY", "audioDirectory must be 'audio'")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[4], help="repository root (defaults to this repo)")
    parser.add_argument("--strict", action="store_true", help="treat format/tone warnings as errors")
    parser.add_argument("--json", action="store_true", help="emit machine-readable results")
    parser.add_argument("--max-details", type=int, default=20, help="maximum individual warnings to print in text mode")
    args = parser.parse_args()
    root = args.root.resolve()
    report = validate(root)
    failed = bool(report.errors) or (args.strict and bool(report.warnings))
    if args.json:
        payload = {
            "ok": not failed,
            "strict": args.strict,
            "root": str(root),
            "stats": dict(report.stats),
            "errors": report.errors,
            "warnings": report.warnings,
            "warningCounts": dict(report.warning_counts),
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        stats = report.stats
        print(f"Xue Cards deck validation: {root}")
        print(f"  {stats['cards']:,} cards · {stats['decks']} decks · {stats['audio_files']:,} MP3s · {stats['syllable_tokens']:,} pinyin tokens")
        if report.errors:
            print(f"\nERRORS ({len(report.errors)}):")
            for item in report.errors[: args.max_details]:
                print(f"  [{item['code']}] {item['where']}: {item['message']}")
            if len(report.errors) > args.max_details:
                print(f"  … {len(report.errors) - args.max_details} more; use --json for the full list")
        if report.warnings:
            print(f"\nWARNINGS ({len(report.warnings)}):")
            for code, count in sorted(report.warning_counts.items()):
                print(f"  {code}: {count}")
            for item in report.warnings[: args.max_details]:
                print(f"  [{item['code']}] {item['where']}: {item['message']}")
            if len(report.warnings) > args.max_details:
                print(f"  … {len(report.warnings) - args.max_details} more warning(s); use --json for the full list")
        if failed:
            if not report.errors and args.strict and report.warnings:
                print("\nFAILED: strict mode does not allow warnings.")
            else:
                print("\nFAILED: fix the errors above before committing.")
        else:
            note = " (warnings allowed in normal mode)" if report.warnings else ""
            print(f"\nOK{note}.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
