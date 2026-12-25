import json
import math
import tempfile
import unittest
from pathlib import Path

from test_vida import DT, GOLF, Pista, mover, situado
from vida_eifel import reglas as R
from vida_eifel.aviso import Aviso
from vida_eifel.calle import zonas
from vida_eifel.coches import POR_NOMBRE
from vida_eifel.mercado import graneros
from vida_eifel.motor import Motor
from vida_eifel.mundo import eifel
from vida_eifel.telemetria import Muestra

MX5 = "Mazda MX-5 NA"


def coche(**k):
    return dict({"km": 0.0, "dano": 0.0, "pagado": 14000, "deposito": 45.0, "ruedas": {"tipo": "turismo", "uso": 0.0}}, **k)


def parado(m, x, z, nombre=MX5):
    m.e["mapa"]["ok"] = True
    m._t_patrullas = 1e9
    for _ in range(4):
        m.tick(Muestra(True, x, z, coche=nombre), 0.1)


def recorrer(m, pts, kmh, dt=0.05, nombre=MX5):
    for a, b in zip(pts, pts[1:]):
        n = max(1, round(math.dist(a, b) / (kmh / 3.6 * dt)))
        for i in range(1, n + 1):
            m._t_patrullas = 1e9
            m.tick(Muestra(True, a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, 0, kmh, coche=nombre), dt)


class TestGasolina(unittest.TestCase):
    def test_gasta_avisa_y_se_llena(self):
        m = Motor()
        m.e.update(dinero=1000, libre=1)
        m.e["garaje"][GOLF] = coche(deposito=R.RESERVA + 1)
        p = Pista(m)
        for c in (50, 49.8, 49.6, 49.4):
            p.comb = c
            p.paso(50)
        self.assertEqual(m.e["dinero"], 1000)               # el propio no se cobra al gastar
        self.assertLess(m.e["garaje"][GOLF]["deposito"], R.RESERVA)
        self.assertTrue(any("reserva" in e["texto"] for e in m.eventos))
        m.e["garaje"][GOLF]["deposito"] = 0.0
        with self.assertRaisesRegex(Aviso, "gasolina"):
            m._apto()
        m.accion("repostar", {"coche": GOLF})
        self.assertAlmostEqual(m.e["garaje"][GOLF]["deposito"], R.DEPOSITO, delta=0.6)
        self.assertEqual(m.e["dinero"], 1000 - math.ceil(R.DEPOSITO * R.PRECIO_LITRO))
        with self.assertRaisesRegex(Aviso, "lleno"):
            m.accion("repostar", {"coche": GOLF})

    def test_solo_en_gasolinera_y_grua(self):
        m, _ = situado()
        m.e["garaje"][MX5] = coche(deposito=0.0)
        g = eifel().por_id["z_gas_adenau"]
        with self.assertRaisesRegex(Aviso, "gasolinera"):
            m.accion("repostar", {"coche": MX5})
        m.accion("grua", {})
        self.assertEqual(m.e["garaje"][MX5]["deposito"], R.GRUA_LITROS)
        parado(m, g["x"], g["z"])
        self.assertEqual(m.hud()["aqui"], g["nombre"] + ": gasolina")
        m.accion("repostar", {"coche": MX5})

    def test_sin_dinero_llena_lo_que_puede(self):
        m = Motor()
        m.e.update(dinero=20, libre=1)
        m.e["garaje"][GOLF] = coche(deposito=0.0)
        m.accion("repostar", {"coche": GOLF})
        self.assertEqual(m.e["dinero"], 0)
        self.assertAlmostEqual(m.e["garaje"][GOLF]["deposito"], 20 / R.PRECIO_LITRO)


