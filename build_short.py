#!/usr/bin/env python3
"""build_short.py — end-to-end assembly of one vertical narration Short.

Pipeline (all ffmpeg, no paid services):
  cover frame (~1.2 s) + per-shot segments (image-to-video clips retimed to
  the narration timeline; a still may stand in for a shot and is rendered as
  a slow zoompan) -> narration track assembled from per-line Kokoro WAVs ->
  ASS subtitles split proportionally across each line's chunks -> music bed
  mixed >=20 dB under the narration stem with sidechain ducking and a small
  payoff lift -> CONSTANT-gain mastering to -15 LUFS (never loudnorm after
  mixing: dynamics processing pumps the bed back up and destroys the
  narration/music ratio) -> post-master measurement gates on the FINISHED
  file (duration band, loudness, true peak, music-only windows vs narration
  windows). A mix that only passes on paper fails the build.

Inputs are described by a JSON config (see example_config.json):
  work_dir    scratch dir; narration lines live here as line1.wav..lineN.wav
              (24 kHz mono, one WAV per script line, in order)
  out         final mp4 path
  bgm         music bed file (looped / trimmed to length)
  cover_img   the episode cover JPG (also the opening frame)
  cover_dur   opening cover-frame duration, seconds (default 1.2)
  clips       one entry per script line: {"src": path, "grade": ""}
              .jpg/.png src = zoompan from still; anything else = video clip
  subs        one list of subtitle chunks per script line (same order)
  payoff_line 1-based line index where the emotional release begins
              (the bed swells gently from there, <= +2 dB)
  bed_gap_db  how far the bed sits under the narration RMS (default 23)
  head        silence before line 1, seconds (default 0.35)
  tail_pad    pause after each line, seconds (default 0.22)
  duration_gate [min, max] finished-runtime gate, seconds (default [62, 75])

Usage: build_short.py CONFIG.json
"""
import subprocess, json, os, sys, re
import numpy as np
import soundfile as sf

cfg = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else {}
W = cfg["work_dir"]
OUT = cfg["out"]
BGM = cfg["bgm"]
COVER_IMG = cfg["cover_img"]
COVER_DUR = cfg.get("cover_dur", 1.2)
CLIPS = [(c["src"], c.get("grade", "")) for c in cfg["clips"]]
SUBS = cfg["subs"]
N = len(CLIPS)
assert len(SUBS) == N, "subs must have one entry per clip/line"
PAYOFF_LINE = cfg.get("payoff_line", N)  # 1-based
BED_GAP_DB = cfg.get("bed_gap_db", 23.0)
HEAD = cfg.get("head", 0.35)
TAIL_PAD = cfg.get("tail_pad", 0.22)
DUR_GATE = cfg.get("duration_gate", [62.0, 75.0])
TARGET_LUFS = cfg.get("target_lufs", -15.0)

SR = 24000
FPS = 30

def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        print("FAILED:", " ".join(cmd)); print(r.stderr[-3000:]); sys.exit(1)
    return r

def dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "json", path], capture_output=True, text=True)
    return float(json.loads(r.stdout)["format"]["duration"])

def rms_db(path, ss=None, t=None):
    cmd = ["ffmpeg", "-v", "info"]
    if ss is not None:
        cmd += ["-ss", str(ss)]
    cmd += ["-i", path]
    if t is not None:
        cmd += ["-t", str(t)]
    cmd += ["-af", "astats=metadata=1", "-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    m = re.findall(r"RMS level dB:\s*(-?[\d.]+|-inf)", r.stderr)
    vals = [float(x) for x in m if x != "-inf"]
    return vals[-1] if vals else -60.0

def loudness_i(path):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", path,
                        "-af", "loudnorm=I=-15:TP=-1.0:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{\s*\"input_i\".*?\}", r.stderr, re.S)
    j = json.loads(m.group(0))
    return float(j["input_i"]), float(j["input_tp"])

# ---- 1. line durations ----
line_durs = []
for i in range(N):
    info = sf.info(f"{W}/line{i+1}.wav")
    assert info.samplerate == SR, info
    line_durs.append(info.frames / info.samplerate)
print("line durations:", [round(d, 2) for d in line_durs], flush=True)

# ---- 2. timeline ----
narr_start, shot_end = [], []
t = 0.0
for i, d in enumerate(line_durs):
    ns = HEAD if i == 0 else t
    narr_start.append(ns)
    end = ns + d + TAIL_PAD
    shot_end.append(end)
    t = end
