# 🛰️ ATLAS

Asistente personal local con **voz**, **visión**, **memoria persistente** y
**multi-canal** (escritorio, Telegram, Discord). Funciona con **Claude, Gemini
o ChatGPT** — solo cambias la API key y Atlas detecta el proveedor solo.

![estado](https://img.shields.io/badge/estado-funcional-success)
![python](https://img.shields.io/badge/python-3.11%2B-blue)

---

## ✨ Características

- 🧠 **Multi-LLM**: Claude (Anthropic), Gemini (Google) o ChatGPT (OpenAI) — autodetección por la clave
- 🎙️ **Voz**: escucha por micrófono (Whisper) y responde hablando (edge-tts)
- 👂 **Wake word**: actívalo diciendo su nombre (modelo entrenado opcional)
- 👁️ **Visión**: captura y analiza tu pantalla
- 💾 **Memoria persistente**: recuerda datos sobre ti entre sesiones (SQLite)
- 🛠️ **17+ herramientas**: música (Spotify), juegos (Steam/Epic), tiempo,
  búsqueda web, control del sistema, archivos, recordatorios, YouTube, etc.
- 🤖 **Agente con planner/executor**: tareas multi-paso encadenadas
- 💬 **Multi-canal**: úsalo desde el escritorio, Telegram o Discord — comparten memoria
- 🪟 **Integración Windows**: icono en bandeja, hotkey global `Ctrl+Espacio`, autoarranque

---

## 📦 Instalación

### Requisitos
- **Windows 10/11**
- **Python 3.11+** ([descargar](https://www.python.org/downloads/) — marca *"Add to PATH"*)
- Una **API key** de uno de estos:
  - [Claude / Anthropic](https://console.anthropic.com/)
  - [OpenAI](https://platform.openai.com/api-keys)
  - [Gemini / Google AI Studio](https://aistudio.google.com/apikey) (tiene plan gratuito)

### Instalación automática

```powershell
git clone https://github.com/xavki/Atlas.git
cd Atlas
powershell -ExecutionPolicy Bypass -File install.ps1
```

El instalador crea el entorno virtual, instala todo y genera tu `.env`.

### Instalación manual

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium   # opcional
copy .env.example .env
copy config\api_keys.example.json config\api_keys.json
```

---

## ⚙️ Configuración

Edita el archivo **`.env`**:

### Mínimo para funcionar
```env
GEMINI_API_KEY=tu_clave_aqui
```
Atlas detecta el proveedor automáticamente:
| Prefijo de la clave | Proveedor |
|---|---|
| `sk-ant-...` | Claude (Anthropic) |
| `sk-...` | ChatGPT (OpenAI) |
| `AIzaSy...` | Gemini (Google) |

### Opcional: Spotify (música)
1. Crea una app en [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
2. Añade `http://127.0.0.1:8765/callback` como *Redirect URI*
3. Rellena `SPOTIFY_CLIENT_ID` y `SPOTIFY_CLIENT_SECRET` en `.env`

### Opcional: Telegram
1. Habla con [@BotFather](https://t.me/BotFather) → `/newbot`
2. Pega el token en `TELEGRAM_TOKEN`

### Opcional: Discord
1. Crea una app en [Discord Developer Portal](https://discord.com/developers/applications)
2. *Bot* → copia el token → `DISCORD_TOKEN`
3. Activa **Message Content Intent** en la sección *Bot*
4. Invita el bot a tu servidor con la URL de *OAuth2 → URL Generator* (`bot` + permisos de texto)

---

## ▶️ Uso

```powershell
# Con consola (ver logs)
.\.venv\Scripts\python.exe main.py

# Sin consola
.\.venv\Scripts\pythonw.exe main.py
```

O haz doble click en **`Atlas.bat`**.

### Comandos de voz
Di **"Atlas, ..."** seguido de tu petición:
- *"Atlas, qué hora es"*
- *"Atlas, pon Bohemian Rhapsody"*
- *"Atlas, qué tiempo hace en Madrid"*
- *"Atlas, abre Chrome"*
- *"Atlas, qué hay en mi pantalla"*

### Autoarranque con Windows
```powershell
.\.venv\Scripts\python.exe autostart.py on     # activar
.\.venv\Scripts\python.exe autostart.py off    # desactivar
```

### Hotkey global
`Ctrl + Espacio` desde cualquier app trae Atlas al frente.

---

## 🎓 Wake word personalizado ("Atlas")

Por defecto Atlas usa un matcher por texto. Para detección **infalible**:

1. Entrena un modelo en el [notebook de openWakeWord](https://github.com/dscripka/openWakeWord)
   (Colab, ~15 min con GPU). Pon `target_word = "atlas"` (o `at_las` fonético).
2. Descarga el `.onnx` resultante a `data/wake_models/atlas.onnx`
3. En `.env`: `WAKE_WORD_MODEL=atlas`
4. Reinicia Atlas

---

## 🗂️ Estructura

```
Atlas/
├── core/          # agente, config, prompts, proveedores LLM
│   └── llm/       # gemini.py, anthropic_provider.py, openai_provider.py
├── tools/         # herramientas (autodescubiertas)
├── actions/       # acciones heredadas (browser, files, etc.)
├── agent/         # planner / executor / task_queue
├── voice/         # STT (Whisper), TTS (edge-tts), wake word, listener
├── channels/      # telegram_bot.py, discord_bot.py
├── memory/        # SQLite (facts + historial)
├── ui/            # ventana PyQt6, system tray, hotkey
├── prompts/       # system.txt, routing.txt, memory.txt
├── data/          # BD, modelos, cache (no se sube a git)
└── main.py
```

### Añadir una herramienta nueva
Crea un archivo en `tools/` con una clase que herede de `Tool`. Se
autodescubre al arrancar — cero cambios en el resto del código.

```python
from tools.base import Tool

class MiTool(Tool):
    name = "mi_tool"
    description = "Qué hace"
    parameters = {"type": "object", "properties": {
        "param": {"type": "string"}}, "required": ["param"]}

    def run(self, param: str = "", **kwargs) -> str:
        return f"Resultado: {param}"
```

---

## 🔒 Seguridad

- `.env` y `config/api_keys.json` están en `.gitignore` — **nunca** se suben
- Restringe los bots con `TELEGRAM_ALLOWED_CHAT_IDS` / `DISCORD_ALLOWED_CHANNEL_IDS`
- Las herramientas se ejecutan en tu máquina con tus permisos — revisa qué le pides

---

## 📄 Licencia

[MIT](LICENSE) © xavki. Las dependencias mantienen sus respectivas licencias.
