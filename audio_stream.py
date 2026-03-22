"""PyAudio microphone stream — yields numpy chunks of raw PCM audio."""

import numpy as np
import pyaudio


class AudioStream:
    def __init__(self, sample_rate=16000, chunk_size=1024, channels=1):
        self.sample_rate = sample_rate
        self.chunk_size = chunk_size
        self.channels = channels
        self.pa = pyaudio.PyAudio()
        self.stream = None

    def open(self):
        self.stream = self.pa.open(
            format=pyaudio.paInt16,
            channels=self.channels,
            rate=self.sample_rate,
            input=True,
            frames_per_buffer=self.chunk_size,
        )
        return self

    def stream_chunks(self):
        """Yield numpy int16 arrays of shape (chunk_size,) from the mic."""
        if self.stream is None:
            self.open()
        while True:
            raw = self.stream.read(self.chunk_size, exception_on_overflow=False)
            yield np.frombuffer(raw, dtype=np.int16)

    def close(self):
        if self.stream is not None:
            self.stream.stop_stream()
            self.stream.close()
        self.pa.terminate()
