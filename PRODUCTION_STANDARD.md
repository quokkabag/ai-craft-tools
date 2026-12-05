# AI Craft Short Video Production Standard

The factory standard the scripts in this repository implement. Every rule
below was earned from a measured failure or a measured win on shipped
episodes; the scripts encode the checks so the standard is enforced by the
build, not by memory.

## Script to the duration target

- Each story is an original English narration script with its own arc and
  visual variation.
- Aim the script at about 155 words so the finished video lands around 65
  seconds, inside the 62–75 second band.
- Keep the finished video at 62 to 75 seconds and never ship one below 62
  seconds: TikTok Creator Rewards requires videos strictly longer than
  1 minute (>60 s), so a video of exactly 60.0 seconds does NOT qualify —
  the 62-second floor carries the safety margin.
- Free tools only, and the best-performing free tool for each job. No paid
  TTS or paid services.

## Narration and music

- Produce the English narration locally (Kokoro TTS) by default.
- Pick a royalty-free music track whose mood matches the story's emotional
  register — not just its genre slot: a warm redemption story never gets a
  dark or dissonant bed.
- Mix the bed at least 20 dB under the narration stem and master with a
  ratio-preserving constant gain — NEVER run loudnorm or any dynamics pass
  after mixing, because it pumps the quiet music sections back up and
  destroys the ratio. Verify on the FINISHED file: measure the genuinely
  music-only moments (the head before narration starts, the pauses between
  lines) with astats — they must sit at least 15 dB below the narration
  windows. A mix that only passes on paper fails the check.
- Use a track whose licence covers all platforms you publish to (a
  platform music-library licence covers only that platform), and add an
  attribution line to the video description when the licence requires one.

## Cover frame and video build

- Open the video with a cover frame of about 1.2 seconds carrying a 3 to
  6 word hook in heavy condensed capitals, white face, black outline.
- Colour one keyword in the hook in brand red and place a red brand tag on
  the frame. Title-block geometry is locked (see `make_cover.py`) so every
  episode looks like the same show.
- Export a standalone cover JPG in the same style for use as the thumbnail.
- Build in 9:16 vertical. Visual route priority: real-motion footage
  first (AI video generation by default; licence-clean stock footage when
  generation is down, slow, or a shot keeps failing); animated stills
  (zoompan) are the last resort only. Every shot must be attractive and
  must fit its story beat — a hard quality gate, not a preference.
- Stock footage only from licence-clean free sources (e.g. Pexels,
  Pixabay), with a source record kept for every clip. Add original
  narration and editing to any stock cut so the result stays clear of
  reused-content rules.
- Premium generation services (Flow / Veo class) are for occasional
  premium pieces only — their credits are a scarce paid resource.

## Cinematography layer: one locked style module per episode

- Build every generated shot's prompt as **[scene] + [style module]** from
  a cinematography reference library. The scene states only who is where
  doing what, with all style words stripped out; the module carries the
  look in six layers (anchor · lighting · colour · texture · composition ·
  mood).
- Lock ONE style module per episode and reuse it verbatim on every shot —
  never re-word it per shot. Multi-shot style drift comes from
  hand-writing a different style description for each shot.
  Memory/flashback passages may switch to a designated second module for
  that passage only.
- For video prompts, drop the composition layer and use the module's
  movement variant (state how much the subject moves — emotional
  close-ups: body still, only the gaze changes).
- When a frame looks wrong, diagnose before re-rolling, in this order:
  **lighting → texture → colour → composition** (the layer whose removal
  collapses the image most gets checked first). Change only one or two
  layers per retry.
- The module governs photographic feel only; layout stays with the cover
  spec, and character consistency stays with character assets/reference
  images — three separate locks.

## Factory check before reporting done

- Check duration, cover frame, hook, brand tag, BGM level, narration
  clarity, AI-content disclosure at publish time, and the standalone cover
  JPG before an episode counts as done. Check every shot for visual pull
  and content fit: a dull shot, or one that does not match its narration
  beat, fails and gets replaced, whichever route produced it.
- An episode that fails a check goes back for rework; never report it done
  with a known gap.
- Keep a rolling stock of 3 to 5 finished videos plus 2 scripts; flag the
  stock when it falls below 2 finished videos.
- File every finished episode into the channel asset library at
  completion, with metadata: title used, hook, specs, BGM and attribution,
  file hash, cover path, production route per shot, known flaws. A
  finished video that is not filed does not count as done.
