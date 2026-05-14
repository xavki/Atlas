"""Text-to-speech using edge-tts (gratis, voces en castellano excelentes)."""
import asyncio
import tempfile
import threading
import os
from pathlib import Path

from core.config import settings


class TTS:
    def __init__(self, voice: str | None = None):
        self.voice = voice or settings.TTS_VOICE
        self._lock = threading.Lock()

    async def _synthesize(self, text: str, out_path: str):
        import edge_tts
        comm = edge_tts.Communicate(text, self.voice)
        await comm.save(out_path)

    def _play(self, path: str):
        from playsound3 import playsound
        playsound(path, block=True)

    def speak(self, text: str, blocking: bool = True):
        """Synthesize and play. blocking=True waits until playback finishes."""
        text = (text or "").strip()
        if not text:
            return

        def _run():
            with self._lock:
                tmp = tempfile.NamedTemporaryFile(
                    suffix=".mp3", delete=False,
                    dir=str(settings.DATA_DIR),
                )
                tmp.close()
                try:
                    asyncio.run(self._synthesize(text, tmp.name))
                    self._play(tmp.name)
                except Exception as e:
                    print(f"[tts] error: {e}")
                finally:
                    try:
                        os.unlink(tmp.name)
                    except Exception:
                        pass

        if blocking:
            _run()
        else:
            threading.Thread(target=_run, daemon=True).start()

    def stop(self):
        pass
