import json
import math
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from vida_eifel import instalador, puente, servidor
from vida_eifel import reglas as R
from vida_eifel.aviso import Aviso
from vida_eifel.carreteras import Red
from vida_eifel.coches import CATALOGO, identificar
from vida_eifel.estructuras import Estatica, Fisica, Graficos
from vida_eifel.motor import Motor
from vida_eifel.mundo import eifel
from vida_eifel.telemetria import Conversor, FuenteEifel, FuenteSimulada, Muestra

DT = 0.1
GOLF = "Volkswagen Golf 8 GTI"


def explorado(minutos=25, semilla=1):
    m, s = Motor(semilla=semilla), FuenteSimulada(semilla=semilla)
    for _ in range(int(minutos * 60 / DT)):
        m.tick(s.paso(DT), DT)
    return m, s


class Pista:
    """Recta en +x para probar comportamientos concretos."""
    def __init__(self, motor, coche=GOLF):
        self.m, self.x, self.v, self.dano, self.coche, self.comb = motor, 0.0, 0.0, 0.0, coche, 50.0

    def paso(self, v, freno=0.0, g=0.0, dt=0.05):
        self.v = v
        self.x += v / 3.6 * dt
        self.m.tick(Muestra(True, self.x, 0, 0, v, g, 0, 0, freno, self.comb, self.dano, self.coche), dt)


class TestTelemetria(unittest.TestCase):
    def paginas(self):
        p, g, s = Fisica(), Graficos(), Estatica()
        p.packetId, p.speedKmh, g.status, g.car_model = 1, 72.0, 2, b"Golf 8 GTI"
        for r in range(4):
            p.tyreContactNormal[r][1] = 1.0
            p.tyreContactPoint[r][:] = [10.0, 300.0, 20.0]
        return p, g, s

    def test_posicion_por_identificador_y_reserva(self):
        p, g, s = self.paginas()
        m = Conversor().convertir(p, g, s, 0.0)
        self.assertEqual((m.x, m.z, m.alt, m.vivo), (10.0, 20.0, 300.0, True))
        g.player_car_id[0] = 77
        g.car_ids[3][0] = 77
        g.car_coordinates[3][:] = [1.0, 2.0, 3.0]
        g.car_coordinates[0][:] = [9.0, 9.0, 9.0]   # otro coche: no debe confundirse
        m = Conversor().convertir(p, g, s, 0.0)
        self.assertEqual((m.x, m.z), (1.0, 3.0))

    def test_eje_vertical_z(self):
        p, g, s = self.paginas()
        for r in range(4):
            p.tyreContactNormal[r][:] = [0.0, 0.0, 1.0]
        m = Conversor().convertir(p, g, s, 0.0)
        self.assertEqual((m.x, m.z, m.alt), (10.0, 300.0, 20.0))

    def test_datos_congelados_y_pausa_no_cuentan(self):
        p, g, s = self.paginas()
        c = Conversor()
        self.assertTrue(c.convertir(p, g, s, 0.0).vivo)
        self.assertFalse(c.convertir(p, g, s, 5.0).vivo)
        p.packetId, g.status = 2, 3
        self.assertFalse(c.convertir(p, g, s, 5.1).vivo)


class TestRed(unittest.TestCase):
    def test_descubre_una_sola_vez(self):
        r = Red()
        ida = sum(r.registrar(x, 0, 0, 80) for x in range(0, 2000, 5))
        r.cortar()
        vuelta = sum(r.registrar(x, 0, 0, 80) for x in range(0, 2000, 5))
        self.assertAlmostEqual(ida, 1980, delta=25)
        self.assertEqual(vuelta, 0)

    def test_puente_no_se_une(self):
        r = Red()
        for x in range(-200, 201, 5):
            r.registrar(x, 0, 0, 50)
        r.cortar()
        for z in range(-200, 201, 5):
            r.registrar(0, z, 10, 50)
        self.assertEqual(r.ruta(r.cercano(-200, 0, 0), r.cercano(0, 200, 10)), [])

    def test_guardar_cargar_y_recuperar_copia(self):
        r = Red()
        for x in range(0, 500, 5):
            r.registrar(x, 0, 0, 80)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "c.json"
            r.guardar(f)
            r.guardar(f)
            f.write_text("{roto")
            c = Red.cargar(f)
        self.assertEqual((c.nudos, c.aristas, c.km), (r.nudos, r.aristas, round(r.km, 3)))


