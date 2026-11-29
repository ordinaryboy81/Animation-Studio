<p align="center"><img src="docs/logo.svg" width="96" alt="Animation Studio logo"></p>

# Animation Studio

A free, local studio for short animated explainer videos (YouTube Shorts, Reels, TikTok).
Claude writes the animated scenes; the studio on your computer does the rest: live preview,
voice-over, translation, subtitles and the final video. Nothing is uploaded anywhere.

![Animation Studio, light theme](docs/screenshot.png)

<table><tr>
<td width="50%"><img src="docs/screenshot-dark.png" alt="Dark theme"><br><sub>Dark theme: switch with Light / Dark at the top right.</sub></td>
<td width="50%"><img src="docs/topic.png" alt="Video from a topic"><br><sub>Video from a topic: the draft is written on your computer; edit any scene before creating the project.</sub></td>
</tr><tr>
<td width="50%"><img src="docs/projects.png" alt="Project picker"><br><sub>Project picker: covers, scene count, length; delete a project with the bin button.</sub></td>
<td></td>
</tr></table>

## What it does

- **Three scene styles**, chosen when you create a project:
  - **Vector** (2D): characters, text animation, icons, charts, scene-to-scene morph transitions.
  - **3D**: soft, clay-like lit scenes with shadows, drawn in the browser with Three.js.
    Free `.glb` models (Kenney, Quaternius, Poly Pizza) can be added.
  - **Pixel art**: a real 180×320 pixel canvas scaled up 6×, with a limited palette, dithered
    fades, pixel fonts (Turkish and Polish letters included) and animated sprites.
- Vertical, wide and square formats.
- **Voice-over on your computer** with Chatterbox: built-in voices, or your own voice from a
  20-second recording. The same voice can narrate in 20+ languages.
- **More voice engines**: VoxCPM2 (30 languages, 48 kHz, design a voice from a written
  description) and Ahenk (fluent, natural Turkish built on VoxCPM2), installed in one click.
- **Video from a topic**: type one sentence, and the language model on your computer writes a
  storyboard and voice-over, built from ten ready-made animated scene templates (hook, big number,
  question, icon, comparison, list, percentage, chart, quote, closing). Edit the draft, press
  Create, and the project is ready to voice and render. Scenes a template can't show can be marked
  for Claude to draw.
- **Background music on your computer** with ACE-Step 1.5: describe the mood, pick a length,
  and the studio writes instrumental tracks into the project.
- **Automatic checking** with Whisper: every generated line is listened to and compared with the
  script, and a line with a skipped word is regenerated.
- **Fit to scene**: audio that runs longer than its scene is sped up slightly or the scene is
  lengthened, so narration never gets cut off.
- **Translation** of narration and on-screen text with a local model.
- **Subtitles**: an `.srt` file for every video, and optional burned-in word-by-word subtitles.
- **Audio mix**: music ducks under speech, and loudness is set to -14 LUFS.
- **Its own window**: the studio opens in a window of its own (no browser tabs or address bar).
  Closing the window closes the studio; a video that is being made finishes in the background.
- **An instrument-panel design** with a light and a dark theme: scenes are pads, the preview is the
  device's screen, the timeline is a ruler. The fonts (Hanken Grotesk and Martian Mono, both open
  licence) ship with the program, so it looks the same on every computer and needs no internet.
- **Project picker**: projects are listed with a small cover, scene count, length and number of
  videos. The bin button deletes a project from your computer, voices and videos included (it asks first).
- **Interface in English and Turkish**, with a built-in guide.
- **Updates itself**: when you open the studio it checks this repository. If a newer version is
  there, it asks you, downloads it and restarts. Your projects, voices and settings are kept.

## Install

Download the latest installer from the [Releases](../../releases) page.

**Windows (x64)** — run `Animation-Studio-Setup-x.y.z-x64.exe`. The installer is not code-signed,
so Windows shows "Windows protected your PC": choose **More info**, then **Run anyway**. No
administrator rights are needed. Open **Animation Studio** from the desktop icon; the first start
downloads Python and the required packages (2–5 minutes).

**macOS (Apple silicon and Intel, macOS 11+)** — unzip and drag **Animation Studio** into
Applications. The app is not notarized: on first start open **System Settings → Privacy &
Security** and choose **Open Anyway** (on older versions: right-click the app → Open). A Terminal
window downloads what is needed once, then the studio opens in its own window.

On Intel Macs the studio, preview and video rendering work, but the Chatterbox voice-over engine
does not (PyTorch no longer ships Intel macOS builds). You can still upload audio made elsewhere.

### What gets downloaded, and how big it is

| Part | When | Size |
| --- | --- | --- |
| Python and base packages | first start | about 300 MB |
| Chatterbox voice-over | when you press Install Chatterbox | about 10 GB with its model |
| VoxCPM2 + Ahenk voice-over (optional) | when you press Install VoxCPM | about 12 GB with the models |
| ACE-Step music generator (optional) | when you press Install music generator | about 10 GB with the models |
| Whisper | first voice-over check | about 1.6 GB |
| Translation model | first translation | about 8 GB |

