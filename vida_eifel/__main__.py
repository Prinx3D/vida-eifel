import argparse
import os
import sys
import threading
import time
import traceback
import webbrowser
from pathlib import Path

from . import __version__, servidor
from .motor import Motor
from .telemetria import FuenteJuego, FuenteSimulada

PUERTO = 8723


def carpeta_datos() -> Path:
    base = os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share"
    return Path(base) / "VidaEifel"


def bucle(motor, fuente, parar: threading.Event):
    ultimo = time.monotonic()
    fallo = ""
    while not parar.is_set():
        ahora = time.monotonic()
        try:
            if fuente.nombre == "simulador" and motor.activo:
                a = motor.activo
                fuente.objetivo = motor.red.nudos[motor._objetivo()][:2] if a else None
            elif fuente.nombre == "simulador":
                fuente.objetivo = None
            motor.tick(fuente.leer(), ahora - ultimo)
        except Exception:       # un dato raro del juego no debe matar la carrera
            texto = traceback.format_exc()
            if texto != fallo:
                fallo = texto
                print(texto, file=sys.stderr)
        ultimo = ahora
        parar.wait(0.05)


def main():
    ap = argparse.ArgumentParser(prog="vida-eifel", description="Modo carrera para AC EVO free roam")
    ap.add_argument("--simular", action="store_true", help="usa un coche virtual (partida aparte)")
    ap.add_argument("--diagnostico", type=int, metavar="SEG", help="graba telemetría cruda y termina")
    ap.add_argument("--red-local", action="store_true", help="permite abrir la web desde el móvil (misma wifi)")
    ap.add_argument("--sin-panel", action="store_true", help="no muestra el panel sobre el juego")
    ap.add_argument("--sin-navegador", action="store_true")
    ap.add_argument("--puerto", type=int, default=PUERTO)
    ap.add_argument("--datos", type=Path, default=None, help="carpeta de la partida")
    ap.add_argument("--version", action="version", version=__version__)
    o = ap.parse_args()
    datos = o.datos or carpeta_datos()

    if o.diagnostico:
        from .diagnostico import grabar
        return grabar(datos / time.strftime("diagnostico-%Y%m%d-%H%M%S.csv"), o.diagnostico)

    motor = Motor(datos / "simulador" if o.simular else datos)
    fuente = FuenteSimulada() if o.simular else FuenteJuego()
    try:
        srv = servidor.crear(motor, "0.0.0.0" if o.red_local else "127.0.0.1", o.puerto)
    except OSError:
        sys.exit(f"El puerto {o.puerto} está ocupado. ¿Ya está abierto Vida Eifel? Prueba con --puerto.")
    parar = threading.Event()
    hilo = threading.Thread(target=bucle, args=(motor, fuente, parar), daemon=True)
    hilo.start()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://localhost:{o.puerto}/"
    print(f"Vida Eifel {__version__} en {url}\nPartida: {motor.carpeta}\nCierra esta ventana o pulsa Ctrl+C para salir.")
    if not o.sin_navegador:
        webbrowser.open(url)
    try:
        if sys.platform == "win32" and not o.sin_panel:
            from .panel import abrir
            abrir(motor, parar.set)
        while not parar.wait(0.5):
            pass
    except KeyboardInterrupt:
        pass
    finally:
        parar.set()
        hilo.join(2)
        srv.shutdown()
        with motor.lock:
            motor.guardar()


if __name__ == "__main__":
    main()
