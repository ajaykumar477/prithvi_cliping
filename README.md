# prithvi_Clipping

prithvi_Clipping turns videos and live streams into vertical, captioned clips. It runs on your computer and opens in your web browser.

![Demo](docs/demo.gif)

![prithvi_Clipping interface](docs/neonclipping-ui.jpg)

## Features

- Import YouTube, Twitch, and Kick videos, or upload MP4, WebM, MOV, or MKV files.
- Find candidate moments using transcript, audio energy, motion, flashes, and scene cuts.
- Choose clip count and duration, one of eleven layouts, and a caption style.
- Create captions in English, Hindi, or Hinglish. Choose faster or more accurate transcription.
- Edit saved clips, layouts, speaker/game areas, and subtitle words without repeating highlight discovery.
- Clip live Twitch and YouTube streams using stream recording and chat activity.
- Rate clips. Ratings and generated files are stored locally in the app's `data/` folder.
- Optionally use Ollama for local AI titles and Gemini for social metadata.

## Install on Windows

### Option 1: Setup installer

1. Use 64-bit Windows and make sure the install drive has at least 6 GB free.
2. [Download `NeonClipping-Setup.bat`](https://raw.githubusercontent.com/ajaykumar477/prithvi_cliping/main/NeonClipping-Setup.bat).
3. Double-click the downloaded `.bat` file and follow the prompts.
4. The installer checks for Python and FFmpeg, installs them if needed, downloads the app, installs its Python packages, and creates a desktop shortcut.
5. Optional prompts offer NVIDIA speech-recognition libraries and Ollama. You can answer no; the app can run without them.
6. When setup finishes, open the desktop shortcut. The app opens at <http://127.0.0.1:8770>.

The installer is a readable PowerShell script launcher. It installs to `%LOCALAPPDATA%\prithvi_Clipping` by default and does not require administrator access.

### Option 2: Install from source

Install Git, then clone the repository and start the app:

```powershell
git clone https://github.com/ajaykumar477/prithvi_cliping.git
cd prithvi_cliping
.\run.ps1
```

On the first run, `run.ps1` automatically installs Python 3.12 if needed, downloads a portable FFmpeg/FFprobe copy if they are missing, creates `.venv`, and installs the packages from `requirements.txt`. No separate Python or FFmpeg download is required. Internet access is needed for this first-time setup. Keep the terminal open while using the app. If PowerShell blocks the script, run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1
```

Open <http://127.0.0.1:8770>. Press `Ctrl+C` in the terminal to stop the server.

## Install on macOS or Linux

Install Python 3.10 or newer, FFmpeg, Git, and the Python virtual-environment/pip components for your distribution. Confirm `python3`, `ffmpeg`, and `ffprobe` are available.

```bash
git clone https://github.com/ajaykumar477/prithvi_cliping.git
cd prithvi_cliping
./run.sh
```

The launcher creates `.venv` and installs the Python dependencies if the environment does not exist. Keep the terminal open and visit <http://127.0.0.1:8770>. Stop the server with `Ctrl+C`.

An alternative scripted installer is `./install.sh`. It installs the app under `~/prithvi_Clipping`, but it does not install system prerequisites for you. This installer has not been tested on a real Mac; the clone-and-run steps above are the recommended route.

## Make your first clips

1. Open the app at <http://127.0.0.1:8770>.
2. Paste a video URL or upload a supported video file.
3. Choose the clip count, minimum and maximum length, language, layout, and caption style.
4. Set the face-camera/game areas if needed.
5. Click **Make clips** and wait for the results.
6. Preview, edit, rate, or download the clips.

Generation, transcription, upload conversion, and exports run in the background. Do not stop or restart the app while a job is running.

## Generation, captions, and AI

### Fast and Deep modes

- **Fast** is intended for long videos. It analyzes audio and captions first, then downloads only selected video sections when possible. YouTube timed captions can avoid speech-model transcription during initial discovery.
- **Deep** downloads the full source and performs additional visual analysis. It is slower and uses more bandwidth and disk space.

### Transcription

The app supports automatic language selection, English, Hindi, and Hinglish (Hindi written in Latin letters). Caption accuracy options are Fast, Accurate, and Best Hindi. Videos without usable YouTube captions need local Whisper transcription; CPU-only transcription can be slow.

### Optional Ollama

Ollama provides local transcript-based titles, hooks, and scoring. Install Ollama, then download the recommended model:

```bash
ollama pull llama3.2:3b
```

The app still works without Ollama; it uses non-LLM scoring and fallback text.

### Optional Gemini social metadata

Social metadata generation requires a Google Gemini API key. Set `GEMINI_API_KEY` or `GOOGLE_API_KEY` in the environment or project `.env` file. When you request this feature, transcript text is sent to Google's Gemini service. It is optional and is not required for clip generation.

## GPU and configuration

NVIDIA GPU support is optional. Video export tries NVENC and falls back to CPU encoding. To install NVIDIA libraries for faster local transcription on a supported Windows NVIDIA setup:

```powershell
.venv\Scripts\python.exe -m pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"
```

To force CPU transcription, set `prithvi_Clipping_CPU=1`. To change the server port, set `prithvi_Clipping_PORT=9000` before starting the app, then open that port in your browser.

For persistent settings, create a `.env` file in the project root:

```dotenv
prithvi_Clipping_PORT=8770
prithvi_Clipping_CPU=0
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-3.8-flash
```

Do not share or commit your `.env` file. It is excluded by `.gitignore`.

## Live clipping

The Live Clipping panel supports live Twitch channels and YouTube Live URLs. It records the stream and can create clips around chat-message spikes. You can also request a clip of the most recent 30 seconds. Live chat and stream availability depend on the platform and network.

Finished videos and VODs should be processed with **Make clips** instead.

## Edit saved clips

Open a saved clip in **My clips**, then select **Edit clip**. Change its layout, speaker/game areas, speaker size, captions, caption style/position, or social handle. Apply changes to one clip or saved clips from the same source video.

Saved edits reuse the source, clip timestamps, and saved transcript. They do not repeat video downloading, highlight discovery, or speech recognition. Keep the original sources in `data/` to edit or export them again.

## Files and privacy

Generated clips, downloaded/uploaded sources, metadata, subtitles, and rating feedback are stored in the project's `data/` folder. The server binds to `127.0.0.1` and is intended for local use. Remote video URLs still require an internet connection; optional Gemini metadata generation sends transcript text to Google's service.

| Location | Contents |
|---|---|
| `data/*.mp4` | Source and exported videos |
| `data/*.json` | Clip metadata and saved settings |
| `data/*.srt`, `data/*.ass` | Subtitle files |
| `data/feedback.jsonl` | Local clip ratings |

## Troubleshooting

- **`ffmpeg` or `ffprobe` not found:** install FFmpeg and add its `bin` folder to `PATH`, then open a new terminal.
- **PowerShell refuses to run `run.ps1`:** use the `-ExecutionPolicy Bypass` command in the Windows source-install steps.
- **Port 8770 is already in use:** set `prithvi_Clipping_PORT` to a free port, restart, and open `http://127.0.0.1:<port>`.
- **Slow transcription:** CPU transcription is slower. NVIDIA libraries can accelerate supported NVIDIA setups.
- **Captions are imperfect:** YouTube auto-captions and local speech recognition can both make mistakes; review subtitles before publishing.

## Development

Run the Python tests:

```bash
python -m unittest discover -s tests -v
```

Check the browser JavaScript:

```bash
node --check app.js
```

| File | Purpose |
|---|---|
| `app.py` | Local FastAPI server, generation, export, and library |
| `smart.py`, `highlights.py`, `action.py` | Candidate discovery and scoring |
| `captions.py`, `captions_yt.py` | Local transcription and YouTube captions |
| `layouts.py`, `reedit.py` | Layouts and saved clip editing |
| `live_session.py`, `live/live_clip.py` | Live stream clipping |
| `app.js`, `index.html`, `style.css` | Browser interface |

## Documentation

- [English/Hindi user guide](docs/NeonClipping-Guide-EN-HI.pdf)
- [Development handoff](docs/DEVELOPMENT-HANDOFF.md)
- [AI setup prompt](docs/NEONCLIPPING-AGENT-SETUP-PROMPT.txt)
- [Demo video](docs/demo.mp4)

## Limits

- Highlight ranking is heuristic, not a guarantee of virality.
- Motion and flash analysis can miss or misclassify action.
- The local language model reads transcript text; it does not understand the video image.
- Speaker presets are starting points, not face detection; adjust the camera area yourself.
- Deep mode analyzes more video and can take longer.

## Credits and license

Built with FastAPI, Uvicorn, yt-dlp, FFmpeg, faster-whisper, OpenCV, Streamlink, pytchat, and optional Ollama.

Created by [Ajay Verma](https://www.instagram.com/ajayvermarohtak/). Licensed under MIT; see [LICENSE](LICENSE).
