#!/usr/bin/env python3
"""Voice + Clap Launcher — "Jarvis Mode"

Say your wake word + a phrase, with optional claps mixed in.
Example: "Jarvis, wake up *clap* *clap* daddy's home"

Runs fully offline using Whisper (tiny) for speech recognition.

Usage:
    python main.py              # Normal mode
    python main.py --calibrate  # Show live audio levels for tuning thresholds
"""

import argparse
import signal
import sys
import threading

import numpy as np

from audio_stream import AudioStream
from vad import VAD
from clap_detector import ClapDetector
from speech_recognizer import SpeechRecognizer
from action_executor import ActionExecutor
from config import load_config


def calibrate(cfg):
    """Print live audio levels so the user can tune thresholds."""
    audio_cfg = cfg["audio"]
    stream = AudioStream(
        sample_rate=audio_cfg["sample_rate"],
        chunk_size=audio_cfg["chunk_size"],
    )
    stream.open()

    print("\n=== CALIBRATION MODE ===")
    print("Speak and clap to see live audio levels.")
    print("Use these values to tune config.json thresholds.")
    print(f"  Current VAD energy_threshold: {cfg['vad']['energy_threshold']}")
    print(f"  Current clap amplitude_threshold: {cfg['clap']['amplitude_threshold']}")
    print("Press Ctrl+C to stop.\n")
    print(f"{'RMS':>8}  {'Peak':>8}  {'Crest':>8}  {'Bar'}")
    print("-" * 60)

    try:
        for chunk in stream.stream_chunks():
            rms = float(np.sqrt(np.mean(chunk.astype(np.float32) ** 2)))
            peak = float(np.max(np.abs(chunk)))
            crest = peak / rms if rms > 0 else 0
            bar_len = min(int(rms / 50), 50)
            bar = "#" * bar_len
            print(f"{rms:8.1f}  {peak:8.0f}  {crest:8.1f}  {bar}", end="\r")
    except KeyboardInterrupt:
        print("\n\nCalibration stopped.")
    finally:
        stream.close()


def run(cfg):
    """Main listener loop — single-state Jarvis mode.

    Flow:
    1. VAD detects speech → collects full audio segment (with pre-buffer)
    2. Batch clap detection on the same segment → instant clap count
    3. Whisper transcription (background thread) → wake word + phrase matching
    4. Combine (phrase, clap_count) → execute action
    """
    audio_cfg = cfg["audio"]
    sample_rate = audio_cfg["sample_rate"]
    chunk_size = audio_cfg["chunk_size"]

    # Initialize components
    stream = AudioStream(sample_rate=sample_rate, chunk_size=chunk_size)
    stream.open()

    vad = VAD(
        energy_threshold=cfg["vad"]["energy_threshold"],
        speech_min_duration_ms=cfg["vad"]["speech_min_duration_ms"],
        silence_timeout_ms=cfg["vad"]["silence_timeout_ms"],
        pre_buffer_ms=cfg["vad"]["pre_buffer_ms"],
        sample_rate=sample_rate,
        chunk_size=chunk_size,
    )

    clap_cfg = cfg["clap"]
    clap_detector = ClapDetector(
        amplitude_threshold=clap_cfg["amplitude_threshold"],
        crest_factor_min=clap_cfg["crest_factor_min"],
        min_gap_ms=clap_cfg["min_gap_ms"],
        sample_rate=sample_rate,
        chunk_size=chunk_size,
    )

    phrases = list(cfg["actions"].keys())
    wake_word = cfg.get("wake_word")
    recognizer = SpeechRecognizer(
        model_size=cfg["whisper"]["model_size"],
        language=cfg["whisper"]["language"],
        phrases=phrases,
        wake_word=wake_word,
    )

    executor = ActionExecutor(cfg["actions"])

    # For threaded Whisper inference
    pending_result = [None]  # (parsed_utterance, clap_count) or None
    whisper_busy = threading.Event()

    def _process_segment(segment):
        """Run in background thread: transcribe + parse."""
        clap_count = clap_detector.count_claps_in_segment(segment)
        parsed = recognizer.parse_utterance(segment, sample_rate)
        pending_result[0] = (parsed, clap_count)
        whisper_busy.clear()

    # Print startup banner
    wake_str = f'"{wake_word}"' if wake_word else "(none — all phrases active)"
    print("\n" + "=" * 55)
    print("  Voice + Clap Launcher — Jarvis Mode")
    print("=" * 55)
    print(f"  Wake word: {wake_str}")
    print(f"  Phrases:   {', '.join(phrases)}")
    print(f"  Say '{wake_word or 'a phrase'}' + clap to trigger actions!")
    print(f"  Press Ctrl+C to quit.")
    print("=" * 55 + "\n")
    print("[listening] Waiting for voice...")

    try:
        for chunk in stream.stream_chunks():
            # Check if a background Whisper thread finished
            if not whisper_busy.is_set() and pending_result[0] is not None:
                parsed, clap_count = pending_result[0]
                pending_result[0] = None

                transcript = parsed["transcript"]
                wake_found = parsed["wake_word_found"]
                phrase = parsed["matched_phrase"]

                if transcript:
                    print(f"\n[heard] \"{transcript}\" ({clap_count} clap(s))")

                if wake_found and phrase:
                    print(f"[match] Phrase: '{phrase}' + {clap_count} clap(s)")
                    executed = executor.execute(phrase, clap_count)
                    if not executed:
                        print(f"[skip] No action for '{phrase}' + {clap_count} clap(s)")
                elif transcript and not wake_found:
                    if wake_word:
                        print(f"[skip] No wake word '{wake_word}' detected")
                elif transcript and wake_found and not phrase:
                    print(f"[skip] No matching phrase found")

                print("[listening] Waiting for voice...")

            # Feed audio to VAD
            segment = vad.feed(chunk)
            if segment is not None and not whisper_busy.is_set():
                # Full utterance captured — process it
                pending_result[0] = None
                whisper_busy.set()
                t = threading.Thread(target=_process_segment, args=(segment,))
                t.daemon = True
                t.start()

    except KeyboardInterrupt:
        print("\n\nShutting down... Goodbye!")
    finally:
        stream.close()


def main():
    parser = argparse.ArgumentParser(
        description="Voice + Clap Launcher — Jarvis Mode"
    )
    parser.add_argument(
        "--calibrate",
        action="store_true",
        help="Show live audio levels for tuning thresholds",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Path to config.json (default: ./config.json)",
    )
    args = parser.parse_args()

    cfg = load_config(args.config)

    # Graceful shutdown
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))

    if args.calibrate:
        calibrate(cfg)
    else:
        run(cfg)


if __name__ == "__main__":
    main()
