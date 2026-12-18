# prithvi_Clipping

prithvi_Clipping is a local desktop-style web app that turns long YouTube, Twitch, Kick, or uploaded videos into vertical, captioned clips.

The app runs in your browser while the Python server runs on your computer. Source videos, transcripts, feedback, and generated clips stay under the app's `data/` folder.

![prithvi_Clipping interface](docs/prithvi_Clipping-ui.jpg)

## What it can do

- Import YouTube links, Twitch videos, Kick videos, and local MP4, WebM, MOV, or MKV files.
- Detect candidate moments using speech, loudness, voice energy, scene cuts, motion, flash, and optional local AI scoring.
- Generate 9:16 clips with burned-in captions and a selected video layout.
- Choose clip length, count, transcription accuracy, language, layout, caption style, and face-camera area.
- Edit saved clips: change layout, speaker size, caption words/style/position, and social handle.
- Apply a layout or subtitle revision to one saved clip or all clips from one source video.
- Download MP4, SRT, and caption metadata for exported clips.
- Run live clipping for Twitch and YouTube Live streams using stream recording and chat activity.
- Generate optional social metadata with a configured Gemini API key.
- Learn from 1-to-5-star clip ratings stored locally.

## Quick start on Windows

### Recommended: one-click setup


Double-click the setup file. It can install Python and FFmpeg, create a private virtual environment, download the app, and add a desktop shortcut.

The default installation directory is:

```text
%LOCALAPPDATA%\prithvi_Clipping
```

Open **prithvi_Clipping** from the desktop shortcut, or visit:

```text
http://127.0.0.1:8770
```

### Run from source

Requirements:

- Windows 10/11, macOS, or Linux
- Python 3.10 or newer
- FFmpeg and FFprobe available on `PATH`
- A working internet connection for remote videos and model downloads

```bash
git clone https://github.com/ajayvermarohtak/prithvi_Clipping.git
cd prithvi_Clipping
```

Windows:

```powershell
.\run.ps1
```

macOS/Linux:

```bash
./run.sh
```

Both launchers create `.venv` and install `requirements.txt` when needed. Open <http://127.0.0.1:8770>.

## First clip

1. Paste a video URL or upload a local file.
2. Choose a preset or draw the camera and game areas.
3. Select the clip count and minimum/maximum duration.
4. Choose a layout and caption style.
5. Click **Make clips**.
6. Preview the generated clips, rate them, edit them, or download the MP4.

prithvi_Clipping creates clips as background work. Do not close or restart the server while downloading, transcribing, rendering, or applying saved edits.

## Generation modes

### Fast mode

Fast mode is intended for longer videos. It downloads audio first, analyzes the transcript and audio energy, and downloads only the selected video sections.

For videos with YouTube-provided timed captions, prithvi_Clipping can reuse those captions and avoid speech-model transcription for the initial clip discovery.

### Deep mode

Deep mode downloads the source video and analyzes more candidates with additional visual motion and cut-density signals. It is slower and uses substantially more bandwidth and disk space.

## Transcription and AI

The app supports:

- Hinglish: Hindi speech rendered in Latin letters
- Hindi
- English
- Automatic language selection

Transcription options include:

| Mode | Model behavior |
|---|---|
| Fast | Faster, smaller Whisper model |
| Accurate | Whisper large-v3-turbo; default |
| Best Hindi | Large-v3-style model for demanding Hindi transcription; slower |

Without YouTube timed captions, candidate moments require local Whisper transcription and can be slower on CPU-only systems.

### Optional Ollama

Ollama can improve titles, hooks, and transcript-based clip scores.

```bash
ollama pull llama3.2:3b
```

If Ollama is unavailable or returns a non-quoted result, the app uses its local fallback to select a short spoken line.

### Optional Gemini social metadata

Set a Gemini API key before starting the app:

```powershell
$env:GEMINI_API_KEY="your-api-key"
python app.py
```

You can alternatively use `GOOGLE_API_KEY`. Gemini is used only for optional social metadata generation.

## GPU acceleration

NVIDIA GPUs are optional. Export falls back from NVENC to CPU encoding with `libx264`.

To enable NVIDIA libraries for faster local speech recognition on Windows:

```powershell
.venv\Scripts\python.exe -m pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"
```

Set `prithvi_Clipping_CPU=1` to prefer CPU-only Whisper execution. Set `prithvi_Clipping_PORT=9000` to run on another local port.

