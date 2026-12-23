"""Instalación en un paso (Windows, sin permisos de administrador).

1. Copia el programa a %LOCALAPPDATA%\\VidaEifel\\app y lo pone a arrancar con Windows, oculto.
2. Copia la app del juego a Saved Games\\ACE\\mods\\uiresources\\ACEUIAppLoader\\vidaeifel.
3. Si falta, descarga ACE UI App Loader (MIT) de su página oficial y comprueba su huella.
"""
from __future__ import annotations

import ctypes
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from . import __version__
from .mundo import ARCHIVO
from .puente import APP, carpeta_app
from .servidor import JUEGO

CARGADOR = "ACEUIAppLoader.kspkg"
REPO = "dreasgrech/ACEUIAppLoader"
CARGADOR_URL = f"https://github.com/{REPO}/releases/download/v0.29.1/ACEUIAppLoader-0.29.1-0.10.2%2Brelease.122.zip"
CARGADOR_SHA = "5466904541727dc58ac9654eb13e76839df41cd8987194055acb58d18bec1f58"
ARRANQUE = r"Software\Microsoft\Windows\CurrentVersion\Run"
DESINSTALAR = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\VidaEifel"
FICHEROS = ("app.json", "textos.js", "calle.js", "historia.js", "prueba.js", "vida.js", "vida.css")


class Fallo(Exception):
    """Problema de instalación explicable al usuario."""


def carpeta_ace() -> Path:
    """Saved Games\\ACE; Windows permite mover Saved Games, así que se le pregunta."""
    if os.environ.get("VIDA_EIFEL_ACE"):
        return Path(os.environ["VIDA_EIFEL_ACE"])
    if sys.platform == "win32":
        guid = (ctypes.c_ubyte * 16)(0xFF, 0x32, 0x5C, 0x4C, 0x9D, 0xBB, 0xB0, 0x43, 0xB5, 0xB4, 0x2D, 0x72, 0xE5, 0x4E, 0xAA, 0xA4)
        ruta = ctypes.c_wchar_p()
        libre = ctypes.windll.ole32.CoTaskMemFree
        libre.argtypes = [ctypes.c_void_p]
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(ruta)) == 0:
            r = Path(ruta.value) / "ACE"
            libre(ruta)
            return r
    return Path.home() / "Saved Games" / "ACE"


def marcador(ace: Path) -> Path:
    """Fichero vacío con el que el cargador descubre la app."""
    return ace / "Video" / f"ACEUIAppLoader-{APP}.settingspreset"


# ---------------------------------------------------------------- app del juego
def poner_app(ace: Path):
    destino = carpeta_app(ace)
    destino.mkdir(parents=True, exist_ok=True)
    for f in FICHEROS:
        shutil.copyfile(JUEGO / f, destino / f)
    shutil.rmtree(destino / "img", ignore_errors=True)
    shutil.copytree(JUEGO / "img", destino / "img")
    shutil.copyfile(ARCHIVO, destino / "mapa.json")
    shutil.copyfile(ARCHIVO.with_name("LICENCIA.md"), destino / "LICENCIA-MAPA.md")
    marcador(ace).parent.mkdir(parents=True, exist_ok=True)
    marcador(ace).write_bytes(b"")


def quitar_app(ace: Path):
    shutil.rmtree(carpeta_app(ace), ignore_errors=True)
    marcador(ace).unlink(missing_ok=True)


# ---------------------------------------------------------------- cargador
def _bajar(url: str) -> bytes:
    p = urllib.request.Request(url, headers={"User-Agent": "instalador", "Accept": "*/*"})
    try:
        with urllib.request.urlopen(p, timeout=60) as r:
            return r.read()
    except (urllib.error.URLError, OSError) as e:
        raise Fallo(f"No se ha podido descargar el cargador de apps ({e}). Comprueba la conexión y repite.") from e


def _ultimo() -> tuple[str, str]:
    """Dirección y huella de la última versión publicada por su autor."""
    datos = json.loads(_bajar(f"https://api.github.com/repos/{REPO}/releases/latest"))
    for a in datos.get("assets", []):
        if re.fullmatch(r"ACEUIAppLoader-\d[\w.+-]*\.zip", a["name"]) and "alternate" not in a["name"]:
            huella = (a.get("digest") or "").removeprefix("sha256:")
            if huella:
                return a["browser_download_url"], huella
    raise Fallo("No encuentro una versión nueva del cargador de apps.")


def poner_cargador(ace: Path, nuevo=False, bajar=_bajar) -> bool:
    """Instala el cargador si falta (o el último, si se pide). Devuelve si ha escrito algo."""
    destino = ace / "mods" / CARGADOR
    if destino.exists() and not nuevo:
        return False                    # puede ser más nuevo que el nuestro: no se toca
    url, huella = _ultimo() if nuevo else (CARGADOR_URL, CARGADOR_SHA)
    crudo = bajar(url)
    if hashlib.sha256(crudo).hexdigest() != huella:
        raise Fallo("La descarga del cargador no coincide con su huella: no se instala.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".tmp")
    try:
        with zipfile.ZipFile(io.BytesIO(crudo)) as z, z.open(f"mods/{CARGADOR}") as f, open(tmp, "wb") as g:
            shutil.copyfileobj(f, g)
        os.replace(tmp, destino)
    except OSError as e:
        tmp.unlink(missing_ok=True)
        raise Fallo("No se puede escribir en la carpeta de mods. Cierra Assetto Corsa EVO y repite.") from e
    return True


# ---------------------------------------------------------------- programa
def _registro(clave, valores: dict | None):
    import winreg
    if valores is None:
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, clave)
        except FileNotFoundError:
            pass
        return
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, clave) as k:
        for n, v in valores.items():
            winreg.SetValueEx(k, n, 0, winreg.REG_SZ, v)


