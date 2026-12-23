import json
import math
import tempfile
import unittest
from pathlib import Path

from test_vida import DT, mover, situado
from vida_eifel import capitulos as C
from vida_eifel import guion as G
from vida_eifel import reglas as R
from vida_eifel import temporadas as T
from vida_eifel.aviso import Aviso
from vida_eifel.coches import CATALOGO, POR_NOMBRE
from vida_eifel.motor import Motor
from vida_eifel.mundo import eifel
from vida_eifel.telemetria import Muestra

MX5 = "Mazda MX-5 NA"


def carrera(paso="1.1", dinero=200_000, carnet=0):
    """Partida situada en el mapa, con coche propio de rally y la historia en el paso pedido."""
    m, s = situado(dinero=dinero)
    m._desplegar = lambda *_: None
    m._t_patrullas = 1e9
    m._controles = lambda *_: None
    m.e["garaje"][MX5] = {"km": 0.0, "dano": 0.0, "pagado": 14000, "deposito": 45.0, "ruedas": {"tipo": "mixto", "uso": 0.0}}
    m.e["carnet"] = carnet
    m.e["historia"].update(paso="fin", inicial=MX5)
    m.e["historia"]["escenas"] = []
    m._empezar_paso(paso)
    return m, s


def cuidar(m):
    m.e["garaje"][MX5].update(deposito=45.0, dano=0.0)
    m.e["garaje"][MX5]["ruedas"]["uso"] = 0.0
    m.e["multas"] = []
    m.patrullas = []


def viajar(caso, m, s):
    cuidar(m)
    caso.assertTrue(mover(m, s, lambda: not m.activo, 40), m.eventos[-4:])


def correr(m, kmh, golpes=0):
    """Recorre el tramo en marcha desde la salida, a ritmo constante."""
    cuidar(m)
    pts, dt = m.rally["puntos"], 0.05
    for _ in range(60):
        m.tick(Muestra(True, *pts[0], 0, 0, coche=MX5), dt)
    for a, b in zip(pts, pts[1:]):
        n = max(1, round(math.dist(a, b) / (kmh / 3.6 * dt)))
        for i in range(1, n + 1):
            m.patrullas = []
            m.tick(Muestra(True, a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, 0, kmh, coche=MX5), dt)
            m.hud()


def dicho(m, texto):
    return any(texto in f for e in m.e["historia"]["escenas"] for _, f in e["lineas"])


def en(m, id):
    x = eifel().por_id[id]
    m.previa = None
    for _ in range(3):
        m.tick(Muestra(True, x["x"], x["z"], coche=MX5), DT)


class TestGuion(unittest.TestCase):
    def test_todo_apunta_a_algo(self):
        w = eifel()
        lugares = [x for p in C.PASOS if p["tipo"] == "viaje" for x in (p["de"], p["a"])]
        lugares += [x for c in G.CLIENTES.values() for v in c["viajes"] for x in (v["de"], v["a"])]
        self.assertLessEqual(set(lugares), set(w.por_id) | {"tramo"})
        self.assertEqual(len({p["id"] for p in C.PASOS}), len(C.PASOS))
        self.assertEqual(len(G.ANECDOTAS), len(w.tramos))
        self.assertLessEqual(set(G.RIVALES), set(R.RIVALES))
        for p in C.PASOS:
            self.assertTrue(p["titulo"] and p["objetivo"])
            self.assertTrue(p["tipo"] != "viaje" or p["encargo"] in R.ENCARGOS)

    def test_las_escenas_caben_en_pantalla(self):
        def listas(x):
            if isinstance(x, list) and x and all(isinstance(y, list) and len(y) == 2 and isinstance(y[1], str) for y in x):
                yield x
            elif isinstance(x, (list, tuple)):
                for y in x:
                    yield from listas(y)
            elif isinstance(x, dict):
                for y in x.values():
                    yield from listas(y)
        todas = list(listas([G.CAPITULOS, G.CLIENTES, G.COPA_FINAL, G.COPA_GANADA, G.COMPLETA]))
        self.assertGreater(len(todas), 60)
        for e in todas:
            self.assertLess(max(len(f) for _, f in e), 230, e)

    def test_clases_del_festival(self):
        for clave, (nombre, lista) in T.CLASES.items():
            n = [c["nombre"] for c in CATALOGO if T.Temporadas._vale_coche(c["nombre"], clave)]
            self.assertTrue(n, nombre)
            for x in lista:
                self.assertTrue(T.Temporadas._vale_coche(x, clave) and any(c == x or c.startswith((x + " ", x + "-")) for c in n), x)
        self.assertEqual(len(T.TROFEOS), 7)


