<p align="center">
  <img src="docs/preview.jpg" alt="GPT-6.3 Astra ran a lie detector on every Elizabeth Holmes interview">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/GPT--6.3-Astra-10a37f?style=for-the-badge&logo=openai&logoColor=white" alt="GPT-6.3 Astra">
  <img src="https://img.shields.io/badge/output-1920x1080_MP4-1f1f1f?style=for-the-badge" alt="1920x1080 MP4">
  <img src="https://img.shields.io/badge/render-about_1_min-3b6fb6?style=for-the-badge" alt="Render about 1 minute">
  <img src="https://img.shields.io/badge/license-MIT-888?style=for-the-badge" alt="MIT">
</p>

<p align="center">
  <b><a href="PROMPT.md">The prompt</a></b> ·
  <a href="#how-to-use">How to use</a> ·
  <a href="#what-is-in-the-video">What is in the video</a> ·
  <a href="#is-it-a-real-lie-detector">Is it real?</a> ·
  <a href="#how-it-is-built">How it is built</a>
</p>

---

Give this repo to **GPT-6.3 Astra** together with any public interview, and it makes a 40-second video that looks
like a leaked screen recording of an internal AI lie detector: the interview plays inside a Jupyter notebook,
68 green points follow the face, a voice spectrogram, a polygraph and a 3D face mesh move under it, and every
answer ends with **LIE 99.9%** or **TRUTH 1.8%**.

The example in `examples/holmes/` checks Elizabeth Holmes. Four interviews, three lies, one truth, and at the end
what really happened: guilty of fraud, 11 years and 3 months.

## How to use

1. Open this repo in Codex with **GPT-6.3 Astra** (or clone it and open the folder).
2. Send it one message:

```
Read PROMPT.md and make a lie detector video of this interview: <link>
```

You can also send only a name (`...of Sam Bankman-Fried`) and Astra finds the interviews itself, or several links
at once.

3. Wait. Astra downloads the clips, writes the transcript, tracks the face, checks every claim against the public
   record, renders the video and hands you `lie_detector.mp4` plus `sources.md` with a source for every verdict.

You need Python 3.10+, `ffmpeg` and `yt-dlp`. Astra installs the rest from `requirements.txt`.

## What is in the video

| | |
|---|---|
| ![Hook](docs/preview.jpg) | **The hook.** The most famous claim, already playing in the first frame. The face box turns red and the verdict lands by second 6. |
| ![Counter](docs/counter.jpg) | **The pattern.** A habit under pressure, like "I don't know", gets a counter that ticks on every time and then spins to the real total. |
| ![Twist](docs/twist.jpg) | **The twist.** The heartbeat stops, the room goes quiet, and the only TRUTH of the video lands: the moment they admit something. |
| ![Summary](docs/summary.jpg) | **The summary.** Every claim with its score, then the real outcome in red. |

Under the video, four live panels never stop moving: the spectrogram of the real voice with its pitch line, a
4-channel polygraph on paper, a rotating 3D mesh of the tracked face, and a lie score that pops up for every word.

## Is it a real lie detector?

No, and the prompt is built around that.

- **Real:** the face landmarks (optical flow on the real footage), the voice pitch (YIN on the real audio), the
  spectrogram, the transcript and the captions.
- **Story:** the lie percentages. A face or a voice cannot prove a lie, so the verdicts come from the public record
  instead. Every LIE has to be contradicted by a court verdict, a regulator, a retraction or a plain later outcome,
  and the agent writes that source into `sources.md`.
- **Rules the agent follows:** public figures only, statements on the public record only, no invented quotes or
  numbers, no private people. See section 1 of [PROMPT.md](PROMPT.md).

## How it is built

Ten small Python scripts in `pipeline/`, one per step, all driven by one `project.json`:

| Step | Script | What it does |
|---|---|---|
| 1 | `01_fetch.py` | downloads the clips (yt-dlp), converts to H.264, extracts the audio |
| 2 | `02_transcribe.py` | faster-whisper with word timestamps |
| 3 | `03_shots.py` | finds the cuts, saves a frame of every shot with a pixel grid so the agent can mark the eyes and mouth |
| 4 | `04_track.py` | a 68-point face template followed by Lucas-Kanade optical flow with RANSAC |
| 5 | `05_pitch.py` | the voice pitch, frame by frame |
| 6 | `06_states.py` | one state per frame: the code typing, the stats, the captions, the lie curve, the annotated video |
| 7 | `07_live_data.py` | spectrograms, loudness, word scores and the mesh for the live panels |
| 8 | `08_audio.py` | the speech plus a synthesised heartbeat, drone, alarms and UI clicks (no samples, no music) |
| 9 | `09_capture.py` | renders `page.html` frame by frame in headless Chromium |
| 10 | `10_finish.py` | -17 LUFS, mux, checks, a contact sheet |

The notebook look is plain on purpose: white Jupyter page, Consolas, matplotlib-style plots and yellow OpenCV debug
text. It has to look like something that was never meant to be posted.

## License

MIT for the code and the prompt. The interview footage belongs to its owners and is not part of this repo:
the pipeline downloads it on your machine when you run it.
