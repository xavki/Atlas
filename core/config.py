import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _csv(name: str, default: str = "") -> list[str]:
    raw = os.getenv(name, default)
    return [s.strip().lower() for s in raw.split(",") if s.strip()]


class Settings:
    # LLM
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "")
    # Proveedor explícito: auto | gemini | openai | anthropic | groq |
    #                      openrouter | deepseek | ollama
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "auto")

    # Spotify
    SPOTIFY_CLIENT_ID: str = os.getenv("SPOTIFY_CLIENT_ID", "")
    SPOTIFY_CLIENT_SECRET: str = os.getenv("SPOTIFY_CLIENT_SECRET", "")
    SPOTIFY_REDIRECT_URI: str = os.getenv(
        "SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8765/callback"
    )

    # Atajos de teclado globales y UI
    HOTKEY_FOCUS: str = os.getenv("HOTKEY_FOCUS", "<ctrl>+<space>")
    HOTKEY_MUTE: str = os.getenv("HOTKEY_MUTE", "")
    SHOW_TOOL_CALLS: bool = os.getenv("SHOW_TOOL_CALLS", "false").lower() in ("true", "1", "yes")

    # Identity & wake
    ASSISTANT_NAME: str = os.getenv("ASSISTANT_NAME", "Atlas")
    WAKE_WORDS: list[str] = _csv("WAKE_WORDS", "atlas")
    REQUIRE_WAKE: bool = os.getenv("REQUIRE_WAKE", "true").lower() not in ("false", "0", "no")
    WAKE_WORD_MODEL: str = os.getenv("WAKE_WORD_MODEL", "")
    WAKE_WORD_THRESHOLD: float = float(os.getenv("WAKE_WORD_THRESHOLD", "0.5"))

    # Micro: índice según `python list_mics.py`. Vacío = por defecto.
    AUDIO_INPUT_DEVICE: int | None = (
        int(os.getenv("AUDIO_INPUT_DEVICE"))
        if os.getenv("AUDIO_INPUT_DEVICE", "").strip().lstrip("-").isdigit()
        else None
    )

    # Canales externos
    TELEGRAM_TOKEN: str = os.getenv("TELEGRAM_TOKEN", "")
    TELEGRAM_ALLOWED_CHAT_IDS: list[int] = [
        int(x) for x in os.getenv("TELEGRAM_ALLOWED_CHAT_IDS", "").split(",")
        if x.strip().lstrip("-").isdigit()
    ]
    DISCORD_TOKEN: str = os.getenv("DISCORD_TOKEN", "")
    DISCORD_ALLOWED_CHANNEL_IDS: list[int] = [
        int(x) for x in os.getenv("DISCORD_ALLOWED_CHANNEL_IDS", "").split(",")
        if x.strip().lstrip("-").isdigit()
    ]
    DISCORD_REQUIRE_MENTION: bool = os.getenv("DISCORD_REQUIRE_MENTION", "true").lower() not in ("false", "0", "no")

    # Voice
    TTS_VOICE: str = os.getenv("TTS_VOICE", "es-ES-ElviraNeural")
    STT_MODEL: str = os.getenv("STT_MODEL", "small")
    STT_LANGUAGE: str = os.getenv("STT_LANGUAGE", "es")

    # Audio
    SAMPLE_RATE: int = 16000
    FRAME_MS: int = 30  # webrtcvad accepts 10, 20, 30
    VAD_AGGRESSIVENESS: int = 2  # 0..3 (3 = most aggressive)
    SILENCE_FRAMES_TO_STOP: int = 15  # 15 * 30ms = 450ms of silence ends utterance
    MAX_UTTERANCE_SECONDS: float = 12.0

    # Paths
    DATA_DIR: Path = BASE_DIR / "data"
    MEMORY_FILE: Path = DATA_DIR / "memory.json"
    TOKEN_CACHE: Path = DATA_DIR / ".spotify_cache"
    WHISPER_CACHE: Path = DATA_DIR / "whisper_models"

    def __init__(self):
        self.DATA_DIR.mkdir(exist_ok=True)
        self.WHISPER_CACHE.mkdir(exist_ok=True)


settings = Settings()