Everything together takes about 42 GB. See [System requirements](#system-requirements) for which
computer each part needs.

## System requirements

The studio itself (preview, scenes, making the video) runs on any recent computer. The AI parts run
on your own computer too, so they need memory and, on Windows, ideally an NVIDIA graphics card.

| Part | Windows (10/11, 64-bit) | Mac (macOS 11+) | Disk |
| --- | --- | --- | --- |
| Studio, preview, video rendering | 8 GB memory | 8 GB memory, Apple silicon or Intel | ~1 GB |
| Chatterbox voice-over + Whisper check | NVIDIA with 6 GB or more recommended; without one it runs on the processor and is very slow | Apple silicon, 8 GB minimum, 16 GB recommended. Not on Intel Macs | ~12 GB |
| Translation and Video from a topic (Qwen3-4B) | NVIDIA with 8 GB or more | Apple silicon, 16 GB or more | ~8 GB |
| VoxCPM2 / Ahenk voice-over | NVIDIA with 8 GB or more | Experimental: may not work; 24 GB or more | ~12 GB |
| Music generator (ACE-Step) | NVIDIA with 8 GB or more | Apple silicon, 16 GB or more | ~10 GB |

**Recommended for everything:** Windows with an NVIDIA RTX 3060 (12 GB) or better and 16 GB of
memory, or an Apple-silicon Mac with 24 GB of memory.

- **Before installing an AI part, the studio checks your computer** (memory, graphics card, free
  disk) and warns you if it is likely to be very slow or not to run. You can still install it.
- **MacBook Air** has no fan: long jobs (voice-over, music, rendering) get slower as it warms up.
  An 8 GB Air runs the studio and Chatterbox, but not translation or the music generator.
- Without the AI parts you can still use the studio: upload voice-overs made elsewhere and pick
  your own music.

## How you use it

1. **Connect Claude to the studio folder.** In the Claude desktop app, start a chat and connect
   the studio folder (`AnimationStudio` in your user folder). Claude reads `CLAUDE.md`, which
   explains how scenes are written.
2. **Describe the video.** For example: *"Using the animation studio in this folder, make a
   40-second vertical video on why octopuses have three hearts. Write the narration in English.
   Propose a storyboard first."* Claude proposes a numbered storyboard, then writes the project
   into `projects/`.
3. **Open the studio** and pick the project. Preview it, use **Storyboard** to check key frames,
   and tell Claude what to change by scene number.
4. **Voice-over**: install Chatterbox once, choose or record a voice, press **Generate missing**.
5. **Translate** if you want more languages, then generate audio for those too.
6. **Make video.** Finished files are in the project's `cikti` folder.

The **Guide** button in the studio walks through the same steps in more detail.

## Run from source

You need Python 3.11 or newer and Microsoft Edge or Google Chrome.

```
git clone https://github.com/ordinaryboy81/Animation-Studio.git
cd Animation-Studio
pip install -r requirements.txt
python studio.py
```

On Windows you can double-click `Start.bat`; on macOS `Start.command` sets up its own Python
environment. The studio opens at http://127.0.0.1:8765.

## Project layout

File and folder names are in English. The code's comments, the project file format
(`video.yaml`) and the scene API are in Turkish; the interface is bilingual.

| Path | What it is |
| --- | --- |
| `studio.py` | the studio: local web server and interface |
| `render.py` | renderer: scenes to frames to video, audio mix, subtitles |
| `voice.py`, `engine/voice_worker.py` | Chatterbox, Whisper and translation workers |
| `engine/voxcpm_worker.py` | VoxCPM2 / Ahenk voice-over worker |
| `music.py` | ACE-Step background music generator |
| `writer.py`, `engine/vector/sablonlar.js` | Video from a topic: draft writer and the scene templates |
| `translation.py` | translation storage |
| `updater.py`, `changelog.json` | self-update from this repository, and its release notes |
| `engine/vector/`, `engine/3d/`, `engine/pixel/` | the three scene engines (vector, Three.js 3D, pixel art) |
| `engine/sounds/` | built-in sound effects and music |
| `tools/grid.py` | draws a coordinate grid on an image, for placing puppet pins |
| `CLAUDE.md` | instructions Claude follows when writing scenes (Turkish) |
| `template.yaml` | every option a project file (`video.yaml`) can have |
| `projects/` | your projects (ignored by git) |
| `packaging/` | installer sources; `bash packaging/build.sh` builds both installers |
| `arayuz.py` | a two-line forwarder to `studio.py`, kept for launchers from version 1.2 and older |

## Building the installers

```
bash packaging/build.sh
```

Needs `makensis` (NSIS 3), `zip`, `curl` and `unzip`. The results appear in `packaging/dist/`.

## Updates and releases

- The studio compares its `.surum` file with the one on the `main` branch of this repository.
  When `main` has a higher version, the studio offers to update; the notes shown come from
  `changelog.json`. You can also check by hand in **Guide → Check for updates**.
- The update downloads the source of `main`, replaces the program files only (never `projects/`,
  voices, the Python environment or settings), reinstalls packages if `requirements.txt`
  changed, and restarts the studio.
- To publish an update: change the code, raise the version in `.surum`, add a note to
  `changelog.json`, and push to `main`. Installed studios pick it up on their next start.
- Installers on the Releases page are only needed for new installs. They are built and published
  automatically by `.github/workflows/release.yml` whenever `.surum` changes on `main`. To build
  them by hand: `bash packaging/build.sh` (results in `packaging/dist/`).
- Forks can point the updater at their own repository with the environment variable
  `ANIMASYON_DEPO=owner/repo`.

## Things to know

- Voice cloning: only use your own voice or voices you have permission to use.
- YouTube and other platforms restrict mass-produced, low-effort AI content. Bring your own
  topics, research and voice.
- Health or statistics videos should cite their sources; `CLAUDE.md` asks Claude to do this.

## License

MIT, see [LICENSE](LICENSE). Third-party components are listed in
[THIRD_PARTY.md](THIRD_PARTY.md).
