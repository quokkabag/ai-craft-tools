# ai-craft-tools

The production toolchain behind **AI Craft**, a fully automated
English-language narration-story channel (YouTube Shorts / TikTok / X).
One operator, one AI agent, zero paid production services — every tool in
the chain is free and open.

## What's inside

- **`build_short.py`** — end-to-end Short assembly with ffmpeg:
  image-to-video segment concatenation, a zoompan closing shot, Kokoro
  TTS narration assembly, ASS subtitle burn-in, sidechain-ducked music
  bed (≥20 dB under narration), constant-gain mastering to −15 LUFS —
  *no loudnorm after mixing*, because dynamics processing pumps the bed
  back up and destroys the narration/music ratio — and an `astats`
  quality gate measured on the finished file, not on paper values.
- **`make_cover.py`** — PIL cover renderer built to a locked spec:
  1080×1920, heavy condensed caps, one keyword in brand red, fixed
  title-block geometry (centre at 48.6% of frame height) so every episode
  looks like the same show.
- **`check_copy.py` / `check_x_copy.py`** — pre-flight validators that
  catch the known failure classes *before* anything is typed into a
  browser: links in an X main post (they belong in the self-reply),
  multi-paragraph X text, X weighted length (CJK = 2, URL = 23),
  a schedule typed as 10:06 instead of 10:00, a missing BGM attribution
  line, a forgotten AI-content disclosure.
- **`new_daily_report.py`** — scaffolds the daily operations report
  (published / scheduled / engagement / metrics snapshot / retro) from
  the standard template.
- **`PRODUCTION_STANDARD.md`** — the factory standard the scripts
  implement: 62–75 s runtime band (TikTok Creator Rewards requires
  strictly >60 s), narration/music mixing ratios verified on the
  finished file, the unified cover-frame spec, free-tools-only rule.

## Pipeline at a glance

script → Kokoro narration (local, `am_michael`) → AI stills →
image-to-video clips → `build_short.py` → cover frame + thumbnail via
`make_cover.py` → copy validated by `check_copy.py` → scheduled publish →
metrics read back into a data ledger that decides the next episode.

14 episodes shipped to date with this chain, each produced end-to-end by
the pipeline above.

## License

MIT.
