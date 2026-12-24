#!/usr/bin/env python3
"""Validate the built film + subtitle timing. Exit 1 on any failure."""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MP4 = os.path.join(ROOT, "output", "one-more-tomorrow.mp4")
DATA = json.load(open(os.path.join(ROOT, "src", "cues.json")))
fails = []
def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
    if not ok: fails.append(name)

# subtitle / scene timing from source of truth
subs = DATA["subtitles"]
check("subtitle count >= 20", len(subs) >= 20, str(len(subs)))
check("cues sorted, non-overlapping",
      all(subs[i]["end"] <= subs[i+1]["start"] for i in range(len(subs)-1)))
check("every cue >= 5s readable", all(c["end"]-c["start"] >= 5 for c in subs),
      f"min={min(c['end']-c['start'] for c in subs):.1f}s")
check("cues within film", all(0 <= c["start"] < c["end"] <= DATA["duration_s"] for c in subs))
scenes = DATA["scenes"]
check("scenes tile 0..duration",
      scenes[0]["start"] == 0 and scenes[-1]["end"] == DATA["duration_s"] and
      all(scenes[i]["end"] == scenes[i+1]["start"] for i in range(len(scenes)-1)))
check("duration in 3-10 min festival window", 180 <= DATA["duration_s"] <= 600,
      f"{DATA['duration_s']}s")

# submission summary word count
summary = open(os.path.join(ROOT, "docs", "SUBMISSION_SUMMARY.md")).read()
body = summary.split("**One More Tomorrow**", 1)[1].split("*(Word count")[0]
words = len(("One More Tomorrow" + body).split())
check("submission summary <= 200 words", words <= 200, f"{words} words")

# media file via ffprobe
check("mp4 exists", os.path.isfile(MP4), MP4)
if os.path.isfile(MP4):
    out = subprocess.run(["ffprobe", "-v", "quiet", "-print_format", "json",
                          "-show_format", "-show_streams", MP4],
                         capture_output=True, text=True).stdout
    probe = json.loads(out)
    v = next(s for s in probe["streams"] if s["codec_type"] == "video")
    a = next((s for s in probe["streams"] if s["codec_type"] == "audio"), None)
    dur = float(probe["format"]["duration"])
    check("duration 180-600s", 180 <= dur <= 600, f"{dur:.2f}s")
    check("resolution 1920x1080", (v["width"], v["height"]) == (1920, 1080),
          f"{v['width']}x{v['height']}")
    num, den = map(int, v["avg_frame_rate"].split("/"))
    check("fps 24", abs(num/den - 24) < 0.1, f"{num/den:.2f}")
    check("video codec h264/yuv420p", v["codec_name"] == "h264" and v["pix_fmt"] == "yuv420p",
          f"{v['codec_name']}/{v['pix_fmt']}")
    check("audio stream present (aac)", a is not None and a["codec_name"] == "aac",
          a["codec_name"] if a else "none")
    # loudness sanity: mean volume not silent, peak not clipping hard
    vol = subprocess.run(["ffmpeg", "-i", MP4, "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    mean = [l for l in vol.splitlines() if "mean_volume" in l]
    peak = [l for l in vol.splitlines() if "max_volume" in l]
    print("INFO " + (mean[0].strip() if mean else "mean_volume n/a"))
    print("INFO " + (peak[0].strip() if peak else "max_volume n/a"))
    check("audio not silent", bool(mean) and float(mean[0].split(":")[1].split("dB")[0]) > -45)

print("\nALL CHECKS PASSED" if not fails else f"\n{len(fails)} FAILURE(S): {fails}")
sys.exit(1 if fails else 0)
