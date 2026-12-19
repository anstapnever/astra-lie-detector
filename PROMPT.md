# PROMPT: make a "leaked lie detector" video

You are going to make a 30-45 second video in which an AI "runs a lie detector" on a public person's interviews.
It looks like a screen recording of an internal Jupyter notebook that was never meant to leak: the real interview
plays inside a notebook cell, green face landmarks follow the face, a voice spectrogram, a polygraph and a 3D face
mesh move under it, and each answer ends with a big **LIE 99.9%** or **TRUTH 1.8%** verdict. At the end there is a
summary table and what really happened to that person (verdict, fine, resignation, retraction).

`examples/holmes/` is a finished project. Its video is what "done" looks like. Open `examples/holmes/project.json`
next to this file and use it as the template for every field.

Work on your own from start to finish. Ask the user only when a hard rule below blocks you.

---

## 0. What the user gives you

One of these:

- **a link or a file** of an interview (YouTube, X, a local mp4), sometimes several;
- **only a name** ("do Sam Bankman-Fried"). Then you find 2-4 public interviews or hearings yourself, where the
  person makes claims that the public record later proved true or false.

And optionally the hook text, the AI name for the hook, or the length. If not given, use the defaults below.

---

## 1. Hard rules (read twice)

The video looks like a joke. The facts in it are not. A false "LIE" on a real person is defamation, so:

1. **Only public figures, only statements they made on the public record** (interviews, hearings, depositions,
   earnings calls, press events). Never a private person, never a leaked private recording, never a minor.
   If the user asks for a private person, stop and say why.
2. **Every LIE needs a public source that contradicts that exact claim**: a court verdict, a regulator's complaint
   or settlement, an official retraction, a company's own later filing, or a plain later outcome
   ("we will launch in 2019" and it never launched). Name that source in the fragment's `note` or `warn` and in
   the `stats` ("contradicted by . SEC complaint, Mar 2018"). If you cannot find such a source, do not use that clip.
3. **Every TRUTH must be backed the same way.** The best TRUTH is the moment the person admits something
   (that is the twist of the whole video).
4. **Never invent a quote, a number or an event.** Captions come from the transcript of the real audio. The final
   summary lines (verdict, sentence, fine) must be real and dated. Measured numbers (voice pitch) come from the
   scripts. Counted numbers (blinks, "I don't know" count) must be counted by you on the clip or taken from a
   public report. If you cannot count it, leave that line out.
5. **Jokes are allowed only when nobody could take them as fact** ("turtleneck ...... steve_jobs_2007").
6. The lie percentages are a storytelling choice, not a measurement. Keep them anchored to the public record:
   90-99.9 for a claim the record clearly proves false, 1-5 for one it clearly proves true.
7. Write `sources.md` in the project folder: one line per fragment with the claim, the verdict and the link to the
   public source. Give it to the user together with the video.

---

## 2. Setup (once)

```bash
python -m pip install -r requirements.txt
python -m playwright install chromium      # skip if Chrome or Edge is installed
```

You also need `ffmpeg` / `ffprobe` and `yt-dlp` on the PATH. Every script runs from `pipeline/` and takes the
project folder as its first argument:

```bash
cd pipeline
python 01_fetch.py ../work/<slug>
```

Make the project folder `work/<slug>/` and copy `examples/holmes/project.json` into it. Then edit it as you go.

---

## 3. The story

The structure is fixed. It works because every fragment raises the stakes and the last one flips the pattern.

| Part | Length | What happens |
|---|---|---|
| **Fragment 1 (hook)** | 5-8 s | The person's most famous claim. The verdict **LIE 9x%** lands by second 6. The video starts already playing, no intro. |
| gap | 1 s | The cell clears and the next file name types in. |
| **Fragment 2** | 5-7 s | A second claim, a different interview, also LIE. |
| gap | 1 s | |
| **Fragment 3 (pattern)** | 5-7 s | A repeated habit under pressure: dodging, "I don't recall", the same phrase again and again. Use a `counter` that ticks on every time they say it and then spins to the real total. LIE. |
| gap | 1 s | |
| **Fragment 4 (twist)** | 6-10 s | The only **TRUTH**: the moment they admit something. Silence and a held breath before the verdict (`hold_breath`). The interviewer's question may play first (`speaker: "Q"`). |
| gap | 1 s | `astra.summary(res_all)` types in. |
| **Summary** | 5 s | One row per fragment with a thumbnail, the quote, the label and the percentage, then 1-2 lines of the real outcome in red. |