class TestPuntos(unittest.TestCase):
    def test_se_pierden_y_vuelven(self):
        m, s = situado()
        m.e["carnet"] = 3
        self.assertFalse(m._medir(105, 100, "x"))
        m._medir(125, 100, "x")
        self.assertEqual(m.e["puntos"]["n"], 10)
        m._medir(250, 100, "x")
        m._medir(250, 100, "x")
        self.assertTrue(m.sin_pasajeros)
        self.assertFalse(set(m._tipos()) & set(R.CON_PASAJEROS))
        self.assertTrue(m._tipos())
        self.assertEqual(m.e["carnet"], 3)
        m.e["multas"] = []
        with self.assertRaisesRegex(Aviso, "puntos"):
            m._puede_comprar(MX5, 1)
        for _ in range(R.PUNTOS_VUELTA):
            m.e["stats"]["km"] += R.PUNTOS_KM + 1
            m.tick(s.paso(DT), DT)
            m.tick(s.paso(DT), DT)
        self.assertEqual((m.e["puntos"]["n"], m.sin_pasajeros), (R.PUNTOS_VUELTA, False))

    def test_curso(self):
        m, _ = situado()
        with self.assertRaisesRegex(Aviso, "todos"):
            m.accion("curso", {})
        m.e["puntos"].update(n=0, retirado=True)
        m.accion("curso", {})
        self.assertEqual(m.e["dinero"], 50000 - R.CURSO_EUR)
        m.limite = 50
        lento, rapido = Muestra(True, kmh=50), Muestra(True, kmh=90)
        m._tick_puntos(lento, 3000)
        m._tick_puntos(rapido, 10)
        self.assertEqual(m.e["puntos"]["curso"], 0)
        m._tick_puntos(lento, R.CURSO_M)
        self.assertEqual((m.e["puntos"]["n"], m.e["puntos"]["curso"], m.sin_pasajeros), (R.CURSO_PUNTOS, None, False))


class TestHuida(unittest.TestCase):
    def test_despistar(self):
        m, _ = situado()
        m.patrullas, m._t_patrullas = [], 1e9
        m._huir(m.u.x, m.u.z)
        x, z = m.u.x, m.u.z
        lejos = Muestra(True, x + 9000, z + 9000, kmh=90)
        for _ in range(int(R.HUIDA_LIBRE_S / 0.5) + 2):
            if m.busca:
                m._tick_huida(lejos, 0.5)
        self.assertIsNone(m.busca)
        self.assertEqual((m.e["multas"], m.e["busca"]), ([], 0))

    def test_entregarse_tardar_o_teletransportarse(self):
        for como in ("parar", "tardar", "salto"):
            m, _ = situado()
            m._huir(m.u.x, m.u.z)
            m.hud()
            with self.assertRaisesRegex(Aviso, "policía"):
                m.accion("prueba", {"id": "b1"})
            if como == "salto":
                m._teletransporte()
            for _ in range(600):
                if m.busca:
                    m._tick_huida(Muestra(True, m.u.x, m.u.z, kmh=0 if como == "parar" else 60), 0.5)
            self.assertIsNone(m.busca)
            self.assertEqual(sum(x["eur"] for x in m.e["multas"]), R.MULTA_CONTROL + R.HUIDA_MULTA, como)
            self.assertEqual(m.e["puntos"]["n"], R.PUNTOS - R.PUNTOS_HUIDA)

    def test_cerrar_el_juego_no_la_borra(self):
        with tempfile.TemporaryDirectory() as d:
            m = Motor(d)
            m._huir(0, 0)
            m.guardar()
            otro = Motor(d)
            self.assertEqual((len(otro.e["multas"]), otro.e["busca"]), (2, 0))


