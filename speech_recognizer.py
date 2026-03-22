"""Local speech recognition using OpenAI Whisper (runs fully offline).

Loads the model once at startup. Supports:
- Full transcript → wake word check → phrase matching
- Fuzzy matching via Levenshtein distance for Whisper transcription errors
"""

import numpy as np
import whisper


def _levenshtein(a: str, b: str) -> int:
    """Compute Levenshtein edit distance between two strings."""
    if len(a) < len(b):
        return _levenshtein(b, a)
    if len(b) == 0:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a):
        curr = [i + 1]
        for j, cb in enumerate(b):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[j] + 1, prev[j + 1] + 1, prev[j] + cost))
        prev = curr
    return prev[-1]


class SpeechRecognizer:
    def __init__(self, model_size="tiny", language="en", phrases=None, wake_word=None):
        self.language = language
        self.phrases = [p.lower() for p in (phrases or [])]
        self.wake_word = wake_word.lower().strip() if wake_word else None
        print(f"[whisper] Loading '{model_size}' model...")
        self.model = whisper.load_model(model_size)
        # Warm up with a silent buffer to avoid slow first inference
        dummy = np.zeros(16000, dtype=np.float32)
        self.model.transcribe(dummy, language=self.language, fp16=False)
        print("[whisper] Ready.")

    def transcribe(self, audio: np.ndarray, sample_rate: int = 16000) -> str:
        """Transcribe an audio segment to text."""
        audio_f32 = audio.astype(np.float32) / 32768.0
        result = self.model.transcribe(
            audio_f32,
            language=self.language,
            fp16=False,
            no_speech_threshold=0.6,
        )
        return result["text"].strip().lower()

    def parse_utterance(self, audio: np.ndarray, sample_rate: int = 16000) -> dict:
        """Parse a full utterance: check wake word, match phrases.

        Returns:
            {
                "transcript": str,        # full whisper transcript
                "wake_word_found": bool,   # was the wake word detected?
                "matched_phrase": str|None, # best matching configured phrase
            }
        """
        transcript = self.transcribe(audio, sample_rate)
        result = {
            "transcript": transcript,
            "wake_word_found": False,
            "matched_phrase": None,
        }

        if not transcript:
            return result

        text = transcript

        # Check for wake word
        if self.wake_word:
            if self.wake_word in text:
                result["wake_word_found"] = True
                # Strip wake word and surrounding punctuation/whitespace
                idx = text.index(self.wake_word)
                text = text[idx + len(self.wake_word) :].lstrip(" ,.-!?")
            else:
                # No wake word found — done
                return result
        else:
            # No wake word configured — everything passes through
            result["wake_word_found"] = True

        # Match remaining text against configured phrases
        if not text:
            return result

        best_phrase = None
        best_score = float("inf")

        for phrase in self.phrases:
            # Exact substring match (best case)
            if phrase in text:
                result["matched_phrase"] = phrase
                return result

            # Fuzzy match: check each window of the transcript
            # against the phrase using Levenshtein distance
            phrase_words = phrase.split()
            text_words = text.split()

            if len(phrase_words) <= len(text_words):
                for i in range(len(text_words) - len(phrase_words) + 1):
                    window = " ".join(text_words[i : i + len(phrase_words)])
                    dist = _levenshtein(window, phrase)
                    # Allow up to 2 edits per phrase, or 30% of phrase length
                    max_dist = min(2, max(1, len(phrase) // 3))
                    if dist <= max_dist and dist < best_score:
                        best_score = dist
                        best_phrase = phrase

        if best_phrase is not None:
            result["matched_phrase"] = best_phrase

        return result
