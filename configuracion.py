"""Configuracion del kit, por capas (las de abajo mandan):
  1. config.json            lo comun (viene con el kit)
  2. config.<idioma>.json   las reglas del idioma en que hablais (p. ej. config.de.json), si existe
  3. config.local.json      lo de cada uno: carpeta del juego, nombre de Steam, idioma... (no se sube a git)

Tambien las rutas entre Linux y Wine: en Linux el juego corre con Proton y ve /home/... como Z:\\home\\...
"""
import json
import os
import re

AQUI = os.path.dirname(os.path.abspath(__file__))


def _leer(ruta):
    try:
        with open(ruta, encoding="utf-8-sig") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def cargar_config(ruta=None):
    ruta = ruta or os.path.join(AQUI, "config.json")
    carpeta = os.path.dirname(os.path.abspath(ruta))
    with open(ruta, encoding="utf-8-sig") as f:
        cfg = json.load(f)
    local = _leer(os.path.join(carpeta, "config.local.json"))
    idioma = local.get("idioma", cfg.get("idioma", "es"))
    cfg.update(_leer(os.path.join(carpeta, f"config.{idioma}.json")))
    cfg.update(local)
    return cfg


def archivo_del_idioma(nombre, idioma):
    """diccionario.txt -> diccionario.de.txt si existe para ese idioma."""
    base, ext = os.path.splitext(os.path.join(AQUI, nombre))
    propio = f"{base}.{idioma}{ext}"
    return propio if os.path.exists(propio) else base + ext


# El idioma se decide al empezar: las reglas (dialogo, respuestas cortas...) se cargan una vez.
IDIOMA = cargar_config().get("idioma", "es")


def a_wine(ruta):
    """Ruta de Linux tal como la ve el juego dentro de Proton (para lo que lee el mod)."""
    if os.name == "posix" and ruta and ruta.startswith("/"):
        return "Z:" + ruta.replace("/", "\\")
    return ruta


def de_wine(ruta):
    """Ruta que escribe el mod (Z:\\home\\...) como ruta de Linux. Lo demas se deja tal cual."""
    if os.name == "posix" and ruta and re.match(r"^[Zz]:[\\/]", ruta):
        return "/" + ruta[3:].replace("\\", "/")
    return ruta