TOTAL = t
seg_durs = [COVER_DUR, shot_end[0] - COVER_DUR] + [shot_end[i] - shot_end[i-1] for i in range(1, N)]
PAYOFF_T = narr_start[PAYOFF_LINE - 1]
print("segments:", [round(d, 2) for d in seg_durs], "TOTAL:", round(TOTAL, 2),
      "payoff at:", round(PAYOFF_T, 2), flush=True)
assert DUR_GATE[0] <= TOTAL <= DUR_GATE[1], \
    f"DURATION GATE FAIL: {TOTAL:.2f}s outside {DUR_GATE[0]}-{DUR_GATE[1]}s"

# ---- 3. ASS subtitles ----
def ts(x):
    h = int(x // 3600); m = int((x % 3600) // 60); s = x % 60
    return f"{h}:{m:02d}:{s:05.2f}"

ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,DejaVu Sans,54,&H00FFFFFF,&H00FFFFFF,&H00000000,&H66000000,-1,0,0,0,100,100,0,0,3,8,0,2,60,60,300,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
for i, chunks in enumerate(SUBS):
    total_chars = sum(len(c) for c in chunks)
    cur = narr_start[i]
    for c in chunks:
        cd = line_durs[i] * len(c) / total_chars
        ass += f"Dialogue: 0,{ts(cur)},{ts(cur + cd)},Sub,,0,0,0,,{c}\n"
        cur += cd
with open(f"{W}/subs.ass", "w") as f:
    f.write(ass)

# ---- 4. video segments ----
segs = []
cover_seg = f"{W}/seg0.mp4"
run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", COVER_IMG,
     "-vf", "scale=1080:1920,fps=30", "-t", f"{COVER_DUR:.3f}",
     "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", cover_seg])
segs.append(cover_seg)
for i, ((src, grade), sd) in enumerate(zip(CLIPS, seg_durs[1:])):
    seg = f"{W}/seg{i+1}.mp4"
    if src.lower().endswith((".jpg", ".jpeg", ".png")):
        frames = max(int(round(sd * FPS)), 1)
        vf = (f"scale=2160:3840,"
              f"zoompan=z='1.0+0.10*on/{frames}':"
              f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
              f"d={frames}:s=1080x1920:fps={FPS},"
              f"{grade}setsar=1,format=yuv420p")
        run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", src, "-vf", vf,
             "-t", f"{sd:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
             "-pix_fmt", "yuv420p", "-an", seg])
        print(f"seg{i+1} done ({sd:.2f}s, zoompan from still)", flush=True)
    else:
        cd = dur(src)
        factor = sd / cd
        vf = (f"scale=1080:1920:force_original_aspect_ratio=increase,"
              f"crop=1080:1920,"
              f"{grade}"
              f"setsar=1,setpts={factor:.4f}*PTS,fps={FPS},format=yuv420p")
        run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vf", vf,
             "-t", f"{sd:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
             "-pix_fmt", "yuv420p", "-an", seg])
        print(f"seg{i+1} done ({sd:.2f}s, src {cd:.2f}s, factor {factor:.3f})", flush=True)
    segs.append(seg)
with open(f"{W}/concat.txt", "w") as f:
    for s in segs:
        f.write(f"file '{s}'\n")
run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", f"{W}/concat.txt",
     "-c", "copy", f"{W}/video.mp4"])

# ---- 5. narration track ----
def silence(name, d):
    p = f"{W}/{name}.wav"
    sf.write(p, np.zeros(int(SR * d), dtype=np.float32), SR)
    return p
order = [silence("sil_head", HEAD)]
for i in range(N):
    order.append(f"{W}/line{i+1}.wav")
    order.append(silence(f"sil_tail{i+1}", TAIL_PAD))
with open(f"{W}/aconcat.txt", "w") as f:
    for s in order:
        f.write(f"file '{s}'\n")
run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", f"{W}/aconcat.txt",
     "-c:a", "pcm_s16le", f"{W}/narration.wav"])
print("narration duration:", round(dur(f"{W}/narration.wav"), 3), flush=True)

# ---- 6. BGM mix: bed BED_GAP_DB under narration RMS, sidechain-ducked,
#         payoff lift <= +2 dB, end fade; CONSTANT gain to TARGET_LUFS.
#         NO loudnorm anywhere. ----
narr_rms = rms_db(f"{W}/narration.wav")
bgm_rms = rms_db(BGM)
gain = (narr_rms - BED_GAP_DB) - bgm_rms
print(f"narration RMS {narr_rms:.1f} dB, BGM RMS {bgm_rms:.1f} dB -> BGM gain {gain:.1f} dB "
      f"(bed target: narration -{BED_GAP_DB} dB)", flush=True)
