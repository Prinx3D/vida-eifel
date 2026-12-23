"""Servidor web local: sirve la interfaz y una API JSON mínima."""
import ipaddress
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .motor import Aviso

WEB = Path(__file__).parent / "web"
TIPOS = {".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml"}
ESTATICOS = {"/" + f.name: f for f in WEB.iterdir() if f.suffix in TIPOS}
ESTATICOS["/"] = WEB / "index.html"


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


def crear(motor, direccion="127.0.0.1", puerto=8723) -> ThreadingHTTPServer:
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
            u = urlsplit(self.path)
            if u.path == "/api/estado":
                return self._json(motor.vista())
            if u.path == "/api/mapa":
                try:
                    desde = int(parse_qs(u.query).get("desde", ["0"])[0])
                except ValueError:
                    desde = 0
                return self._json(motor.mapa(desde))
            f = ESTATICOS.get(u.path)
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
                motor.accion(self.path.removeprefix("/api/"), datos)
            except Aviso as e:
                return self._json({"error": str(e)}, 409)
            except (ValueError, TypeError, AttributeError):
                return self._json({"error": "Petición incorrecta"}, 400)
            self._json({"ok": True})

    s = ThreadingHTTPServer((direccion, puerto), Manejador)
    s.daemon_threads = True
    return s
