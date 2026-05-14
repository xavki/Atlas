"""
Detector de wake word con openWakeWord (modelos pre-entrenados, ONNX).

Modelos disponibles por defecto:
  alexa, hey_jarvis, hey_mycroft, hey_rhasspy, weather, timer
"""
import threading
import time
import numpy as np


# openWakeWord expects chunks of 1280 int16 samples @ 16kHz (80ms)
_CHUNK_SAMPLES = 1280


class WakeWordDetector:
    def __init__(self,
                 model_name: str = "hey_jarvis",
                 threshold: float = 0.5,
                 on_wake=None):
        self.model_name = model_name
        self.threshold = threshold
        self.on_wake = on_wake or (lambda: None)
        self._oww = None
        self._model_key = model_name
        self._lock = threading.Lock()
        self._cooldown_until = 0.0
        self._buf = np.empty((0,), dtype=np.int16)
        self._last_logged_score = 0.0

    def _load(self):
        if self._oww is not None:
            return self._oww
        from openwakeword.model import Model
        import os
        from pathlib import Path

        # ¿Hay un modelo custom en data/wake_models/<name>.onnx?
        custom_dir = Path(__file__).resolve().parent.parent / "data" / "wake_models"
        custom_path = custom_dir / f"{self.model_name}.onnx"

        if custom_path.exists():
            print(f"[wake_word] loading CUSTOM model: {custom_path}")
            self._oww = Model(
                wakeword_models=[str(custom_path)],
                inference_framework="onnx",
            )
            # El nombre interno del modelo custom es el nombre del archivo sin ext
            self._model_key = custom_path.stem
        else:
            # Modelo pre-entrenado de openWakeWord
            try:
                from openwakeword.utils import download_models
                download_models([self.model_name])
            except Exception as e:
                print(f"[wake_word] download warn: {e}")
            self._oww = Model(
                wakeword_models=[self.model_name],
                inference_framework="onnx",
            )
            self._model_key = self.model_name
            print(f"[wake_word] loaded pretrained model '{self.model_name}'")
        return self._oww

    def feed(self, pcm_int16: np.ndarray):
        """Buffer interno: solo predice cuando hay ≥1280 muestras."""
        if time.time() < self._cooldown_until:
            return
        try:
            # Asegurar int16
            if pcm_int16.dtype != np.int16:
                pcm_int16 = pcm_int16.astype(np.int16)

            self._buf = np.concatenate([self._buf, pcm_int16])

            while len(self._buf) >= _CHUNK_SAMPLES:
                chunk = self._buf[:_CHUNK_SAMPLES]
                self._buf = self._buf[_CHUNK_SAMPLES:]

                oww = self._load()
                with self._lock:
                    preds = oww.predict(chunk)
                # El key puede ser el nombre del modelo o el del archivo custom
                score = max(preds.values()) if preds else 0.0

                # DEBUG: log cualquier score > 0.05 con todas las keys
                if score > 0.05 and abs(score - self._last_logged_score) > 0.03:
                    self._last_logged_score = score
                    print(f"[wake_word] preds={ {k: round(v,3) for k,v in preds.items()} }")

                if score >= self.threshold:
                    print(f"[wake_word] DETECTED ({self._model_key} = {score:.2f})")
                    self._cooldown_until = time.time() + 2.5
                    self._buf = np.empty((0,), dtype=np.int16)
                    try:
                        self.on_wake()
                    except Exception as e:
                        print(f"[wake_word] callback error: {e}")
                    return
        except Exception as e:
            print(f"[wake_word] feed error: {e}")
