#!/usr/bin/env python3
"""Three-platform pre-flight validator for AI Craft publishing jobs.

Validates a JSON job file BEFORE anything is typed into a browser, so the
known failure classes (X link in main post, multi-paragraph X text, schedule
set to 10:06 instead of 10:00, YouTube description missing its BGM
attribution, AI disclosure/label forgotten) are caught on the ground.

Job file schema (all platform sections optional, but at least one required):

  {
    "id": "S7",
    "line": "S",                                    // "S" (default) or "L"
    "market_basis": "R5 + R12 — 研究 §1.1 ...",      // REQUIRED (R12 gate):
                                                    // must cite >=1 R-number
                                                    // token (e.g. R5) and a
                                                    // § reference
    "schedule": "2026-11-28T10:00:00+08:00",        // optional global default
    "youtube": {
      "kind": "video",                              // default "video"
      "title": "...",                               // required, <=100 chars
      "description": "...",                         // required
      "bgm": "Canon in D Major",                    // if present, description
                                                    // MUST carry the matching
                                                    // Kevin MacLeod attribution;
                                                    // also drives the TikTok
                                                    // caption attribution check
      "required_hashtags": ["#shorts", "#storytime", "#aistory"],
                                                    // S-line default. L-line
                                                    // ("line": "L"): #shorts NOT
                                                    // required; instead a
                                                    // non-empty "playlist"
                                                    // field is required
      "playlist": "AI Stories — Long",              // required for L-line
      "ai_disclosure": true,                        // MUST be true for video
      "schedule": "2026-11-28 10:00"                // per-platform override
    },
    "x": {
      "text": "...",                                // single paragraph, no link,
                                                    // <=280 weighted chars
      "allow_long_post": false,                     // X Plus override: cap
                                                    // becomes 2000 weighted;
                                                    // using it must be noted
                                                    // in the publish record
      "schedule": "..."
    },
    "tiktok": {
      "caption": "...",                             // non-empty, <=2200 chars,
                                                    // hashtags <=5, no #fyp,
                                                    // no "true story" / no
                                                    // #truestory (2026-11-25
                                                    // honesty decision);
                                                    // if the job has a bgm,
                                                    // caption MUST name
                                                    // Kevin MacLeod
      "bgm": "Canon in D Major",                    // optional per-section bgm
      "ai_label": true,                             // MUST be true for our videos
      "schedule": "..."
    }
  }

Schedule rules (SKILL.md §1.3): datetime must parse, minutes must be exactly
:00 (and seconds :00 when present), and the time must be in the future.
Naive datetimes are read as Asia/Shanghai.

Usage:
  check_copy.py job.json
  check_copy.py --now 2026-11-25T15:00:00+08:00 job.json   // test hook

Exit code: 0 = all PASS, 1 = any FAIL, 2 = usage / unreadable job file.
"""

import datetime as dt
import json
import re
import sys
import unicodedata
from pathlib import Path

try:
    from zoneinfo import ZoneInfo

    TZ = ZoneInfo("Asia/Shanghai")
except Exception:  # pragma: no cover
    TZ = dt.timezone(dt.timedelta(hours=8), "Asia/Shanghai")

# --- X rules: same link patterns as check_x_copy.py -------------------------
LINK_PATTERNS = [
    r"https?://\S+",
    r"www\.\S+",
    r"\bt\.co/\S+",
    r"\b(?:youtube\.com|youtu\.be|x\.com|twitter\.com|tiktok\.com|github\.com|huggingface\.co)/\S+",
]
X_WEIGHTED_LIMIT = 280
X_LONG_LIMIT = 2000
URL_WEIGHT = 23
YOUTUBE_TITLE_LIMIT = 100
TIKTOK_CAPTION_LIMIT = 2200
TIKTOK_HASHTAG_LIMIT = 5
DEFAULT_YT_HASHTAGS = ["#shorts", "#storytime", "#aistory"]
_URL_RE = re.compile("|".join(f"(?:{p})" for p in LINK_PATTERNS))


