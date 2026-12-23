import json
import math
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from vida_eifel import reglas as R
from vida_eifel import servidor
from vida_eifel.carreteras import Red
from vida_eifel.coches import CATALOGO, identificar
from vida_eifel.estructuras import Estatica, Fisica, Graficos
from vida_eifel.motor import Aviso, Motor
from vida_eifel.panel import lineas
from vida_eifel.telemetria import Conversor, FuenteSimulada, Muestra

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
                      "a_recogida": 0, "pago": 100, "limite": 60}]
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
        m.m = Muestra(True, 0, 0)
        m.rumbo = (0.0, -1.0)                       # hacia arriba del mapa
        m.red._nuevo(100, 0, 0)
        m.activo = {"fase": "recogida", "origen": 0, "ruta": []}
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
        m.e["dinero"] = 20000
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
        for ruta in ("/", "/app.js", "/estilo.css", "/api/mapa?desde=zz"):
            self.assertEqual(self.pedir(ruta)[0], 200)
        self.assertEqual(json.loads(self.pedir("/api/estado")[1])["dinero"], R.DINERO_INICIAL)
        self.assertEqual(self.pedir("/../motor.py")[0], 404)
        self.assertEqual(self.pedir("/api/estado", Host="malo.example")[0], 403)
        self.assertEqual(self.pedir("/api/espejo", b"{}")[0], 403)
        self.assertEqual(self.pedir("/api/espejo", b"{}", **{"X-Vida-Eifel": "1"})[0], 200)
        self.assertEqual(self.pedir("/api/comprar", b'{"coche":"nada"}', **{"X-Vida-Eifel": "1"})[0], 409)
        self.assertEqual(self.pedir("/api/comprar", b"[1]", **{"X-Vida-Eifel": "1"})[0], 400)


class TestPanel(unittest.TestCase):
    def test_todos_los_estados(self):
        m, _ = explorado(12)
        self.assertIn("1.", lineas(m.vista())[1][0])
        m.accion("aceptar", {"id": m.ofertas[0]["id"]})
        self.assertIn("recogida", lineas(m.vista())[1][0])
        self.assertEqual(lineas(Motor().vista())[0], "Vida Eifel")


@unittest.skipUnless(sys.platform == "win32", "memoria compartida real solo en Windows")
class TestWindows(unittest.TestCase):
    def test_lee_paginas_con_nombre(self):
        """Publica páginas falsas con los nombres del juego y las lee como si fuera él."""
        import ctypes
        import mmap
        import time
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

    def test_panel_se_abre(self):
        import tkinter
        import vida_eifel.panel as panel
        m, _ = explorado(12)
        original = tkinter.Tk.mainloop

        def breve(raiz, n=0):
            raiz.after(600, raiz.destroy)
            original(raiz, n)
        tkinter.Tk.mainloop = breve
        try:
            panel.abrir(m, lambda: None)
        finally:
            tkinter.Tk.mainloop = original


if __name__ == "__main__":
    unittest.main()
