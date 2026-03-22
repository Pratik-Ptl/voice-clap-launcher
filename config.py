"""Loads and validates config.json."""

import json
import os

DEFAULTS = {
    "wake_word": None,
    "audio": {"sample_rate": 16000, "chunk_size": 1024},
    "vad": {
        "energy_threshold": 300,
        "speech_min_duration_ms": 300,
        "silence_timeout_ms": 700,
        "pre_buffer_ms": 500,
    },
    "clap": {
        "amplitude_threshold": 8000,
        "crest_factor_min": 10.0,
        "min_gap_ms": 150,
    },
    "whisper": {"model_size": "tiny", "language": "en"},
    "actions": {},
}


def load_config(path=None):
    if path is None:
        path = os.path.join(os.path.dirname(__file__), "config.json")

    with open(path) as f:
        cfg = json.load(f)

    # Merge defaults for missing keys
    for key, default in DEFAULTS.items():
        if key not in cfg:
            cfg[key] = default
        elif isinstance(default, dict):
            for k, v in default.items():
                cfg[key].setdefault(k, v)

    # Normalize wake word
    if cfg.get("wake_word"):
        cfg["wake_word"] = cfg["wake_word"].lower().strip()

    if not cfg["actions"]:
        print("[config] Warning: no actions configured in config.json")

    return cfg