class TestCoches(unittest.TestCase):
    def test_nombres_parecidos(self):
        for crudo, bien in [("ks_volkswagen_golf_8_gti", GOLF), ("vw_golf_gti_mk1", "Volkswagen Golf GTI Mk1"),
                            ("Porsche 992 GT3 Cup", "Porsche 911 GT3 Cup (992)"), ("Mazda MX-5 NA", "Mazda MX-5 NA"),
                            ("Audi R8 LMS GT3", "Audi R8 LMS GT3 Evo II"), ("Mi Mod Raro", "Mi Mod Raro")]:
            self.assertEqual(identificar(crudo), bien)
        for c in CATALOGO:
            self.assertEqual(identificar(c["nombre"].lower()), c["nombre"])


class TestCarrera(unittest.TestCase):
    def test_partida_completa(self):
        """Explorar, recibir ofertas, aceptar, recoger, entregar y cobrar."""
        m, s = explorado()
        self.assertGreater(m.red.km, R.KM_PARA_ENCARGOS)
        self.assertTrue(m.ofertas)
        self.assertTrue(m.e["radares"])
        m.accion("aceptar", {"id": m.ofertas[0]["id"]})
        fases = set()
        for _ in range(int(3600 / DT)):
            if not m.activo:
                break
            fases.add(m.activo["fase"])
            s.objetivo = m.red.nudos[m._objetivo()][:2]
            m.tick(s.paso(DT), DT)
            m.vista()
        self.assertEqual(fases, {"recogida", "entrega"})
        self.assertEqual(m.e["stats"]["encargos"], 1, m.eventos[-3:])
        self.assertGreater(m.e["historial"][0]["eur"], 0)

    def activo(self, tipo="fragil"):
        m = Motor()
        p = Pista(m)
        for _ in range(1500):
            p.paso(80)
        fin = m.red.cercano(p.x, 0, 0)
        m.ofertas = [{"id": 9, "tipo": tipo, "nombre": "X", "texto": "x", "origen": fin, "destino": 0, "km": 1.0,
                      "a_recogida": 0, "pago": 100, "limite": 60, "base": False}]
        m.accion("aceptar", {"id": 9})
        for _ in range(40):
            p.paso(0)
        self.assertEqual(m.activo["fase"], "entrega")
        return m, p

    def test_brusquedad_y_golpe_bajan_satisfaccion(self):
        m, p = self.activo()
        for _ in range(20):
            p.paso(50)
        self.assertEqual(m.activo["sat"], 100)
        for _ in range(20):
            p.paso(50, g=0.9)
        con_g = m.activo["sat"]
        self.assertLess(con_g, 100)
        p.dano += 50
        p.paso(50)
        self.assertLess(m.activo["sat"], con_g - 10)

    def test_teletransporte_y_cambio_de_coche_cancelan(self):
        m, p = self.activo()
        p.x -= 1000
        p.paso(50)
        self.assertIsNone(m.activo)
        m, p = self.activo()
        p.coche = "Toyota GR86"
        p.paso(50)
        self.assertIsNone(m.activo)

    def test_pausa_no_cuenta_tiempo(self):
        m, p = self.activo()
        p.paso(50)
        t = m.activo["t"]
        for _ in range(100):
            m.tick(Muestra(vivo=False, coche=GOLF), 0.1)
        self.assertEqual(m.activo["t"], t)

    def test_guia_derecha_izquierda(self):
        m = Motor()
        m.m = m.u = Muestra(True, 0, 0)
        m.rumbo = (0.0, -1.0)                       # hacia arriba del mapa
        m.red._nuevo(100, 0, 0)
        m._fijar_guia(nudo=0, base=False)
        self.assertEqual(m._guia()[1], 90)
        m.hacer_espejo()
        self.assertEqual(m._guia()[1], -90)

    def test_detecta_mapa_en_espejo(self):
        for signo in (1, -1):
            m = Motor()
            for i in range(400):
                a = i * 0.02
                m.tick(Muestra(True, 100 * math.cos(a), signo * 100 * math.sin(a), 0, 70, volante=0.3, coche=GOLF), 0.1)
            self.assertEqual(m.signo, signo)