Three fragments are fine when the material is thin (skip the pattern). Five is the maximum. Total length 30-45 s.

**Picking clips from the transcript.** After step 2 you have `t<N>.txt` with timed lines. Look for short, quotable
sentences with one clear claim. A fragment needs one sentence or two, not a speech. For exact cut points use
the word times in `t<N>.json`:

- the audio piece starts 0.05-0.3 s before the first word and ends 0.05-0.15 s after the last word;
- `lock` (the moment the verdict appears) sits right at the end of the last word, never in the middle of a word;
- the video piece runs 0.5-1.2 s past the audio, so the face stays on screen while the verdict lands. For the end
  of the fragment use a frozen frame: `{"t0": ..., "t1": ..., "video": N, "src": <time>, "freeze": true}`;
- `freeze_head` holds the first frame for a moment, so the very first frame of the video already shows a face
  with landmarks instead of a cut;
- several `pieces` inside one fragment let you jump between moments of the same tape (question, then answer).
  Keep `audio` pieces in step with the video pieces.

---

## 4. Step by step

### Step 1. Get the videos

Put every source into `project.json -> "videos"` as `"1": {"url": "...", "what": "CNBC, Oct 2015"}`, then:

```bash
python 01_fetch.py ../work/<slug>
```

If a download fails with HTTP 403, run `yt-dlp -F <url>`, pick a video and an audio format that exist and write
them as `"format": "136+234"`. When a video has several audio tracks (dubbed languages), pick the original one.
You get `v<N>.mp4` and `a<N>.wav`.

### Step 2. Transcribe

```bash
python 02_transcribe.py ../work/<slug>              # English
python 02_transcribe.py ../work/<slug> small        # other languages
```

Read every `t<N>.txt` in full and choose the fragments (section 3). Fill in `fragments` in `project.json`.
`t0` / `t1` are output seconds on the final video. `src` is the second inside the source video.

### Step 3. Find the shots

```bash
python 03_shots.py ../work/<slug>
```

It finds every hard cut inside the pieces you chose and saves the first frame of each shot with a yellow pixel
grid to `shots/`. Open every image and read three points of the subject's face in source pixels:

- `eyeL`: the eye on the **left of the screen**, `eyeR`: the eye on the right of the screen;
- `mouth`: the centre of the mouth.

Copy `shots/shots.json` into `project.json -> "shots"` and fill in those three points per shot. When the camera
zooms or the person turns a lot inside one shot, split it into two shots with their own points. A shot that does
not show the subject's face (a cutaway, the interviewer) gets no landmarks: leave it out of `shots`.

### Step 4. Track the face

```bash
python 04_track.py ../work/<slug>
```

Open `track_check.jpg`. It shows the start, the middle and the end of every shot. The green points must sit on
the eyes, brows, nose, lips and jaw in all three columns. If they slide off, fix the keys or split the shot and run
the step again. Do not go on with a bad track: the landmarks are what makes the video believable.

### Step 5. Voice pitch

```bash
python 05_pitch.py ../work/<slug>
```

It prints the subject's median pitch per fragment. Set `subject.voice_norm` to the normal range for comparison
(adult women about 165-255 Hz, adult men about 85-155 Hz) and write it in the stats like the example:
`"voice f0 ........ {f0}   [[(female avg 165-255)]]"`. `{f0}` is filled in live, frame by frame.

### Step 6. Fill in the text of every fragment

For each fragment in `project.json`:

