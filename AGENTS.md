# Agent guide

This repository is the Git sync source for the **Xue Cards** Mandarin flashcard applet on a Facebook Portal.

## Before editing vocabulary, decks, pinyin, definitions, or audio

Read and follow the repository skill:

**[`.agents/skills/xue-vocab-curator/SKILL.md`](.agents/skills/xue-vocab-curator/SKILL.md)**

It defines the card schema, correct tone-marked pinyin formatting, sense and script conventions, audio naming, stable IDs, and how to update the manifest.

After any content change, from the repository root:

```bash
python .agents/skills/xue-vocab-curator/scripts/finalize_deck.py
python .agents/skills/xue-vocab-curator/scripts/validate_deck.py
```

Fix every validation error and avoid introducing new warnings. Do not rewrite contributed cards outside the requested change. Only committed and pushed changes on `main` reach the Portal; it pulls content one way and its review progress is not stored here.
