import argparse
import os
import sys
import threading
import time
import traceback
import webbrowser
from pathlib import Path

from . import __version__, instalador, servidor
from .motor import Motor
from .puente import Puente, carpeta_app
from .telemetria import FuenteEifel, FuenteJuego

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
            if fuente.nombre == "simulador":
                fuente.seguir(motor)
            motor.atender(fuente.leer(), ahora - ultimo)
        except Exception:       # un dato raro del juego no debe matar la carrera
            texto = traceback.format_exc()
            if texto != fallo:
                fallo = texto
                print(texto, file=sys.stderr)
        ultimo = ahora
        parar.wait(0.05 if fuente.conectada else 0.5)


def main():
    ap = argparse.ArgumentParser(prog="vida-eifel", description="Modo carrera para Assetto Corsa EVO")
    ap.add_argument("--instalar", action="store_true", help="instala sin preguntar")
    ap.add_argument("--desinstalar", action="store_true", help="quita todo menos la partida")
    ap.add_argument("--segundo-plano", action="store_true", help="solo el programa, sin abrir nada (así arranca con Windows)")
    ap.add_argument("--simular", action="store_true", help="usa un coche virtual (partida aparte)")
    ap.add_argument("--diagnostico", type=int, metavar="SEG", help="graba telemetría cruda y termina")
    ap.add_argument("--puerto", type=int, default=PUERTO)
    ap.add_argument("--datos", type=Path, default=None, help="carpeta de la partida")
    ap.add_argument("--version", action="version", version=__version__)
    o = ap.parse_args()
    datos = (o.datos or carpeta_datos()).resolve()
    if sys.stdout is None or sys.stderr is None:    # ejecutable sin consola
        datos.mkdir(parents=True, exist_ok=True)
        sys.stdout = sys.stderr = open(datos / "registro.txt", "w", encoding="utf-8", buffering=1)

    if o.instalar or o.desinstalar:
        try:
            print((instalador.instalar if o.instalar else instalador.desinstalar)(datos, o.puerto))
        except instalador.Fallo as e:
            print(e, file=sys.stderr)
            sys.exit(1)
        return
    if o.diagnostico:
        from .diagnostico import grabar
        return grabar(datos / time.strftime("diagnostico-%Y%m%d-%H%M%S.csv"), o.diagnostico)
    if getattr(sys, "frozen", False) and not (o.segundo_plano or o.simular):
        return instalador.dialogo(datos, o.puerto)

    def grabar_diagnostico():
        from .diagnostico import grabar
        destino = datos / time.strftime("diagnostico-%Y%m%d-%H%M%S.csv")
        threading.Thread(target=grabar, args=(destino, 180), daemon=True).start()
        return destino

    parar = threading.Event()
    motor = Motor(datos / "simulador" if o.simular else datos)
    fuente = FuenteEifel() if o.simular else FuenteJuego()
    if not o.simular:
        motor.al_diagnosticar = grabar_diagnostico
    try:
        srv = servidor.crear(motor, o.puerto, parar.set)
    except OSError:
        print(f"El puerto {o.puerto} está ocupado: Vida Eifel ya está en marcha.", file=sys.stderr)
        sys.exit(1)
    hilo = threading.Thread(target=bucle, args=(motor, fuente, parar), daemon=True)
    hilo.start()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ace = instalador.carpeta_ace()
    if carpeta_app(ace).exists():
        puente = Puente(motor, ace, lambda: fuente.conectada)
        threading.Thread(target=puente.bucle, args=(parar,), daemon=True).start()
    url = f"http://localhost:{o.puerto}/"
    print(f"Vida Eifel {__version__}. Vista previa en {url}\nPartida: {motor.carpeta}")
    if not o.segundo_plano:
        webbrowser.open(url)
    try:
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
