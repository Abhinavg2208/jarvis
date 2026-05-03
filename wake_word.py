"""Wake word detection using openWakeWord with the built-in 'hey_jarvis' model."""
import logging
import time

import numpy as np
import pyaudio
from openwakeword.model import Model

import config

log = logging.getLogger(__name__)

FRAME_LENGTH = 1280  # 80 ms at 16 kHz


class WakeWordDetector:
    def __init__(self, threshold: float = None):
        self.threshold = threshold if threshold is not None else config.WAKE_THRESHOLD
        self.model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
        self.pa = pyaudio.PyAudio()
        self.stream = self.pa.open(
            rate=16000,
            channels=1,
            format=pyaudio.paInt16,
            input=True,
            frames_per_buffer=FRAME_LENGTH,
        )
        log.info("openWakeWord ready (model=hey_jarvis, threshold=%.2f)", self.threshold)

    def _reset(self) -> None:
        """Clear model activation + drain any buffered mic audio."""
        try:
            for m in self.model.models.values():
                if hasattr(m, "reset"):
                    m.reset()
            # zero-out the prediction buffers
            for k in self.model.prediction_buffer:
                self.model.prediction_buffer[k].clear()
        except Exception as e:
            log.debug("reset warn: %s", e)
        # drain ~0.5s of mic
        for _ in range(10):
            try:
                self.stream.read(FRAME_LENGTH, exception_on_overflow=False)
            except Exception:
                break

    def pause(self) -> None:
        """Stop reading mic (call before TTS so speaker audio doesn't leak in)."""
        try:
            self.stream.stop_stream()
        except Exception:
            pass

    def resume(self) -> None:
        try:
            self.stream.start_stream()
        except Exception:
            pass
        self._reset()

    def listen(self) -> None:
        """Block until 'hey jarvis' is detected with confidence > threshold."""
        log.info("Listening for wake word...")
        # Make sure the stream is running (may have been paused by STT)
        try:
            if self.stream.is_stopped():
                self.stream.start_stream()
        except Exception:
            pass
        self._reset()
        while True:
            try:
                pcm = self.stream.read(FRAME_LENGTH, exception_on_overflow=False)
            except OSError as e:
                log.warning("Stream read error (%s) — reopening", e)
                try:
                    self.stream.stop_stream()
                except Exception:
                    pass
                try:
                    self.stream.start_stream()
                except Exception:
                    # Last resort: recreate the stream
                    self.stream = self.pa.open(
                        rate=16000, channels=1, format=pyaudio.paInt16,
                        input=True, frames_per_buffer=FRAME_LENGTH,
                    )
                continue
            audio = np.frombuffer(pcm, dtype=np.int16)
            scores = self.model.predict(audio)
            for name, score in scores.items():
                if score > self.threshold:
                    log.info("Wake word '%s' detected (score=%.3f)", name, score)
                    self._reset()
                    return

    def close(self) -> None:
        try:
            self.stream.close()
            self.pa.terminate()
        except Exception as e:
            log.warning("Error closing wake word resources: %s", e)
