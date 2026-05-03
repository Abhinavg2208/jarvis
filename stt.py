"""Record mic audio until silence, then transcribe with local Whisper."""
import logging
import os
import tempfile
import time
import wave

import numpy as np
import pyaudio
import whisper

import config

MIN_SPEECH_SECONDS = 0.4  # must have at least this much non-silent audio to count

log = logging.getLogger(__name__)

_model = None


def _get_model():
    global _model
    if _model is None:
        log.info("Loading Whisper model '%s'...", config.WHISPER_MODEL)
        _model = whisper.load_model(config.WHISPER_MODEL)
    return _model


def record_until_silence() -> str:
    """Records mic until ~SILENCE_DURATION of silence. Returns wav file path."""
    pa = pyaudio.PyAudio()
    stream = pa.open(
        format=pyaudio.paInt16,
        channels=config.CHANNELS,
        rate=config.SAMPLE_RATE,
        input=True,
        frames_per_buffer=config.CHUNK_SIZE,
    )
    log.info("Recording...")
    frames = []
    silent_chunks = 0
    voiced_chunks = 0
    chunks_per_sec = config.SAMPLE_RATE / config.CHUNK_SIZE
    max_silent = int(config.SILENCE_DURATION * chunks_per_sec)
    max_chunks = int(config.MAX_RECORD_SECONDS * chunks_per_sec)
    min_voiced = int(MIN_SPEECH_SECONDS * chunks_per_sec)
    started = False
    start = time.time()

    for _ in range(max_chunks):
        data = stream.read(config.CHUNK_SIZE, exception_on_overflow=False)
        frames.append(data)
        samples = np.frombuffer(data, dtype=np.int16).astype(np.float32)
        rms = int(np.sqrt(np.mean(samples ** 2))) if samples.size else 0
        if rms >= config.SILENCE_THRESHOLD:
            started = True
            voiced_chunks += 1
            silent_chunks = 0
        elif started:
            silent_chunks += 1
            # Only stop if we have enough real speech
            if silent_chunks >= max_silent and voiced_chunks >= min_voiced:
                break
            # If we've been silent for way too long after a false start, reset
            if silent_chunks >= max_silent * 3 and voiced_chunks < min_voiced:
                started = False
                voiced_chunks = 0
                silent_chunks = 0
        if time.time() - start > config.MAX_RECORD_SECONDS:
            break

    stream.stop_stream()
    stream.close()
    pa.terminate()

    if voiced_chunks < min_voiced:
        log.info("No speech detected (voiced=%d < %d)", voiced_chunks, min_voiced)
        return ""

    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    with wave.open(tmp.name, "wb") as wf:
        wf.setnchannels(config.CHANNELS)
        wf.setsampwidth(pa.get_sample_size(pyaudio.paInt16))
        wf.setframerate(config.SAMPLE_RATE)
        wf.writeframes(b"".join(frames))
    log.info("Saved recording to %s", tmp.name)
    return tmp.name


def transcribe(wav_path: str) -> str:
    model = _get_model()
    log.info("Transcribing...")
    try:
        result = model.transcribe(wav_path, fp16=False)
        text = (result.get("text") or "").strip()
        log.info("Transcript: %s", text)
        return text
    finally:
        try:
            os.unlink(wav_path)
        except OSError:
            pass


def listen_and_transcribe() -> str:
    wav = record_until_silence()
    if not wav:
        return ""
    return transcribe(wav)