def x_weighted_len(text: str) -> int:
    """X weighted length: URLs count 23 flat; wide/fullwidth chars and
    most emoji count 2; everything else counts 1.
    Identical logic to check_x_copy.py — keep the two in sync."""
    total = 0

    def _url_sub(_m: re.Match) -> str:
        nonlocal total
        total += URL_WEIGHT
        return ""

    rest = _URL_RE.sub(_url_sub, text)
    for ch in rest:
        if unicodedata.east_asian_width(ch) in ("W", "F"):
            total += 2
        elif ord(ch) >= 0x1F000 or ch in "☀☁☂☃★☆♠♣♥♦♪":
            total += 2
        else:
            total += 1
    return total


class Report:
    def __init__(self) -> None:
        self.fails = 0
        self.passes = 0

    def line(self, platform: str, field: str, ok: bool, detail: str = "") -> None:
        tag = "PASS" if ok else "FAIL"
        if ok:
            self.passes += 1
        else:
            self.fails += 1
        suffix = f" — {detail}" if detail else ""
        print(f"[{platform}] {field}: {tag}{suffix}")


def check_schedule(rep: Report, platform: str, value, now: dt.datetime) -> None:
    if value is None:
        return
    field = "schedule"
    if not isinstance(value, str) or not value.strip():
        rep.line(platform, field, False, f"not a datetime string: {value!r}")
        return
    raw = value.strip()
    parsed = None
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M%z", "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"):
        try:
            candidate = dt.datetime.strptime(raw.replace("+08:00", "+0800").replace("Z", "+0000"), fmt)
            parsed = candidate
            break
        except ValueError:
            continue
    if parsed is None:
        try:
            parsed = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            parsed = None
    if parsed is None:
        rep.line(platform, field, False, f"unparseable datetime: {raw!r} (want e.g. 2026-11-28T10:00:00+08:00)")
        return
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=TZ)
    if parsed.minute != 0 or parsed.second != 0:
        rep.line(platform, field, False,
                 f"{raw!r} is not on the hour — schedules must be exactly :00 (got :{parsed.minute:02d})")
        return
    if parsed <= now:
        rep.line(platform, field, False, f"{raw!r} is not in the future (now {now.isoformat()})")
        return
    rep.line(platform, field, True, raw)


def check_youtube(rep: Report, yt: dict, now: dt.datetime, global_schedule, line: str = "S") -> None:
    p = "YouTube"
    kind = yt.get("kind", "video")

    title = yt.get("title")
    if not isinstance(title, str) or not title.strip():
        rep.line(p, "title", False, "missing or empty")
    elif len(title) > YOUTUBE_TITLE_LIMIT:
        rep.line(p, "title", False, f"{len(title)} chars > {YOUTUBE_TITLE_LIMIT} limit")
    else:
        rep.line(p, "title", True, f"{len(title)} chars")

    desc = yt.get("description")
    if not isinstance(desc, str) or not desc.strip():
        rep.line(p, "description", False, "missing or empty")
        desc = ""
    else:
        rep.line(p, "description", True, f"{len(desc)} chars")

    bgm = yt.get("bgm")
    if bgm:
        # Accepted attribution forms (see references/copy-templates.md §1):
        #   "Music: ... Kevin MacLeod ..."
        #   "\"<Track>\" Kevin MacLeod (incompetech.com), Licensed under ..."
        track = re.escape(str(bgm))
        pat_music = re.compile(r"Music:\s*[^\n]*Kevin MacLeod", re.IGNORECASE)
        pat_template = re.compile(rf"[\"“]?{track}[\"”]?\s+Kevin MacLeod", re.IGNORECASE)
        if pat_music.search(desc) or pat_template.search(desc):
            rep.line(p, "bgm_attribution", True, f"attribution for {bgm!r} present")
        else:
            rep.line(p, "bgm_attribution", False,
                     f"bgm is {bgm!r} but description has no matching Kevin MacLeod attribution line")
    else:
        rep.line(p, "bgm_attribution", True, "no bgm field — check skipped")

    if line == "L":
        # L-line (16:9 long-form): #shorts is NOT required; a non-empty
        # playlist field IS required (long videos go to the playlist named
        # in the job — default suggestion "AI Stories — Long").
        playlist = yt.get("playlist")
        if not isinstance(playlist, str) or not playlist.strip():
            rep.line(p, "playlist", False,
                     "L-line job must name a non-empty 'playlist' (e.g. 'AI Stories — Long')")
        else:
            rep.line(p, "playlist", True, playlist.strip())
        required = yt.get("required_hashtags", [])
    else:
        required = yt.get("required_hashtags", DEFAULT_YT_HASHTAGS)
    missing = [t for t in required if t not in desc]
    if missing:
        rep.line(p, "hashtags", False, f"missing required hashtags: {', '.join(missing)}")
    elif required:
        rep.line(p, "hashtags", True, f"all {len(required)} required hashtags present")
    else:
        rep.line(p, "hashtags", True, "no required hashtags for this line")

    if kind == "video":
        if yt.get("ai_disclosure") is True:
            rep.line(p, "ai_disclosure", True, "true (required for our videos)")
        else:
            rep.line(p, "ai_disclosure", False,
                     "must be true for video (altered/synthetic = Yes); text/image posts must not use this job type")
    else:
        rep.line(p, "ai_disclosure", True, f"kind={kind!r} — video rule not applied")

    check_schedule(rep, p, yt.get("schedule", global_schedule), now)


