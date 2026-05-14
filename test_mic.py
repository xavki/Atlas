"""Graba 5s del micro configurado y reporta nivel de audio."""
import sys
sys.path.insert(0, ".")

import numpy as np
import sounddevice as sd
from core.config import settings

DURATION = 5
SR = settings.SAMPLE_RATE

dev = settings.AUDIO_INPUT_DEVICE
if dev is None:
    print("[test] Usando micro POR DEFECTO del sistema")
else:
    name = sd.query_devices()[dev]["name"]
    print(f"[test] Usando micro #{dev}: {name}")

print(f"[test] Grabando {DURATION}s. HABLA AHORA...")
audio = sd.rec(
    int(DURATION * SR),
    samplerate=SR,
    channels=1,
    dtype="int16",
    device=dev,
)
sd.wait()
print("[test] Listo.")

audio = audio.flatten()
rms = float(np.sqrt(np.mean(audio.astype(np.float32) ** 2)))
peak = int(np.max(np.abs(audio)))

print(f"\n[resultado]")
print(f"  RMS  = {rms:>8.0f}   (umbral voz ~ 200+)")
print(f"  Peak = {peak:>8d}   (max int16 = 32768)")
print(f"  Muestras > 1000: {int(np.sum(np.abs(audio) > 1000))}")

if rms < 30:
    print("\n  >>> NO HAY AUDIO. El micro no captura nada.")
    print("      Soluciones:")
    print("      - Comprueba que el micro esté conectado y desmuteado")
    print("      - Windows: Configuracion > Privacidad > Microfono")
    print("      - Prueba otro indice de micro:")
    print("           python list_mics.py")
elif rms < 150:
    print("\n  >>> Audio MUY BAJO. Sube el volumen del micro en Windows.")
else:
    print("\n  >>> Micro OK. Audio captado correctamente.")