def _arranque(orden: str | None):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, ARRANQUE) as k:
        if orden:
            winreg.SetValueEx(k, "VidaEifel", 0, winreg.REG_SZ, orden)
        else:
            try:
                winreg.DeleteValue(k, "VidaEifel")
            except FileNotFoundError:
                pass


def parar_anterior(puerto: int):
    """Pide a la copia en marcha que guarde y se cierre."""
    try:
        p = urllib.request.Request(f"http://127.0.0.1:{puerto}/api/salir", data=b"{}", headers={"X-Vida-Eifel": "1"})
        # Sin proxy: es una petición a este mismo ordenador.
        urllib.request.build_opener(urllib.request.ProxyHandler({})).open(p, timeout=3).close()
        time.sleep(3)
    except (urllib.error.URLError, OSError):
        pass


def instalar(datos: Path, puerto: int, cargador_nuevo=False, arrancar=True) -> str:
    ace = carpeta_ace()
    if not ace.exists():
        raise Fallo(f"No encuentro {ace}. Abre Assetto Corsa EVO una vez y vuelve a intentarlo.")
    parar_anterior(puerto)
    puesto = poner_cargador(ace, cargador_nuevo)
    poner_app(ace)
    nota = datos / "instalacion.json"
    datos.mkdir(parents=True, exist_ok=True)
    previo = json.loads(nota.read_text("utf-8")) if nota.exists() else {}
    nota.write_text(json.dumps({"version": __version__, "cargador_nuestro": puesto or previo.get("cargador_nuestro", False)}), "utf-8")
    if getattr(sys, "frozen", False):
        exe = datos / "app" / "VidaEifel.exe"
        exe.parent.mkdir(parents=True, exist_ok=True)
        if Path(sys.executable).resolve() != exe.resolve():
            for intento in range(10):   # la copia anterior puede tardar en soltarse
                try:
                    shutil.copyfile(sys.executable, exe)
                    break
                except PermissionError:
                    if intento == 9:
                        raise Fallo("Vida Eifel sigue abierto. Reinicia el ordenador y repite.") from None
                    time.sleep(1)
        _arranque(f'"{exe}" --segundo-plano')
        _registro(DESINSTALAR, {"DisplayName": "Vida Eifel", "DisplayVersion": __version__, "DisplayIcon": str(exe),
                                "UninstallString": f'"{exe}" --desinstalar'})
        if arrancar:
            subprocess.Popen([str(exe), "--segundo-plano"], close_fds=True)
    return ("Instalado. Reinicia Assetto Corsa EVO si estaba abierto: verás VIDA EIFEL en el menú principal, en el de "
            "pausa y, conduciendo, con la tecla J.")


def desinstalar(datos: Path, puerto: int) -> str:
    ace = carpeta_ace()
    parar_anterior(puerto)
    quitar_app(ace)
    nota = datos / "instalacion.json"
    info = json.loads(nota.read_text("utf-8")) if nota.exists() else {}
    otras = carpeta_app(ace).parent
    if info.get("cargador_nuestro") and not (otras.exists() and any(p.is_dir() for p in otras.iterdir())):
        try:
            (ace / "mods" / CARGADOR).unlink(missing_ok=True)
        except OSError as e:
            raise Fallo("Cierra Assetto Corsa EVO y repite.") from e
    nota.unlink(missing_ok=True)
    if sys.platform == "win32":
        _arranque(None)
        _registro(DESINSTALAR, None)
        if getattr(sys, "frozen", False):
            # Un ejecutable no puede borrarse a sí mismo: lo hace cmd cuando ya ha terminado.
            subprocess.Popen(f'cmd /c ping -n 4 127.0.0.1 >nul & rmdir /s /q "{datos / "app"}"', creationflags=0x08000000)
    return f"Desinstalado. Tu partida sigue en {datos}."


def dialogo(datos: Path, puerto: int):
    """Doble clic en el instalador."""
    import tkinter as tk
    from tkinter import messagebox
    raiz = tk.Tk()
    raiz.withdraw()
    try:
        ya = (carpeta_ace() / "mods" / CARGADOR).exists()
        if not messagebox.askokcancel("Vida Eifel", f"Se va a instalar Vida Eifel {__version__} en Assetto Corsa EVO.\n\n"
                                      "Cierra el juego antes de continuar."):
            return
        nuevo = ya and messagebox.askyesno("Vida Eifel", "Ya tienes ACE UI App Loader, el cargador de apps.\n\n¿Quieres "
                                           "actualizarlo a la última versión? Hazlo si el juego se ha actualizado.", default="no")
        messagebox.showinfo("Vida Eifel", instalar(datos, puerto, nuevo))
    except Fallo as e:
        messagebox.showerror("Vida Eifel", str(e))
