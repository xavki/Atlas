"""
Canal Telegram: Atlas responde a mensajes en un chat de Telegram.

Cada chat tiene su PROPIO Agent (su propia historia conversacional), pero
comparten la memoria persistente y todas las tools.
"""
import asyncio
import threading

from core.config import settings
from core.agent import Agent


class TelegramChannel:
    def __init__(self, stt=None):
        self._agents: dict[int, Agent] = {}
        self._loop = None
        self._stt = stt  # opcional, para transcribir notas de voz

    def _agent_for(self, chat_id: int) -> Agent:
        if chat_id not in self._agents:
            print(f"[telegram] new agent for chat {chat_id}")
            self._agents[chat_id] = Agent(
                on_state=lambda s: None,
                on_log=lambda role, text: print(f"[tg:{chat_id}:{role}] {text[:80]}"),
                on_speak=lambda text: None,
                load_history=False,  # session independiente del escritorio
                save_history=False,
            )
        return self._agents[chat_id]

    def _is_allowed(self, chat_id: int) -> bool:
        allowed = settings.TELEGRAM_ALLOWED_CHAT_IDS
        if not allowed:
            return True
        return chat_id in allowed

    async def _handle_voice(self, update, _context):
        """Transcribe notas de voz / audios y los procesa como texto."""
        msg = update.message
        if not msg:
            return
        chat_id = msg.chat.id

        if not self._is_allowed(chat_id):
            await msg.reply_text(f"⛔ Chat no autorizado. Tu chat_id: `{chat_id}`",
                                 parse_mode="Markdown")
            return

        if self._stt is None:
            await msg.reply_text("🔇 La transcripción de voz no está disponible.")
            return

        audio = msg.voice or msg.audio
        if not audio:
            return

        import tempfile, os
        try:
            await msg.chat.send_action("typing")
            tg_file = await audio.get_file()
            tmp = tempfile.NamedTemporaryFile(suffix=".ogg", delete=False)
            tmp.close()
            await tg_file.download_to_drive(tmp.name)

            loop = asyncio.get_event_loop()
            text = await loop.run_in_executor(
                None, self._stt.transcribe_file, tmp.name
            )
            try:
                os.unlink(tmp.name)
            except Exception:
                pass

            if not text:
                await msg.reply_text("🎤 No entendí el audio. Prueba otra vez.")
                return

            print(f"[telegram] voice chat={chat_id} → {text[:80]}")
            await msg.reply_text(f"🎤 _{text}_", parse_mode="Markdown")

            agent = self._agent_for(chat_id)
            reply = await loop.run_in_executor(None, agent.chat, text)
            await msg.reply_text(reply or "(sin respuesta)")
        except Exception as e:
            print(f"[telegram] voice error: {e}")
            await msg.reply_text(f"❌ Error con el audio: {e}")

    async def _handle_message(self, update, _context):
        msg = update.message
        if not msg or not msg.text:
            return

        chat_id = msg.chat.id
        text = msg.text.strip()
        print(f"[telegram] chat={chat_id} text={text[:80]}")

        if not self._is_allowed(chat_id):
            await msg.reply_text(
                f"⛔ Chat no autorizado. Pide acceso a tu admin.\n"
                f"Tu chat_id: `{chat_id}`",
                parse_mode="Markdown",
            )
            return

        # /start
        if text.lower() in ("/start", "/help"):
            await msg.reply_text(
                "👋 Atlas listo. Escríbeme cualquier petición:\n"
                "• \"qué hora es\"\n"
                "• \"pon Bad de Michael Jackson\"\n"
                "• \"qué tiempo hace en Barcelona\"\n"
                "• \"recuérdame mañana a las 9 que llame al médico\"\n"
                "• \"abre Chrome\""
            )
            return

        if text.lower() == "/reset":
            self._agents.pop(chat_id, None)
            await msg.reply_text("🔄 Historial conversacional borrado.")
            return

        # Procesar con Atlas
        agent = self._agent_for(chat_id)
        try:
            # agent.chat es síncrono y bloquea — corre en thread aparte
            await msg.chat.send_action("typing")
            loop = asyncio.get_event_loop()
            reply = await loop.run_in_executor(None, agent.chat, text)
            if reply:
                await msg.reply_text(reply)
            else:
                await msg.reply_text("(sin respuesta)")
        except Exception as e:
            print(f"[telegram] error: {e}")
            await msg.reply_text(f"❌ Error: {e}")

    def _run_in_thread(self):
        """Ejecuta el bot en un event loop propio en un thread aparte."""
        from telegram.ext import (
            ApplicationBuilder, MessageHandler, filters, CommandHandler,
        )

        asyncio.set_event_loop(asyncio.new_event_loop())
        loop = asyncio.get_event_loop()
        self._loop = loop

        async def _main():
            app = ApplicationBuilder().token(settings.TELEGRAM_TOKEN).build()
            app.add_handler(CommandHandler("start", self._handle_message))
            app.add_handler(CommandHandler("help",  self._handle_message))
            app.add_handler(CommandHandler("reset", self._handle_message))
            app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND,
                                           self._handle_message))
            app.add_handler(MessageHandler(filters.VOICE | filters.AUDIO,
                                           self._handle_voice))
            print("[telegram] bot polling…")
            async with app:
                await app.start()
                await app.updater.start_polling(drop_pending_updates=True)
                # Loop infinito
                while True:
                    await asyncio.sleep(3600)

        try:
            loop.run_until_complete(_main())
        except Exception as e:
            print(f"[telegram] crashed: {e}")

    def start(self):
        if not settings.TELEGRAM_TOKEN:
            print("[telegram] disabled (no TELEGRAM_TOKEN)")
            return
        threading.Thread(target=self._run_in_thread, daemon=True,
                         name="telegram-bot").start()
        print("[telegram] thread started")