fade_st = max(TOTAL - 2.5, 0)
lift = f"1+0.26*min(max((t-{PAYOFF_T:.2f})/3,0),1)"
fc = (
    f"[0:a]aresample=48000,pan=stereo|c0=c0|c1=c0[narr];"
    f"[1:a]aresample=48000,atrim=0:{TOTAL:.3f},volume={gain:.2f}dB,"
    f"volume='{lift}':eval=frame,afade=t=out:st={fade_st:.2f}:d=2.5[bed];"
    f"[bed][narr]sidechaincompress=threshold=0.02:ratio=4:attack=20:release=400[duck];"
    f"[narr][duck]amix=inputs=2:duration=first:normalize=0[mix]"
)
run(["ffmpeg", "-y", "-v", "error", "-i", f"{W}/narration.wav",
     "-stream_loop", "-1", "-i", BGM,
     "-filter_complex", fc, "-map", "[mix]", "-c:a", "pcm_s16le",
     "-t", f"{TOTAL:.3f}", f"{W}/mix_raw.wav"])

raw_i, raw_tp = loudness_i(f"{W}/mix_raw.wav")
cgain = TARGET_LUFS - raw_i
print(f"mix_raw loudness {raw_i:.2f} LUFS, TP {raw_tp:.2f} -> constant gain {cgain:+.2f} dB to {TARGET_LUFS} LUFS", flush=True)
run(["ffmpeg", "-y", "-v", "error", "-i", f"{W}/mix_raw.wav",
     "-af", f"volume={cgain:.2f}dB,alimiter=limit=0.891:level=false",
     "-ar", "48000", "-c:a", "pcm_s16le", f"{W}/mix.wav"])
fin_i, fin_tp = loudness_i(f"{W}/mix.wav")
print(f"FINAL mix loudness: I = {fin_i:.2f} LUFS, TP = {fin_tp:.2f} dBTP", flush=True)
assert TARGET_LUFS - 1.0 <= fin_i <= TARGET_LUFS + 1.0, f"LOUDNESS GATE FAIL: {fin_i:.2f} LUFS"
assert fin_tp < 0.0, f"TRUE PEAK GATE FAIL: {fin_tp:.2f} dBTP"

run(["ffmpeg", "-y", "-v", "error", "-i", BGM, "-af",
     f"aresample=48000,volume={gain:.2f}dB", "-t", f"{TOTAL:.3f}",
     "-c:a", "pcm_s16le", f"{W}/bed.wav"])
bed_rms = rms_db(f"{W}/bed.wav")
print(f"bed stem RMS {bed_rms:.1f} dB vs narration RMS {narr_rms:.1f} dB "
      f"-> bed is {narr_rms - bed_rms:.1f} dB under narration", flush=True)

# ---- 7. final mux + burn subtitles ----
run(["ffmpeg", "-y", "-v", "error", "-i", f"{W}/video.mp4", "-i", f"{W}/mix.wav",
     "-vf", f"ass={W}/subs.ass", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
     "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
     "-movflags", "+faststart", "-t", f"{TOTAL:.3f}", OUT])
print("DONE ->", OUT, flush=True)

# ---- 8. post-master measurement gate on the FINAL file ----
def win_rms(ss, t):
    return rms_db(OUT, ss=ss, t=t)
head = win_rms(0, HEAD)
narr_a = win_rms(12, 8)
narr_b = win_rms(35, 8)
cover_win = win_rms(0, COVER_DUR)
pauses = []
for i in range(N - 1):
    pauses.append(win_rms(shot_end[i] - TAIL_PAD, TAIL_PAD))
print(f"GATE windows on final file: head(0-{HEAD}s)={head:.1f} dB, cover(0-{COVER_DUR}s)={cover_win:.1f} dB, "
      f"narr(12s+8s)={narr_a:.1f} dB, narr(35s+8s)={narr_b:.1f} dB", flush=True)
print("inter-line pause windows:", [round(p, 1) for p in pauses], flush=True)
narr_ref = min(narr_a, narr_b)
worst_music = max([head] + pauses)
gap = narr_ref - worst_music
print(f"music-only worst window {worst_music:.1f} dB vs narration ref {narr_ref:.1f} dB "
      f"-> gap {gap:.1f} dB (gate: >=10 dB, target >=15 dB)", flush=True)
assert gap >= 10.0, f"BED GATE FAIL: music-only windows only {gap:.1f} dB below narration"
print("ALL GATES PASSED", flush=True)