| Field | What to write |
|---|---|
| `code_file` | a dry file name, like a data scientist would save it: `sec_deposition_jul_2017.mp4` |
| `src` | where the clip is from: `SEC deposition, Jul 2017` |
| `label`, `p` | `LIE` with p 90-99.9, or `TRUTH` with p 1-5 (p is always the *lie* probability) |
| `p0`, `ramp` | where the live curve starts and when it rises. Default is fine for most fragments. |
| `stats` | 5 lines, the label padded with dots to the same column. `{f0}` = live pitch, `{spk}` = who speaks now. Put text in `[[...]]` to make it red (norms, warnings). One line should name the public source. |
| `stats_all_at_once` | `true` for the first fragment, so the hook frame is already full |
| `note` | the verdict line in plain words: `she is lying (contradicted by SEC complaint, 2018)` |
| `warn` | one dry `UserWarning:` line, like a real notebook. It can be funny or it can add the key fact. |
| `counter` | only for the pattern fragment: the phrase, the source seconds where it is said, the real total |
| `hold_breath` | only for the twist: `[start, lock]`, the heartbeat and the drone go quiet there |
| `summary_quote` | a short quote for the summary table |

Then `summary.thumbs` (which output second to show per row), `summary.verdict` (1-2 real outcome lines with a
date), the `hook` and the `notebook` names.

**Hook.** Default: `"<AI model name>"` in the black chip + `"ran a lie detector on every <Full Name> interview"`.
Plain words, one line, it must stay under 1500 px wide (the page shrinks it if not, but a shorter hook is better).

### Step 7. Build, look, fix

```bash
python 06_states.py ../work/<slug>
python 07_live_data.py ../work/<slug>
python 08_audio.py ../work/<slug>
python 09_capture.py ../work/<slug> 30,180,400,700,1100     # stills, pick frames from every part
```

Open every still at full size and check:

- the face box and its LIE / TRUTH label are inside the video frame and on the face;
- the caption matches what the person says at that moment and fits in one line;
- the stats column, the verdict, the big percentage and the note do not overlap;
- the four panels below are alive: the spectrogram shows speech, the polygraph pens move, the mesh is a face,
  the word bars grow;
- in the summary every thumbnail shows the face, and the outcome lines are there.

Fix `project.json` and repeat step 6-7 until every still is right.

### Step 8. Render

```bash
python 09_capture.py ../work/<slug>          # about 3-6 minutes for 40 s
python 10_finish.py ../work/<slug> <name>
```

`10_finish.py` sets the loudness to -17 LUFS, muxes, checks the size, length and loudness, and writes
`contact.jpg` (one frame per second). Look at the contact sheet from top to bottom: there must be no black or
empty frames, no frame without a face in a fragment, and the story must read in order.

### Step 9. Deliver

Give the user `<name>.mp4` and `sources.md`, and tell them in two or three lines what each fragment says and
which source backs each verdict.

---

## 5. The look: why it must stay ugly

The video works because it does not look made for social media. It looks like something an engineer recorded on
their own screen. So:

- keep the plain white Jupyter page, Consolas code, the default matplotlib-looking plots and the yellow OpenCV debug
  text. Do not add gradients, glow, rounded cards, brand colours, music or animated titles;
- the only element made for the viewer is the hook on top (white box, black chip with the AI name);
- 1920x1080, 30 fps. Nothing else in the frame moves on its own except what the pipeline draws;
- `page.html` and `live.js` already do all of this. Change them only to fix a real problem (a long text that
  overflows), never to "make it nicer".

## 6. The sound

`08_audio.py` builds it from the original speech plus synthesised sounds: a heartbeat that gets faster with the lie
probability, a low drone, typing clicks, an alarm on every LIE, a soft chime on the TRUTH, ticks for the counter and
two hits under the summary. You only control:

- `gain` on an audio piece when one tape is quieter than the others;
- `hold_breath` before the twist.

No music, no voiceover.

## 7. If something breaks

| Problem | Fix |
|---|---|
| `yt-dlp` HTTP 403 | pick formats by hand with `yt-dlp -F`, write them in `format` |
| Whisper says CUDA / cuBLAS / cuDNN is missing | it falls back to CPU by itself, just slower |
| the face points slide off | split the shot, check that eyeL is the left eye *on screen* |
| the label box is cut off at the top | the box is clamped to y >= 44; if the face is that high, pick another moment |
| no pitch line in a fragment | the tape is quiet or noisy; raise `gain`, or drop the `voice f0` line there |
| a caption shows the interviewer's words | mark that audio piece `"speaker": "Q"` |
| the video is longer or shorter than planned | `summary.t0 + summary.dur` is the length; fragments must not overlap |