class TestEconomia(unittest.TestCase):
    def test_compra_dano_taller_venta(self):
        m = Motor()
        p = Pista(m, "Mazda MX-5 NA")
        with self.assertRaises(Aviso):
            m.accion("comprar", {"coche": "Mazda MX-5 NA"})
        m.e.update(dinero=20000, libre=1)
        m.accion("comprar", {"coche": "Mazda MX-5 NA"})
        self.assertEqual(m.e["dinero"], 6000)
        p.paso(50)
        p.paso(50)
        p.dano = 200
        p.paso(50)
        self.assertEqual(m.e["garaje"]["Mazda MX-5 NA"]["dano"], 200)
        m.accion("reparar", {"coche": "Mazda MX-5 NA"})
        self.assertLess(m.e["dinero"], 6000)
        m.accion("vender", {"coche": "Mazda MX-5 NA"})
        self.assertLess(m.e["dinero"], 20000)

    def test_alquiler_paga_franquicia_una_vez(self):
        m = Motor()
        p = Pista(m)
        p.paso(50)
        p.paso(50)
        p.dano = 100
        p.paso(50)
        for _ in range(10):
            p.paso(0)
        self.assertEqual(sum("Franquicia" in h["por"] for h in m.e["historial"]), 1)

    def test_repostar_no_da_dinero(self):
        m = Motor()
        p = Pista(m)
        for c in (50, 49.5, 49, 48.5, 47.9, 60):
            p.comb = c
            p.paso(50)
        self.assertEqual(m.e["dinero"], R.DINERO_INICIAL - round(2.1 * R.PRECIO_LITRO))

    def test_carnet_bloquea_coche(self):
        m = Motor()
        m.e["dinero"] = 10**8
        with self.assertRaises(Aviso):
            m.accion("comprar", {"coche": "Ferrari F2004"})

    def test_guardado(self):
        with tempfile.TemporaryDirectory() as d:
            m = Motor(d)
            m.cobrar(123, "x")
            m.guardar()
            self.assertEqual(Motor(d).e, m.e)


class TestCarnets(unittest.TestCase):
    def rampa(self, p, a, b, seg, freno=0.0):
        n = int(seg / 0.05)
        for i in range(1, n + 1):
            p.paso(a + (b - a) * i / n, freno)

    def test_carnet_b(self):
        m = Motor()
        p = Pista(m)
        p.paso(30)
        m.accion("prueba", {"id": "b1"})
        for _ in range(int(3100 / (72 / 3.6) / 0.05)):
            p.paso(72)
        self.assertEqual(m.e["pruebas"]["b1"]["medalla"], 3)
        m.accion("prueba", {"id": "b2"})
        for _ in range(640):
            p.paso(51.5)
        self.assertEqual(m.e["pruebas"]["b2"]["medalla"], 2)
        m.accion("prueba", {"id": "b3"})
        self.rampa(p, 51, 90, 5)
        self.rampa(p, 90, 0, 2.7, freno=1.0)       # unos 27 m desde 80
        self.assertAlmostEqual(m.e["pruebas"]["b3"]["valor"], 26.7, delta=2)
        self.assertEqual(m.e["carnet"], 1)

    def test_aceleracion_y_golpe(self):
        m = Motor()
        m.e["carnet"] = 1
        p = Pista(m)
        p.paso(0)
        m.accion("prueba", {"id": "a1"})
        p.paso(0)
        self.rampa(p, 0, 101, 7)
        self.assertAlmostEqual(m.e["pruebas"]["a1"]["valor"], 7, delta=0.2)
        m.accion("prueba", {"id": "a3"})
        p.paso(100)
        p.dano = 30
        p.paso(100)
        self.assertIsNone(m.prueba)
        self.assertNotIn("a3", m.e["pruebas"])

    def test_prueba_fuera_de_nivel(self):
        m = Motor()
        Pista(m).paso(10)
        with self.assertRaises(Aviso):
            m.accion("prueba", {"id": "p1"})


def situado(coche="Mazda MX-5 NA", desde="g_motor_milk", dinero=50000):
    """Partida con el mapa ya reconocido y un coche virtual en sus carreteras."""
    m, s = Motor(semilla=2), FuenteEifel(coche, desde=desde)
    m.e["mapa"]["ok"] = True
    m.e["dinero"] = dinero
    m.r.random = lambda: 0.9
    m.tick(s.paso(DT), DT)
    return m, s


def mover(m, s, hasta, minutos=40):
    for _ in range(int(minutos * 60 / DT)):
        s.seguir(m)
        m.tick(s.paso(DT), DT)
        m.hud()
        if hasta():
            return True
    return False


