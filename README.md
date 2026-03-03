# 📋 Clipboard Manager

> A lightweight, privacy-first clipboard history utility for Windows — built with Python and Tkinter.

![Python](https://img.shields.io/badge/Python-3.7%2B-blue?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows)
![License](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/Status-Stable-brightgreen)

---

## Overview

Clipboard Manager is a desktop productivity tool that silently monitors your system clipboard and keeps a searchable, persistent history of everything you copy. It runs entirely on your local machine — no telemetry, no cloud sync, no external dependencies beyond a small set of Python packages.

The project ships in two variants:

| File | Description |
|---|---|
| `clipboard_manager.py` | Full-featured build — system tray icon, global hotkey (`Ctrl+Shift+V`), rich UI |
| `clipboard_manager_stable.py` | Stable, dependency-light build — no tray / hotkey, maximum compatibility |

---

## Features

- **Automatic capture** — every clipboard copy is recorded instantly without any user action
- **Persistent history** — entries survive application restarts via a local JSON store (`~/.clipboard_manager_data.json`)
- **Pinned items** — pin important snippets to a dedicated tab; they are never removed by history clears
- **Real-time search** — filter the full history list as you type
- **Content preview** — single-click any entry to inspect its full text before copying
- **One-click re-copy** — double-click or right-click → Copy to put any historical entry back on the clipboard
- **System tray integration** *(full build)* — minimises to tray; the window never clutters the taskbar
- **Global hotkey** *(full build)* — `Ctrl+Shift+V` toggles the window from anywhere on the desktop
- **Duplicate suppression** — identical consecutive copies are stored only once
- **Configurable limits** — history cap, poll interval and preview length are top-level class constants

---

## Project Structure

```
clipboard-manager/
│
├── clipboard_manager.py          # Full build (tray + hotkey)
├── clipboard_manager_stable.py   # Stable build (no extra deps)
├── requirements.txt              # Python dependencies
└── README.md
```

---

## Requirements

**Python 3.7 or newer** is required. You can download it from [python.org](https://www.python.org/downloads/).

### Full build dependencies

```
pyperclip
pystray
Pillow
keyboard
```

### Stable build dependencies

```
pyperclip
```

---

## Installation

### Option A — Automatic (recommended)

1. Make sure Python 3.7+ is installed and added to your `PATH`.
2. Double-click `clipboard_manager.py`.
3. Wait for pip to start. Done.

### Option B — Manual

```bash
# Clone the repository
git clone https://github.com/Korbut-Serhii/ClipboardManager
cd clipboard-manager

# Install dependencies
pip install -r requirements.txt          # full build
```

---

## Usage

### Starting the application

```bash
# Full build (tray + hotkey)
python clipboard_manager.py

# Stable build
python clipboard_manager_stable.py
```

Or double-click `clipboard_manager.py` on Windows.

### Workflow

1. **Capture** — copy any text as usual (`Ctrl+C`). The manager records it silently in the background.
2. **Browse** — open the manager window (or press `Ctrl+Shift+V` in the full build) to see your history.
3. **Search** — type in the search box to filter entries in real time.
4. **Re-copy** — double-click any entry to copy it back to the clipboard, then paste wherever you need it.
5. **Pin** — right-click an entry → *Pin* to move it to the Pinned tab for permanent storage.
6. **Delete / Clear** — remove individual entries via right-click, or wipe the entire history with the *Clear History* button. Pinned items are never affected.

### Keyboard & mouse reference

| Action | Gesture |
|---|---|
| Show / hide window | `Ctrl+Shift+V` *(full build)* |
| Re-copy entry | Double-click |
| Context menu | Right-click |
| Search | Type in the search field |

---

## Configuration

Key parameters are exposed as class-level constants at the top of `ClipboardManager` in the full build:

```python
HOTKEY        = 'ctrl+shift+v'   # Global hotkey to toggle the window
MAX_HISTORY   = 200              # Maximum number of history entries to retain
POLL_INTERVAL = 0.5              # Clipboard polling frequency in seconds
PREVIEW_LEN   = 120              # Character limit for the list preview label
```

Adjust these values to suit your workflow before launching.

---

## Data & Privacy

- All data is stored **locally** in `~/.clipboard_manager_data.json`.
- No data is ever transmitted over a network.
- You have full control: edit or delete the JSON file at any time.
- The application requests no special system permissions beyond reading the clipboard.

---

## Known Limitations

- The `keyboard` library (used for global hotkeys) may require the script to be run as Administrator on some Windows configurations.
- `pystray` tray icon support depends on the Windows notification area being accessible.
- Clipboard content containing binary or non-text data (images, files) is silently skipped.

---

## Contributing

Contributions are welcome. Please open an issue first to discuss any significant change.

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m "feat: add your feature"`
4. Push to the branch: `git push origin feature/your-feature`
5. Open a Pull Request

---

## Acknowledgements

Built with [Tkinter](https://docs.python.org/3/library/tkinter.html), [pyperclip](https://github.com/asweigart/pyperclip), [pystray](https://github.com/moses-palmer/pystray), [Pillow](https://python-pillow.org/), and [keyboard](https://github.com/boppreh/keyboard).