"""
Pipeline de escucha continua:
  micro → VAD (energía) → STT → comprobar wake word → callback.

Solo dispara el callback si la transcripción contiene una palabra de WAKE_WORDS.
"""
import threading
import queue
import re
import unicodedata
from typing import Callable, Optional

import numpy as np
import sounddevice as sd

from core.config import settings
from voice.stt import STT


def _strip_accents(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", s)
        if unicodedata.category(c) != "Mn"
    )


class VoiceListener:
    def __init__(self,
                 stt: STT,
                 on_command: Callable[[str], None],
                 on_state: Optional[Callable[[str], None]] = None,
                 on_log: Optional[Callable[[str, str], None]] = None):
        self.stt = stt
        self.on_command = on_command
        self.on_state = on_state or (lambda s: None)
        self.on_log = on_log or (lambda role, text: None)

        self._frame_samples = int(settings.SAMPLE_RATE * settings.FRAME_MS / 1000)

        self._running = False
        self._muted = False
        self._audio_q: queue.Queue[np.ndarray] = queue.Queue()
        self._wake_pattern = self._build_wake_pattern()

        # Wake word entrenado (openWakeWord) — si configurado, sobreescribe
        # el matcher por Whisper.
        self._wake_detector = None
        self._wake_armed = False
        if settings.WAKE_WORD_MODEL:
            try:
                from voice.wake_word import WakeWordDetector
                self._wake_detector = WakeWordDetector(
                    model_name=settings.WAKE_WORD_MODEL,
                    threshold=settings.WAKE_WORD_THRESHOLD,
                    on_wake=self._on_wake_detected,
                )
                print(f"[listener] wake-word detector: {settings.WAKE_WORD_MODEL}")
            except Exception as e:
                print(f"[listener] wake-word disabled: {e}")
                self._wake_detector = None

        # Energy-based VAD calibration
        self._noise_floor: float = 0.0
        self._calibrated = False
        self._calib_frames: list[float] = []
        self._speech_multiplier = 2.0
        self._min_threshold = 50.0
        # Debug
        self._debug_counter = 0
        self._max_energy_seen = 0.0

    def _on_wake_detected(self):
        """Llamado por openWakeWord cuando detecta la palabra."""
        self._wake_armed = True
        try:
            self.on_log("system", "👂 Wake word detectada")
        except Exception:
            pass

    def _build_wake_pattern(self) -> re.Pattern:
        words = [_strip_accents(w.lower()) for w in settings.WAKE_WORDS if w]
        if not words:
            words = [_strip_accents(settings.ASSISTANT_NAME.lower())]

        # Expand with common Whisper mistranscriptions for short Spanish names.
        # Generate fuzzy variants: same first 3 chars + any suffix up to 4 chars.
        expanded: set[str] = set()
        for w in words:
            expanded.add(w)
            if len(w) >= 4:
                # e.g. "atlas" → match anything starting with "atl" up to 7 chars
                expanded.add(w[:3])

        escaped = [re.escape(w) for w in expanded]
        # Match if any of these prefixes appears as a whole-word starting prefix.
        pat = r"(?:^|[\s,.!?:;¡¿])(" + "|".join(escaped) + r")[a-záéíóúñ]{0,4}(?:[\s,.!?:;]|$)"
        return re.compile(pat, re.IGNORECASE)

    def set_muted(self, value: bool):
        self._muted = value

    def stop(self):
        self._running = False

    def start(self):
        if self._running:
            return
        # Pre-cargar el modelo de wake-word ANTES de abrir el micro,
        # para que cargar ONNX no bloquee la captura de audio.
        if self._wake_detector is not None:
            try:
                self._wake_detector._load()
                print("[listener] wake-word model preloaded")
            except Exception as e:
                print(f"[listener] wake-word preload failed: {e}")
                self._wake_detector = None
        self._running = True
        threading.Thread(target=self._capture_loop, daemon=True, name="mic-capture").start()
        threading.Thread(target=self._process_loop, daemon=True, name="vad-stt").start()
        print(f"[listener] active. Wake words: {settings.WAKE_WORDS}")

    def _capture_loop(self):
        def callback(indata, frames, time_info, status):
            if not self._running or self._muted:
                return
            self._audio_q.put(indata.copy().flatten())

        try:
            kwargs = dict(
                samplerate=settings.SAMPLE_RATE,
                blocksize=self._frame_samples,
                dtype="int16",
                channels=1,
                callback=callback,
            )
            if settings.AUDIO_INPUT_DEVICE is not None:
                kwargs["device"] = settings.AUDIO_INPUT_DEVICE
                print(f"[listener] using mic device #{settings.AUDIO_INPUT_DEVICE}")
            with sd.InputStream(**kwargs):
                while self._running:
                    sd.sleep(100)
        except Exception as e:
            print(f"[listener] mic error: {e}")

    def _energy(self, frame: np.ndarray) -> float:
        # RMS of int16 samples
        if len(frame) == 0:
            return 0.0
        f = frame.astype(np.float32)
        return float(np.sqrt(np.mean(f * f)))

    def _threshold(self) -> float:
        return max(self._noise_floor * self._speech_multiplier, self._min_threshold)

    def _calibrate(self, energy: float):
        self._calib_frames.append(energy)
        # ~1.5 seconds of calibration
        target = int(1500 / settings.FRAME_MS)
        if len(self._calib_frames) >= target:
            self._noise_floor = float(np.median(self._calib_frames))
            self._calibrated = True
            print(f"[listener] noise floor={self._noise_floor:.0f}, "
                  f"speech threshold={self._threshold():.0f}")

    def _process_loop(self):
        speaking = False
        speech_frames: list[np.ndarray] = []
        silence_count = 0
        max_frames = int(settings.MAX_UTTERANCE_SECONDS * 1000 / settings.FRAME_MS)

        while self._running:
            try:
                frame = self._audio_q.get(timeout=0.5)
            except queue.Empty:
                continue

            energy = self._energy(frame)

            # Alimentar al detector de wake-word entrenado (siempre)
            if self._wake_detector is not None:
                try:
                    self._wake_detector.feed(frame)
                except Exception:
                    pass

            if not self._calibrated:
                self._calibrate(energy)
                continue

            # Adapt noise floor slowly while silent
            if not speaking and energy < self._threshold():
                self._noise_floor = 0.95 * self._noise_floor + 0.05 * energy

            is_speech = energy > self._threshold()

            if is_speech:
                if not speaking:
                    speaking = True
                    silence_count = 0
                    speech_frames = []
                speech_frames.append(frame)
                if len(speech_frames) >= max_frames:
                    self._finalize(speech_frames)
                    speaking = False
                    speech_frames = []
                    silence_count = 0
            else:
                if speaking:
                    speech_frames.append(frame)  # trailing
                    silence_count += 1
                    if silence_count >= settings.SILENCE_FRAMES_TO_STOP:
                        self._finalize(speech_frames)
                        speaking = False
                        speech_frames = []
                        silence_count = 0

    def _finalize(self, frames: list[np.ndarray]):
        if not frames:
            return
        pcm = np.concatenate(frames)
        if len(pcm) < settings.SAMPLE_RATE * 0.25:
            # too short, probably noise
            return

        self.on_state("THINKING")
        try:
            text = self.stt.transcribe(pcm)
        except Exception as e:
            print(f"[listener] STT error: {e}")
            self.on_state("LISTEN")
            return

        text = (text or "").strip()
        if not text:
            self.on_state("LISTEN")
            return

        print(f"[listener] heard: {text}")
        # Mostrar siempre en el log lo que se ha oído (para depurar)
        try:
            self.on_log("heard", text)
        except Exception:
            pass

        # Aceptar AMBOS caminos:
        #   1) openWakeWord ha disparado (_wake_armed)
        #   2) El texto transcrito contiene la wake word (matcher Whisper)
        normalized = _strip_accents(text.lower())
        m = self._wake_pattern.search(normalized)
        woken_by_detector = self._wake_armed

        if settings.REQUIRE_WAKE and not (woken_by_detector or m):
            # Ni openWakeWord ni la palabra en el texto — descarta
            self.on_state("LISTEN")
            return

        self._wake_armed = False  # consumir
        if m:
            command = self._wake_pattern.sub(" ", normalized, count=1).strip(" ,.!?:;\n")
        else:
            command = text.strip()

        if not command:
            command = "¿Sí?"

        try:
            self.on_command(command)
        except Exception as e:
            print(f"[listener] callback error: {e}")
        finally:
            self.on_state("LISTEN")