class TestZonas(unittest.TestCase):
    def test_datos(self):
        z = zonas(eifel())
        self.assertGreaterEqual(len(z), 5)
        self.assertEqual(len({x["id"] for x in z}), len(z))
        for x in z:
            self.assertEqual(x["marcas"], sorted(x["marcas"]))

    def test_medalla_en_los_dos_sentidos(self):
        d = zonas(eifel())[0]
        for pts in (d["puntos"], d["puntos"][::-1]):
            m, _ = situado()
            m._teletransporte()
            antes = [pts[0][0] * 2 - pts[2][0], pts[0][1] * 2 - pts[2][1]]
            recorrer(m, [antes] + pts, d["marcas"][1] + 5)
            f = m.e["media"][d["id"]]
            self.assertEqual(f["medalla"], 2, m.eventos)
            self.assertAlmostEqual(f["mejor"], d["marcas"][1] + 5, delta=3)
            m.accion("ir_zona", {"id": d["id"]})

    def test_salirse_la_anula(self):
        d = zonas(eifel())[0]
        m, _ = situado()
        m._teletransporte()
        p = d["puntos"]
        recorrer(m, [[p[0][0] * 2 - p[2][0], p[0][1] * 2 - p[2][1]]] + p[:10], 90)
        self.assertTrue(m.zona)
        m.hud()
        recorrer(m, [p[9], [p[9][0] + 150, p[9][1] + 150], [p[9][0] + 300, p[9][1] + 300]], 90)
        self.assertIsNone(m.zona)
        self.assertEqual(m.e["media"], {})


class TestMercado(unittest.TestCase):
    def test_ocasion(self):
        m, s = situado(dinero=200000)
        m.tick(s.paso(DT), DT)
        o = m.e["ocasion"]
        self.assertEqual(len(o["lista"]), R.OCASION_COCHES)
        for x in o["lista"]:
            self.assertLess(x["precio"], POR_NOMBRE[x["coche"]]["precio"] * 0.8)
        for tara in ("sed", "itv", "golpe", "ruedas", "ninguna"):
            m.e["ocasion"]["lista"].append({"id": tara, "coche": list(POR_NOMBRE)[0], "precio": 5000, "km": 90000, "tara": tara, "visto": False})
        campa = m._campa
        m.u = Muestra(True, 0, 0)
        with self.assertRaisesRegex(Aviso, campa["nombre"]):
            m.accion("ocasion", {"id": "sed"})
        parado(m, campa["x"], campa["z"])
        self.assertIsNone(next(x for x in m.vista()["mercado"]["ocasion"] if x["id"] == "sed")["tara"])
        m.accion("revisar", {"id": "sed"})
        self.assertIn("cascado", next(x for x in m.vista()["mercado"]["ocasion"] if x["id"] == "sed")["tara"])
        m.e["carnet"] = 4
        n = list(POR_NOMBRE)[0]
        m.accion("ocasion", {"id": "sed"})
        self.assertGreater(m.coste_taller(n), 0)
        c = m.e["garaje"][n]
        antes = c["deposito"]
        m._quemar(c, 1)
        self.assertAlmostEqual(antes - c["deposito"], R.CONSUMO * R.SED)
        m.e["libre"] = 1
        m.accion("reparar", {"coche": n})
        self.assertNotIn("tara", c)
        del m.e["garaje"][n]
        m.accion("ocasion", {"id": "itv"})
        self.assertEqual(m.e["multas"][0]["eur"], R.OCASION_ITV)

    def test_la_lista_cambia(self):
        m, s = situado()
        m.tick(s.paso(DT), DT)
        n = m.e["ocasion"]["n"]
        m.e["stats"]["km"] += R.OCASION_KM + 1
        m._t_mercado = -1e9
        m.tick(s.paso(DT), DT)
        self.assertEqual(m.e["ocasion"]["n"], n + 1)

    def test_seguro(self):
        m, s = situado()
        m.e["garaje"][MX5] = coche(dano=600.0)
        sin, grua = m.coste_taller(MX5), m.coste_grua(MX5)
        with self.assertRaisesRegex(Aviso, "averiado"):
            m.accion("seguro", {"coche": MX5, "tipo": "total"})
        m.e["garaje"][MX5]["dano"] = 0.0
        m.accion("seguro", {"coche": MX5, "tipo": "total"})
        m.e["garaje"][MX5]["dano"] = 600.0
        self.assertAlmostEqual(m.coste_taller(MX5), sin * 0.2, delta=1)
        self.assertLess(m.coste_grua(MX5), grua / 3)
        m.e["stats"]["km"] += R.SEGURO_KM + 1
        m._t_mercado = -1e9
        m._mercado(m.m)
        self.assertEqual((m.e["seguros"], m.coste_taller(MX5)), ({}, sin))

    def test_plazas_y_garajes(self):
        m, _ = situado(dinero=10**6)
        for n in list(POR_NOMBRE)[:R.PLAZAS]:
            m.e["garaje"][n] = coche()
        m.e["carnet"], m.e["libre"] = 4, 1
        nuevo = list(POR_NOMBRE)[10]
        with self.assertRaisesRegex(Aviso, "caben"):
            m.accion("comprar", {"coche": nuevo})
        m.e["libre"] = 0
        g = R.GARAJES[0]
        with self.assertRaisesRegex(Aviso, "Herschbroich"):
            m.accion("garaje", {"id": g["id"]})
        s = eifel().por_id[g["id"]]
        parado(m, s["x"], s["z"])
        m.accion("garaje", {"id": g["id"]})
        m.e["libre"] = 1
        m.accion("comprar", {"coche": nuevo})
        self.assertGreaterEqual(R.PLAZAS + sum(g["plazas"] for g in R.GARAJES), len(POR_NOMBRE))

    def test_graneros(self):
        l = graneros(eifel())
        self.assertEqual(len(l), len(R.GRANERO_COCHES))
        for g in l:
            self.assertIn(g["coche"], POR_NOMBRE)
            self.assertLess(math.dist(g["zona"], (g["x"], g["z"])), 270)
        m, s = situado(dinero=10**6)
        with self.assertRaises(Aviso):
            m.accion("ir_pista", {"n": 0})
        m.red.km = R.GRANERO_KM[1]
        m._t_mercado = -1e9
        m.tick(s.paso(DT), DT)
        self.assertEqual(m.e["graneros"]["pistas"], [0, 1])
        m.accion("ir_pista", {"n": 0})
        for g in l[:2]:
            parado(m, g["x"], g["z"])
        self.assertEqual(m.e["graneros"]["hallados"], {"0": "abandonado", "1": "abandonado"})
        json.dumps(m.vista())
        antes = m.e["dinero"]
        m.accion("chatarra", {"n": 1})
        self.assertGreater(m.e["dinero"], antes)
        with self.assertRaises(Aviso):
            m.accion("chatarra", {"n": 1})
        m.e["libre"] = 1
        m.accion("restaurar", {"n": 0})
        self.assertIn(l[0]["coche"], m.e["garaje"])
        self.assertLess(m.valor_venta(l[0]["coche"]), m.e["garaje"][l[0]["coche"]]["pagado"])


