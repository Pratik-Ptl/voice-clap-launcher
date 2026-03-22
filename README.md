# Voice + Clap Launcher

A local macOS command system that opens apps and websites using your voice and clap patterns. Say a phrase, clap a few times, and your Mac does the rest.

**Fully offline. No cloud. No API keys. No data leaves your machine.**

## How It Works

```
You speak + clap  →  Mic captures audio  →  Whisper transcribes locally
                                          →  Clap detector counts claps
                                          →  Matches phrase + clap count
                                          →  Opens your app / URL
```

**Example:**

> Say **"wake up"** + clap once → Terminal opens
> Say **"work time"** + clap twice → Opera, Terminal, and Claude all open
> Say **"music"** → Spotify opens in your browser

## Demo

```
=======================================================
  Voice + Clap Launcher — Jarvis Mode
=======================================================
  Wake word: (none — all phrases active)
  Phrases:   wake up, music, work time
  Say 'a phrase' + clap to trigger actions!
  Press Ctrl+C to quit.
=======================================================

[listening] Waiting for voice...

[heard] "wake up" (1 clap(s))
[match] Phrase: 'wake up' + 1 clap(s)
[action] Opening app: Terminal
[listening] Waiting for voice...
```

## Installation

### Prerequisites

- macOS (Apple Silicon or Intel)
- Python 3.9+
- Homebrew

### Setup

```bash
# Install portaudio (required for microphone access)
brew install portaudio

# Clone the repo
git clone https://github.com/Pratik-Ptl/voice-clap-launcher.git
cd voice-clap-launcher

# Create virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> First run downloads the Whisper `tiny` model (~75MB). This happens once and is cached locally.

> macOS will ask for microphone permission on first run — grant it in System Settings > Privacy & Security > Microphone.

## Usage

### Run the launcher

```bash
source .venv/bin/activate
python main.py
```

### Calibrate for your environment

Before your first real use, calibrate to see your mic's audio levels:

```bash
python main.py --calibrate
```

This shows live readings:

```
     RMS      Peak     Crest  Bar
------------------------------------------------------------
   145.2      2892      8.3  ###
