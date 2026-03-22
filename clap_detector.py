"""Clap pattern detection — counts claps in audio.

Supports two modes:
1. Batch mode: scan an already-recorded audio buffer for clap spikes
   (used in Jarvis mode where claps are mixed with speech)
2. Real-time mode: feed chunks one at a time during a listening window
   (kept for backward compatibility / calibration)

Claps are identified by high peak amplitude + high crest factor (peak/RMS).
"""

import time
import numpy as np


class ClapDetector:
    def __init__(
        self,
        amplitude_threshold=8000,
        crest_factor_min=10.0,
        min_gap_ms=150,
        sample_rate=16000,
        chunk_size=1024,
    ):
        self.amplitude_threshold = amplitude_threshold
        self.crest_factor_min = crest_factor_min
        self.min_gap_samples = int(min_gap_ms / 1000.0 * sample_rate)
        self.sample_rate = sample_rate
        self.chunk_size = chunk_size

    def count_claps_in_segment(self, audio: np.ndarray) -> int:
        """Batch mode: scan an audio buffer and count clap events.

        Processes the audio in chunk_size windows, checking each for
        clap characteristics (high peak + high crest factor).

        Returns the number of claps found.
        """
        clap_count = 0
        last_clap_pos = -self.min_gap_samples  # allow first clap at position 0

        for start in range(0, len(audio) - self.chunk_size, self.chunk_size):
            chunk = audio[start : start + self.chunk_size]
            peak = float(np.max(np.abs(chunk)))
            rms = float(np.sqrt(np.mean(chunk.astype(np.float32) ** 2)))

            if rms <= 0:
                continue

            crest_factor = peak / rms

            if (
                peak > self.amplitude_threshold
                and crest_factor > self.crest_factor_min
                and (start - last_clap_pos) >= self.min_gap_samples
            ):
                clap_count += 1
                last_clap_pos = start

        return clap_count

    # --- Real-time mode (kept for calibration / backward compat) ---

    def start_listening(self, window_s=2.5, max_gap_ms=600):
        """Begin a real-time clap detection window."""
        self.rt_clap_count = 0
        self.rt_last_clap_time = 0.0
        self.rt_start_time = time.monotonic()
        self.rt_window_s = window_s
        self.rt_max_gap_s = max_gap_ms / 1000.0
        self.rt_active = True

    def feed(self, chunk: np.ndarray):
        """Real-time mode: feed one chunk. Returns clap count when done, else None."""
        if not self.rt_active:
            return None

        now = time.monotonic()
        peak = float(np.max(np.abs(chunk)))
        rms = float(np.sqrt(np.mean(chunk.astype(np.float32) ** 2)))
        crest_factor = peak / rms if rms > 0 else 0.0

        min_gap_s = self.min_gap_samples / self.sample_rate

        if (
            peak > self.amplitude_threshold
            and crest_factor > self.crest_factor_min
            and (now - self.rt_last_clap_time) > min_gap_s
        ):
            self.rt_clap_count += 1
            self.rt_last_clap_time = now

        # Early termination
        if self.rt_clap_count > 0 and (now - self.rt_last_clap_time) > self.rt_max_gap_s:
            return self._rt_finalize()

        if (now - self.rt_start_time) >= self.rt_window_s:
            return self._rt_finalize()

        return None

    def _rt_finalize(self):
        count = self.rt_clap_count
        self.rt_active = False
        return count
