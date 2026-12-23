"""Panel superpuesto al juego (Windows, juego en ventana sin bordes).

Atajos globales: Ctrl+Alt+1..4 acepta un encargo, Ctrl+Alt+0 pide otros,
Ctrl+Alt+X abandona, Ctrl+Alt+H oculta o muestra el panel.
"""
import ctypes
import math

from .motor import Aviso

FONDO, TEXTO, SUAVE, ACENTO, MAL = "#14201b", "#f2efe4", "#9db0a5", "#f5c518", "#ff7a5c"
ANCHO, ALTO = 400, 168


def flecha(angulo, cx, cy, r):
    """Puntos de una flecha girada: 0 = de frente, positivo = derecha."""
    a = math.radians(angulo)
    base = [(0, -r), (r * .7, r * .75), (0, r * .35), (-r * .7, r * .75)]
    return [v for x, y in base for v in (cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a))]


def distancia(m):
    return f"{m / 1000:.1f} km" if m >= 1000 else f"{round(m / 10) * 10} m"


def reloj(s):
    signo, s = ("-" if s < 0 else ""), abs(int(s))
    return f"{signo}{s // 60}:{s % 60:02d}"


def lineas(v):
    """Contenido del panel: (título, [líneas], ángulo o None, alerta)."""
    if v["online"]:
        return "Sesión online", ["La carrera está en pausa"], None, False
    if not v["vivo"]:
        return "Vida Eifel", ["Esperando a que conduzcas…"], None, False
    if v["prueba"]:
        p = v["prueba"]
        valor = "" if p["valor"] is None else f"{p['valor']:.1f} {p['unidad']}"
        return p["titulo"], [p["guia"], valor, "Bronce {} · Plata {} · Oro {}".format(*p["marcas"])], None, False
    if v["encargo"]:
        a = v["encargo"]
        if a["fase"] == "recogida":
            return a["nombre"], ["Ve a la recogida y para", a["texto"], distancia(a["resto"])], a["angulo"], False
        resta = a["limite"] - a["t"]
        tiempo = f"{a['t']:.1f} s · oro {a['marcas'][2]}" if a["marcas"] else reloj(resta)
        return a["nombre"], [a["texto"], f"{distancia(a['resto'])}   {tiempo}",
                             f"Satisfacción {a['sat']:.0f} %   {a['pago']} €"], a["angulo"], resta < 0 or a["sat"] < 40
    if not v["permitido"]:
        return v["coche"], ["Tu carnet no cubre este coche"], None, True
    if v["km_red"] < v["km_min"]:
        return "Explora la zona", [f"{v['km_red']:.1f} de {v['km_min']} km para recibir encargos"], None, False
    return "Encargos · Ctrl+Alt+nº", [f"{i}. {o['nombre']} · {o['km']} km · {o['pago']} €"
                                      for i, o in enumerate(v["ofertas"][:4], 1)] or ["Buscando clientes…"], None, False


def abrir(motor, al_cerrar):
    """Bloquea el hilo principal con la ventana. Lanza ImportError si no hay tkinter."""
    import tkinter as tk
    raiz = tk.Tk()
    raiz.title("Vida Eifel")
    raiz.overrideredirect(True)
    raiz.attributes("-topmost", True)
    raiz.attributes("-alpha", 0.88)
    raiz.geometry(f"{ANCHO}x{ALTO}+24+24")
    lienzo = tk.Canvas(raiz, width=ANCHO, height=ALTO, bg=FONDO, highlightthickness=0)
    lienzo.pack()
    raiz.update()
    user32 = ctypes.windll.user32
    user32.GetParent.restype = ctypes.c_void_p
    user32.GetParent.argtypes = [ctypes.c_void_p]
    user32.GetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int]
    user32.SetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_long]
    hwnd = user32.GetParent(raiz.winfo_id())
    # Transparente al ratón, sin foco y fuera de Alt+Tab.
    user32.SetWindowLongW(hwnd, -20, user32.GetWindowLongW(hwnd, -20) | 0x80000 | 0x20 | 0x80 | 0x08000000)

    pulsadas, visible, visto = set(), [True], [0]
    aviso = {"texto": "", "tipo": "info", "quedan": 0}

    def tecla(codigo):
        baja = bool(user32.GetAsyncKeyState(codigo) & 0x8000)
        nueva = baja and codigo not in pulsadas
        (pulsadas.add if baja else pulsadas.discard)(codigo)
        return nueva

    def hacer(nombre, **datos):
        try:
            motor.accion(nombre, datos)
        except Aviso as e:
            aviso.update(texto=str(e), tipo="mal", quedan=25)

    def atajos(v):
        nuevas = {c for c in (*b"012345XH",) if tecla(c)}
        if not (user32.GetAsyncKeyState(0x11) & 0x8000 and user32.GetAsyncKeyState(0x12) & 0x8000):
            return
        for i, o in enumerate(v["ofertas"][:4], 1):
            if ord(str(i)) in nuevas:
                hacer("aceptar", id=o["id"])
        if ord("0") in nuevas:
            hacer("renovar")
        if ord("X") in nuevas:
            hacer("abandonar")
        if ord("H") in nuevas:
            visible[0] = not visible[0]
            (raiz.deiconify if visible[0] else raiz.withdraw)()

    def ciclo():
        try:
            pintar()
        finally:                # un fallo al dibujar no debe dejar el panel congelado
            raiz.after(100, ciclo)

    def pintar():
        v = motor.vista()
        atajos(v)
        for e in v["eventos"]:
            if e["n"] > visto[0]:
                visto[0] = e["n"]
                aviso.update(texto=e["texto"], tipo=e["tipo"], quedan=50)
        titulo, filas, angulo, alerta = lineas(v)
        lienzo.delete("all")
        lienzo.create_rectangle(0, 0, 5, ALTO, fill=MAL if alerta else ACENTO, width=0)
        lienzo.create_text(20, 12, anchor="nw", text=titulo, fill=TEXTO, font=("Segoe UI Semibold", 13),
                           width=250)
        lienzo.create_text(ANCHO - 14, 14, anchor="ne", text=f"{v['dinero']:,} €".replace(",", "."),
                           fill=ACENTO, font=("Segoe UI Semibold", 12))
        ancho = 290 if angulo is not None else ANCHO - 36
        for i, fila in enumerate(filas):
            lienzo.create_text(20, 42 + i * 22, anchor="nw", text=fila, fill=MAL if alerta and i == len(filas) - 1 else TEXTO,
                               font=("Segoe UI", 11), width=ancho)
        if angulo is not None:
            lienzo.create_polygon(flecha(angulo, ANCHO - 48, 78, 26), fill=ACENTO)
        if aviso["quedan"]:
            aviso["quedan"] -= 1
            lienzo.create_text(20, ALTO - 12, anchor="sw", text=aviso["texto"], width=ANCHO - 36,
                               fill={"mal": MAL, "bien": ACENTO}.get(aviso["tipo"], SUAVE), font=("Segoe UI", 10))

    raiz.protocol("WM_DELETE_WINDOW", al_cerrar)
    ciclo()
    raiz.mainloop()
