"""Lo pedido tras probar la 0.4 en el juego: pausa, lugares, taxis, ruedas y garaje."""
import json
import math
import tempfile
import unittest
from pathlib import Path

from test_vida import situado, mover
from vida_eifel import reglas as R
from vida_eifel.aviso import Aviso
from vida_eifel.motor import Motor
from vida_eifel.mundo import eifel
from vida_eifel.telemetria import Muestra

MX5 = "Mazda MX-5 NA"


def en(m, id, kmh=0, dx=0.0):
    s = eifel().por_id[id]
    m.previa = None
    for _ in range(2):
        m.tick(Muestra(True, s["x"] + dx, s["z"], 0, kmh, coche=MX5), 0.1)
    return s


def propio(m, uso=0.0, dano=0.0):
    m.e["garaje"][MX5] = {"km": 0.0, "dano": dano, "pagado": 14000, "ruedas": {"tipo": "turismo", "uso": uso}}
    m.e["historia"]["paso"] = "fin"


class TestPausa(unittest.TestCase):
    def test_nada_cuenta_hasta_empezar_ni_en_pausa(self):
        m = Motor()
        corre = lambda x0: [m.atender(Muestra(True, x0 + i * 5, 0, 0, 180, coche=MX5), 0.1) for i in range(400)]
        corre(0)
        self.assertEqual((m.pausa, m.e["stats"]["km"], m.red.km, m.eventos), ("inicio", 0, 0, []))
        m.accion("empezar", {"coche": MX5})
        corre(0)
        km = m.e["stats"]["km"]
        self.assertGreater(km, 1)
        m.accion("pausa", {})
        corre(5000)
        self.assertEqual((m.pausa, m.e["stats"]["km"], m.hud()["pausa"], m.vista()["pausa"]), ("jugador", km, "jugador", "jugador"))
        m.accion("pausa", {})
        m.accion("modo", {"libre": False})
        corre(9000)
        self.assertEqual((m.pausa, m.e["stats"]["km"]), ("modo", km))
        m.accion("modo", {"libre": True})
        self.assertIsNone(m.pausa)

    def test_la_pausa_conserva_el_encargo_y_no_libra_de_la_policia(self):
        m, s = situado()
        propio(m)
        mover(m, s, lambda: m.ofertas, 2)
        m.accion("aceptar", {"id": m.ofertas[0]["id"]})
        x, z = m.u.x, m.u.z
        m.accion("pausa", {})
        for i in range(5):
            m.atender(Muestra(True, x + 10 * i, z, 0, 50, coche=MX5), 0.1)
        m.accion("pausa", {})
        m.atender(Muestra(True, x + 50, z, 0, 50, coche=MX5), 0.1)
        self.assertTrue(m.activo)
        # Pero no sirve para llegar sin conducir, tampoco pasando por un circuito.
        for poner, quitar in ((("pausa", {}),) * 2, (("modo", {"libre": False}), ("modo", {"libre": True}))):
            m.previa = None
            m.atender(Muestra(True, x, z, 0, 50, coche=MX5), 0.1)
            if not m.activo:
                m._ofrecer("reparto", eifel().por_id["z_hotel_ring"], 0)
                m.accion("aceptar", {"id": m.ofertas[0]["id"]})
            m.accion(*poner)
            m.atender(Muestra(True, x + 3000, z, 0, 50, coche=MX5), 0.1)
            self.assertTrue(m.activo)
            m.accion(*quitar)
            m.atender(Muestra(True, x + 3000, z, 0, 0, coche=MX5), 0.1)
            self.assertIsNone(m.activo)
            self.assertIn("teletransportado", " ".join(e["texto"] for e in m.eventos))
        m.busca = {"x": 0}
        with self.assertRaises(Aviso):
            m.accion("pausa", {})


class TestLugares(unittest.TestCase):
    def test_sin_situar_no_hay_encargos_en_mitad_de_la_nada(self):
        m = Motor()
        m.red.km = 50
        m._generar_ofertas()
        self.assertEqual(m.ofertas, [])

    def test_se_llega_al_lugar_y_se_dice_cual_es(self):
        m, s = situado()
        propio(m)
        w = eifel()
        lejos = w.por_id["g_gp_fahrerlager"]
        m.ofertas = []
        m._ofrecer("reparto", lejos, 0)
        o = m.ofertas[0]
        m.accion("aceptar", {"id": o["id"]})
        self.assertEqual(m.guia["punto"], [lejos["x"], lejos["z"]])
        self.assertIn("Nurburgring GP Fahrerlager", " ".join(m.hud()["tarea"]["lineas"]))
        en(m, "g_gp_fahrerlager", dx=80)                # dentro del recinto, a 80 m del centro
        for _ in range(15):
            m.tick(Muestra(True, lejos["x"] + 80, lejos["z"], 0, 0, coche=MX5), 0.1)
        self.assertEqual(m.activo["fase"], "entrega")
        fin = w.por_id[o["hacia"]]
        self.assertEqual(m.guia["punto"], [fin["x"], fin["z"]])
        self.assertIn(fin["nombre"], " ".join(m.hud()["tarea"]["lineas"]))
        # Desde la carretera de al lado también vale, por si no se puede entrar.
        n = w.red.nudos[o["destino"]]
        m.previa = None
        m.activo["armado"] = True
        for _ in range(15):
            m.tick(Muestra(True, n[0], n[1], 0, 0, coche=MX5), 0.1)
        self.assertIsNone(m.activo)

    def test_la_ruta_llega_a_la_interfaz(self):
        m, s = situado()
        self.assertIsNone(m.vista()["ruta"])
        m.accion("ir", {"id": "z_hotel_ring"})
        r = m.vista()["ruta"]
        d = eifel().por_id["z_hotel_ring"]
        self.assertGreater(len(r), 10)
        self.assertEqual(r[-1], [d["x"], d["z"]])
        self.assertLess(math.dist(r[0], (m.u.x, m.u.z)), 100)


