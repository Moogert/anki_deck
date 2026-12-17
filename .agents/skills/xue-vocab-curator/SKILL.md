---
name: xue-vocab-curator
description: Format, repair, review, and validate Mandarin vocabulary cards for this repository's Xue Cards GitHub deck. Use when adding, editing, converting, or quality-checking cards, decks, pinyin, English senses, audio references, JSONL, or manifest/revision metadata in anki_deck.
---

# Xue Vocab Curator

Use this skill whenever you touch vocabulary in this repository. The repo is the
single source for an **offline Mandarin flashcard applet on a Facebook Portal**.
Each commit can reach the device on its next sync, so format and pronunciation
errors are visible immediately. Your job is to produce accurate, consistent,
plain-text UTF-8 records that the existing app can consume without code changes.

## Non-negotiables

- **Preserve other people's cards and decks.** Edit only the records the user asked
  you to add, change, or repair. Do not rewrite the whole 16k-card file, reorder
  existing lines, or regenerate exported HSK decks unless explicitly asked.
- **Never change a stable `id`** for an existing word/card or a deck `id`. Portal
  review progress is keyed to them. Add new ids; do not recycle old ones.
- **Keep the published schema.** The app ignores unknown fields and may reject a
  snapshot whose manifest counts do not match. Do not invent new top-level keys or
  change `schema` from `xue-anki-export/v1`.
- **UTF-8, plain text, one JSON object per line.** No BOM, no comments, no Markdown
  fences, no trailing commas, no HTML/Markdown markup, no replacement characters.
- **Do not fabricate Mandarin.** Pinyin, tones, definitions, script variants and
  audio must be verified. If a reading, sense or recording is uncertain, flag it
  for the user rather than guessing.
- **Do not alter audio or exported HSK records as a formatting shortcut.** Only
  touch audio when the user supplied or approved it, and keep unreferenced/orphan
  clips out of the repo.

## Repository layout

```text
manifest.json     schema, revision, counts, generatedAt, data file names
decks.json        {"schema":"xue-anki-export/v1","decks":[{id,name,cardCount}, …]}
cards.jsonl       one compact card object per line; authoritative card list
audio/            referenced MP3s, lowercase 40-hex-character ASCII filenames
README.md         human summary (counts, decks, format); keep its totals current
```

`manifest.json` counts must equal reality: `decks` = length of `decks` array,
`cards` = number of JSONL records, `audioClips` = number of MP3 files in `audio/`.
Each deck's `cardCount` must equal the number of cards assigned to its id.

The repository also carries `scripts/validate_deck.py` and
`scripts/finalize_deck.py` in this skill directory. Run them from the repo root:

```bash
python .agents/skills/xue-vocab-curator/scripts/validate_deck.py
python .agents/skills/xue-vocab-curator/scripts/finalize_deck.py
python .agents/skills/xue-vocab-curator/scripts/validate_deck.py --strict
```

`--json` gives full machine-readable diagnostics. Normal validation exits nonzero
only for structural errors. `--strict` also fails on formatting/tone warnings.

## Card schema

Every line of `cards.jsonl` is one object with exactly these fields in this order:

```json
{"id":"c1727276928107","deck":"d1783980881933","word":"爱","alt":"愛","syllables":[{"t":"ài","tone":4}],"meanings":["to love; to be fond of; to like","affection","to be inclined (to do sth); to tend to (happen)"],"audio":"796a3a32ba21e984c595d3bd522321fed5d6316b.mp3"}
```

This is an existing repo card showing the canonical shape. Never copy its id for a
new entry.

