"""Speech-to-text con faster-whisper (offline)."""
import numpy as np

from core.config import settings


class STT:
    def __init__(self, model_name: str | None = None):
        self._model = None
        self._model_name = model_name or settings.STT_MODEL

    def _load(self):
        if self._model is not None:
            return self._model
        from faster_whisper import WhisperModel
        print(f"[stt] loading model '{self._model_name}' (first run downloads ~150MB)...")
        self._model = WhisperModel(
            self._model_name,
            device="cpu",
            compute_type="int8",
            download_root=str(settings.WHISPER_CACHE),
        )
        print("[stt] model ready")
        return self._model

    def transcribe(self, pcm_int16: np.ndarray) -> str:
        model = self._load()
        # faster-whisper expects float32 in [-1, 1] mono
        audio = pcm_int16.astype(np.float32) / 32768.0
        segments, _info = model.transcribe(
            audio,
            language=settings.STT_LANGUAGE,
            beam_size=5,
            best_of=5,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 250, "threshold": 0.5},
            condition_on_previous_text=False,
            no_speech_threshold=0.6,
            temperature=0.0,
            initial_prompt="Atlas, Jarvis, Spotify, YouTube, Chrome, abre, pon, busca, qué hora es, qué tiempo, recordatorio.",
        )
        text = " ".join(s.text for s in segments).strip()
        if _is_hallucination(text):
            return ""
        return text

    def transcribe_file(self, file_path: str) -> str:
        """Transcribe un archivo de audio (ogg, mp3, wav, m4a...). faster-whisper
        decodifica con ffmpeg internamente."""
        model = self._load()
        segments, _info = model.transcribe(
            file_path,
            language=settings.STT_LANGUAGE,
            beam_size=5,
            best_of=5,
            vad_filter=True,
            condition_on_previous_text=False,
            no_speech_threshold=0.6,
            temperature=0.0,
        )
        text = " ".join(s.text for s in segments).strip()
        if _is_hallucination(text):
            return ""
        return text


_HALLUCINATIONS = {
    "subtítulos realizados por la comunidad de amara.org",
    "¡suscríbete!", "suscríbete", "subscribete", "subscribe",
    "gracias por ver el video", "gracias por ver el vídeo",
    "hasta la próxima", "hasta la proxima",
    "muchas gracias por ver el video",
    "amara.org", "youtube.com",
    "subtitulado por la comunidad",
    "subtítulos por", "subtitulos por",
    "subtítulos en español", "thank you",
    ".", "...", "¿?", "¡!",
}


def _is_hallucination(text: str) -> bool:
    t = text.lower().strip(" .,!?¡¿\n")
    if not t:
        return True
    if t in _HALLUCINATIONS:
        return True
    # very short and only punctuation
    if len(t) < 3:
        return True
    return False
