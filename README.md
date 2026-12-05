<p align="center">
  <picture>
    <img src="docs/assets/readme/primr-icon.svg" width="220" alt="PRIMR logo">
  </picture>
</p>

# PRIMR

**PRIMR** (*Page Recording Interface for Media Review*) is a desktop application for creating smooth, concise web page demos. Record your real browser interactions: scrolling, clicking, and typing. Adjust the timing and positions to match your preference and let the automated bot replay and record them into a MP4 video or GIF.

> **Note:** This project is currently in early development (`v0.4.0`).

## ✨ Features

- **Interaction Recording:** Capture user actions directly on a webpage, including scrolling, clicking, and text input.
- **Smooth Bot Replay:** Automatically re-run your recorded interactions with clean, consistent motion to eliminate human jitter and pauses.
- **Timeline & Action Tuning:**
  - Adjust scroll target positions for exact framing.
  - Configure wait durations after clicks.
  - Insert waits between any actions for natural pacing.
- **Custom Aspect Ratios:** Frame your webpage recording to fit your target platform.
- **Automated Capture & Export:** Record the bot replay automatically and export the final demo to **MP4** or **GIF**.

## 🔄 How It Works

1. **Record** — Browse and interact with a webpage (scroll, click, type) to capture a sequence of actions.
2. **Tune** — Refine scroll target positions, add post-click pauses, or insert delays between steps.
3. **Replay & Export** — Let the bot perform the tuned sequence smoothly while PRIMR captures and exports the result as an MP4 or GIF.

## 🛠️ Tech Stack

- **Python** (`>= 3.12`)
- **PySide6** — Desktop GUI
- **Selenium** — Browser automation and interaction replay
- **mss** — Fast screen capture
- **imageio / imageio-ffmpeg & Pillow** — Video (MP4) and GIF encoding

## 🚀 Getting Started

### Prerequisites

- [uv](https://docs.astral.sh/uv/)
- Python `>= 3.12`
- Google Chrome installed on your machine

### Installation

You can check the latest release and download the disk image from the [release page](https://github.com/patiphan2000/primr/releases) and drag PRIMR into Applications.

<!-- #### Build it yourself
   ```bash
   git clone https://github.com/patiphan2000/primr.git
   cd primr
   uv sync
   ```
   Then you can run `uv run pyinstaller` with your prefer arguments. -->

## 🗺️ Roadmap

- [x] Initial release
- [x] Custom Aspect Ratio
- [x] Click support
- [X] Text input support
- [ ] Side scroll support
- [ ] Click & Drag support
- [ ] Custom scrolling speed
- [ ] Page change / navigation support

<!--
## 🤝 Contributing

Contributions are welcome! Details coming soon.
-->

## 📄 License

Distributed under the GNU General Public License v3.0. See the [`LICENSE`](LICENSE) file for more information.

<!--
## 📬 Contact

Coming soon.
-->