class TestTaxis(unittest.TestCase):
    def test_parada_sin_carnet(self):
        m, _ = situado()
        propio(m)
        en(m, "z_hotel_ring")
        en(m, "z_mp_drees")
        taxis = [o for o in m.ofertas if o.get("parada")]
        self.assertEqual((m.e["carnet"], len(taxis)), (0, 3))
        self.assertTrue(all(o["tipo"] == "taxi" and o["desde"] == "z_mp_drees" for o in taxis))
        self.assertIn("parada de taxis", m.hud()["aqui"])
        avisos = [e["texto"] for e in m.eventos if "Parada de taxis" in e["texto"]]
        self.assertEqual(len(avisos), 1)
        m.accion("aceptar", {"id": taxis[0]["id"]})
        for _ in range(15):
            en(m, "z_mp_drees")
        self.assertEqual(m.activo["fase"], "entrega")

    def test_al_irse_desaparecen(self):
        m, _ = situado()
        propio(m)
        en(m, "z_mp_drees")
        en(m, "z_mp_drees", kmh=40, dx=50)
        self.assertFalse(any(o.get("parada") for o in m.ofertas))


class TestRuedasYGaraje(unittest.TestCase):
    def test_se_ensena_lo_que_queda(self):
        m, _ = situado()
        propio(m, uso=79.99)
        en(m, "z_mp_wirft")
        self.assertEqual((m.hud()["coche"]["vida"], m.vista()["garaje"][0]["vida"], m.hud()["taller"]), (20, 20, None))
        m._gastar_ruedas(m.e["garaje"][MX5], m.m, 1000)
        self.assertIn("Ruedas al 20 %", m.eventos[-1]["texto"])
        t = m.hud()["taller"]
        self.assertTrue(t["nombre"])
        self.assertGreater(t["dist"], 1000)
        m.e["garaje"][MX5]["ruedas"]["uso"] = 120
        self.assertEqual(m.hud()["coche"]["vida"], 0)

    def test_en_el_garaje_del_juego_se_cambian(self):
        m, _ = situado()
        propio(m, uso=90, dano=50)
        en(m, "z_mp_wirft")
        with self.assertRaises(Aviso):
            m.accion("ruedas", {"coche": MX5, "tipo": "turismo"})
        m.accion("ruedas", {"coche": MX5, "tipo": "turismo", "en_garaje": True})
        m.accion("reparar", {"coche": MX5, "en_garaje": True})
        c = m.e["garaje"][MX5]
        self.assertEqual((c["dano"], c["ruedas"]["uso"], m.en_garaje), (0, 0, False))
        with self.assertRaises(Aviso):                  # solo talleres: los coches se compran donde siempre
            m.accion("comprar", {"coche": "Hyundai i30 N Hatchback", "en_garaje": True})

    def test_la_leccion_lleva_al_taller(self):
        m, _ = situado()
        propio(m, uso=72)
        m.e["historia"]["paso"] = "encargo"
        m.e["stats"]["encargos"] = 1
        en(m, "z_mp_wirft")
        self.assertEqual(m.e["historia"]["paso"], "ruedas")
        self.assertTrue(eifel().por_id and m.guia["sitio"])


class TestDinero(unittest.TestCase):
    def test_explorar_paga_poco_y_cada_cinco(self):
        m = Motor()
        m.e["prox_radar_km"] = 999
        antes = m.e["dinero"]
        for _ in range(105):
            m.red.km += 0.1
            m._explorar(100)
        self.assertEqual(m.e["dinero"] - antes, R.EXPLORAR_EUR_KM * 10)
        self.assertEqual(len(m.eventos), 2)

    def test_partida_de_la_0_4(self):
        """Sin las claves nuevas y con un encargo a medias en otra versión, todo sigue."""
        with tempfile.TemporaryDirectory() as d:
            e = Motor().e
            e.pop("pausa")
            e["dinero"] = 77
            e["historia"]["paso"] = "fin"
            (Path(d) / "carrera.json").write_text(json.dumps(e))
            m = Motor(d)
            self.assertEqual((m.e["dinero"], m.pausa), (77, None))
            m.vista()