class TestMundo(unittest.TestCase):
    def test_datos_coherentes(self):
        w = eifel()
        self.assertGreater(len(w.tramos), 15)
        self.assertEqual(len({t["id"] for t in w.tramos}), len(w.tramos))
        for t in w.tramos:
            self.assertLess(max(math.dist(a, b) for a, b in zip(t["puntos"], t["puntos"][1:])), 60)
        for s in w.sitios:
            self.assertIsNotNone(s["nudo"], s["id"])
        for c in CATALOGO:
            self.assertTrue(w.vende(c["nombre"]))
        for t in ("taller", "ruedas", "compra", "gasolinera"):
            self.assertTrue(w.mas_cerca(0, 0, t))

    def test_el_mapa_se_valida_conduciendo(self):
        m, s = Motor(), FuenteEifel()
        self.assertTrue(mover(m, s, lambda: m.e["mapa"]["ok"], 5))
        m, s = Motor(), FuenteSimulada()            # carreteras que no existen en el mapa
        for _ in range(9000):
            m.tick(s.paso(DT), DT)
        self.assertEqual((m.e["mapa"]["ok"], m.en_cualquier_sitio), (False, True))

    def test_encargo_entre_lugares(self):
        m, s = situado()
        mover(m, s, lambda: m.ofertas, 2)
        self.assertIn("De ", m.ofertas[0]["lugares"])
        m.accion("aceptar", {"id": m.ofertas[0]["id"]})
        self.assertTrue(mover(m, s, lambda: not m.activo), m.eventos)
        self.assertEqual(m.e["stats"]["encargos"], 1, m.eventos)


class TestTaller(unittest.TestCase):
    def test_comprar_solo_en_su_concesionario(self):
        m, s = situado("Hyundai i30 N Hatchback")
        with self.assertRaisesRegex(Aviso, "Hyundai N Lounge"):
            m.accion("comprar", {"coche": "Hyundai i30 N Hatchback"})
        m.accion("ir", {"id": "z_poi_hyundain"})
        self.assertTrue(mover(m, s, lambda: not m.guia))
        for _ in range(100):
            s.v = 0
            s.objetivo, s.ruta, s.j = (0, 0), [], None
            m.tick(s.paso(DT), DT)
        m.accion("comprar", {"coche": "Hyundai i30 N Hatchback"})
        self.assertIn("Hyundai i30 N Hatchback", m.e["garaje"])

    def test_ruedas_se_gastan_y_se_cambian(self):
        m = Motor()
        m.e.update(dinero=60000, libre=1)
        m.accion("comprar", {"coche": GOLF})
        p, r = Pista(m), lambda: m.e["garaje"][GOLF]["ruedas"]
        for _ in range(2000):
            p.paso(100)
        suave = r()["uso"]
        self.assertAlmostEqual(suave, 100 * 2.78 / 110, delta=0.1)
        for _ in range(2000):
            p.paso(100, g=1.0)
        self.assertGreater(r()["uso"] - suave, suave * 3)
        r()["uso"] = 99.99
        for _ in range(100):
            p.paso(100)
        m.ofertas = [{"id": 1}]
        with self.assertRaisesRegex(Aviso, "ruedas"):
            m.accion("aceptar", {"id": 1})
        antes = m.e["dinero"]
        m.accion("ruedas", {"coche": GOLF, "tipo": "mixto"})
        self.assertEqual(r(), {"tipo": "mixto", "uso": 0.0})
        self.assertLess(m.e["dinero"], antes)

    def test_taller_exige_estar_alli_y_la_grua_no(self):
        m, s = situado()
        m.e["garaje"]["Mazda MX-5 NA"] = {"km": 0, "dano": 90, "pagado": 14000, "ruedas": {"tipo": "turismo", "uso": 85}}
        m.tick(s.paso(DT), DT)
        s.i = eifel().por_id["z_mp_wirft"]["nudo"]
        m.u = m.m = Muestra(True, -4048, 2008, 0, 0, coche="Mazda MX-5 NA")
        with self.assertRaisesRegex(Aviso, "taller"):
            m.accion("reparar", {"coche": "Mazda MX-5 NA"})
        m.accion("grua", {})
        c = m.e["garaje"]["Mazda MX-5 NA"]
        self.assertEqual((c["dano"], c["ruedas"]["uso"]), (0, 0))

    def test_partida_antigua(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "carrera.json").write_text(json.dumps(
                {"v": 1, "dinero": 7, "garaje": {GOLF: {"km": 5, "dano": 0, "pagado": 38000}}}))
            m = Motor(d)
            m.vista()
            self.assertEqual((m.e["dinero"], m.e["garaje"][GOLF]["ruedas"]["uso"]), (7, 0))


