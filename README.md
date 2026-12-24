# One More Tomorrow — Runway AI Festival 2027 (Film track) entry

Original 4-minute silent short film with burned English subtitles.
**Status: built and validated locally; NOT registered, NOT submitted.**
Submission is Diego's step (see blockers below).

## Film
- `output/one-more-tomorrow.mp4` — 1920×1080, 24 fps, H.264 + AAC, 4:00
- `output/soundtrack.wav` — synthesized score/soundscape (48 kHz stereo)
- `preview/contact_sheet.png` — one frame per scene

## Contents
| Path | What |
|---|---|
| `src/build_film.py` | Reproducible build: procedural animation + synthesized audio + ffmpeg encode |
| `src/cues.json` | Scene timings + 27 burned-subtitle cues (single source of truth) |
| `docs/SCRIPT.md` | Full script with subtitle lines |
| `docs/SHOT_LIST.md` | 10 shots, motion and sound per shot |
| `docs/AI_DISCLOSURE.md` | Exact AI/technique disclosure for the entry form |
| `docs/SUBMISSION_SUMMARY.md` | ≤200-word summary for the entry form |
| `SCORE.md` | Builder self-score (not independent) with deductions |
| `tests/validate.py` | Duration/resolution/fps/codec/audio + subtitle-timing checks |

## Rebuild
```bash
python3 src/build_film.py            # full render (a few minutes)
python3 src/build_film.py --preview  # contact sheet only
python3 tests/validate.py            # must print ALL CHECKS PASSED
```
Requirements: Python 3, Pillow, numpy, ffmpeg. No paid tools, no network,
no stock/copyrighted assets. Deterministic (fixed seeds).

## Rules snapshot (from task brief; re-verify on official page before submitting)
- Official rules: https://aif.runway.com/terms-film
- Free entry; 18+; China not in the excluded list (Cuba/Iran/North Korea/
  Russia/Syria/Crimea/DNR/LNR); deadline **2027-04-05 11:59:59 AM ET**.
- Cash prizes: Grand $50k / Gold $25k / Silver $10k / Honoree 2×$5k /
  Merit 5×$1k. Film must be 3–10 min, complete narrative, AI-generated
  video element, AI techniques disclosed.
- **Risk to accept before entering: entry grants a perpetual licence** to
  the film (per brief). Diego should read that clause himself before
  submitting.

## Blockers to submit (none are build blockers)
1. Diego registers/enters on the official site (Google sign-in preferred),
   confirms eligibility + perpetual-licence clause, uploads the MP4 and
   pastes `docs/SUBMISSION_SUMMARY.md` + `docs/AI_DISCLOSURE.md`.
2. Judging-fit risk: rules ask for AI-generated video; this film's visuals
   are locally procedurally generated with AI-assisted writing, disclosed
   honestly. It may score low on "AI technique" or be ruled ineligible if
   the festival requires a generative-video model — Diego decides whether
   to enter as-is, or first re-render key shots with a free generative
   tool and update the disclosure. Do not claim Runway Gen was used.
3. Identity/tax/prize-claim verification if selected — Diego only.
