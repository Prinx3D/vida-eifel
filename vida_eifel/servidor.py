"""Vista previa en el navegador: la misma app del juego, servida en local.

Solo sirve para desarrollar y como reserva si una actualización del juego rompe el cargador.
También es la puerta por la que una instalación nueva pide a la anterior que se cierre.
"""
import ipaddress
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .mundo import ARCHIVO
from .puente import ejecutar

JUEGO = Path(__file__).parent / "juego"
TIPOS = {".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json",
         ".png": "image/png", ".jpg": "image/jpeg"}
ESTATICOS = {"/" + f.name: f for f in JUEGO.iterdir() if f.suffix in TIPOS}
ESTATICOS.update({"/img/" + f.name: f for f in (JUEGO / "img").iterdir() if f.suffix in TIPOS})
ESTATICOS.update({"/": JUEGO / "previa.html", "/mapa.json": ARCHIVO})


def host_valido(host: str) -> bool:
    """Solo localhost o una IP: evita que otra web llegue aquí mediante su propio dominio."""
    nombre = urlsplit("//" + host).hostname or ""
    if nombre == "localhost":
        return True
    try:
        ipaddress.ip_address(nombre)
        return True
    except ValueError:
        return False


class Servidor(ThreadingHTTPServer):
    daemon_threads = True
    # En Windows, reutilizar la dirección dejaría abrir dos copias en el mismo puerto.
    allow_reuse_address = sys.platform != "win32"


def crear(motor, puerto=8723, al_salir=lambda: None) -> Servidor:
    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def _enviar(self, codigo, cuerpo: bytes, tipo="application/json"):
            self.send_response(codigo)
            self.send_header("Content-Type", tipo + "; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(cuerpo)

        def _json(self, datos, codigo=200):
            self._enviar(codigo, json.dumps(datos, ensure_ascii=False).encode())

        def do_GET(self):
            if not host_valido(self.headers.get("Host", "")):
                return self._json({"error": "Host no permitido"}, 403)
            ruta = urlsplit(self.path).path
            if ruta == "/hud.json":
                return self._json(dict(motor.hud(), v=motor.cambios))
            if ruta == "/estado.json":
                return self._json(motor.vista())
            f = ESTATICOS.get(ruta)
            if f is None:
                return self._json({"error": "No existe"}, 404)
            self._enviar(200, f.read_bytes(), TIPOS[f.suffix])

        def do_POST(self):
            # La cabecera propia obliga a preflight CORS: una web ajena no puede enviar acciones.
            if not host_valido(self.headers.get("Host", "")) or self.headers.get("X-Vida-Eifel") != "1":
                return self._json({"error": "No permitido"}, 403)
            try:
                largo = min(int(self.headers.get("Content-Length", 0)), 10_000)
                datos = json.loads(self.rfile.read(largo) or b"{}")
            except ValueError:
                return self._json({"error": "Petición incorrecta"}, 400)
            accion = self.path.removeprefix("/api/")
            if accion == "salir":
                self._json({"ok": True})
                return al_salir()
            error = ejecutar(motor, accion, datos)
            self._json({"error": error}, 409 if error else 200)

    return Servidor(("127.0.0.1", puerto), Manejador)