def check_x(rep: Report, x: dict, now: dt.datetime, global_schedule) -> None:
    p = "X"
    text = x.get("text")
    if not isinstance(text, str) or not text.strip():
        rep.line(p, "text", False, "missing or empty")
        text = ""
    else:
        rep.line(p, "text", True, "present")

    if text:
        if "\n" in text.strip() or "\r" in text.strip():
            rep.line(p, "single_paragraph", False,
                     "contains newline(s): main posts must be a SINGLE paragraph (split into self-replies)")
        else:
            rep.line(p, "single_paragraph", True)

        link_hit = None
        for pat in LINK_PATTERNS:
            m = re.search(pat, text)
            if m:
                link_hit = m.group(0)
                break
        if link_hit:
            rep.line(p, "no_link_in_main_post", False,
                     f"contains a link ({link_hit!r}): links belong ONLY in the self-reply")
        else:
            rep.line(p, "no_link_in_main_post", True)

        w = x_weighted_len(text.strip())
        allow_long = x.get("allow_long_post") is True
        limit = X_LONG_LIMIT if allow_long else X_WEIGHTED_LIMIT
        if w > limit:
            mode = " (allow_long_post override, X Plus)" if allow_long else ""
            rep.line(p, "weighted_length", False,
                     f"{w} weighted chars > {limit}{mode} — >280 FAILs unless the job "
                     "sets allow_long_post: true (cap 2000; override use must be noted "
                     "in the publish record)")
        else:
            note = " (allow_long_post override in use — note it in the publish record)" \
                if allow_long and w > X_WEIGHTED_LIMIT else ""
            rep.line(p, "weighted_length", True, f"{w}/{limit} weighted chars{note}")

    check_schedule(rep, p, x.get("schedule", global_schedule), now)


def check_tiktok(rep: Report, tt: dict, now: dt.datetime, global_schedule, job_bgm=None) -> None:
    p = "TikTok"
    kind = tt.get("kind", "video")
    caption = tt.get("caption")
    if not isinstance(caption, str) or not caption.strip():
        rep.line(p, "caption", False, "missing or empty")
        caption = ""
    elif len(caption) > TIKTOK_CAPTION_LIMIT:
        rep.line(p, "caption", False, f"{len(caption)} chars > {TIKTOK_CAPTION_LIMIT} limit")
    else:
        rep.line(p, "caption", True, f"{len(caption)} chars")

    if caption:
        tags = re.findall(r"#\w+", caption)
        if not tags:
            rep.line(p, "hashtags", False, "caption has no hashtags")
        elif len(tags) > TIKTOK_HASHTAG_LIMIT:
            rep.line(p, "hashtags", False,
                     f"{len(tags)} hashtags > {TIKTOK_HASHTAG_LIMIT} max: {', '.join(tags)}")
        elif any(t.lower() == "#fyp" for t in tags):
            rep.line(p, "hashtags", False, "#fyp is banned (SKILL.md §5.3) — remove it")
        else:
            rep.line(p, "hashtags", True, f"{len(tags)} hashtag(s): {', '.join(tags[:5])}")

        # Caption honesty (project decision, 2026-11-25):
        # our stories are AI fiction — the caption must not claim truth.
        # "true story" (any case) and the #truestory hashtag are both
        # truth claims and are banned; the standard opener is "Story time:".
        honesty_hits = []
        if re.search(r"true\s+story", caption, re.IGNORECASE):
            honesty_hits.append("'true story' wording")
        if any(t.lower() == "#truestory" for t in tags):
            honesty_hits.append("#truestory hashtag")
        if honesty_hits:
            rep.line(p, "caption_honesty", False,
                     f"caption claims truth ({'; '.join(honesty_hits)}): our stories are "
                     "AI fiction — use the 'Story time:' opener and drop #truestory "
                     "(project decision, 2026-11-25)")
        else:
            rep.line(p, "caption_honesty", True, "no truth claim in caption")

        # BGM attribution （口径统一， SKILL.md §5.3): whenever the track's
        # licence requires attribution (all our Kevin MacLeod CC-BY tracks
        # do), the caption must carry the short attribution naming him.
        bgm = tt.get("bgm") or job_bgm
        if bgm:
            if "Kevin MacLeod" in caption:
                rep.line(p, "bgm_attribution", True,
                         f"caption names Kevin MacLeod for bgm {bgm!r}")
            else:
                rep.line(p, "bgm_attribution", False,
                         f"bgm is {bgm!r} (CC-BY: attribution required) but the caption "
                         "does not name Kevin MacLeod — append: "
                         f"🎵 \"{bgm}\" — Kevin MacLeod (CC-BY 4.0)")
        else:
            rep.line(p, "bgm_attribution", True, "no bgm in job — check skipped")

    if kind == "video":
        if tt.get("ai_label") is True:
            rep.line(p, "ai_label", True, "true (required for our videos)")
        else:
            rep.line(p, "ai_label", False, "must be true for our videos (AI-generated content label)")
    else:
        rep.line(p, "ai_label", True, f"kind={kind!r} — video rule not applied")

    check_schedule(rep, p, tt.get("schedule", global_schedule), now)