class TestCapitulos(unittest.TestCase):
    def test_historia_entera(self):
        """De la carta al epílogo, conduciendo cada viaje y cada carrera."""
        m, s = carrera()
        h = m.e["historia"]
        cap = lambda: h["cap"]
        avanzar = lambda: mover(m, s, lambda: True)

        def paso(siguiente):
            avanzar()
            self.assertEqual(cap(), siguiente, m.eventos[-4:])

        def viaje(siguiente):
            m.accion("historia", {})
            self.assertTrue(m.activo["historia"])
            viajar(self, m, s)
            avanzar()
            self.assertEqual(cap(), siguiente, m.eventos[-4:])

        def pista(accion, datos, kmh):
            m.accion(accion, datos)
            u = m.u
            correr(m, kmh)
            m.previa = m.u = u              # el coche virtual sigue donde estaba

        # Capítulo 1
        self.assertTrue(dicho(m, "goteando"))
        m.accion("hablar", {})
        paso("1.2")
        with self.assertRaises(Aviso):
            m.accion("hablar", {})
        viaje("1.3")
        # Con un golpe hay que repetir el parabrisas; sin él, no.
        m.accion("historia", {})
        m.activo["golpes"] = 1
        viajar(self, m, s)
        avanzar()
        self.assertTrue(cap() == "1.3" and dicho(m, "mosaico. ¿Probamos"))
        viaje("1.4")
        with self.assertRaises(Aviso):
            m.accion("mejora", {"id": "cafetera"})
        dinero = m.e["dinero"]
        m.accion("aportar", {"euros": 500})
        avanzar()
        self.assertEqual(cap(), "1.4")
        m.accion("aportar", {"euros": 10_000})
        self.assertEqual(m.e["dinero"], dinero - R.DEUDA[0])
        paso("1.5")
        m.e["carnet"] = 1
        paso("2.1")
        self.assertTrue(dicho(m, "«Notas. L. y K.»"))

        # Capítulo 2
        viaje("2.2")
        self.assertEqual(h["testimonios"]["2.1"], 2)
        self.assertEqual(h["clientes"]["Hilde"]["estrellas"], 1)
        s.objetivo = None
        with self.assertRaisesRegex(Aviso, "taller"):
            m.accion("hablar", {})
        m.e["libre"] = 1
        m.accion("hablar", {})
        paso("2.3")
        self.assertEqual(len(m.vista()["historia"]["cuaderno"]), 27)
        tramos = [t for t in eifel().tramos if t["m"] < 2200][:3]
        for t in tramos[:2]:
            pista("rally", {"id": t["id"], "reconocer": True}, 60)
        self.assertTrue(dicho(m, "Derecha larga") and dicho(m, "dos segundos"))
        self.assertEqual(cap(), "2.4")
        viaje("2.5")
        pista("rally", {"id": tramos[0]["id"]}, 60)
        self.assertEqual(cap(), "3.0")

        # Capítulo 3
        m.e["stats"]["encargos"] += 2
        paso("3.1")
        m.e["carnet"] = 2
        paso("3.2")
        pista("rally", {"id": tramos[0]["id"]}, 50)
        self.assertIn("Krüger", [x[0] for x in m.e["rally"][tramos[0]["id"]]["tabla"]])
        self.assertEqual(cap(), "3.3")
        viaje("3.4")
        m.accion("aportar", {"euros": 20_000})
        paso("3.5")
        pista("rally", {"id": tramos[1]["id"]}, 25)
        self.assertEqual((cap(), h["intentos"]), ("3.5", 1))
        pista("rally", {"id": tramos[1]["id"]}, 110)
        self.assertEqual(cap(), "4.0")

        # Capítulo 4
        m.e["carnet"] = 3
        paso("4.1")
        viaje("4.2")
        m.accion("hablar", {})
        paso("4.3")
        t, z = m.tramo_accidente(), m.vista()["historia"]["zona"]
        self.assertLess(math.dist(t["puntos"][0], (z["x"], z["z"])), z["radio"])
        self.assertGreater(math.dist(t["puntos"][0], (z["x"], z["z"])), 200)
        m.accion("historia", {})
        self.assertEqual(m.guia["sitio"], "Zona del accidente")
        m.guia = None
        s.objetivo = tuple(t["puntos"][0])
        fin = s.red.cercano(*s.objetivo, radio=50)
        s.seguir = lambda _: None
        self.assertTrue(mover(m, s, lambda: cap() == "4.4", 60), (fin, m.eventos[-3:]))
        del s.seguir
        self.assertTrue(dicho(m, "poste torcido"))
        viaje("4.5")
        pista("historia", {}, 50)
        self.assertEqual(cap(), "5.1")
        self.assertTrue(dicho(m, "zanja"))

        # Capítulo 5
        viaje("5.2")
        m.e["dinero"] = 100_000
        m.accion("aportar", {"euros": 100_000})
        self.assertEqual(h["aportado"], sum(R.DEUDA))
        paso("5.3")
        pista("historia", {}, 25)
        self.assertEqual(cap(), "5.3")
        self.assertTrue(dicho(m, "Ya he esperado bastante"))
        pista("historia", {}, 110)
        self.assertEqual(cap(), "5.4")
        m.accion("hablar", {})
        paso("6.1")
        self.assertIn("tejado", h["mejoras"])
        m.accion("grabar_tramo", {})
        s.objetivo = None
        mover(m, s, lambda: m.grabando["m"] > 900, 3)
        m.accion("grabar_tramo", {})
        paso("fin")
        self.assertIsNone(m.hud()["mision"])
        self.assertTrue(m.vista()["temporada"]["abierta"])
        json.dumps(m.vista())

    def test_partida_de_la_03(self):
        """Una partida anterior conserva lo suyo y empieza el capítulo 1."""
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "carrera.json").write_text(json.dumps({"dinero": 5, "xp": 100, "garaje": {}, "historia": {
                "paso": "fin", "inicial": MX5, "consejos": ["rally"]}}))
            m = Motor(d)
            m._avanzar_historia()
            self.assertEqual((m.e["historia"]["cap"], m.e["historia"]["consejos"], m.e["dinero"]), ("1.1", ["rally"], 5))
            m.guardar()
            self.assertEqual(Motor(d).e["historia"]["cap"], "1.1")
            m.vista()

    def test_saltar_y_empezar_de_cero(self):
        m, _ = carrera()
        m.accion("saltar_capitulos", {})
        self.assertTrue(m.final)
        with self.assertRaises(Aviso):
            m.accion("saltar_capitulos", {})
        m.accion("nueva", {})
        self.assertEqual((m.e["historia"]["cap"], m.vista()["historia"]["cap"]), (None, None))

    def test_testigo_que_se_calla(self):
        m, s = carrera("2.1", carnet=1)
        m.accion("historia", {})
        while m.activo["fase"] == "recogida":
            mover(m, s, lambda: True)
        m.activo["sat"] = 70.0
        viajar(self, m, s)
        self.assertEqual(m.e["historia"]["testimonios"]["2.1"], 1)
        self.assertFalse(dicho(m, "huerto"))
        m.accion("repetir_viaje", {"paso": "2.1"})
        viajar(self, m, s)
        self.assertEqual(m.e["historia"]["testimonios"]["2.1"], 2)
        self.assertTrue(dicho(m, "huerto"))
        with self.assertRaises(Aviso):
            m.accion("repetir_viaje", {"paso": "2.1"})

    def test_cliente_fijo(self):
        m, s = carrera("2.3", carnet=1)
        with self.assertRaisesRegex(Aviso, "conoces"):
            m.accion("cliente", {"nombre": "Brandt"})
        m.accion("cliente", {"nombre": "Hilde"})
        viajar(self, m, s)
        self.assertTrue(dicho(m, "ciruela"))
        with self.assertRaisesRegex(Aviso, "otros encargos"):
            m.accion("cliente", {"nombre": "Hilde"})
        m.e["stats"]["encargos"] += R.CLIENTE_ESPERA
        m.e["historia"]["clientes"]["Hilde"].update(viajes=9)
        m.e["puntos"].update(n=0, retirado=True)
        with self.assertRaisesRegex(Aviso, "puntos"):
            m.accion("cliente", {"nombre": "Hilde"})
        m.e["puntos"].update(n=12, retirado=False)
        m.accion("cliente", {"nombre": "Hilde"})
        viajar(self, m, s)

    def test_sin_mapa_se_puede_terminar(self):
        """En un juego cuyo mapa no coincide, la historia usa lo ya conducido y los tramos propios."""
        m, _ = carrera("4.3", carnet=3)
        m.e["mapa"].update(ok=False, fallo=True)
        with self.assertRaisesRegex(Aviso, "Graba"):
            m.accion("historia", {})
        m.e["tramos"].append({"id": "p1", "nombre": "Mi tramo 1", "m": 900, "puntos": [[0, 0], [450, 0], [900, 0]]})
        m._tick_capitulos(m.m)
        m._avanzar_historia()
        self.assertEqual(m.e["historia"]["cap"], "4.4")
        json.dumps(m.vista())

    def test_final_sin_mapa(self):
        """Del tramo del accidente a la confesión, con un tramo propio y encargos por carreteras descubiertas."""
        m, _ = carrera("4.5", carnet=3)
        m.e["mapa"].update(ok=False, fallo=True)
        self.assertTrue(m.en_cualquier_sitio)
        m.e["tramos"].append({"id": "p1", "nombre": "Mi tramo 1", "m": 900, "puntos": [[k * 30, 0] for k in range(31)]})
        m.accion("historia", {})
        self.assertEqual(m.rally["id"], "p1")
        correr(m, 50)
        self.assertEqual(m.e["historia"]["cap"], "5.1")
        for x in range(0, 3000, 5):             # hace falta carretera descubierta para trazar el viaje
            m.red.registrar(x, 0, 0, 60)
        m.red.cortar()
        m.u = m.m = Muestra(True, 0, 0, coche=MX5)
        m.accion("historia", {})
        self.assertTrue(m.activo["historia"])
        m._completar()
        m._avanzar_historia()
        self.assertEqual(m.e["historia"]["cap"], "5.2")
        m.accion("aportar", {"euros": 100_000})
        m.accion("historia", {})
        correr(m, 120)
        m.accion("hablar", {})
        self.assertEqual(m.e["historia"]["cap"], "6.1")

    def test_partida_avanzada_de_la_03(self):
        """Con tramos ya reconocidos, el 2.3 no se atasca, y los premios de nivel no se repiten al recargar."""
        tramos = eifel().tramos
        for vistos in (5, len(tramos) - 1, len(tramos)):
            with tempfile.TemporaryDirectory() as d:
                (Path(d) / "carrera.json").write_text(json.dumps({
                    "dinero": 0, "xp": 100 * 10 ** 2, "garaje": {}, "mapa": {"ok": True, "fallo": False, "bien": 0, "total": 0},
                    "rally": {t["id"]: {"visto": True, "cortado": False, "mejor": None, "puesto": None, "veces": 0}
                              for t in tramos[:vistos]},
                    "historia": {"paso": "fin", "inicial": MX5, "consejos": []}}))
                m = Motor(d)
                m._avanzar_historia()
                premios = R.PREMIOS_NIVEL[5] + R.PREMIOS_NIVEL[10]
                self.assertEqual(m.e["dinero"], premios)
                m._empezar_paso("2.3")
                m = Motor(d)
                m._avanzar_historia()
                self.assertEqual(m.e["dinero"], premios)
                for t in tramos[vistos:vistos + 2]:
                    self.assertEqual(m.e["historia"]["cap"], "2.3")
                    m._ficha(t["id"])["visto"] = True
                    m._avanzar_historia()
                self.assertEqual(m.e["historia"]["cap"], "2.4")

    def test_sin_puntos(self):
        """Sin puntos no hay clientes fijos, pero la historia sigue."""
        m, _ = carrera("2.4", carnet=1)
        m.e["puntos"].update(n=0, retirado=True)
        with self.assertRaisesRegex(Aviso, "Sin puntos"):
            m.accion("cliente", {"nombre": "Hilde"})
        m.accion("historia", {})
        self.assertEqual(m.activo["nombre"], "Falk")

    def test_tramo_del_accidente(self):
        """Siempre hay uno con la curva a la izquierda, aunque el jugador vaya descartando."""
        for signo in (1, -1):
            m, _ = carrera("4.5", carnet=3)
            m.e["espejo_manual"] = int(signo < 0)
            for _ in range(5):
                t = m.tramo_accidente()
                self.assertTrue(any(-170 < g * signo < -85 for _, g in C.giros(tuple(map(tuple, t["puntos"])))))
                m.accion("tramo_cortado", {"id": t["id"]})

    def test_notas_de_lola(self):
        self.assertEqual(C.nota_de(-120), "izquierda cerrada, no cortes")
        self.assertEqual(C.nota_de(40), "derecha larga")
        # Hacia +x y luego hacia -z (arriba en el mapa): a la izquierda.
        self.assertLess(C.giros(((0, 0), (50, 0), (100, 0), (100, -50), (100, -100)))[0][1], 0)
        m, _ = carrera("2.5", carnet=1)
        t = m.tramo_accidente()
        m._ficha(t["id"])["visto"] = True
        m.accion("rally", {"id": t["id"]})
        m.rally["fase"] = "curso"
        notas = set()
        for i in range(len(t["puntos"]) - 1):
            m.rally["i"] = i
            notas.add(m._nota_rally(m.rally))
        self.assertTrue(any(n and "izquierda" in n for n in notas), notas)

    def test_mejoras(self):
        m, _ = carrera("2.3")
        antes = m._multiplicador(), m.coste_reparacion("Ferrari F40 LM", 500)
        for k in ("cafetera", "elevador"):
            m.accion("mejora", {"id": k})
        self.assertAlmostEqual(m._multiplicador(), antes[0] * 1.05)
        self.assertLess(m.coste_reparacion("Ferrari F40 LM", 500), antes[1])
        for k in ("cafetera", "tejado", "piscina"):
            with self.assertRaises(Aviso):
                m.accion("mejora", {"id": k})

    def test_premios_por_nivel(self):
        m, _ = carrera("fin")
        m.e["dinero"], m.e["xp"] = 0, 100 * 9 ** 2
        m._avanzar_historia()
        m._avanzar_historia()
        self.assertEqual(m.e["dinero"], R.PREMIOS_NIVEL[5] + R.PREMIOS_NIVEL[10])
        m.e["xp"] = 100 * 60 ** 2
        m._avanzar_historia()
        self.assertEqual(m.e["historia"]["premio"], 60)
        self.assertEqual(m.e["dinero"], sum(R.PREMIOS_NIVEL.values()) + 1_000_000)
        self.assertEqual(m.vista()["temporada"]["premio"], {"nivel": 70, "eur": 1_000_000})


