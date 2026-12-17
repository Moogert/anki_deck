# Anki deck · HSK and technical Mandarin vocabulary for Xue Cards

This repository is the sync source for the **Xue Cards** applet on my Portal.
It contains the export from my local Anki collection plus curated technical vocabulary.

- **16,397 cards** across **12 decks**
- **10,538 Mandarin pronunciation recordings** in `audio/`
- Revision: `c6f9b25bd3e87be4`
- Generated: 2026-12-17T18:27:47Z

## Decks

- ALL HSK V2 — 66 cards
- HSK 3.0 Level 1 — 711 cards
- HSK 3.0 Level 2 — 1,048 cards
- HSK 3.0 Level 3 — 1,420 cards
- HSK 3.0 Level 4 — 1,462 cards
- HSK 3.0 Level 5 — 1,607 cards
- HSK 3.0 Level 6 — 1,674 cards
- HSK 3.0 Level 7-9 — 8,048 cards

- LaserBot Engineering (HSK 1 + Presentation) — 137 cards
- Mathematics Terms — 64 cards
- Computer Science Terms — 80 cards
- Electrical Engineering Terms — 80 cards

The three technical decks add **224 cards and 224 Mandarin audio clips** with Simplified/Traditional scripts, one-syllable-per-token tone-marked pinyin, plain English definitions, and stable ASCII ids (`math001…`, `cs001…`, `ee001…`). Mathematics covers algebra, calculus, linear algebra, topology, probability/statistics; Computer Science covers programming, data structures, algorithms, operating systems, databases, networking, Git, security and machine learning; Electrical Engineering covers circuits, components, electromagnetism, AC analysis, electronics and digital logic. Existing HSK and LaserBot records are unchanged.

## Contributing vocabulary — agent skill

Other LLMs and human helpers should start with the repo-local
**[Xue Vocab Curator skill](.agents/skills/xue-vocab-curator/SKILL.md)**. It explains
the JSONL schema, one-syllable-per-token tone-marked pinyin, Simplified/Traditional
fields, plain-text English senses, stable IDs, MP3 naming, manifest revisions, and
the pre-commit workflow. `AGENTS.md` and `CLAUDE.md` point agents to it.

After changing cards, audio or decks, recompute metadata and validate:

```bash
python .agents/skills/xue-vocab-curator/scripts/finalize_deck.py
python .agents/skills/xue-vocab-curator/scripts/validate_deck.py
```

The validator emits structured warnings/errors (`--json`) and has a `--strict`
mode. Legacy imported records with grouped pinyin tokens are tolerated as warnings;
new vocabulary should use one syllable per token for accurate tone colours.

## Format

`manifest.json` identifies the schema revision and counts. `decks.json` lists deck
ids and names. `cards.jsonl` has one UTF-8 JSON card per line with the primary
Hanzi, alternative script when different, tone-coloured pinyin syllables, English
senses, and the ASCII-named MP3 in `audio/`.

Only vocabulary content and its pronunciation audio are exported. Personal review
history, scheduling state, tags and account details stay in local Anki.

The companion app treats this as a read-only, one-way content source. You can edit
the export with `tools/export_anki.py` in the Xue Cards workspace and push a new
commit; the Portal picks up the new manifest revision on its next sync.