class TestTrafico(unittest.TestCase):
    def cruzar(self, x, z, kmh, m, largo=400):
        """Pasa en línea recta por un punto."""
        for i in range(int(largo * 2 / (kmh / 3.6 * 0.05))):
            m.tick(Muestra(True, x - largo + i * kmh / 3.6 * 0.05, z, 0, kmh, coche=GOLF), 0.05)

    def test_radar_fijo_multa_solo_si_corres(self):
        c = eifel().camaras[0]
        for kmh, multas in ((52, 0), (95, 1)):
            m, _ = situado(GOLF)
            m._t_patrullas = 1e9
            m._teletransporte()
            m._t_patrullas = 1e9
            self.cruzar(c["x"], c["z"], kmh, m)
            self.assertEqual(len(m.e["multas"]), multas, m.eventos)
        self.assertEqual(m.e["multas"][0]["eur"], 600)
        with self.assertRaisesRegex(Aviso, "multas"):
            m.accion("comprar", {"coche": GOLF})
        m.accion("pagar", {})
        self.assertEqual((m.e["multas"], m.e["dinero"]), ([], 49400))

    def test_embargo(self):
        m, s = situado()
        m.multar(100, "x")
        m.e["stats"]["km"] += R.EMBARGO_KM + 1
        m.tick(s.paso(DT), DT)
        m.tick(s.paso(DT), DT)
        self.assertEqual((m.e["multas"], m.e["historial"][0]["eur"]), ([], -150))

    def patrulla(self, para):
        m, s = situado()
        mover(m, s, lambda: s.v > 60, 1)
        nudos = eifel().red
        lejos, _ = nudos.distancias(s.j, 450)
        ruta = next(r for r in (nudos.ruta(s.j, n) for n, d in lejos.items() if d > 350)
                    if s.i not in r and math.dist(nudos.nudos[r[-1]][:2], nudos.nudos[r[0]][:2]) > 280)
        x, z = nudos.nudos[ruta[-1]][:2]
        m.patrullas = [{"x": x, "z": z, "nudo": ruta[-1], "limite": 100, "tipo": "control", "hecho": False}]
        m._t_patrullas = 1e9
        s.ruta, s.objetivo, s._meta = ruta[1:], None, None
        vio = False
        for _ in range(900):
            if para:
                s.seguir(m)
            m.tick(s.paso(DT), DT)
            vio |= bool(m.control)
        self.assertTrue(vio)
        return m

    def test_control_parando(self):
        m = self.patrulla(True)
        self.assertFalse(m.e["multas"])
        self.assertTrue(any("en regla" in e["texto"] for e in m.eventos), m.eventos)

    def test_control_saltado(self):
        m = self.patrulla(False)
        self.assertTrue(m.busca or any("despistado" in e["texto"] for e in m.eventos) or m.e["multas"], m.eventos)
        self.assertTrue(any("persiguen" in e["texto"] for e in m.eventos), m.eventos)

    def test_patrullas_cambian_de_sitio(self):
        m, s = situado()
        m.r.random = lambda: 0.1
        m.tick(s.paso(DT), DT)
        m.tick(s.paso(DT), DT)
        uno = [p["nudo"] for p in m.patrullas]
        self.assertEqual(len(uno), R.PATRULLAS)
        m._reloj += R.PATRULLAS_S * 1.5
        m.control = None
        m.tick(s.paso(DT), DT)
        self.assertNotEqual(uno, [p["nudo"] for p in m.patrullas])