```

- **Clap** and note the `Peak` value — set `amplitude_threshold` in `config.json` slightly below it
- **Speak** and note the `RMS` value — set `energy_threshold` slightly below it
- **Stay silent** to see your noise floor — thresholds should be above this

Press `Ctrl+C` to stop calibration.

### Custom config path

```bash
python main.py --config /path/to/my-config.json
```

## Configuration

Everything is controlled by `config.json`. No code changes needed.

### Actions — Map phrases + claps to apps/URLs

```json
{
  "actions": {
    "wake up": {
      "1": { "type": "app", "target": "Terminal" }
    },
    "music": {
      "0": { "type": "url", "target": "https://open.spotify.com" }
    },
    "work time": {
      "2": [
        { "type": "app", "target": "Opera" },
        { "type": "app", "target": "Terminal" },
        { "type": "app", "target": "Claude" }
      ]
    }
  }
}
```

| Key | What it means |
|-----|---------------|
| `"wake up"` | The phrase you say |
| `"1"` | Number of claps (use `"0"` for no claps) |
| `"type": "app"` | Opens a macOS application |
| `"type": "url"` | Opens a URL in your default browser |
| `[...]` array | Opens multiple things at once |

### Wake word (optional)

Add a wake word so the system only responds when you say it first:

```json
{
  "wake_word": "jarvis",
  "actions": {
    "wake up": { "1": { "type": "app", "target": "Terminal" } }
  }
}
```

Now you'd say **"Jarvis, wake up"** + clap. Without "Jarvis", nothing happens — prevents false triggers from normal conversation.

Set to `null` to disable (all phrases are always active).

### Audio tuning

```json
{
  "vad": {
    "energy_threshold": 200,
    "speech_min_duration_ms": 300,
    "silence_timeout_ms": 700,
    "pre_buffer_ms": 500
  },
  "clap": {
    "amplitude_threshold": 800,
    "crest_factor_min": 5.0,
    "min_gap_ms": 500
  }
}
```

| Setting | What it does | Tune if... |
|---------|-------------|------------|
| `energy_threshold` | Min RMS to detect speech | Voice not being picked up → lower it |
| `amplitude_threshold` | Min peak to count as a clap | Claps not detected → lower it |
| `crest_factor_min` | Peak/RMS ratio filter | Speech counting as claps → raise it |
| `min_gap_ms` | Min time between claps | Single clap counted as multiple → raise it |
| `silence_timeout_ms` | Silence before speech ends | Getting cut off → raise it |
| `pre_buffer_ms` | Audio kept before speech starts | Leading claps missed → raise it |

### Whisper model

```json
{
  "whisper": {
    "model_size": "tiny",
    "language": "en"
  }
}
```

| Model | Size | Speed | Accuracy |
|-------|------|-------|----------|
| `tiny` | 75MB | ~200ms | Good for short phrases |
| `base` | 140MB | ~400ms | Better with accents/noise |
| `small` | 460MB | ~1s | High accuracy |

`tiny` is recommended for this use case — you're matching short known phrases, not transcribing paragraphs.

## Use Cases

### Developer workflow

```json
"work time": {
  "2": [
    { "type": "app", "target": "Visual Studio Code" },
    { "type": "app", "target": "Terminal" },
    { "type": "url", "target": "https://github.com" }
  ]
}
```
> Say "work time" + 2 claps → your entire dev setup opens

### Quick launch apps

```json
"terminal": { "0": { "type": "app", "target": "Terminal" } },
"browser":  { "0": { "type": "app", "target": "Google Chrome" } },
"messages":  { "0": { "type": "app", "target": "Messages" } }
```
> Just say the word, no claps needed

### Different actions per clap count

```json
"search": {
  "1": { "type": "url", "target": "https://google.com" },
  "2": { "type": "url", "target": "https://youtube.com" },
  "3": { "type": "url", "target": "https://github.com" }
}
```
> "Search" + 1 clap = Google, 2 claps = YouTube, 3 claps = GitHub

### Multi-app workflows

```json
"design mode": {
  "1": [
    { "type": "app", "target": "Figma" },
    { "type": "url", "target": "https://dribbble.com" },
    { "type": "app", "target": "Spotify" }
  ]
}
```
> "Design mode" + 1 clap → Figma, Dribbble, and Spotify all open together

### Meeting prep

```json
"meeting": {
  "1": [
    { "type": "url", "target": "https://meet.google.com" },
    { "type": "app", "target": "Notes" },
    { "type": "app", "target": "Slack" }
  ]
}
```

### Wind down / end of day

```json
"shut down": {
  "0": [
    { "type": "app", "target": "Music" },
    { "type": "url", "target": "https://youtube.com" }
  ]
}
```

## How It Works Under the Hood

| Component | File | What it does |
|-----------|------|-------------|
| Audio capture | `audio_stream.py` | Streams mic input as numpy arrays via PyAudio |
| Voice detection | `vad.py` | RMS energy-based gate — only processes audio when you're speaking |
| Clap detection | `clap_detector.py` | Finds amplitude spikes with high crest factor (peak/RMS ratio) |
| Speech recognition | `speech_recognizer.py` | OpenAI Whisper running locally — transcribes speech, matches phrases |
| Action execution | `action_executor.py` | Opens apps via `open -a` and URLs via default browser |
| Orchestration | `main.py` | State machine tying it all together |
| Configuration | `config.py` + `config.json` | Loads settings, merges defaults |

### Why it's fast

- **VAD gates Whisper** — the model only runs when you're actually speaking (~0.1% CPU when idle)
- **Whisper runs in a background thread** — mic stream never drops frames during inference
- **Clap detection is batch** — scans the same audio buffer as speech, no separate listening window
- **Pre-buffer** — keeps 500ms of audio before speech starts so leading claps aren't missed

### Privacy

Everything runs on your machine:
- Whisper model runs locally (no API calls)
- Audio never leaves your computer
- No telemetry, no logging, no cloud

## Run on startup (optional)

To have it start automatically when you log in, create a Launch Agent:

```bash
cat > ~/Library/LaunchAgents/com.voiceclap.launcher.plist << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.voiceclap.launcher</string>
    <key>ProgramArguments</key>
    <array>
        <string>/path/to/voice-clap-launcher/.venv/bin/python</string>
        <string>/path/to/voice-clap-launcher/main.py</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/tmp/voiceclap.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/voiceclap.err</string>
</dict>
</plist>
EOF

# Update the paths above, then load it:
launchctl load ~/Library/LaunchAgents/com.voiceclap.launcher.plist
```

To stop: `launchctl unload ~/Library/LaunchAgents/com.voiceclap.launcher.plist`

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Voice not detected | Run `--calibrate`, lower `energy_threshold` |
| Claps not detected | Run `--calibrate`, lower `amplitude_threshold` |
| Single clap counts as 2+ | Raise `min_gap_ms` (try 500) |
| Speech triggers clap detection | Raise `crest_factor_min` (try 8.0) |
| Getting cut off mid-sentence | Raise `silence_timeout_ms` (try 1000) |
| Wrong phrase matched | Whisper may mishear — try a more distinct phrase |
| "No module named pyaudio" | Run `brew install portaudio && pip install pyaudio` |
| Mic permission denied | System Settings > Privacy & Security > Microphone > enable Terminal |

## License

MIT
