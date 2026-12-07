"""Segunda parte del instalador para Linux: la lanza linux/instalar.sh con el Python del kit (.venv).

Modelo de Whisper, carpeta del juego, nombre de Steam, config.local.json, plugin del anfitrion y config del mod en
cada perfil con MirageVoces (Gale, r2modman), y el servicio de systemd que arranca Whisper en vivo.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KIT)
from configuracion import a_wine  # noqa: E402

CASA = os.path.expanduser("~")
LOCAL = os.path.join(KIT, "config.local.json")


def paso(t):
    print(f"\n\033[36m== {t} ==\033[0m")


def bien(t):
    print(f"   \033[32mOK\033[0m  {t}")


def ojo(t):
    print(f"   \033[33m!!\033[0m  {t}")


def mal(t):
    print(f"   \033[31mXX\033[0m  {t}")
    sys.exit(1)


def leer_json(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


# ------------------------------------------------------------------ Steam
STEAMS = [os.path.join(CASA, ".local/share/Steam"), os.path.join(CASA, ".steam/steam"),
          os.path.join(CASA, ".var/app/com.valvesoftware.Steam/.local/share/Steam")]


def buscar_juego():
    libs = []
    for raiz in STEAMS:
        libs.append(raiz)
        try:
            with open(os.path.join(raiz, "steamapps/libraryfolders.vdf"), encoding="utf-8") as f:
                libs += re.findall(r'"path"\s+"([^"]+)"', f.read())
        except OSError:
            pass
    vistos = set()
    for lib in libs:
        real = os.path.realpath(lib)
        if real in vistos:
            continue
        vistos.add(real)
        juego = os.path.join(real, "steamapps/common/Lethal Company")
        if os.path.exists(os.path.join(juego, "Lethal Company.exe")):
            return juego
    return None


def nombre_steam():
    """El nombre de la cuenta con la que se entro la ultima vez."""
    mejor, cuando = "", -1
    for raiz in STEAMS:
        try:
            with open(os.path.join(raiz, "config/loginusers.vdf"), encoding="utf-8") as f:
                texto = f.read()
        except OSError:
            continue
        for bloque in re.findall(r'"\d{17}"\s*\{([^}]*)\}', texto):
            m = re.search(r'"PersonaName"\s+"([^"]+)"', bloque)
            if not m:
                continue
            t = re.search(r'"timestamp"\s+"(\d+)"', bloque, re.I)
            c = 2 ** 62 if re.search(r'"MostRecent"\s+"1"', bloque) else int(t.group(1)) if t else 0
            if c > cuando:
                mejor, cuando = m.group(1), c
    return mejor


# ------------------------------------------------------------------ perfiles del mod manager
PERFILES = [
    ("Gale", os.path.join(CASA, ".local/share/com.kesomannen.gale/lethal-company/profiles")),
    ("Gale (Flatpak)", os.path.join(CASA, ".var/app/com.kesomannen.gale/data/com.kesomannen.gale/lethal-company/profiles")),
    ("r2modman", os.path.join(CASA, ".config/r2modmanPlus-local/LethalCompany/profiles")),
    ("r2modman (Flatpak)", os.path.join(CASA, ".var/app/com.github.ebkr.r2modman/config/r2modmanPlus-local/LethalCompany/profiles")),
]


def con_mirage_voces(carpeta):
    plugins = os.path.join(carpeta, "BepInEx/plugins")
    return bool(glob.glob(os.path.join(plugins, "MirageVoces.dll")) or glob.glob(os.path.join(plugins, "*/MirageVoces.dll")))


def buscar_perfiles(juego):
    res = []
    for app, raiz in PERFILES:
        for d in sorted(glob.glob(os.path.join(raiz, "*"))):
            if os.path.isdir(d) and con_mirage_voces(d):
                res.append((f"{app}: {os.path.basename(d)}", d))
    if juego and con_mirage_voces(juego):
        res.append(("BepInEx instalado en el juego", juego))
    return res


def poner(ruta, seccion, clave, valor, solo_si=None):
    """'clave = valor' en [seccion] de una config de BepInEx (respeta el resto y los finales de linea).
    solo_si: cambiarlo solo si ahora vale eso (para no pisar lo que haya cambiado el usuario)."""
    try:
        with open(ruta, encoding="utf-8-sig", newline="") as f:
            texto = f.read()
    except FileNotFoundError:
        texto = ""
    nl = "\r\n" if "\r\n" in texto or not texto else "\n"
    lineas = texto.split(nl) if texto else []
    try:
        ini = lineas.index(f"[{seccion}]")
    except ValueError:
        lineas += ([""] if lineas and lineas[-1] != "" else []) + [f"[{seccion}]", "", f"{clave} = {valor}", ""]
    else:
        fin = next((i for i in range(ini + 1, len(lineas)) if lineas[i].startswith("[")), len(lineas))
        for i in range(ini + 1, fin):
            if re.match(rf"^{re.escape(clave)}\s*=", lineas[i]):
                actual = lineas[i].split("=", 1)[1].strip()
                if solo_si is None or actual == solo_si:
                    lineas[i] = f"{clave} = {valor}"
                break
        else:
            lineas.insert(ini + 1, "")
            lineas.insert(ini + 2, f"{clave} = {valor}")
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        f.write(nl.join(lineas))


# ------------------------------------------------------------------ Whisper
def preparar_modelo(modelo, idioma):
    """Descarga el modelo y lo prueba una vez en la grafica (ROCm compila sus piezas la primera vez: mejor ahora
    que en la primera partida)."""
    import numpy as np
    import torch
    import whisper
    disp = "cuda" if torch.cuda.is_available() else "cpu"
    if disp == "cuda":
        bien(f"PyTorch {torch.__version__} ve la grafica: {torch.cuda.get_device_name(0)}")
    else:
        ojo(f"PyTorch {torch.__version__} no ve la grafica: Whisper ira con el procesador.")
    from mirage_voces import whisper_sin_triton
    whisper_sin_triton()  # como en la partida (AMD: sin los kernels de Triton de Whisper, que no compilan)
    t0 = time.time()
    m = whisper.load_model(modelo, device=disp)
    t1 = time.time()
    tono = (0.1 * np.sin(2 * np.pi * 220 * np.arange(16000 * 2) / 16000)).astype(np.float32)
    for _ in range(2):
        m.transcribe(tono, language=idioma, fp16=disp == "cuda", temperature=0, word_timestamps=True)
    bien(f"Modelo '{modelo}' listo en {disp} (cargar {t1 - t0:.1f} s, probar {time.time() - t1:.1f} s)")
    return disp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vram", type=int, default=0, help="memoria de la grafica en MB (la mira instalar.sh)")
    ap.add_argument("--idioma", help="idioma de la partida: es, de...")
    ap.add_argument("--modelo", help="modelo de Whisper (si no, segun la memoria de la grafica)")
    args = ap.parse_args()

    local = leer_json(LOCAL)
    idioma = args.idioma or local.get("idioma") or leer_json(os.path.join(KIT, "config.json")).get("idioma", "es")
    modelo = args.modelo or local.get("modelo_whisper") or (
        "turbo" if args.vram >= 6000 else "small" if args.vram >= 3500 else "base")

    paso("4/6 Modelo de Whisper")
    preparar_modelo(modelo, idioma)

    paso("5/6 Juego, perfiles y configuracion")
    if subprocess.run(["pgrep", "-f", "Lethal Company.exe"], capture_output=True).returncode == 0:
        mal("El juego esta abierto: cierralo y vuelve a lanzar linux/instalar.sh (al salir reescribiria la config).")
    juego = local.get("carpeta_juego") if os.path.isdir(local.get("carpeta_juego") or "") else buscar_juego()
    if not juego:
        mal("No encuentro Lethal Company en tus bibliotecas de Steam.")
    bien(f"Juego: {juego}")
    nombre = local.get("mi_nombre_steam") or nombre_steam()
    bien(f"Nombre de Steam: {nombre or '(no lo encuentro: ponlo en config.local.json)'}")
    perfiles = buscar_perfiles(juego)
    if not perfiles:
        mal("No encuentro ningun perfil con MirageVoces. Instala MirageVoces y Mirage en Gale o r2modman, "
            "abre el juego una vez y vuelve a lanzar linux/instalar.sh.")

    script = a_wine(os.path.join(KIT, "mirage_vivo.py"))
    plugin = os.path.join(KIT, "plugin", "MirageVoces.Anfitrion.dll")
    for nombre_perfil, carpeta in perfiles:
        destino = os.path.join(carpeta, "BepInEx/plugins/MirageVoces-Anfitrion")
        os.makedirs(destino, exist_ok=True)
        shutil.copy2(plugin, destino)
        cfg = os.path.join(carpeta, "BepInEx/config/lloreria.miragevoces.cfg")
        poner(cfg, "Whisper en vivo", "Python", "linux")
        poner(cfg, "Whisper en vivo", "Script", script)
        # La frase de invocar solo se cambia si sigue siendo la de serie de cada idioma (no pisar la vuestra)
        if idioma == "de":
            poner(cfg, "Whisper en vivo", "Frase para invocar", "hol den", solo_si="que venga el")
        elif idioma == "es":
            poner(cfg, "Whisper en vivo", "Frase para invocar", "que venga el", solo_si="hol den")
        poner(os.path.join(carpeta, "BepInEx/config/lloreria.miragevoces.anfitrion.cfg"), "General", "Idioma", idioma)
        bien(f"Listo en '{nombre_perfil}'")

    local.update(carpeta_juego=juego, mi_nombre_steam=nombre, idioma=idioma, modelo_whisper=modelo,
                 config_mod=os.path.join(perfiles[0][1], "BepInEx/config/lloreria.miragevoces.cfg"))
    with open(LOCAL, "w", encoding="utf-8") as f:
        json.dump(local, f, ensure_ascii=False, indent=2)
        f.write("\n")
    bien(f"config.local.json: idioma={idioma}, modelo={modelo}")

    paso("6/6 Servicio de systemd")
    unidades = os.path.join(CASA, ".config/systemd/user")
    os.makedirs(unidades, exist_ok=True)
    for nombre_unidad in ("mirage-voces.path", "mirage-voces.service"):
        with open(os.path.join(KIT, "linux", nombre_unidad + ".in"), encoding="utf-8") as f:
            texto = f.read().replace("@KIT@", KIT)
        with open(os.path.join(unidades, nombre_unidad), "w", encoding="utf-8") as f:
            f.write(texto)
    peticion = os.path.join(KIT, "linux", "arrancar.txt")
    if os.path.exists(peticion):
        os.remove(peticion)   # una peticion vieja no debe arrancar nada ahora
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
    subprocess.run(["systemctl", "--user", "enable", "--now", "mirage-voces.path"], check=True)
    bien("mirage-voces.path activo: Whisper arranca solo cuando hagas de anfitrion")

    print("\n\033[32mTODO LISTO\033[0m")
    print("   Abre Lethal Company desde tu perfil y haz de anfitrion: Whisper arranca solo.")
    print(f"   Registro: {os.path.join(juego, 'Mirage/Centralizado/Vivo/servidor.log')}")
    print("   Avisa a tu grupo: el anfitrion graba lo que se dice por el chat de voz.")


if __name__ == "__main__":
    main()
