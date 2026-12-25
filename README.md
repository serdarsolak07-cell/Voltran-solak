<div align="right">

**[🇹🇷 Türkçe](README.tr.md)** &nbsp;|&nbsp; **🇬🇧 English**

</div>

<div align="center">

<img src="gui/logo.svg" alt="Voltran Solak logo" width="160">

# Voltran Solak

### A modular, local-first AI agent system — one panel, many MCP modules

*Skills, plugins, tools, code, web, memory, voice and phone control,
each in its own module, joined through MCP. If one part breaks,
the rest keeps working.*

![Panel](https://img.shields.io/badge/panel-127.0.0.1%3A3950-blue)
![Modules](https://img.shields.io/badge/modules-17-green)
![Tools](https://img.shields.io/badge/brain%20tools-78-orange)
![Language](https://img.shields.io/badge/interface-TR%20%7C%20EN-purple)
![Local first](https://img.shields.io/badge/local--first-yes-success)

</div>


**Keywords:** AI agent, local AI assistant, MCP, Model Context Protocol, multi-agent orchestrator, self-hosted AI, Ollama, LM Studio, local LLM, AI automation, browser automation, phone control, voice assistant, Turkish AI assistant, reverse engineering, binary analysis, file dissector

---

## 🚀 Quick start (3 steps)

> **Requirements:** Python 3.10+ (3.12 recommended), Node.js 22+.
> Linux is the fully tested platform; Windows/macOS run the core
> (panel + Python modules) via the cross-platform scripts below.
> Chrome/Chromium is only needed for the browser modules.
> A model is needed to chat: a free/paid API key **or** a local model
> (Ollama / LM Studio / Unsloth).

| Step | 🐧 Linux | 🍎 macOS | 🪟 Windows |
|---|---|---|---|
| **1. Install** | `bash kurulum.sh` | `bash kurulum.sh` | double-click `kurulum.bat` (or `py kurulum.py`) |
| **2. Start** | `bash voltran-calistir.sh` | `python3 voltran_baslat.py` | double-click `voltran-baslat.bat` (or `py voltran_baslat.py`) |
| **3. Open** | http://127.0.0.1:3950 | http://127.0.0.1:3950 | http://127.0.0.1:3950 |

The installer is automatic: it checks Python/Node, creates the
virtual environments, installs Node packages and builds
`skill-mcp`. Nothing is uploaded anywhere. On Windows, tick
**“Add python.exe to PATH”** when installing Python, and install
Node.js 22+ from https://nodejs.org/. On macOS:
`brew install python@3.12 node` (or the official installers).

> **Platform honesty:** Linux starts all 17 modules. The
> cross-platform launcher (`voltran_baslat.py`) starts the core
> Python modules + panel + search on Windows/macOS; the Node
> browser modules and phone control are Linux-tested and may need
> path tweaks (Chrome/adb locations) on other systems.

Stop everything with:

```bash
bash voltran-durdur.sh
```

Already-running parts are not started twice, so running the start
script again is safe.

### First run checklist

1. Open **http://127.0.0.1:3950**.
2. Language: use the visible **TR | EN** switch at the **top-right**
   of the panel (or Settings → General → Interface language).
3. Add a model: **⚙ Settings → Model** → paste an API key
   (DeepSeek, Gemini, NVIDIA NIM, OpenRouter, xAI, Anthropic…)
   **or** pick a local Ollama/LM Studio/Unsloth model.
   Keys are stored only on your computer in `model-mcp/.env`
   (permission `600`) and are never shown back in the panel.
4. Optional: **⚙ Settings → Ready Systems → 🔍 Scan computer and
   add** to discover your local programs/services, or add your own
   with the **➕ Add your own program** form.
5. Say hello. The brain routes the task to the right modules.

---

## 🧩 What is inside?

Voltran is not one big program. It is a **brain** (orchestrator)
connected to independent **MCP modules**. Each module has its own
folder, its own start/stop script and its own localhost port, so it
can be developed, restarted or replaced on its own.

```mermaid
flowchart LR
    U([You]) --> P[Panel<br/>127.0.0.1:3950]
    P --> B[Brain / Orchestrator<br/>beyin-mcp 3936]
    B --> M[Model gateway<br/>model-mcp 3934]
    M --> API[Cloud APIs<br/>or local Ollama]
    B --> S[skill-mcp 3921]
    B --> PL[plugin-mcp 3923]
    B --> T[tools-mcp 3926]
    B --> C[kod-mcp 3928]
    B --> G[gozcu-mcp 3930]
    B --> W[web-mcp 3932]
    B --> A[arama-mcp 3938]
    B --> TA[talimat-mcp 3939]
    B --> MO[mobilerun 3940]
    B --> BA[bakim-mcp 3941]
    B --> BR[tarayici-mcp 3942]
    B --> DT[devtools-mcp 3943]
    B --> HR[headroom-mcp 3944]
    B --> PA[parcalayici-mcp 3945]
```

| Module | Port | What it does |
|---|---|---|
| **panel** | 3950 | Chat UI, settings, module control, TR \| EN switch |
| **beyin-mcp** | 3936/3937 | Orchestrator brain, task routing, parallel tools |
| **model-mcp** | 3934/3935 | Model gateway: cloud providers + local models, fallback chain |
| **skill-mcp** | 3921/3922 | Skill catalog (search / read / validate skills) |
| **plugin-mcp** | 3923/3924 | Plugin catalog |
| **tools-mcp** | 3926/3927 | General tool catalog |
| **kod-mcp** | 3928/3929 | Code search/read/write (approval-gated) |
| **gozcu-mcp** | 3930/3931 | Watcher: review, secret scan, approval gate |
| **web-mcp** | 3932/3933 | Web / website templates |
| **arama-mcp** | 3938 | Web search with sources |
| **talimat-mcp** | 3939 | Spec / plan / task / instruction generator (SpecKit) |
| **mobilerun** | 3940 | Android phone control over ADB (screenshot, tap, swipe) |
| **bakim-mcp** | 3941 | Health, activity stream, routines, connectors |
| **tarayici-mcp** | 3942 | Playwright MCP browser automation (isolated profile) |
| **devtools-mcp** | 3943 | Chrome DevTools MCP, slim (isolated profile) |
| **headroom-mcp** | 3944 | Headroom token compression: compress tool output/logs/JSON before sending to the model, retrieve originals by hash, stats (3 brain tools) |
| **parcalayici-mcp** | 3945 | Universal file/program dissector (Parçalayıcı + REA): analyse a folder or a single file (exe/dll/ELF/APK/archive/PDF/SQLite/wasm…) **without running it**, report the important parts, extract selected parts with approval; optional REA (Reverse Engineer Anything) MCP deep inspection (7 brain tools) |
| **ortak-hafiza** | 3925 | Shared-memory copy (kept off by default) |

All ports bind to **127.0.0.1 only**. Nothing is exposed to the
internet by default.

### Highlights

- 🤖 **Task modes:** General, Code, Visual, Local, Cheap, Hard task,
  and 🎮 Player mode for phone/desktop games.
- 🛡️ **Approval mode:** file writes and commands can require your
  approval; the watcher module reviews work independently.
- **Parallel tools:** independent read/search calls run in
  parallel (up to 4); writes always run one at a time.
- 🔬 **Dissector (Parçalayıcı + REA):** point it at a program folder or a
  single file (exe/dll/ELF/APK/archive/PDF/SQLite/wasm…) and it reports
  the important parts **without running the file**; selected parts are
  extracted only with your approval. Optional REA MCP integration adds
  deep static inspection.
- 🧠 **Shared memory (Ortak Hafıza):** agents read/write a common
  memory; relevant memories are pulled in at the start of a turn.
- 🎤 **Voice:** browser speech or local Whisper STT + Piper/XTTS TTS.
- 📱 **Phone connection:** Wi-Fi ADB, USB cable, or QR pairing from
  Settings → Phone Connection.
- 🔗 **Google (optional):** Gmail / Calendar / Drive, read-only,
  connected only when you add your own OAuth token.
- 🌍 **Bilingual UI:** Turkish and English, switchable any time from
  the **TR | EN** buttons at the top-right of the panel.
- 🖥️ **Ready Systems + auto-scan:** Settings → Ready Systems lists
  the local programs/services on *your* computer with a live status
  dot, open link and start button. Press **🔍 Scan computer and add**
  and Voltran finds running local web services (Ollama, n8n,
  ComfyUI, Jupyter, …) and adds them automatically; desktop
  shortcuts are offered as candidates you add with one click.
  You can also add any program yourself with the **➕ Add your own
  program** form (name + address/port + optional start command)
  and delete your entries again. Your list is stored only on your
  computer in `panel/kullanici-sistemleri.json` (never committed);
  on a fresh install it starts empty and fills from your machine,
  not from the author's.

---

## 🛠️ Installation in detail

`kurulum.py` (via `kurulum.sh` / `kurulum.bat` / `kurulum.ps1`) does the following, and only this:

1. Checks `python3` and `node`/`npm` and tells you what is missing.
2. Creates Python virtual environments where a module needs one
   (`arama-mcp/.venv`, `ortak/.venv`, `mobilerun/.venv`) and installs
   that module's `requirements.txt`.
3. Runs `npm install` in the Node modules (`skill-mcp`,
   `tarayici-mcp`, `devtools-mcp`) and builds `skill-mcp`.
4. Prints the start command. It does **not** start services, does
   not ask for keys and does not upload anything.

Most Python modules use only the standard library, so they need no
installation at all.

Optional extras:

| Extra | Needed for |
|---|---|
| Google Chrome / Chromium | `tarayici-mcp`, `devtools-mcp` |
| `adb` (Android platform-tools) | `mobilerun` phone control |
| `qrencode` | QR phone pairing in the panel |
| Ollama / LM Studio / Unsloth | fully local models |
| SearXNG | `arama-mcp` web search backend |

### Run a single module

Every module can also run on its own:

```bash
bash panel/baslat.sh        # only the panel  -> http://127.0.0.1:3950
bash beyin-mcp/baslat.sh    # only the brain
bash panel/durdur.sh        # stop the panel
```

### Desktop launcher

`Voltran-Solak.desktop` starts everything and opens the panel.
On first use you may need right-click → “Allow Launching”.

---

## 🔐 Security notes

- Panel and modules listen on **127.0.0.1 only**; the panel also
  checks Host/Origin.
- API keys live in `model-mcp/.env` (mode `600`), are never shown
  back in the panel, and `.env` files are git-ignored.
- Browser modules use **isolated profiles** — your logged-in
  sessions are not opened.
- Phone control has a hard financial block: payment/store/banking
  screens are never tapped.
- Before publishing a fork, run a secret scan and check
  `.gitignore` — personal settings, databases, logs and the
  `website-templates/` folder are excluded by default.

---

## 🧪 Tests

```bash
python3 panel/test_dil.py       # TR | EN switch + language persistence
python3 panel/test_telefon.py   # phone connection / QR
python3 panel/test_google.py    # Google settings tab
python3 panel/test_oyuncu.py    # player mode
```

Each module folder also carries its own `test_*.py`.

---

## ❓ Troubleshooting

| Problem | Fix |
|---|---|
| Panel does not open | `bash voltran-calistir.sh`, then open `http://127.0.0.1:3950`. Check `panel/panel.log`. |
| A module is red/off | Settings → MCP Modules → Start. Its log is in `<module>/.run/`. |
| “No model / no key” | Settings → Model: add an API key or start Ollama and pick a local model. |
| Port already in use | Another copy is running; `bash voltran-durdur.sh`, then start again. |
| Phone not connecting | Settings → Phone Connection: use the current IP:port from the phone's Wireless debugging screen, USB cable, or QR pairing. |
| Browser module fails | Install Chrome/Chromium; check `tarayici-mcp/.run/` logs. |

---

## 📌 Status

Personal project, built and used daily on Linux. The agent side is
the strong part; phone-game automation is experimental (real button
templates still need recording for reliable play). Google connection
is optional and off until you add a token.

Bundled third-party components keep their own licences
(e.g. `skill-mcp` is MIT, © KDPA LLC — see its `LICENSE` file).

<div align="center">

**Voltran Solak** — built piece by piece, joined with MCP

[🇹🇷 Türkçe README](README.tr.md)

</div>
