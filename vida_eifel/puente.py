"""Puente de ficheros con las páginas del juego.

La interfaz de AC EVO (Coherent Gameface) no tiene red: una página solo puede leer ficheros
sueltos de mods/uiresources y guardar valores en el almacén del juego. Así que:

  programa -> juego  hud.json (varias veces por segundo) y estado.json (cuando cambia),
                     dentro de la carpeta de la app.
  juego -> programa  la app guarda sus peticiones con la clave CLAVE; el juego las escribe
                     al momento en Saved Games/ACE/ui_storage.uistorage y aquí se leen.

Lo descubrió y documentó ace-daily-portal (MIT); ver docs/CREDITOS.md.
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
import traceback
from pathlib import Path

from .aviso import Aviso

CLAVE = "vidaeifel.salida"
APP = "vidaeifel"
CADUCA_MS = 60_000
VOLATIL = ("x", "z", "kmh", "rumbo", "hora", "guia", "eventos")


def carpeta_app(ace: Path) -> Path:
    return ace / "mods" / "uiresources" / "ACEUIAppLoader" / APP


# ---------------------------------------------------------------- almacén del juego (protobuf)
def _varint(b, i):
    r = d = 0
    while True:
        r |= (b[i] & 0x7F) << d
        i += 1
        if not b[i - 1] & 0x80:
            return r, i
        d += 7


def _campos(b):
    """Campos de longitud variable de un mensaje: (número, bytes)."""
    i = 0
    while i < len(b):
        clave, i = _varint(b, i)
        tipo = clave & 7
        if tipo == 0:
            _, i = _varint(b, i)
        elif tipo == 1:
            i += 8
        elif tipo == 5:
            i += 4
        elif tipo == 2:
            n, i = _varint(b, i)
            if i + n > len(b):
                raise ValueError("fichero a medio escribir")
            yield clave >> 3, b[i:i + n]
            i += n
        else:
            raise ValueError("formato desconocido")


def leer_peticiones(crudo: bytes) -> list[dict]:
    """El fichero es una lista de {1: clave, 2: valor en JSON}; el texto puede venir codificado dos veces."""
    for n, entrada in _campos(crudo):
        if n != 1:
            continue
        par = dict(_campos(entrada))
        if par.get(1) != CLAVE.encode():
            continue
        v = json.loads(par.get(2, b"null"))
        if isinstance(v, str):
            v = json.loads(v)
        lista = v.get("peticiones") if isinstance(v, dict) else None
        return [p for p in lista or [] if isinstance(p, dict) and isinstance(p.get("id"), str)]
    return []


# ---------------------------------------------------------------- puente
def ejecutar(motor, nombre, datos) -> str | None:
    """Devuelve el mensaje de error, o None si ha ido bien."""
    try:
        motor.accion(str(nombre), datos if isinstance(datos, dict) else {})
    except Aviso as e:
        return str(e)
    except (TypeError, ValueError):
        return "Petición incorrecta"
    return None


class Puente:
    def __init__(self, motor, ace: Path, conectada=lambda: True):
        self.motor, self.ace, self.conectada = motor, Path(ace), conectada
        self.dir = carpeta_app(self.ace)
        self.almacen = self.ace / "ui_storage.uistorage"
        self.vistas: dict[str, float] = {}
        self.respuestas: dict[str, dict] = {}
        self._marca = None
        self._firma = ""
        self._t_hud = self._t_estado = self._t_vivo = -1e9
        self._version = int(time.time())
        for p in self._peticiones():        # lo que quedó de otra sesión no se ejecuta
            self.vistas[p["id"]] = time.time()

    def _peticiones(self) -> list[dict]:
        try:
            s = self.almacen.stat()
            marca = (s.st_mtime_ns, s.st_size)
            if marca == self._marca:
                return []
            r = leer_peticiones(self.almacen.read_bytes())
            self._marca = marca
            return r
        except (OSError, ValueError, IndexError):
            return []                       # no existe o está a medio escribir: se reintenta

    def _escribir(self, nombre, datos) -> bool:
        tmp = self.dir / (nombre + ".tmp")
        try:
            tmp.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), "utf-8")
            os.replace(tmp, self.dir / nombre)
            return True
        except OSError:                     # el juego lo está leyendo justo ahora
            return False

    def paso(self, ahora: float | None = None):
        ahora = time.monotonic() if ahora is None else ahora
        reloj = time.time()
        atendida = False
        for p in self._peticiones():
            if p["id"] in self.vistas:
                continue
            self.vistas[p["id"]] = reloj
            if abs(reloj * 1000 - float(p.get("t") or 0)) > CADUCA_MS:
                continue
            self.respuestas[p["id"]] = {"error": ejecutar(self.motor, p.get("accion"), p.get("datos")), "en": reloj}
            atendida = True
        self.respuestas = {k: v for k, v in self.respuestas.items() if reloj - v["en"] < 60}
        self.vistas = {k: v for k, v in self.vistas.items() if reloj - v < 600}
        if self.conectada():
            self._t_vivo = ahora
        activo = ahora - self._t_vivo < 20
        if atendida or ahora - self._t_estado > (2 if activo else 10):
            v = self.motor.vista()
            firma = json.dumps({k: x for k, x in v.items() if k not in VOLATIL}, sort_keys=True)
            self._t_estado = ahora
            if firma != self._firma and self._escribir("estado.json", v):
                self._firma = firma
                self._version += 1
        ritmo = 0.2 if self.motor.m.vivo else 1.0 if activo else 10.0
        if atendida or ahora - self._t_hud >= ritmo:
            h = self.motor.hud()
            h.update(t=round(reloj * 1000), v=self._version,
                     respuestas={k: x["error"] for k, x in self.respuestas.items()})
            if self._escribir("hud.json", h):
                self._t_hud = ahora

    def bucle(self, parar: threading.Event):
        fallo = ""
        while not parar.is_set():
            try:
                self.paso()
            except Exception:
                texto = traceback.format_exc()
                if texto != fallo:
                    fallo = texto
                    print(texto, file=sys.stderr)
            parar.wait(0.1 if self.motor.m.vivo else 0.25)
