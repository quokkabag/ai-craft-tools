#!/usr/bin/env python3
"""Validate a draft X (Twitter) main post against AI Craft posting rules.

Rules enforced (see ../SKILL.md §5.1 and references/copy-templates.md):
  FAIL  - empty text
  FAIL  - contains a newline / multiple paragraphs
          (the Mac AX typing channel cannot deliver paragraph breaks into
          X's composer; multi-paragraph drafts get mangled or stripped.
          Main posts must be a single paragraph. Put links and follow-ups
          in self-replies.)
  FAIL  - contains a link (http/https/www./t.co or a bare domain like
          youtube.com/...). Links belong ONLY in the self-reply.
  FAIL  - weighted length > 280 (X counts CJK/wide chars and most emoji
          as 2, everything else as 1, and any URL as a flat 23). This is
          the SAME weighted counting as check_copy.py — one standard.
  FAIL  - with --allow-long (X Plus long posts): weighted length > 2000.
          Using the override must be noted in the publish record.
  WARN  - more than 3 hashtags (cluttered main posts underperform).
  WARN  - leading/trailing whitespace.

Usage:
  check_x_copy.py "post text"
  check_x_copy.py --file draft.txt
  check_x_copy.py --allow-long "long post text"
  echo "post text" | check_x_copy.py -

Exit code: 0 = PASS (warnings allowed), 1 = FAIL, 2 = usage error.
"""

import re
import sys
import unicodedata

WEIGHTED_LIMIT = 280
LONG_LIMIT = 2000
HASHTAG_SOFT_LIMIT = 3
URL_WEIGHT = 23

LINK_PATTERNS = [
    r"https?://\S+",
    r"www\.\S+",
    r"\bt\.co/\S+",
    # bare domains commonly pasted without scheme
    r"\b(?:youtube\.com|youtu\.be|x\.com|twitter\.com|tiktok\.com|github\.com|huggingface\.co)/\S+",
]
URL_PATTERN = re.compile("|".join(f"(?:{p})" for p in LINK_PATTERNS))


def x_weighted_len(text: str) -> int:
    """X weighted length: URLs count 23 flat; wide/fullwidth chars and
    most emoji count 2; everything else counts 1.
    Identical logic to check_copy.py — keep the two in sync."""
    total = 0

    def _url_sub(_m: re.Match) -> str:
        nonlocal total
        total += URL_WEIGHT
        return ""

    rest = URL_PATTERN.sub(_url_sub, text)
    for ch in rest:
        if unicodedata.east_asian_width(ch) in ("W", "F"):
            total += 2
        elif ord(ch) >= 0x1F000 or ch in "☀☁☂☃★☆♠♣♥♦♪":
            total += 2
        else:
            total += 1
    return total


def check(text: str, allow_long: bool = False) -> tuple[list[str], list[str]]:
    fails: list[str] = []
    warns: list[str] = []

    stripped = text.strip()
    if not stripped:
        fails.append("text is empty")
        return fails, warns

    if text != stripped:
        warns.append("leading/trailing whitespace present")

    if "\n" in stripped or "\r" in stripped:
        fails.append(
            "contains newline(s): main posts must be a SINGLE paragraph "
            "(the typing channel cannot deliver paragraph breaks; split "
            "extra material into self-replies)"
        )

    for pat in LINK_PATTERNS:
        m = re.search(pat, stripped)
        if m:
            fails.append(
                f"contains a link ({m.group(0)!r}): links belong ONLY in the self-reply, never in the main post"
            )
            break

    w = x_weighted_len(stripped)
    limit = LONG_LIMIT if allow_long else WEIGHTED_LIMIT
    if w > limit:
        mode = " (allow_long_post override, X Plus)" if allow_long else ""
        fails.append(
            f"weighted length {w} exceeds the limit of {limit}{mode}: "
            "main posts >280 weighted chars FAIL unless the job sets "
            "allow_long_post: true (cap 2000, and the override must be "
            "noted in the publish record)"
        )

    tags = re.findall(r"#\w+", stripped)
    if len(tags) > HASHTAG_SOFT_LIMIT:
        warns.append(f"{len(tags)} hashtags (> {HASHTAG_SOFT_LIMIT}): trim to the essential ones")

    return fails, warns


def main(argv: list[str]) -> int:
    args = argv[1:]
    allow_long = False
    if "--allow-long" in args:
        allow_long = True
        args.remove("--allow-long")

    if len(args) == 1 and args[0] == "-":
        text = sys.stdin.read()
        text = text.rstrip("\n")
    elif len(args) == 2 and args[0] == "--file":
        try:
            with open(args[1], encoding="utf-8") as fh:
                text = fh.read()
        except OSError as exc:
            print(f"ERROR: cannot read file: {exc}")
            return 2
    elif len(args) == 1:
        text = args[0]
    else:
        print(__doc__)
        return 2

    fails, warns = check(text, allow_long=allow_long)

    for w in warns:
        print(f"WARN: {w}")
    for f in fails:
        print(f"FAIL: {f}")

    if fails:
        print(f"RESULT: FAIL ({len(fails)} blocking issue(s), {len(warns)} warning(s))")
        return 1
    print(f"RESULT: PASS ({len(warns)} warning(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
