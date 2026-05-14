"""Lista todos los micrófonos disponibles para sounddevice."""
import sounddevice as sd

print("\n=== MICRÓFONOS DISPONIBLES ===\n")
default_in = sd.default.device[0]
hostapis = sd.query_hostapis()

for i, d in enumerate(sd.query_devices()):
    if d["max_input_channels"] > 0:
        marker = " ← POR DEFECTO" if i == default_in else ""
        host = hostapis[d["hostapi"]]["name"]
        print(f"  [{i:>3}] {d['name']}")
        print(f"        host={host}, canales={d['max_input_channels']}, "
              f"sr={int(d['default_samplerate'])}Hz{marker}\n")

print(f"\nPara forzar un micro, edita .env y añade:")
print(f"  AUDIO_INPUT_DEVICE=<numero del micro>\n")
