#!/usr/bin/env bash
# Whisper en vivo en Linux. Lo arranca systemd (mirage-voces.service) cuando el juego deja linux/arrancar.txt:
# el plugin del anfitrion corre dentro de Proton y no puede lanzar el Python de Linux (ver plugin/codigo/Anfitrion.cs).
set -euo pipefail
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$KIT"
PETICION="$KIT/linux/arrancar.txt"

[[ -f "$PETICION" ]] || exit 0
edad=$(( $(date +%s) - $(stat -c %Y "$PETICION") ))
rm -f "$PETICION"
if (( edad > 120 )); then
    echo "Peticion de hace ${edad} s: el juego ya no la espera, no arranco."
    exit 0
fi

VIVO="$(.venv/bin/python -c 'import os; from configuracion import cargar_config
print(os.path.join(cargar_config()["carpeta_juego"], "Mirage", "Centralizado", "Vivo"))')"
mkdir -p "$VIVO"
touch "$VIVO/servidor_latido.txt"   # el plugin ya lo da por arrancado mientras carga
exec .venv/bin/python -u mirage_vivo.py --latido 30 --log "$VIVO/servidor.log"
