# Anki deck · HSK vocabulary for Xue Cards

This repository is the sync source for the **Xue Cards** applet on my Portal.
It is exported from my local Anki collection.

- **16,173 cards** across **9 decks**
- **10,314 Mandarin pronunciation recordings** in `audio/`
- Revision: `77375bb911bad47e`
- Generated: 2026-12-17T15:18:17Z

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
