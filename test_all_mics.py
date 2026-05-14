"""Prueba TODOS los micros, graba 2s en cada uno y muestra cuál captura audio."""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import numpy as np
import sounddevice as sd

DURATION = 2
SR = 16000

hostapis = sd.query_hostapis()
mics = [(i, d) for i, d in enumerate(sd.query_devices()) if d["max_input_channels"] > 0]

print(f"\nProbando {len(mics)} dispositivos. Habla durante TODA la prueba.\n")

results = []
for idx, d in mics:
    host = hostapis[d["hostapi"]]["name"]
    print(f"  [{idx:>3}] {d['name'][:40]:<40} ({host})", end="", flush=True)
    try:
        audio = sd.rec(int(DURATION * SR), samplerate=SR, channels=1,
                       dtype="int16", device=idx)
        sd.wait()
        rms = float(np.sqrt(np.mean(audio.astype(np.float32) ** 2)))
        marker = "  <<<<<< CAPTURA AUDIO" if rms > 100 else ""
        print(f"  RMS={rms:>6.0f}{marker}")
        results.append((idx, d["name"], host, rms))
    except Exception as e:
        print(f"  ERROR: {e}")

print("\n=== RESULTADO ===")
good = sorted([r for r in results if r[3] > 100], key=lambda x: -x[3])
if good:
    print("Estos micros captan audio:")
    for idx, name, host, rms in good:
        print(f"  → AUDIO_INPUT_DEVICE={idx}  ({name} - {host}, RMS={rms:.0f})")
else:
    print("NINGÚN micro captura audio. Comprueba:")
    print("  - Cable del micro / conexión USB")
    print("  - Windows: configuración → sonido → entrada → prueba el micro")
    print("  - Permisos: privacidad → micrófono → permitir apps de escritorio")
