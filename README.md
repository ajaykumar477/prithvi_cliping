<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&height=230&color=0:00F0FF,50:7B2FFF,100:FF00E5&text=prithvi_Clipping&fontColor=ffffff&fontSize=54&fontAlignY=38&desc=Videos%20and%20live%20streams%20%E2%86%92%20vertical%2C%20captioned%20clips&descAlignY=60&descSize=20&animation=fadeIn" alt="prithvi_Clipping banner" width="100%"/>

<img src="https://readme-typing-svg.demolab.com?font=Orbitron&weight=600&size=20&pause=1400&color=00B8E6&center=true&vCenter=true&width=760&height=44&lines=Turn+videos+into+vertical+captioned+clips;Runs+on+your+computer+%E2%80%94+opens+in+your+browser;Captions+in+English+%7C+Hindi+%7C+Hinglish;Live+clipping+for+Twitch+and+YouTube+streams" alt="Animated tagline"/>

<br/>

![Python](https://img.shields.io/badge/Python-3.10%2B-00B8E6?style=for-the-badge&logo=python&logoColor=white&labelColor=0a0e1a)
![FastAPI](https://img.shields.io/badge/FastAPI-Local%20Server-7B2FFF?style=for-the-badge&logo=fastapi&logoColor=white&labelColor=0a0e1a)
![FFmpeg](https://img.shields.io/badge/FFmpeg-Powered-FF00E5?style=for-the-badge&logo=ffmpeg&logoColor=white&labelColor=0a0e1a)
![Platform](https://img.shields.io/badge/Windows%20%C2%B7%20macOS%20%C2%B7%20Linux-00B8E6?style=for-the-badge&labelColor=0a0e1a)
![License](https://img.shields.io/badge/License-MIT-7B2FFF?style=for-the-badge&labelColor=0a0e1a)

<br/>

<img src="docs/demo.gif" alt="prithvi_Clipping demo" width="88%"/>

<br/><br/>

[⚡ Features](#features) · [🛰️ Install](#install) · [🎬 First Clips](#first-clips) · [🧠 AI & Captions](#ai) · [⚙️ Config](#config) · [🔴 Live](#live) · [✏️ Edit](#edit) · [🔒 Privacy](#privacy) · [🛠️ Troubleshooting](#troubleshooting) · [📚 Docs](#docs)

</div>

<img src="https://capsule-render.vercel.app/api?type=rect&height=3&color=0:00F0FF,50:7B2FFF,100:FF00E5" width="100%" alt=""/>

## 🌐 Mission Briefing

**prithvi_Clipping** turns videos and live streams into vertical, captioned clips. It runs on your computer and opens in your web browser.

| 📥 INPUT | 🧠 ENGINE | 📤 OUTPUT |
|:---:|:---:|:---:|
| YouTube · Twitch · Kick<br/>MP4 · WebM · MOV · MKV | Transcript · audio energy<br/>motion · flashes · scene cuts | Vertical captioned clips<br/>English · Hindi · Hinglish |

<div align="center">

<img src="docs/prithvi_cliping-ui.jpg" alt="prithvi_Clipping interface" width="92%"/>

</div>

<a id="features"></a>

## ⚡ Features

| Module | Capability |
|:---|:---|
| 📥 **Import** | YouTube, Twitch, and Kick videos, or upload MP4, WebM, MOV, or MKV files. |
| 🎯 **Moment discovery** | Finds candidate moments using transcript, audio energy, motion, flashes, and scene cuts. |
| 🎛️ **Control** | Choose clip count and duration, one of **eleven layouts**, and a caption style. |
| 💬 **Captions** | English, Hindi, or Hinglish. Choose faster or more accurate transcription. |
| ✏️ **Re-edit** | Edit saved clips, layouts, speaker/game areas, and subtitle words without repeating highlight discovery. |
| 🔴 **Live clipping** | Clip live Twitch and YouTube streams using stream recording and chat activity. |
| ⭐ **Ratings** | Rate clips. Ratings and generated files are stored locally in the app's `data/` folder. |
| 🤖 **Optional AI** | Ollama for local AI titles and Gemini for social metadata. |

<img src="https://capsule-render.vercel.app/api?type=rect&height=3&color=0:00F0FF,50:7B2FFF,100:FF00E5" width="100%" alt=""/>

<a id="install"></a>

## 🛰️ Installation

| Platform | Requirements | Launcher |
|:---|:---|:---|
| 🪟 **Windows** | 64-bit Windows, at least 6 GB free on the install drive | `prithvi_cliping-Setup.bat` or `run.ps1` |
| 🍎🐧 **macOS / Linux** | Python 3.10+, FFmpeg, Git, and the Python venv/pip components for your distro | `run.sh` or `install.sh` |

### 🪟 Windows

#### Option 1 — Setup installer

[![Download installer](https://img.shields.io/badge/DOWNLOAD-prithvi__cliping--Setup.bat-00B8E6?style=for-the-badge&labelColor=0a0e1a)](https://raw.githubusercontent.com/ajaykumar477/prithvi_cliping/main/prithvi_cliping-Setup.bat)

1. Use 64-bit Windows and make sure the install drive has at least 6 GB free.
2. [Download `prithvi_cliping-Setup.bat`](https://raw.githubusercontent.com/ajaykumar477/prithvi_cliping/main/prithvi_cliping-Setup.bat).
3. Double-click the downloaded `.bat` file and follow the prompts.
4. The installer checks for Python and FFmpeg, installs them if needed, downloads the app, installs its Python packages, and creates a desktop shortcut.
5. Optional prompts offer NVIDIA speech-recognition libraries and Ollama. You can answer no; the app can run without them.
6. When setup finishes, open the desktop shortcut. The app opens at <http://127.0.0.1:8770>.

> [!NOTE]
> The installer is a readable PowerShell script launcher. It installs to `%LOCALAPPDATA%\prithvi_Clipping` by default and does not require administrator access.

#### Option 2 — Install from source

Install Git, then clone the repository and start the app:

```powershell
git clone https://github.com/ajaykumar477/prithvi_cliping.git
cd prithvi_cliping
.\run.ps1
```

On the first run, `run.ps1` automatically installs Python 3.12 if needed, downloads a portable FFmpeg/FFprobe copy if they are missing, creates `.venv`, and installs the packages from `requirements.txt`. No separate Python or FFmpeg download is required. Internet access is needed for this first-time setup. Keep the terminal open while using the app.

If PowerShell blocks the script, run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1
```

Open <http://127.0.0.1:8770>. Press `Ctrl+C` in the terminal to stop the server.

### 🍎🐧 macOS / Linux

Install Python 3.10 or newer, FFmpeg, Git, and the Python virtual-environment/pip components for your distribution. Confirm `python3`, `ffmpeg`, and `ffprobe` are available.

```bash
git clone https://github.com/ajaykumar477/prithvi_cliping.git
cd prithvi_cliping
./run.sh
```

The launcher creates `.venv` and installs the Python dependencies if the environment does not exist. Keep the terminal open and visit <http://127.0.0.1:8770>. Stop the server with `Ctrl+C`.

An alternative scripted installer is `./install.sh`. It installs the app under `~/prithvi_Clipping`, but it does not install system prerequisites for you.

> [!WARNING]
> `./install.sh` has not been tested on a real Mac. The clone-and-run steps above are the recommended route.

<img src="https://capsule-render.vercel.app/api?type=rect&height=3&color=0:00F0FF,50:7B2FFF,100:FF00E5" width="100%" alt=""/>

<a id="first-clips"></a>

## 🎬 Make Your First Clips

```mermaid
%%{init: {'theme':'dark'}}%%
flowchart LR
    A["📥 Paste URL<br/>or upload video"] --> B["🎛️ Pick count, length,<br/>language, layout, captions"]
    B --> C["🎬 Make clips"]
    C --> D["👁️ Preview"]
    D --> E["✏️ Edit"]
    D --> F["⭐ Rate"]
    D --> G["⬇️ Download"]
    classDef neon fill:#0a0e1a,stroke:#00E5FF,color:#00E5FF,stroke-width:2px;
    class A,B,C,D,E,F,G neon;
```

1. Open the app at <http://127.0.0.1:8770>.
2. Paste a video URL or upload a supported video file.
3. Choose the clip count, minimum and maximum length, language, layout, and caption style.
4. Set the face-camera/game areas if needed.
5. Click **Make clips** and wait for the results.
6. Preview, edit, rate, or download the clips.

> [!IMPORTANT]
> Generation, transcription, upload conversion, and exports run in the background. Do not stop or restart the app while a job is running.

<a id="ai"></a>

## 🧠 Generation, Captions & AI

### Fast vs Deep

| Mode | Built for | How it works | Trade-off |
|:---|:---|:---|:---|
| 🚀 **Fast** | Long videos | Analyzes audio and captions first, then downloads only selected video sections when possible. YouTube timed captions can avoid speech-model transcription during initial discovery. | — |
| 🔬 **Deep** | Maximum analysis | Downloads the full source and performs additional visual analysis. | Slower; uses more bandwidth and disk space. |

### Transcription

| Setting | Options |
|:---|:---|
| 🌍 **Language** | Automatic · English · Hindi · Hinglish (Hindi written in Latin letters) |
| 🎚️ **Caption accuracy** | Fast · Accurate · Best Hindi |

Videos without usable YouTube captions need local Whisper transcription; CPU-only transcription can be slow.

### 🦙 Optional — Ollama

Ollama provides local transcript-based titles, hooks, and scoring. Install Ollama, then download the recommended model:

```bash
ollama pull llama3.2:3b
```

The app still works without Ollama; it uses non-LLM scoring and fallback text.

### ✨ Optional — Gemini social metadata

Social metadata generation requires a Google Gemini API key. Set `GEMINI_API_KEY` or `GOOGLE_API_KEY` in the environment or project `.env` file.

> [!NOTE]
> When you request this feature, transcript text is sent to Google's Gemini service. It is optional and is not required for clip generation.

<img src="https://capsule-render.vercel.app/api?type=rect&height=3&color=0:00F0FF,50:7B2FFF,100:FF00E5" width="100%" alt=""/>

<a id="config"></a>

## ⚙️ GPU & Configuration

NVIDIA GPU support is optional. Video export tries NVENC and falls back to CPU encoding. To install NVIDIA libraries for faster local transcription on a supported Windows NVIDIA setup:

```powershell
.venv\Scripts\python.exe -m pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"
```

| Variable | Purpose | Example |
|:---|:---|:---|
| `prithvi_Clipping_CPU` | Set to `1` to force CPU transcription | `1` |
| `prithvi_Clipping_PORT` | Change the server port (set before starting, then open that port in your browser) | `9000` |
| `GEMINI_API_KEY` / `GOOGLE_API_KEY` | Enables Gemini social metadata | `your-gemini-api-key` |
| `GEMINI_MODEL` | Gemini model to use | `gemini-3.8-flash` |

For persistent settings, create a `.env` file in the project root:

```dotenv
prithvi_Clipping_PORT=8770
prithvi_Clipping_CPU=0
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-3.8-flash
```

> [!CAUTION]
> Do not share or commit your `.env` file. It is excluded by `.gitignore`.

<a id="live"></a>

## 🔴 Live Clipping

The Live Clipping panel supports live **Twitch** channels and **YouTube Live** URLs. It records the stream and can create clips around chat-message spikes. You can also request a clip of the most recent 30 seconds. Live chat and stream availability depend on the platform and network.

> [!TIP]
> Finished videos and VODs should be processed with **Make clips** instead.

<a id="edit"></a>

## ✏️ Edit Saved Clips

Open a saved clip in **My clips**, then select **Edit clip**.

| You can change | Scope |
|:---|:---|
| Layout · speaker/game areas · speaker size | Apply to one clip, or to saved clips from the same source video |
| Captions · caption style/position | |
| Social handle | |

Saved edits reuse the source, clip timestamps, and saved transcript. They do not repeat video downloading, highlight discovery, or speech recognition. Keep the original sources in `data/` to edit or export them again.

<a id="privacy"></a>

## 🔒 Files & Privacy

Generated clips, downloaded/uploaded sources, metadata, subtitles, and rating feedback are stored in the project's `data/` folder. The server binds to `127.0.0.1` and is intended for local use. Remote video URLs still require an internet connection; optional Gemini metadata generation sends transcript text to Google's service.

| Location | Contents |
|:---|:---|
| `data/*.mp4` | Source and exported videos |
| `data/*.json` | Clip metadata and saved settings |
| `data/*.srt`, `data/*.ass` | Subtitle files |
| `data/feedback.jsonl` | Local clip ratings |

<img src="https://capsule-render.vercel.app/api?type=rect&height=3&color=0:00F0FF,50:7B2FFF,100:FF00E5" width="100%" alt=""/>

<a id="troubleshooting"></a>

## 🛠️ Troubleshooting

| Symptom | Fix |
|:---|:---|
| `ffmpeg` or `ffprobe` not found | Install FFmpeg and add its `bin` folder to `PATH`, then open a new terminal. |
| PowerShell refuses to run `run.ps1` | Use the `-ExecutionPolicy Bypass` command in the Windows source-install steps. |
| Port 8770 is already in use | Set `prithvi_Clipping_PORT` to a free port, restart, and open `http://127.0.0.1:<port>`. |
| Slow transcription | CPU transcription is slower. NVIDIA libraries can accelerate supported NVIDIA setups. |
| Captions are imperfect | YouTube auto-captions and local speech recognition can both make mistakes; review subtitles before publishing. |

## 🧪 Development

Run the Python tests:

```bash
python -m unittest discover -s tests -v
```

Check the browser JavaScript:

```bash
node --check app.js
```

| File | Purpose |
|:---|:---|
| `app.py` | Local FastAPI server, generation, export, and library |
| `smart.py`, `highlights.py`, `action.py` | Candidate discovery and scoring |
| `captions.py`, `captions_yt.py` | Local transcription and YouTube captions |
| `layouts.py`, `reedit.py` | Layouts and saved clip editing |
| `live_session.py`, `live/live_clip.py` | Live stream clipping |
| `app.js`, `index.html`, `style.css` | Browser interface |

<a id="docs"></a>

## 📚 Documentation

| Resource | Link |
|:---|:---|
| 📘 English/Hindi user guide | [docs/prithvi_cliping-Guide-EN-HI.pdf](docs/prithvi_cliping-Guide-EN-HI.pdf) |
| 🧾 Development handoff | [docs/DEVELOPMENT-HANDOFF.md](docs/DEVELOPMENT-HANDOFF.md) |
| 🤖 AI setup prompt | [docs/prithvi_cliping-AGENT-SETUP-PROMPT.txt](docs/prithvi_cliping-AGENT-SETUP-PROMPT.txt) |
| 🎥 Demo video | [docs/demo.mp4](docs/demo.mp4) |

## ⚠️ Known Limits

> [!WARNING]
> - Highlight ranking is heuristic, not a guarantee of virality.
> - Motion and flash analysis can miss or misclassify action.
> - The local language model reads transcript text; it does not understand the video image.
> - Speaker presets are starting points, not face detection; adjust the camera area yourself.
> - Deep mode analyzes more video and can take longer.

## 🙌 Credits & License

<div align="center">

Built with

![FastAPI](https://img.shields.io/badge/FastAPI-00B8E6?style=flat-square&labelColor=0a0e1a)
![Uvicorn](https://img.shields.io/badge/Uvicorn-7B2FFF?style=flat-square&labelColor=0a0e1a)
![yt-dlp](https://img.shields.io/badge/yt--dlp-FF00E5?style=flat-square&labelColor=0a0e1a)
![FFmpeg](https://img.shields.io/badge/FFmpeg-00B8E6?style=flat-square&labelColor=0a0e1a)
![faster-whisper](https://img.shields.io/badge/faster--whisper-7B2FFF?style=flat-square&labelColor=0a0e1a)
![OpenCV](https://img.shields.io/badge/OpenCV-FF00E5?style=flat-square&labelColor=0a0e1a)
![Streamlink](https://img.shields.io/badge/Streamlink-00B8E6?style=flat-square&labelColor=0a0e1a)
![pytchat](https://img.shields.io/badge/pytchat-7B2FFF?style=flat-square&labelColor=0a0e1a)
![Ollama](https://img.shields.io/badge/Ollama%20(optional)-FF00E5?style=flat-square&labelColor=0a0e1a)

<br/>

Created by [**Ajay Verma**](https://www.instagram.com/ajayvermarohtak/) · Licensed under MIT — see [LICENSE](LICENSE).

</div>

<img src="https://capsule-render.vercel.app/api?type=waving&section=footer&height=120&color=0:FF00E5,50:7B2FFF,100:00F0FF" width="100%" alt=""/>