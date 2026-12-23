"""Graba telemetría cruda en un CSV para comprobar qué publica el juego en free roam."""
import csv
import time
from pathlib import Path

from .telemetria import FuenteJuego

COLUMNAS = ["t", "status", "sesion", "pista", "coche", "online", "paquete", "kmh", "volante", "g_x", "g_y", "g_z",
            "coches_activos", "jugador_id", "indice_id", "coord_x", "coord_y", "coord_z", "coord0_x", "coord0_y",
            "coord0_z", "rueda_x", "rueda_y", "rueda_z", "normal_x", "normal_y", "normal_z", "litros",
            "dano_del", "dano_tras", "dano_izq", "dano_der", "dano_cen", "desgaste_0", "desgaste_1", "desgaste_2", "desgaste_3", "suciedad_0", "version"]


def fila(p, g, s, t):
    yo = tuple(g.player_car_id)
    idx = next((i for i in range(60) if any(yo) and tuple(g.car_ids[i]) == yo), -1)
    pos = list(g.car_coordinates[idx]) if idx >= 0 else ["", "", ""]
    txt = lambda b: b.decode("utf-8", "replace")
    return [round(t, 2), g.status, s.session, txt(s.track), txt(g.car_model), int(s.is_online), p.packetId,
            round(p.speedKmh, 1), round(g.steering_percent, 3), g.g_forces_x, g.g_forces_y, g.g_forces_z,
            g.active_cars, int(any(yo)), idx, *pos, *g.car_coordinates[0], *p.tyreContactPoint[0],
            *p.tyreContactNormal[0], g.fuel_litros, *p.carDamage, *p.tyreWear, p.tyreDirtyLevel[0], txt(s.ac_evo_version)]


def grabar(destino: Path, segundos: int):
    fuente = FuenteJuego()
    destino.parent.mkdir(parents=True, exist_ok=True)
    print(f"Grabando {segundos} s en {destino}. Conduce con normalidad (Ctrl+C para terminar).")
    n, inicio = 0, None
    with open(destino, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(COLUMNAS)
        try:
            while inicio is None or time.monotonic() - inicio < segundos:
                pags = fuente.paginas()
                if pags:
                    inicio = inicio or time.monotonic()
                    w.writerow(fila(*pags, time.monotonic() - inicio))
                    n += 1
                time.sleep(0.1)
        except KeyboardInterrupt:
            pass
    print(f"{n} muestras guardadas.")