class TestPartidas(unittest.TestCase):
    def test_sin_el_fichero_de_carreteras(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "carrera.json").write_text(json.dumps(
                {"v": 1, "dinero": 5, "radares": [{"nudo": 900, "marcas": [1, 2, 3], "medalla": 1, "mejor": 90}]}))
            m = Motor(d)
            parado(m, 0, 0)
            self.assertEqual((m.vista()["radares"], m.e["dinero"]), ([], 5))

    def test_una_partida_de_la_0_3_sigue_igual(self):
        viejo = {"v": 1, "dinero": 777, "xp": 500, "carnet": 1, "historia": {"paso": "fin", "inicial": MX5, "consejos": ["mapa"]},
                 "garaje": {n: {"km": 5.0, "dano": 3.0, "pagado": 100, "ruedas": {"tipo": "turismo", "uso": 10}} for n in list(POR_NOMBRE)[:6]}}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "carrera.json").write_text(json.dumps(viejo))
            m = Motor(d)
            self.assertEqual((m.e["dinero"], m.plazas(), len(m.e["garaje"])), (777, 6, 6))
            m.guardar()
            m = Motor(d)
            self.assertEqual(m.plazas(), 6)
            parado(m, 0, 0, list(POR_NOMBRE)[0])
            m._apto()
            json.dumps(m.vista())
            m.accion("nueva", {})
            self.assertEqual((m.plazas(), m.e["puntos"]["n"]), (R.PLAZAS, R.PUNTOS))


if __name__ == "__main__":
    unittest.main()
