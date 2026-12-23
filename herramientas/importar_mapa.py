"""Genera vida_eifel/data/eifel/mapa.json a partir de una copia de Evo-RP.

Uso: python herramientas/importar_mapa.py <carpeta de Evo-RP>
Los datos resultantes conservan la licencia de su origen: ver data/eifel/LICENCIA.md.
"""
import json
import math
import sys
from pathlib import Path

DESTINO = Path(__file__).resolve().parent.parent / "vida_eifel" / "data" / "eifel" / "mapa.json"
TIPOS = {"Meeting Point": "encuentro", "Hotel": "hotel", "Restaurant": "restaurante",
         "Gas Station": "gasolinera", "POI": "lugar"}
# Qué se puede hacer en cada sitio. marcas: "*" = todo lo que no venda otro concesionario.
SERVICIOS = {
    "g_adenau_garage": {"taller": 1, "ruedas": 1},
    "g_tf_garage": {"taller": 1, "ruedas": 1},
    "g_teststrecke_garage": {"taller": 1, "ruedas": 1},
    "g_hist_fahrerlager": {"taller": 1, "ruedas": 1},
    "g_gp_fahrerlager": {"taller": 1, "ruedas": 1},
    "z_poi_ringspeed": {"taller": 1, "ruedas": 1},
    "z_poi_vulcan": {"taller": 1},
    "z_poi_tyretrade": {"ruedas": 0.85},
    "g_motor_milk": {"taller": 1, "ruedas": 1, "marcas": ["*"]},
    "g_bmw_m_testcenter": {"marcas": ["BMW", "Mini"]},
    "z_poi_hyundain": {"marcas": ["Hyundai", "Toyota", "Honda", "Mazda", "Datsun"]},
    "z_poi_jlr": {"marcas": ["Lotus", "Caterham", "Morgan"]},
    "z_poi_rsr": {"marcas": ["Porsche", "Ferrari", "Lamborghini", "Maserati", "Dallara"]},
    "z_poi_blackfalcon": {"marcas": ["Mercedes-AMG", "Mercedes-Benz", "Audi", "Volkswagen", "Ford", "Chevrolet", "KTM"]},
}
PASO = 25           # separación máxima entre nudos
LARGA = 250         # por encima, si no es casi recto, el origen ha perdido su forma: solo sirve para calcular rutas


def dentro(x, z, pol):
    r = False
    for (ax, az), (bx, bz) in zip(pol, pol[1:] + pol[:1]):
        if (az > z) != (bz > z) and x < (bx - ax) * (z - az) / (bz - az) + ax:
            r = not r
    return r


def main(origen: Path):
    g, lim, loc = (json.loads((origen / f).read_text("utf-8")) for f in
                   ("eifel_road_graph.json", "eifel_speed_limits.json", "eifel_locations.json"))
    nudos = [[round(x), round(z)] for x, z in g["nodes"]]
    limites = [0] * len(nudos)
    aristas = []

    def limite(x, z, base):
        for t in lim["town_zones"]:
            if t.get("polygon") and dentro(x, z, t["polygon"]):
                return t["limit"]
        return base

    for (a, b, d), v, sup in zip(g["edges"], g["limits"], g["surfaces"]):
        tierra = sup != "paved"
        larga = d > LARGA and d > 1.08 * math.dist(nudos[a], nudos[b])
        n = 1 if larga else max(1, math.ceil(d / PASO))
        cadena = [a]
        for i in range(1, n):
            k = i / n
            cadena.append(len(nudos))
            nudos.append([round(nudos[a][e] + (nudos[b][e] - nudos[a][e]) * k) for e in (0, 1)])
            limites.append(0)
        cadena.append(b)
        for i, j in zip(cadena, cadena[1:]):
            aristas.append([i, j, max(1, round(d / n)), (1 if tierra else 0) + (2 if larga else 0)])
            if not tierra:
                for q in (i, j):
                    limites[q] = max(limites[q], limite(*nudos[q], v))
    sitios = []
    for s in loc["garages"] + loc["zones"]:
        sitios.append({"id": s["id"], "nombre": s["name"], "tipo": TIPOS.get(s.get("type"), "taller"),
                       "pueblo": s["town"], "x": round(s["x"]), "z": round(s["z"]), "radio": s["radius"],
                       **SERVICIOS.get(s["id"], {})})
    # El tipo es para agrupar: manda lo que se puede hacer en el sitio.
    for s in sitios:
        if s.get("marcas"):
            s["tipo"] = "concesionario"
        elif s.get("taller") or s.get("ruedas"):
            s["tipo"] = "taller"
        elif s["tipo"] == "taller":
            s["tipo"] = "lugar"
    camaras = [{"id": c["id"], "x": round(c["x"]), "z": round(c["z"]), "limite": c["limit"]} for c in lim["cameras"]]
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(json.dumps({"nudos": [[*n, v] for n, v in zip(nudos, limites)], "aristas": aristas,
                                   "sitios": sitios, "camaras": camaras},
                                  ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(len(nudos), "nudos,", len(aristas), "aristas,", len(sitios), "sitios,", len(camaras), "radares,",
          DESTINO.stat().st_size, "bytes")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