class TestRally(unittest.TestCase):
    COCHE = "Mazda MX-5 NA"

    def recorrer(self, m, pts, kmh, desvio=0):
        dt, x, z = 0.05, *pts[0]
        for _ in range(60):
            m.tick(Muestra(True, x, z, 0, 0, coche=self.COCHE), dt)
        for a, b in zip(pts, pts[1:]):
            n = max(1, round(math.dist(a, b) / (kmh / 3.6 * dt)))
            for i in range(1, n + 1):
                m.tick(Muestra(True, a[0] + (b[0] - a[0]) * i / n + desvio, a[1] + (b[1] - a[1]) * i / n, 0, kmh, coche=self.COCHE), dt)
                m.hud()

    def test_reconocer_y_correr(self):
        m, _ = situado()
        t = eifel().tramos[0]
        with self.assertRaisesRegex(Aviso, "reconocer"):
            m.accion("rally", {"id": t["id"]})
        m._t_patrullas = 1e9
        m._teletransporte()
        m._t_patrullas = 1e9
        m.u = Muestra(True, *t["puntos"][0], coche=self.COCHE)
        m.accion("rally", {"id": t["id"], "reconocer": True})
        self.recorrer(m, t["puntos"], 50)
        self.assertTrue(m.e["rally"][t["id"]]["visto"], m.eventos)
        with self.assertRaisesRegex(Aviso, "propio"):
            m.accion("rally", {"id": t["id"]})
        m.e["garaje"][self.COCHE] = {"km": 0, "dano": 0, "pagado": 14000, "ruedas": {"tipo": "turismo", "uso": 0}}
        with self.assertRaisesRegex(Aviso, "mixtos"):
            m.accion("rally", {"id": t["id"]})
        m.e["garaje"][self.COCHE]["ruedas"]["tipo"] = "mixto"
        m.accion("rally", {"id": t["id"]})
        self.recorrer(m, t["puntos"][::-1], 90)
        f = m.e["rally"][t["id"]]
        self.assertEqual((f["puesto"], len(f["tabla"])), (1, 6), m.eventos)
        self.assertGreater(m.e["historial"][0]["eur"], 500)
        self.assertGreater(m.e["garaje"][self.COCHE]["ruedas"]["uso"], 0)
        # salirse del camino descalifica
        m.u = Muestra(True, *t["puntos"][0], coche=self.COCHE)
        m.accion("rally", {"id": t["id"]})
        self.recorrer(m, t["puntos"][:2], 50)
        self.recorrer(m, [[p[0] + 200, p[1]] for p in t["puntos"]], 50)
        self.assertIsNone(m.rally)
        self.assertEqual(f["veces"], 1)
        json.dumps(m.vista())

    def test_tramo_propio_y_cortado(self):
        m, s = situado()
        m.accion("grabar_tramo", {})
        mover(m, s, lambda: m.grabando["m"] > 900, 3)
        m.accion("grabar_tramo", {})
        self.assertEqual([t["id"] for t in m.e["tramos"]], ["p1"])
        antes = len(m._vista_rally())
        m.accion("tramo_cortado", {"id": eifel().tramos[0]["id"]})
        m.accion("borrar_tramo", {"id": "p1"})
        self.assertEqual(len(m._vista_rally()), antes - 2)