def main(argv: list[str]) -> int:
    args = [a for a in argv[1:]]
    now = dt.datetime.now(TZ)
    if "--now" in args:
        i = args.index("--now")
        try:
            now = dt.datetime.fromisoformat(args[i + 1].replace("Z", "+00:00"))
            if now.tzinfo is None:
                now = now.replace(tzinfo=TZ)
        except (IndexError, ValueError):
            print("ERROR: --now needs an ISO datetime")
            return 2
        del args[i:i + 2]
    if len(args) != 1:
        print(__doc__)
        return 2

    try:
        job = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot load job file: {exc}")
        return 2
    if not isinstance(job, dict):
        print("ERROR: job file must be a JSON object")
        return 2

    print(f"JOB: {job.get('id', args[0])}")
    rep = Report()

    # R12 gate (SKILL.md §3.6): every job must carry a market_basis string
    # citing at least one rule number (R\d{1,2}) and a study § reference.
    mb = job.get("market_basis")
    if not isinstance(mb, str) or not mb.strip():
        rep.line("JOB", "market_basis", False,
                 "missing: R12 requires a market_basis citing >=1 R-number (e.g. R5) "
                 "and a § reference into the viral-mechanics study — no basis, no publish")
    elif not re.search(r"R\d{1,2}\b", mb):
        rep.line("JOB", "market_basis", False,
                 f"no R-number token (R\\d{{1,2}}) found in market_basis: {mb!r}")
    elif not re.search(r"§\s*\d", mb):
        rep.line("JOB", "market_basis", False,
                 f"no § reference (e.g. §1.1) found in market_basis: {mb!r}")
    else:
        rep.line("JOB", "market_basis", True, mb.strip()[:80])

    line = str(job.get("line", "S")).upper()
    if line not in ("S", "L"):
        rep.line("JOB", "line", False, f"line must be 'S' or 'L', got {job.get('line')!r}")
        line = "S"

    global_schedule = job.get("schedule")
    present = [k for k in ("youtube", "x", "tiktok") if isinstance(job.get(k), dict)]
    if not present:
        print("FAIL: job has no youtube / x / tiktok section")
        return 1

    job_bgm = job.get("bgm") or (job.get("youtube") or {}).get("bgm")
    if "youtube" in present:
        check_youtube(rep, job["youtube"], now, global_schedule, line=line)
    if "x" in present:
        check_x(rep, job["x"], now, global_schedule)
    if "tiktok" in present:
        check_tiktok(rep, job["tiktok"], now, global_schedule, job_bgm=job_bgm)

    print(f"RESULT: {'FAIL' if rep.fails else 'PASS'} ({rep.passes} passed, {rep.fails} failed)")
    return 1 if rep.fails else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