| Field | Type | Rule |
|---|---|---|
| `id` | string | Globally unique, non-empty, no whitespace/control chars. Existing Anki exports use `c` + the numeric Anki card id. New manual cards may use another stable ASCII scheme, but never reuse an id for a different word. |
| `deck` | string | Must match an `id` in `decks.json`. Reuse the right existing deck when the user names one; add a deck only when needed. |
| `word` | string | Trimmed non-empty plain text shown on the card front. Primary Hanzi/word or full Chinese sentence, including punctuation/spaces that belong in the prompt. No HTML or trailing ASCII spaces. |
| `alt` | string | Other script form when genuinely different (for example `"word":"爱","alt":"愛"`), otherwise `""`. Never put pinyin, English or a second unrelated word here. |
| `syllables` | array | Non-empty ordered array of spoken syllables: `{"t":"pinyin token","tone":1|2|3|4|5}`. Details below. |
| `meanings` | array | Non-empty ordered array of English glosses. First entry is the primary meaning; additional entries are separate senses. Each is a single plain-text string. |
| `audio` | string | Filename only, e.g. `796a3a32ba21e984c595d3bd522321fed5d6316b.mp3`; it must exist under `audio/`. Use `""` only when no recording is available (validator warns). |

No `tags`, `notes`, `source`, Anki scheduling fields or other extras are consumed by
the Portal. Put usage/domain guidance into `meanings`; do not add arbitrary fields.

## Formatting `word` and `alt`

1. **Use the script the user/deck teaches.** A Simplified-first Hanzi deck normally
   puts Simplified in `word` and the accurate Traditional form in `alt`. A
   Traditional-first deck does the reverse. Empty `alt` when both scripts are the
   same or no distinct alternate applies. Never produce a mechanical
   character-by-character conversion; check variant characters in context.
2. **Keep the prompt clean.** Examples: `"爱"`, `"冰淇淋"`, `"对不起"`,
   `"开 / 关"` (spaces around slash for two alternatives), `"洗手间在哪里？"`.
   Keep sentence punctuation. Do not include `[sound:…]`, `<br>`, Markdown,
   numbering, pinyin or English in `word`.
3. **Mixed-language technical prompts are allowed.** Preserve Latin casing and
   Chinese punctuation, e.g. `"56个测试都通过了，我推送到 GitHub。"`.
4. **One pronunciation per spoken Mandarin syllable, in order.** Do not add
   pinyin tokens for Latin words, digits read as English letters, punctuation,
   spaces or slashes unless that is how the supplied phrase is actually spoken.
   For a slash list such as `开 / 关`, include tokens for both alternatives in
   order.

## Pinyin and tones — the most common source of errors

`syllables` drives the coloured pronunciation line. The most learner-friendly,
and the expected format for **new or edited cards**, is **one spoken syllable per
token**, with lowercase tone-marked Hanyu Pinyin and the matching numeric tone.

| Tone | Diacritic | Examples | `tone` |
|---|---|---|---:|
| 1 high level | macron: ā ē ī ō ū ǖ | mā, hē, yī, gōng | 1 |
| 2 rising | acute: á é í ó ú ǘ | má, hé, yí, tóng | 2 |
| 3 dipping | caron: ǎ ě ǐ ǒ ǔ ǚ | mǎ, hěn, nǐ, hǎo | 3 |
| 4 falling | grave: à è ì ò ù ǜ | mà, kè, xiè, zài | 4 |
| neutral / light | no mark | ma, de, zi, xie (second syllable), le | 5 |

### Write tone marks correctly

- Put the mark on **a** or **e** if present: hǎo, xiè, jiào, kuài, xiǎo.
- In **ou**, mark the **o**: hǒu, dōu, gòu. In **iu/ui**, mark the final vowel:
  jiǔ, duì, shuǐ, guì.
- Write **ü** with its two dots (never `v`) and put the tone on it:
  `lǜ`, `nǚ`, `qù` is plain u after q; `yǔ`, `jué`, `xuě`, `yuán` follow
  standard spelling. With numbered input, `lv4` → `lǜ`, `nv3` → `nǚ`.
- No space inside one syllable; no digits in `t`. `ni3` is **wrong** output;
  convert to `{"t":"nǐ","tone":3}`. A capitalized sentence-initial letter is
  tolerated (`Wǒ`), but lowercase is preferred for vocabulary entries.
- Neutral syllables have no accent and `tone:5`: `xiè xie` → `[{"t":"xiè","tone":4},{"t":"xie","tone":5}]`;
  `péng you` → 2 then neutral 5.