class TestHistoria(unittest.TestCase):
    COCHE = R.INICIALES[0]["nombre"]

    def test_los_iniciales_son_los_mas_baratos(self):
        nombres = [c["nombre"] for c in sorted(CATALOGO, key=lambda c: c["precio"])[:4]]
        self.assertEqual({c["nombre"] for c in R.INICIALES}, set(nombres))

    def test_empezar(self):
        m = Motor()
        with self.assertRaises(Aviso):
            m.accion("empezar", {"coche": "Ferrari F40"})
        with self.assertRaises(Aviso):
            m.accion("saltar_historia", {})
        m.accion("empezar", {"coche": self.COCHE, "dificultad": "duro"})
        self.assertEqual((m.e["historia"]["paso"], m.e["dificultad"], list(m.e["garaje"])), ("volante", "duro", [self.COCHE]))
        with self.assertRaisesRegex(Aviso, "regalo"):
            m.accion("vender", {"coche": self.COCHE})
        m.accion("otro_coche", {})
        self.assertEqual((m.e["historia"]["paso"], m.e["garaje"]), ("bienvenida", {}))
        with self.assertRaises(Aviso):
            m.accion("empezar", {"coche": self.COCHE, "dificultad": "imposible"})
        self.assertEqual(m.e["garaje"], {})

    def test_mision_completa(self):
        """La presentación entera, conduciendo un coche virtual por el mapa real."""
        m, s = Motor(semilla=2), FuenteEifel(self.COCHE)
        m._desplegar = lambda *_: None
        m.accion("empezar", {"coche": self.COCHE})
        paso = lambda: m.e["historia"]["paso"]
        self.assertTrue(mover(m, s, lambda: paso() == "encargo", 5), paso())
        mover(m, s, lambda: m.ofertas, 2)
        m.accion("aceptar", {"id": m.ofertas[0]["id"]})
        self.assertTrue(mover(m, s, lambda: paso() == "ruedas"), m.eventos)
        m.accion("ir", {"servicio": "ruedas"})
        self.assertTrue(mover(m, s, lambda: not m.guia))
        m.accion("libre", {})
        m.accion("ruedas", {"coche": self.COCHE, "tipo": "turismo"})
        m.accion("libre", {})
        self.assertEqual(paso(), "radar")
        s.v_obj = 45
        s.j = s.j if s.j is not None else next(iter(s.red.aristas[s.i]))
        m.accion("ir", {"servicio": "radar"})
        self.assertTrue(mover(m, s, lambda: paso() == "carnet"), (paso(), m.eventos))
        m._fin_prueba(next(p for p in R.PRUEBAS if p["id"] == "b2"), 1.5)
        mover(m, s, lambda: paso() == "tierra", 1)
        m._ficha(eifel().tramos[0]["id"])["visto"] = True
        mover(m, s, lambda: paso() == "fin", 1)
        self.assertEqual(paso(), "fin")
        self.assertIn("tuyo", m.hud()["escenas"][0]["lineas"][0][1])
        self.assertEqual(m.hud()["mision"]["id"], "1.1")
        json.dumps(m.vista())

    def test_sin_mapa_no_se_atasca(self):
        m = Motor()
        m.accion("empezar", {"coche": self.COCHE})
        m.e["mapa"]["fallo"] = True
        m.e["historia"]["paso"] = "radar"
        m._avanzar_historia()
        self.assertEqual(m.e["historia"]["paso"], "carnet")

    def test_partidas_anteriores_y_nueva(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "carrera.json"
            f.write_text(json.dumps({"garaje": {}, "dinero": 9}))
            self.assertEqual(Motor(d).e["historia"]["paso"], "bienvenida")
            f.write_text(json.dumps({"garaje": {GOLF: {"km": 5, "dano": 0, "pagado": 38000}}, "dinero": 77}))
            m = Motor(d)
            self.assertEqual(m.e["historia"]["paso"], "fin")
            m.accion("consejo", {"id": "rally"})
            m.accion("consejo", {"id": "cualquiera"})
            self.assertEqual(m.vista()["historia"]["consejos"], ["rally"])
            m.accion("nueva", {})
            self.assertEqual((m.e["historia"]["paso"], m.e["garaje"], m.e["dinero"]), ("bienvenida", {}, R.DINERO_INICIAL))
            copia = next(Path(d).glob("anterior-*/carrera.json"))
            self.assertEqual(json.loads(copia.read_text("utf-8"))["dinero"], 77)


def almacen(peticiones, doble=False):
    """ui_storage.uistorage como lo escribe el juego: protobuf con pares clave-valor."""
    def campo(n, b):
        largo, cab = len(b), bytes([n << 3 | 2])
        while largo > 127:
            cab += bytes([largo & 127 | 128])
            largo >>= 7
        return cab + bytes([largo]) + b
    v = json.dumps({"peticiones": peticiones})
    v = json.dumps(v) if doble else v
    otra = campo(1, campo(1, b"HUD") + campo(2, b'{"x":1}'))
    return otra + campo(1, campo(1, puente.CLAVE.encode()) + campo(2, v.encode())) + otra


class TestPuente(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.ace, self.m = Path(d.name), Motor()
        puente.carpeta_app(self.ace).mkdir(parents=True)

    def peticion(self, id, accion, datos, hace=0):
        return {"id": id, "t": time.time() * 1000 - hace, "accion": accion, "datos": datos}

    def test_ida_y_vuelta(self):
        f = self.ace / "ui_storage.uistorage"
        f.write_bytes(almacen([self.peticion("vieja", "dificultad", {"valor": "duro"})]))
        p = puente.Puente(self.m, self.ace)
        p.paso(0)
        self.assertEqual(self.m.e["dificultad"], "normal")      # era de antes de arrancar
        f.write_bytes(almacen([self.peticion("vieja", "dificultad", {"valor": "duro"}),
                               self.peticion("a", "dificultad", {"valor": "relajado"}),
                               self.peticion("b", "comprar", {"coche": "nada"}), self.peticion("c", "guardar", {}),
                               self.peticion("d", "espejo", {"x": 1}), self.peticion("e", "espejo", {}, 1e6)], True))
        p.paso(1)
        p.paso(2)
        h = json.loads((p.dir / "hud.json").read_text("utf-8"))
        self.assertEqual(h["respuestas"], {"a": None, "b": "Coche desconocido", "c": "Acción desconocida",
                                           "d": "Petición incorrecta"})
        self.assertEqual(self.m.e["dificultad"], "relajado")
        self.assertEqual(json.loads((p.dir / "estado.json").read_text("utf-8"))["dificultad"], "relajado")

    def test_fichero_a_medias(self):
        p = puente.Puente(self.m, self.ace)
        entero = almacen([self.peticion("a", "libre", {})])
        for n in (0, 5, len(entero) // 2, len(entero) - 1):
            (self.ace / "ui_storage.uistorage").write_bytes(entero[:n])
            p.paso(n)
        (self.ace / "ui_storage.uistorage").write_bytes(entero)
        p.paso(999)
        self.assertEqual(self.m.e["libre"], 1)


class TestInstalador(unittest.TestCase):
    def test_app_y_cargador(self):
        with tempfile.TemporaryDirectory() as d:
            ace = Path(d)
            instalador.poner_app(ace)
            app = json.loads((puente.carpeta_app(ace) / "app.json").read_text("utf-8"))
            for f in app["scripts"] + app["styles"] + app["files"]:
                self.assertTrue((puente.carpeta_app(ace) / f).is_file(), f)
            self.assertEqual(app["version"], instalador.__version__)
            self.assertEqual(instalador.marcador(ace).read_bytes(), b"")
            with self.assertRaisesRegex(instalador.Fallo, "huella"):
                instalador.poner_cargador(ace, bajar=lambda u: b"otra cosa")
            self.assertFalse((ace / "mods" / instalador.CARGADOR).exists())
            (ace / "mods" / instalador.CARGADOR).write_bytes(b"del usuario")
            self.assertFalse(instalador.poner_cargador(ace))
            instalador.quitar_app(ace)
            self.assertFalse(puente.carpeta_app(ace).exists() or instalador.marcador(ace).exists())

    def test_css_y_js_sin_lo_que_gameface_no_admite(self):
        css, js = ((servidor.JUEGO / f).read_text("utf-8") for f in ("vida.css", "vida.js"))
        js += "".join(f.read_text("utf-8") for f in servidor.JUEGO.glob("*.js") if f.name != "vida.js")
        css = css.split("*/", 1)[1]
        for malo in ("inline-block", "inline-flex", "grid", "gap:", "text-transform", ":not(", ":empty", "overflow"):
            self.assertNotIn(malo, css)
        for malo in ("fetch(", "WebSocket", "Intl.", "toLocale", "confirm(", "prompt(", ".click("):
            self.assertNotIn(malo, js)


class TestServidor(unittest.TestCase):
    def setUp(self):
        self.motor = Motor()
        self.s = servidor.crear(self.motor, puerto=0)
        threading.Thread(target=self.s.serve_forever, daemon=True).start()
        self.addCleanup(self.s.server_close)
        self.addCleanup(self.s.shutdown)

    def pedir(self, ruta, datos=None, **cab):
        r = urllib.request.Request(f"http://127.0.0.1:{self.s.server_port}{ruta}", data=datos, headers=cab)
        try:
            with urllib.request.urlopen(r) as x:
                return x.status, x.read()
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read()

    def test_api(self):
        for ruta in ("/", "/vida.js", "/vida.css", "/mapa.json", "/hud.json"):
            self.assertEqual(self.pedir(ruta)[0], 200)
        self.assertEqual(json.loads(self.pedir("/estado.json")[1])["dinero"], R.DINERO_INICIAL)
        self.assertEqual(self.pedir("/../motor.py")[0], 404)
        self.assertEqual(self.pedir("/estado.json", Host="malo.example")[0], 403)
        self.assertEqual(self.pedir("/api/espejo", b"{}")[0], 403)
        self.assertEqual(self.pedir("/api/espejo", b"{}", **{"X-Vida-Eifel": "1"})[0], 200)
        self.assertEqual(self.pedir("/api/comprar", b'{"coche":"nada"}', **{"X-Vida-Eifel": "1"})[0], 409)
        self.assertEqual(self.pedir("/api/comprar", b"[1", **{"X-Vida-Eifel": "1"})[0], 400)


@unittest.skipUnless(sys.platform == "win32", "memoria compartida real solo en Windows")
class TestWindows(unittest.TestCase):
    def test_lee_paginas_con_nombre(self):
        """Publica páginas falsas con los nombres del juego y las lee como si fuera él."""
        import ctypes
        import mmap
        from vida_eifel.telemetria import PAGINAS, FuenteJuego
        f, g, s = Fisica(), Graficos(), Estatica()
        f.packetId, f.speedKmh, g.status, g.car_model = 5, 88.0, 2, b"Toyota GR86"
        for r in range(4):
            f.tyreContactNormal[r][1] = 1.0
            f.tyreContactPoint[r][:] = [5.0, 1.0, 6.0]
        mapas = []
        for (nombre, tipo), dato in zip(PAGINAS.values(), (f, g, s)):
            mm = mmap.mmap(-1, ctypes.sizeof(tipo), tagname=nombre)
            mm[:] = bytes(dato)
            mapas.append(mm)
        fuente = FuenteJuego()
        fuente._reintento = time.monotonic() - 1
        m = fuente.leer()
        self.assertEqual((m.vivo, m.coche, round(m.kmh), m.x, m.z), (True, "Toyota GR86", 88, 5.0, 6.0))
        for mm in mapas:
            mm.close()

    def test_carpeta_del_juego(self):
        self.assertEqual(instalador.carpeta_ace().name, "ACE")
        self.assertTrue(instalador.carpeta_ace().is_absolute())


if __name__ == "__main__":
    unittest.main()