## Live clipping

The Live Clipping panel accepts a Twitch channel or YouTube Live URL. It records with Streamlink and, for Twitch, reads anonymous chat messages through IRC. YouTube Live chat uses `pytchat`.

Automatic cuts use chat-message bursts relative to a recent baseline. A clip can also be created on demand with **Clip the last 30 seconds**.

Live clipping is for streams that are currently live. Finished VODs and streams should be processed with **Make clips**.

## Editing saved clips

Open a clip in **My clips**, then choose **Edit clip**.

The editor can change:

- One of eleven native layouts
- Speaker and gameplay areas
- Speaker size and position
- Caption style and position
- Editable subtitle words
- Social handle and placement

Use **Apply to this clip** for only the open export, or **Apply to this video's clips** for saved clips from the same source URL.

Saved-edit updates reuse the source, exact timestamps, and per-clip transcript. They do not repeat downloading, highlight discovery, or speech recognition.

## Local storage

prithvi_Clipping stores files in `data/`:

| Path or pattern | Purpose |
|---|---|
| `data/*.mp4` | Source and exported videos |
| `data/*.srt` | Subtitle exports |
| `data/*.ass` | Burned-in subtitle timing |
| `data/*.json` | Clip metadata and saved settings |
| `data/feedback.jsonl` | Local 1-to-5-star ratings and learned preferences |

Keep the original source files in `data/` when revising or re-exporting clips.

The FastAPI server binds to `127.0.0.1`, not `0.0.0.0`. It is intended for local use.

## Configuration

Create a `.env` file in the project root if you need persistent environment settings:

```dotenv
prithvi_Clipping_PORT=8770
prithvi_Clipping_CPU=0
GEMINI_API_KEY=your-api-key
GEMINI_MODEL=gemini-3.8-flash
```

The app also accepts shell environment variables. No environment key or API key is printed or intentionally uploaded by the app.

## Project structure

| File | Responsibility |
|---|---|
| `app.py` | FastAPI server, generation/export endpoints, library, live-session routes |
| `standalone.py` | Browser source/import setup |
| `smart.py` | Transcript-aware candidate discovery and local AI scoring |
| `highlights.py` | Audio and visual highlight signals |
| `action.py` | Low-resolution motion, flash, and cut analysis |
| `captions.py` | Faster-Whisper transcription and ASS/SRT export |
| `captions_yt.py` | YouTube timed-caption extraction |
| `layouts.py` | Eleven layouts and shared preview/export geometry |
| `reedit.py` | Saved clip update logic and batch metadata |
| `live_session.py` | Stream recording and chat-spike detection |
| `live/live_clip.py` | Command-line live-clipping entry point |
| `app.js` | Browser UI and polling |
| `index.html` | Main web interface |
| `style.css` | Interface styling |

## Tests

Run Python tests:

```bash
python -m unittest discover -s tests -v
```

Check the browser script:

```bash
node --check app.js
```

Windows PowerShell:

```powershell
python -m unittest discover -s tests -v
node --check app.js
```

## Limits

- Highlight and viral-score ranking is heuristic. It does not guarantee engagement or identify every important moment.
- Motion and flash analysis examines reduced-resolution frames; it can miss or misclassify action.
- The local language model reads transcripts, not the video screen.
- Automatic captions depend on source audio quality and may be inaccurate.
- Deep mode is slower because it downloads and analyzes the source video.
- Speaker presets do not detect faces. Set the correct corner or draw the camera area manually.
- Live chat and stream availability depend on Twitch/YouTube behavior and network access.
- Saved revisions create new exports; source files should be kept available in `data/`.

## Documentation

- [English/Hindi guide](docs/prithvi_Clipping-Guide-EN-HI.pdf)
- [Development handoff](docs/DEVELOPMENT-HANDOFF.md)
- [AI agent setup prompt](docs/prithvi_Clipping-AGENT-SETUP-PROMPT.txt)
- [Project website](https://ajayvermarohtak.github.io/prithvi_Clipping/)

## Credits

prithvi_Clipping uses or references open-source components including FastAPI, Uvicorn, yt-dlp, FFmpeg, faster-whisper, OpenCV, Streamlink, pytchat, and Ollama.

Created by [Ajay Verma](https://www.instagram.com/ajayvermarohtak/) and maintained for free/local use.

## License

MIT. See [LICENSE](LICENSE).