- Erhua and contractions follow actual pronunciation, e.g. `nà huìr` may be
  tokenized as spoken; don't force a token count equal to Hanzi count when the
  phrase legitimately differs.

### Examples that catch mistakes

| Card | Correct syllables |
|---|---|
| 你好 | `nǐ` (3), `hǎo` (3) |
| 谢谢 | `xiè` (4), `xie` (5) |
| 对不起 | `duì` (4), `bu` (5), `qǐ` (3) |
| 冰淇淋 | `bīng` (1), `qí` (2), `lín` (2) |
| 银行 (bank) | `yín` (2), `háng` (2) — 行 is háng here, not xíng |
| 音乐 | `yīn` (1), `yuè` (4) — 乐 is yuè here, not lè |
| 睡觉 | `shuì` (4), `jiào` (4) |

For polyphones and technical/specialist vocabulary, verify the reading in
context using a reliable dictionary or the user's supplied source. Do not blindly
reuse a default single-character reading. Preserve intentional tone-sandhi
readings already present in a source card (for example `bú kè qi` may appear as
`bú` tone 2 before a fourth tone), and make the number agree with the written
mark. For normal new headwords, use the standard dictionary reading unless the
user asks to display sandhi.

### Why warnings say `GROUPED_TONES`

Some older HSK records (57 rows) and parts of the contributed LaserBot deck store
several syllables in one token, e.g. `{"t":"jīxièbì","tone":1}` or `"wèntí"`.
Those cards still display verbatim, but if a token contains multiple tone marks
the app intentionally renders it in neutral slate rather than showing a misleading
single tone colour. **Leave legacy rows alone unless you are editing them.** For
new cards, split into `jī` tone 1, `xiè` tone 4, `bì` tone 4; and `wèn` tone 4,
`tí` tone 2. Then every syllable gets its own accurate colour.

## Formatting `meanings`

- Put the most useful concise English translation first. Examples:
  `"hello; hi"`, `"to love; to be fond of; to like"`, `"ice cream"`.
- Put additional distinct senses in later array elements, not in one giant
  string: `["to like; to be fond of","interest; hobby"]`.
- Use plain UTF-8 punctuation. Semicolons separate near-synonyms inside one
  sense; additional senses are separate entries. No newlines, HTML tags, Markdown
  bullets, trailing periods unless part of a phrase, or empty strings.
- Technical/domain meaning is welcome when accurate: `"Wire / cable / beam line"`
  or a short bracketed context label. Do not paste unrelated personal notes.
- Remove duplication and check simplified/traditional entries have appropriate
  definitions for their primary script.

## Adding a deck or card IDs

`decks.json` shape:

```json
{
  "schema": "xue-anki-export/v1",
  "decks": [
    {"id": "d1842907312", "name": "LaserBot Engineering (HSK 1 + Presentation)", "cardCount": 137}
  ]
}
```

- Reuse an existing deck id when adding to an existing deck. Only change its
  `name` for a requested rename; ids stay stable. `Parent::Child` expresses
  hierarchy in Anki exports. App shows the last segment, and a trailing
  `" (subtitle)"` becomes the tile subtitle.
- For a genuinely new standalone deck, create a new unique `id` and a clear
  learner-facing `name`. Card `deck` fields reference that id.
- New card ids must not collide with any existing id. The exporter uses `c` plus
  Anki's stable numeric card id. For manually contributed cards, keep the id
  scheme used by that contributor/deck; the validator enforces uniqueness, not
  a particular prefix.
- `finalize_deck.py` fills `cardCount` from the actual cards; run it after edits.

## Adding or replacing audio

- A referenced clip must be a real MP3 under `audio/` and pronounce the front
  word/sentence (including all alternatives listed on that card). Check it is
  clear, not truncated and not a different word. Do not synthesize a bogus clip or
  copy an existing clip from a different pronunciation unless the audio truly
  matches.
