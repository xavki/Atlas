"""
Canal Discord: Atlas responde en canales de tu servidor.

Cada canal de Discord tiene su propio Agent (historia independiente).
Comparten memoria persistente y todas las tools con el resto de canales.
"""
import asyncio
import threading

from core.config import settings
from core.agent import Agent


class DiscordChannel:
    def __init__(self):
        self._agents: dict[int, Agent] = {}

    def _agent_for(self, channel_id: int) -> Agent:
        if channel_id not in self._agents:
            print(f"[discord] new agent for channel {channel_id}")
            self._agents[channel_id] = Agent(
                on_state=lambda s: None,
                on_log=lambda role, text: print(f"[dc:{channel_id}:{role}] {text[:80]}"),
                on_speak=lambda text: None,
                load_history=False,
                save_history=False,
            )
        return self._agents[channel_id]

    def _is_allowed(self, channel_id: int) -> bool:
        allowed = settings.DISCORD_ALLOWED_CHANNEL_IDS
        if not allowed:
            return True
        return channel_id in allowed

    def _run_in_thread(self):
        import discord

        asyncio.set_event_loop(asyncio.new_event_loop())
        loop = asyncio.get_event_loop()

        intents = discord.Intents.default()
        intents.message_content = True
        client = discord.Client(intents=intents)

        @client.event
        async def on_ready():
            print(f"[discord] connected as {client.user}")

        @client.event
        async def on_message(msg: discord.Message):
            if msg.author == client.user or msg.author.bot:
                return
            if not msg.content:
                return

            # Filtrar por canal autorizado
            if not self._is_allowed(msg.channel.id):
                return

            text = msg.content.strip()

            # Si requiere mención, sólo responde cuando le hablan
            mentioned = client.user in msg.mentions
            if settings.DISCORD_REQUIRE_MENTION and not mentioned:
                return

            # Quitar la mención del texto
            if mentioned:
                text = text.replace(f"<@{client.user.id}>", "").strip()
                text = text.replace(f"<@!{client.user.id}>", "").strip()
            if not text:
                await msg.reply("¿Sí?")
                return

            print(f"[discord] channel={msg.channel.id} user={msg.author} text={text[:80]}")

            agent = self._agent_for(msg.channel.id)
            try:
                async with msg.channel.typing():
                    reply = await loop.run_in_executor(None, agent.chat, text)
                if reply:
                    # Discord limita a 2000 chars
                    if len(reply) > 1900:
                        reply = reply[:1900] + "..."
                    await msg.reply(reply)
                else:
                    await msg.reply("(sin respuesta)")
            except Exception as e:
                print(f"[discord] error: {e}")
                await msg.reply(f"❌ Error: {e}")

        try:
            loop.run_until_complete(client.start(settings.DISCORD_TOKEN))
        except Exception as e:
            print(f"[discord] crashed: {e}")

    def start(self):
        if not settings.DISCORD_TOKEN:
            print("[discord] disabled (no DISCORD_TOKEN)")
            return
        threading.Thread(target=self._run_in_thread, daemon=True,
                         name="discord-bot").start()
        print("[discord] thread started")
