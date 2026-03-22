"""Voice Activity Detection — gates Whisper to save CPU.

Uses RMS energy to detect speech segments. Keeps a rolling pre-buffer
so that claps or sounds just before speech aren't lost. Emits the
complete audio segment (pre-buffer + speech + trailing silence) when
silence returns.
"""

import collections
import numpy as np


class VAD:
    def __init__(
        self,
        energy_threshold=300,
        speech_min_duration_ms=300,
        silence_timeout_ms=700,
        pre_buffer_ms=500,
        sample_rate=16000,
        chunk_size=1024,
    ):
        self.energy_threshold = energy_threshold
        self.sample_rate = sample_rate
        self.chunk_size = chunk_size

        # Convert ms to chunk counts
        ms_per_chunk = (chunk_size / sample_rate) * 1000
        self.speech_min_chunks = int(speech_min_duration_ms / ms_per_chunk)
        self.silence_timeout_chunks = int(silence_timeout_ms / ms_per_chunk)
        pre_buffer_chunks = max(1, int(pre_buffer_ms / ms_per_chunk))

        # Rolling pre-buffer: keeps recent audio so claps before speech aren't lost
        self.pre_buffer = collections.deque(maxlen=pre_buffer_chunks)

        # State
        self.speech_frames = []
        self.speech_chunk_count = 0
        self.silence_chunk_count = 0
        self.in_speech = False

    def _rms(self, chunk: np.ndarray) -> float:
        return float(np.sqrt(np.mean(chunk.astype(np.float32) ** 2)))

    def feed(self, chunk: np.ndarray):
        """Feed a chunk. Returns a concatenated audio segment (np.ndarray)
        when a complete utterance is detected, or None.

        The returned segment includes the pre-buffer (audio before speech
        started) so that claps mixed into the beginning aren't missed.
        """
        rms = self._rms(chunk)
        is_loud = rms > self.energy_threshold

        if not self.in_speech:
            if is_loud:
                self.speech_frames.append(chunk)
                self.speech_chunk_count += 1
                if self.speech_chunk_count >= self.speech_min_chunks:
                    # Speech confirmed — prepend the pre-buffer
                    pre = list(self.pre_buffer)
                    self.speech_frames = pre + self.speech_frames
                    self.pre_buffer.clear()
                    self.in_speech = True
            else:
                # Not speech yet — maintain rolling pre-buffer
                if self.speech_chunk_count > 0:
                    # Had some loud chunks but not enough — move them to pre-buffer
                    for frame in self.speech_frames:
                        self.pre_buffer.append(frame)
                    self.speech_frames.clear()
                    self.speech_chunk_count = 0
                self.pre_buffer.append(chunk)
        else:
            # In speech mode
            self.speech_frames.append(chunk)
            if is_loud:
                self.silence_chunk_count = 0
            else:
                self.silence_chunk_count += 1
                if self.silence_chunk_count >= self.silence_timeout_chunks:
                    # Speech ended — emit full segment
                    segment = np.concatenate(self.speech_frames)
                    self._reset()
                    return segment

        return None

    def _reset(self):
        self.speech_frames.clear()
        self.speech_chunk_count = 0
        self.silence_chunk_count = 0
        self.in_speech = False
        self.pre_buffer.clear()