class TestTemporadas(unittest.TestCase):
    def jugar(self, m, cual, kmh=130):
        while m.e["temporada"][cual]:
            c = m.e["temporada"][cual]
            i = c["i"]
            m.accion("competir", {"cual": cual})
            reconocer = m.rally["reconocer"]
            correr(m, kmh)
            self.assertIsNone(m.rally)
            self.assertEqual(c["i"], i if reconocer else i + 1, m.eventos[-3:])

    def test_asfaltados(self):
        w = eifel()
        for t in T.tramos_asfaltados(w):
            self.assertGreater(t["m"], 1500)
            self.assertLessEqual(max(math.dist(a, b) for a, b in zip(t["puntos"], t["puntos"][1:])), 31)

    def test_temporada_y_trofeo(self):
        m, _ = carrera("3.0", carnet=4)
        with self.assertRaisesRegex(Aviso, "terminar la historia"):
            m.accion("temporada", {})
        m._empezar_paso("fin")
        with self.assertRaisesRegex(Aviso, "Gana antes"):
            m.accion("trofeo", {"coche": T.TROFEOS[0]})
        m.accion("temporada", {})
        self.assertTrue(dicho(m, "merienda"))
        self.assertEqual([p["tierra"] for p in m.e["temporada"]["liga"]["pruebas"]], list(T.LIGA))
        json.dumps(m.vista())
        antes = m.e["dinero"]
        self.jugar(m, "liga")
        e = m.e["temporada"]
        self.assertEqual((e["n"], e["cupones"], e["estacion"], e["palmares"]), (2, 1, 1, {"liga": 1}))
        self.assertGreater(m.e["dinero"], antes + R.TEMPORADA_PREMIO)
        self.assertGreater(m.e["historia"]["rivales"]["Weber"]["tu"], 0)
        m.e.update(dinero=10_000_000, libre=1)
        coche = max(T.TROFEOS, key=lambda c: POR_NOMBRE[c]["precio"])
        m.accion("trofeo", {"coche": coche})
        self.assertEqual(m.e["dinero"], 10_000_000 - round(POR_NOMBRE[coche]["precio"] * R.TROFEO_PRECIO))
        self.assertIn(coche, m.e["garaje"])

    def test_perder_no_sube_de_temporada(self):
        m, _ = carrera("fin")
        m.accion("temporada", {})
        self.jugar(m, "liga", 20)
        self.assertEqual((m.e["temporada"]["n"], m.e["temporada"]["cupones"]), (1, 0))

    def test_copa_del_eifel(self):
        m, _ = carrera("fin", carnet=3)
        m.e["temporada"]["n"] = 8
        with self.assertRaisesRegex(Aviso, "Pro"):
            m.accion("temporada", {})
        m.e["carnet"] = 4
        m.accion("temporada", {})
        self.assertEqual(len(m.e["temporada"]["liga"]["rivales"]), 7)
        self.jugar(m, "liga")
        self.assertTrue(m.vista()["temporada"]["eifel"])
        self.assertTrue(dicho(m, "No corté"))
        m.accion("temporada", {})       # después sigue habiendo temporadas

    def test_festival(self):
        m, _ = carrera("fin")
        with self.assertRaises(Aviso):
            m.accion("copa", {"clave": "mx5"})
        m.accion("copa", {"clave": "barro"})
        self.jugar(m, "copa")
        self.assertEqual(m.e["temporada"]["palmares"], {"barro": 1})
        m.e["temporada"]["estacion"] = 2
        m.accion("copa", {"clave": "italia"})
        with self.assertRaisesRegex(Aviso, "italianos"):
            m.accion("competir", {"cual": "copa"})
        m.accion("retirarse", {"cual": "copa"})
        self.assertIsNone(m.e["temporada"]["copa"])

    def test_cambiar_prueba_y_solo_asfalto(self):
        m, _ = carrera("fin")
        m.accion("solo_asfalto", {})
        m.accion("temporada", {})
        c = m.e["temporada"]["liga"]
        self.assertFalse(any(p["tierra"] for p in c["pruebas"]))
        antes = c["pruebas"][0]["id"]
        m.accion("cambiar_prueba", {"cual": "liga"})
        self.assertNotEqual(c["pruebas"][0]["id"], antes)
        # Aunque se descarten todos los caminos, siempre queda dónde correr.
        for _ in range(12):
            m.accion("cambiar_prueba", {"cual": "liga"})

    def test_liga_a_medias(self):
        """Se guarda y se recarga entre pruebas, y un camino cortado se cambia sin perder los puntos."""
        m, _ = carrera("fin")
        m.accion("temporada", {})
        m.accion("competir", {"cual": "liga"})
        correr(m, 130)
        with tempfile.TemporaryDirectory() as d:
            m.carpeta = Path(d)
            m.guardar()
            n = Motor(d, semilla=2)
        self.assertEqual(n.e["temporada"], m.e["temporada"])
        n._controles = lambda *_: None
        n.tick(m.u, DT)
        c = n.e["temporada"]["liga"]
        puntos, corrida, corta = dict(c["puntos"]), dict(c["pruebas"][0]), c["pruebas"][1]["id"]
        n.accion("competir", {"cual": "liga"})
        n.accion("tramo_cortado", {"id": corta})        # en plena prueba
        self.assertIsNone(n.rally)
        self.assertNotIn(corta, [p["id"] for p in c["pruebas"][1:]])
        self.assertEqual((c["puntos"], c["pruebas"][0], c["i"]), (puntos, corrida, 1))
        self.jugar(n, "liga")
        self.assertEqual(n.e["temporada"]["n"], 2)

    def test_sin_mapa(self):
        m, _ = carrera("fin")
        m.e["mapa"]["ok"] = False
        with self.assertRaisesRegex(Aviso, "graba"):
            m.accion("temporada", {})
        m.e["tramos"].append({"id": "p1", "nombre": "Mi tramo 1", "m": 900, "puntos": [[k * 30, 0] for k in range(31)]})
        m.accion("temporada", {})
        json.dumps(m.vista())

    def test_coleccion_completa(self):
        m, _ = carrera("fin")
        for c in CATALOGO:
            m.e["garaje"].setdefault(c["nombre"], dict(m.e["garaje"][MX5]))
        m._avanzar_historia()
        self.assertTrue(dicho(m, "dónde aparco"))
        self.assertEqual(m.vista()["temporada"]["coleccion"], len(CATALOGO))