- Filenames are **exactly 40 lowercase hexadecimal characters + `.mp3`**, e.g.
  `d8ece34ead9185e5b5ed5c600625cb041df44b26.mp3`. Existing names are opaque ids
  inherited from the exporters; they are **not required to equal SHA-1 of the
  file bytes**. New unique names can use a fresh SHA-1 of the exact audio bytes or
  the contributor's existing naming scheme, but stay within the 40-hex pattern.
- Store only the basename in `"audio"`, never `audio/...`, a URL, Chinese filename
  or original Anki `[sound:…]` wrapper.
- Every non-empty reference must exist and every file in `audio/` should be
  referenced. Reuse the same filename only when two cards intentionally share the
  identical recording. Keep binary files out of text diffs; `.gitattributes`
  already marks `*.mp3 binary`.
- If the user supplies a vocabulary list without audio, set `"audio":""` and warn
  them that those cards will have no `Hear it` button on this Portal; do not invent
  or scrape unapproved recordings.

## Workflow for a vocabulary contribution

1. **Read the user's source.** Usually a spreadsheet/CSV/TSV, text list, or their
   local Anki export. Preserve their intended entries and note any ambiguous
   polyphones, missing meanings, duplicates or uncertain scripts.
2. **Inspect existing ids/decks first.** Decide whether the new cards belong to a
   new deck or existing deck. Do not clobber another contributor's rows.
3. **Convert to canonical records.** Validate each pinyin mark against its tone
   number, convert numbered pinyin, split syllables, normalize whitespace and
   Unicode (NFC) carefully, remove markup, and choose stable ids. For a large
   programmatic edit, parse JSON rather than using fragile regex replacements.
4. **Write only affected files.** Append compact single-line JSON objects to
   `cards.jsonl` (preserve existing line text). Add new audio bytes and update
   `decks.json` when needed.
5. **Finalize metadata.** From repo root run:

   ```bash
   python .agents/skills/xue-vocab-curator/scripts/finalize_deck.py
   ```

   It normalizes JSONL line endings, recomputes `cardCount`, `decks`, `cards`,
   `audioClips`, a deterministic content revision and UTC `generatedAt`, and writes
   `manifest.json`. Never leave content changed with an unchanged revision: the
   Portal would skip the update.

6. **Validate.**

   ```bash
   python .agents/skills/xue-vocab-curator/scripts/validate_deck.py --json > validation.json
   ```

   Fix every error. Aim for **zero warnings on the card ids you added or edited**;
   historical `GROUPED_TONES` warnings on untouched legacy rows are acceptable.
   `--strict` is appropriate only when the whole repo is clean; the imported HSK
   and LaserBot decks currently have legacy grouped tokens (and two arrow
   annotation tokens in a contributed phrase), so whole-repo strict mode
   intentionally reports those historical warnings. Do not silence warnings by
   editing unrelated cards, and do not commit a saved validation report.

7. **Update `README.md`** totals/deck inventory if counts changed. Then inspect
   `git status --short` and `git diff --stat` (and a small `git diff -- cards.jsonl`
   if helpful), ensuring only intended files changed. Commit with a descriptive
   message and push only when the user asked you to publish.

The Portal pulls `main` automatically on its next launch/resume or when the user
taps **Sync now**. It validates manifest revision and counts before replacing the
offline snapshot. Do not tell the user the Portal has new cards until a commit is
actually on `main`; syncing is one-way and your local commit alone is not deployed.

## Quick pre-commit checklist

- [ ] Each requested word has correct Hanzi, optional alternate script, and
  accurate context-appropriate pinyin/tone numbers.
- [ ] New cards use one syllable per token, real tone marks, no digits/`v`, neutral
  tone marked 5, and no grouped-token warnings on touched rows.
- [ ] English senses are clear, plain text, in useful order, with markup removed.
- [ ] Every id/deck id is unique/stable and points to an existing deck.
- [ ] Every non-empty audio reference exists under `audio/`; no orphans; new audio
  actually matches the card.
- [ ] `finalize_deck.py` ran; manifest counts/revision changed when content did.
- [ ] Validator has zero errors and no warnings attributable to new/edited rows.
- [ ] Only intended cards/decks/audio/docs changed; no personal Anki history,
  validation reports, temp files or secrets were added.
