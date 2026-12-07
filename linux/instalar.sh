#!/usr/bin/env bash
# Instalador del kit del anfitrion de MirageVoces para Linux (Lethal Company con Proton, perfil de Gale o r2modman).
# Se puede repetir sin miedo: lo que ya esta hecho, lo deja como esta.
#   linux/instalar.sh [--idioma de|es] [--modelo turbo|small|base]
# Hace lo mismo que INSTALAR.bat en Windows, y ademas deja un servicio de systemd del usuario que arranca
# Whisper en vivo cuando el juego lo pide (el juego corre dentro de Proton y no llega al Python de Linux).
set -euo pipefail
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$KIT"

paso() { printf '\n\e[36m== %s ==\e[0m\n' "$*"; }
bien() { printf '   \e[32mOK\e[0m  %s\n' "$*"; }
ojo()  { printf '   \e[33m!!\e[0m  %s\n' "$*"; }
mal()  { printf '   \e[31mXX\e[0m  %s\n' "$*"; exit 1; }

paso "1/6 Herramientas"
command -v uv >/dev/null || mal "Falta uv (https://docs.astral.sh/uv/). Instalalo con tu gestor de paquetes."
command -v ffmpeg >/dev/null || mal "Falta ffmpeg. Instalalo con tu gestor de paquetes."
# (sin grep -q: con pipefail, cortar la tuberia antes de tiempo cuenta como fallo de ffmpeg)
ffmpeg -hide_banner -encoders 2>/dev/null | grep libopus >/dev/null || mal "Tu ffmpeg no tiene libopus."
command -v systemctl >/dev/null || mal "Hace falta systemd (con sesion de usuario)."
bien "uv, ffmpeg (con libopus), systemd"

paso "2/6 Grafica"
# AMD: ROCm. Las tarjetas que PyTorch no trae compiladas se hacen pasar por la de su familia que si
# (RX 6600/6650/6700 = gfx1031/1032 -> gfx1030).
indice="cpu"; hsa=""; vram=0; dispositivo="procesador"
gfx=0
for p in /sys/class/kfd/kfd/topology/nodes/*/properties; do
    [[ -r "$p" ]] || continue
    v=$(awk '/^gfx_target_version/ {print $2}' "$p")
    if (( v > gfx )); then gfx=$v; fi
done
if (( gfx > 0 )); then
    mayor=$(( gfx / 10000 )); menor=$(( gfx / 100 % 100 )); paso_=$(( gfx % 100 ))
    indice="rocm7.14"; dispositivo="AMD gfx$(printf '%d%d%x' $mayor $menor $paso_) (ROCm)"
    if (( mayor == 10 && menor == 3 && paso_ != 0 )); then hsa="10.3.0"; fi
    if (( mayor == 11 && menor == 0 && paso_ != 0 )); then hsa="11.0.0"; fi
    for f in /sys/class/drm/card*/device/mem_info_vram_total; do
        [[ -r "$f" ]] || continue
        m=$(( $(cat "$f") / 1048576 )); if (( m > vram )); then vram=$m; fi
    done
elif command -v nvidia-smi >/dev/null; then
    linea=$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits | head -1)
    vram=$(echo "$linea" | awk -F', ' '{print int($2)}')
    indice="cu126"; [[ "$linea" =~ RTX\ 50|RTX\ PRO|Blackwell ]] && indice="cu128"
    dispositivo="NVIDIA ${linea%%,*} (CUDA)"
fi
if [[ "$indice" == "cpu" ]]; then
    ojo "No veo una grafica AMD ni NVIDIA: Whisper ira con el procesador (mas lento y menos preciso)."
else
    bien "$dispositivo, $(( vram / 1024 )) GB${hsa:+, HSA_OVERRIDE_GFX_VERSION=$hsa}"
fi
{
    echo "# Lo genera linux/instalar.sh: el entorno de Whisper en vivo (lo lee systemd)."
    echo "PYTHONIOENCODING=utf-8"
    [[ -n "$hsa" ]] && echo "HSA_OVERRIDE_GFX_VERSION=$hsa"
} > linux/entorno
[[ -n "$hsa" ]] && export HSA_OVERRIDE_GFX_VERSION="$hsa"

paso "3/6 PyTorch y Whisper"
PY="$KIT/.venv/bin/python"
[[ -x "$PY" ]] || uv venv --python 3.12 .venv
if "$PY" -c "import torch, whisper" 2>/dev/null; then
    bien "Ya instalados"
else
    echo "   Se descarga PyTorch ($indice) y Whisper: varios GB, puede tardar un rato."
    uv pip install --python "$PY" torch --index-url "https://download.pytorch.org/whl/$indice"
    # Whisper pide el triton de NVIDIA, que pisaria el de PyTorch ROCm: fuera (ver linux/overrides.txt).
    uv pip install --python "$PY" -r requirements.txt --override linux/overrides.txt
    bien "PyTorch y Whisper instalados"
fi

exec "$PY" "$KIT/linux/instalar.py" --vram "$vram" "$@"
