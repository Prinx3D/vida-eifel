/*
 * Vida Eifel dentro del juego. Se carga con ACE UI App Loader en tres páginas:
 *   menu.html    botón en el menú principal
 *   ingame.html  botón en el menú de pausa
 *   hud.html     panel de conducción y atajo de teclado
 *   el garaje     botón propio; ahí también se atiende el coche. No se sabe con seguridad en qué página
 *                 vive, así que la app se carga en todas y en las demás no hace nada
 * Todas abren el mismo panel lateral.
 *
 * Esta app no decide nada: pinta hud.json y estado.json, que escribe el programa, y le manda
 * peticiones por el almacén del juego (ver vida_eifel/puente.py).
 *
 * Límites de Gameface: sin red, sin Intl, sin grid ni gap, sin inline-block, sin overflow auto,
 * sin :not() ni text-transform. Las listas se paginan en vez de desplazarse.
 */
(function () {
    "use strict";
    const L = window.ACEUIAppLoader;
    const me = L.app("vidaeifel");
    const EN_HUD = L.page === "hud.html";
    const CONOCIDA = ["hud.html", "ingame.html", "menu.html"].indexOf(L.page) >= 0;
    const GARAJE = ["ks-page-garage-freeroam", "ks-garage-freeroam", "garage-freeroam", "#garage-freeroam", ".garage-freeroam"].join(", ");
    const enGaraje = function () {
        if (L.page.indexOf("garage") >= 0 || String(location.href).indexOf("garage-freeroam") >= 0) { return true; }
        const n = document.querySelector(GARAJE);
        return Boolean(n && n.getBoundingClientRect().width > 0);
    };
    const CLAVE = "vidaeifel.salida";
    const TECLAS = ["KeyJ", "KeyK", "KeyU", "KeyO", "F7", "F8"];
    const T = window.VidaEifelTextos;
    const PESTANAS = [["inicio", "Inicio"], ["encargos", "Encargos"], ["rally", "Rally"], ["garaje", "Garaje"], ["tienda", "Concesionarios"],
        ["lugares", "Lugares"], ["carnets", "Carnets"], ["mapa", "Mapa"], ["carrera", "Carrera"], ["ayuda", "Ayuda"]];
    const MEDALLAS = ["Sin medalla", "Bronce", "Plata", "Oro"];
    const SERVICIOS = [["taller", "Talleres"], ["concesionario", "Concesionarios"], ["gasolinera", "Gasolineras"], ["encuentro", "Paradas de taxi"], ["otros", "Hoteles y otros"]];

    // ------------------------------------------------------------ utilidades
    const el = function (clase, texto, hijos) {
        const n = document.createElement("div");
        if (clase) { n.className = clase; }
        if (texto !== undefined && texto !== null) { n.textContent = String(texto); }
        (hijos || []).forEach(function (h) { if (h) { n.appendChild(h); } });
        return n;
    };
    const miles = function (n) { return String(Math.abs(Math.round(n))).replace(/\B(?=(\d{3})+$)/g, "."); };
    const eur = function (n) { return (n < 0 ? "-" : "") + miles(n) + " €"; };
    const num = function (n) { return String(Math.round(n * 10) / 10).replace(".", ","); };
    const dist = function (m) { return m >= 1000 ? num(m / 1000) + " km" : Math.round(m / 10) * 10 + " m"; };
    const minutos = function (s) { const r = Math.floor(s % 60); return Math.floor(s / 60) + ":" + (r < 10 ? "0" : "") + r; };
    const nombreTecla = function (t) { return t.replace("Key", ""); };

    // ------------------------------------------------------------ comunicación
    let hud = null, estado = null, mapa = null, vEstado = -1, tEstado = 0, pidiendoMapa = false;
    let pendientes = [], cuenta = 0, abierta = false, alCambiar = function () {};

    const leer = function (fichero, listo) {
        const x = new XMLHttpRequest();
        x.onreadystatechange = function () {
            if (x.readyState !== 4) { return; }
            let d = null;
            try { d = JSON.parse(x.responseText); } catch (e) { d = null; }     // aún no existe, o a medio escribir
            listo(d);
        };
        try { x.open("GET", me.base + fichero, true); x.send(); } catch (e) { listo(null); }
    };
    const enLinea = function () { return Boolean(hud) && Date.now() - hud.t < 25000; };

    const guardarSalida = function () {
        return L.persist.writeStore(CLAVE, { peticiones: pendientes.map(function (p) {
            return { id: p.id, t: p.t, accion: p.accion, datos: p.datos };
        }) });
    };
    const pedir = function (accion, datos, callado) {
        if (!enLinea()) { avisar("Vida Eifel no responde. Reinicia el juego o vuelve a instalarlo", "mal"); return; }
        cuenta += 1;
        const p = { id: Date.now() + "-" + cuenta, t: Date.now(), accion: accion, datos: datos || {} };
        if (enGaraje()) { p.datos.en_garaje = true; }
        pendientes.push(p);
        if (!guardarSalida()) {
            pendientes = pendientes.filter(function (q) { return q !== p; });
            if (!callado) { avisar("El juego aún no está listo: inténtalo en un momento", "mal"); }
        }
    };
    const respuestas = function () {
        const r = hud.respuestas || {};
        const antes = pendientes.length;
        pendientes = pendientes.filter(function (p) {
            if (r[p.id] === undefined) {
                if (Date.now() - p.t < 15000) { return true; }
                avisar("Vida Eifel no ha contestado", "mal");
                return false;
            }
            if (r[p.id]) { avisar(r[p.id], "mal"); }
            tEstado = 0;
            return false;
        });
        if (pendientes.length !== antes) { guardarSalida(); }
    };

    // ------------------------------------------------------------ avisos
    let cajaAvisos = null;
    const avisar = function (texto, tipo) {
        if (!cajaAvisos) { return; }
        const n = el("ve-aviso ve-aviso-" + (tipo || "info"), texto);
        cajaAvisos.appendChild(n);
        while (cajaAvisos.childNodes.length > 3) { cajaAvisos.removeChild(cajaAvisos.firstChild); }
        setTimeout(function () { if (n.parentNode) { n.parentNode.removeChild(n); } }, 7000);
    };
    const eventos = function () {
        const lista = hud.eventos || [];
        const ultimo = lista.length ? lista[lista.length - 1].n : 0;
        let visto = me.recall("visto", null);
        if (visto === null || visto > ultimo) { visto = Math.max(0, ultimo - 1); }
        lista.forEach(function (e) { if (e.n > visto) { avisar(e.texto, e.tipo); } });
        if (ultimo !== visto) { me.remember("visto", ultimo); }
    };

    // ------------------------------------------------------------ controles
    const boton = function (texto, alPulsar, opc) {
        const o = opc || {};
        const n = el("ve-boton" + (o.no ? " ve-no" : " focusable") + (o.si ? " ve-si" : ""), texto);
        if (o.no) { return n; }
        let seguro = !o.confirma;
        const pulsar = function (e) {
            if (e) { e.stopPropagation(); }
            if (!seguro) {                      // los cuadros de confirmación del navegador no existen aquí
                seguro = true;
                n.textContent = o.confirma;
                setTimeout(function () { seguro = false; n.textContent = texto; }, 4000);
                return;
            }
            alPulsar();
        };
        n.setAttribute("tabindex", "-1");
        n.addEventListener("click", pulsar);
        n.addEventListener("sn:enter-down", pulsar);        // confirmar con mando o teclado
        return n;
    };
    const accion = function (texto, nombre, datos, opc) { return boton(texto, function () { pedir(nombre, datos); }, opc); };
    const fila = function (titulo, lineas, derecha) {
        return el("ve-fila", null, [
            el("ve-fila-texto", null, [el("ve-fila-titulo", titulo)].concat((lineas || []).filter(Boolean).map(function (t) { return el("ve-fila-linea", t); }))),
            el("ve-fila-dcha", null, derecha)]);
    };
    const nota = function (t) { return el("ve-nota", t); };
    const titulo = function (t) { return el("ve-titulo", t); };
    const barra = function (pct, mal) {
        const i = el("ve-barra-i" + (mal ? " ve-mal" : ""));
        i.style.width = Math.max(0, Math.min(100, pct)) + "%";
        return el("ve-barra", null, [i]);
    };

    // ------------------------------------------------------------ pantalla de carrera
    const ui = { tab: "inicio", pag: {}, sub: {}, zoom: 0.08, hoja: 0, inicial: null, dificultad: "normal" };
    const paginar = function (id, lista, porPagina, pintar) {
        const total = Math.max(1, Math.ceil(lista.length / porPagina));
        const p = Math.min(ui.pag[id] || 0, total - 1);
        const ir = function (d) { return function () { ui.pag[id] = p + d; alCambiar(true); }; };
        const nodos = lista.slice(p * porPagina, (p + 1) * porPagina).map(pintar);
        if (total > 1) {
            nodos.push(el("ve-paginas", null, [boton("Anterior", ir(-1), { no: p === 0 }),
                el("ve-pagina", (p + 1) + " de " + total), boton("Siguiente", ir(1), { no: p === total - 1 })]));
        }
        return nodos;
    };
    const elegir = function (id, opciones, defecto) {
        const actual = ui.sub[id] || defecto || opciones[0][0];
        const botones = opciones.map(function (o) {
            const b = boton(o[1], function () { ui.sub[id] = o[0]; ui.pag[id] = 0; alCambiar(true); });
            if (o[0] === actual) { b.className += " ve-activo"; }
            return b;
        });
        const fila1 = botones.length > 5 ? Math.ceil(botones.length / 2) : botones.length;     // en el panel no caben más
        return el("ve-subs", null, [el("ve-sub", null, botones.slice(0, fila1))].concat(fila1 < botones.length ? [el("ve-sub", null, botones.slice(fila1))] : []));
    };
    const metrosA = function (p) { return Math.hypot(p[0] - hud.x, p[1] - hud.z); };
    const sitio = function (id) {
        const l = (mapa && mapa.sitios) || [];
        for (let i = 0; i < l.length; i++) { if (l[i].id === id) { return l[i]; } }
        return null;
    };
    const enMarcha = function (S) { return Boolean(S.encargo || S.prueba || hud.tarea); };

    // ------------------------------------------------------------ bienvenida
    const retrato = function () { return el("ve-retrato", "L"); };
    const habla = function (parrafos, pie) {
        return el("ve-habla", null, [retrato(), el("ve-habla-texto", null, [el("ve-habla-n", "Lola, mecánica")]
            .concat(parrafos.map(function (p) { return el("ve-parrafo", p); })).concat(pie || []))]);
    };
    const pulsable = function (nodo, alPulsar) {
        nodo.className += " focusable";
        nodo.setAttribute("tabindex", "-1");
        nodo.addEventListener("click", alPulsar);
        nodo.addEventListener("sn:enter-down", alPulsar);
        return nodo;
    };
    const bienvenida = function (S) {
        const hojas = T.bienvenida.length + 2, n = Math.min(ui.hoja, hojas - 1);
        const ir = function (d) { return function () { ui.hoja = n + d; alCambiar(true); }; };
        const puntos = [];
        for (let i = 0; i < hojas; i++) { puntos.push(el("ve-punto" + (i === n ? " ve-activo" : ""))); }
        const H = T.bienvenida[n];
        let nodos, sigue = boton(n ? "Siguiente" : "Empezar", ir(1), { si: true });
        if (H) {
            nodos = [el("ve-grande", H.titulo)];
            if (H.parrafos) { nodos.push(habla(H.parrafos)); }
            if (H.tarjetas) {
                nodos.push(el("ve-tarjetas", null, H.tarjetas.map(function (t) {
                    return el("ve-tarjeta", null, [el("ve-tarjeta-t", t.titulo), el("ve-parrafo", t.texto)]);
                })));
            }
        } else if (n === hojas - 2) {
            nodos = [el("ve-grande", "¿Cómo quieres vivirlo?"), nota("Puedes cambiarlo después en Carrera."),
                el("ve-tarjetas", null, T.dificultades.map(function (d) {
                    return pulsable(el("ve-tarjeta ve-elegible" + (ui.dificultad === d[0] ? " ve-activo" : ""), null,
                        [el("ve-tarjeta-t", d[1]), el("ve-parrafo", d[2])]), function () { ui.dificultad = d[0]; alCambiar(true); });
                }))];
        } else {
            nodos = [el("ve-grande", "Elige tu primer coche"),
                nota("Son los cuatro trastos que Lola tiene en el patio, con las ruedas ya gastadas. Es un regalo, y tendrás que elegir el mismo en el juego."),
                el("ve-tarjetas", null, S.historia.iniciales.map(function (c) {
                    return pulsable(el("ve-tarjeta ve-elegible" + (ui.inicial === c.nombre ? " ve-activo" : ""), null,
                        [el("ve-tarjeta-l", c.lema), el("ve-tarjeta-t", c.nombre), el("ve-tarjeta-d", c.traccion), el("ve-parrafo", c.texto)]),
                    function () { ui.inicial = c.nombre; alCambiar(true); });
                }))];
            sigue = accion(ui.inicial ? "Coger las llaves" : "Elige un coche", "empezar",
                { coche: ui.inicial, dificultad: ui.dificultad }, { si: true, no: !ui.inicial });
        }
        nodos.push(el("ve-hojas", null, [boton("Atrás", ir(-1), { no: n === 0 }), el("ve-puntos", null, puntos), sigue]));
        return nodos;
    };
    const verTema = function (id) { return function () { ui.sub.ayuda = id; ui.tab = "ayuda"; alCambiar(true); }; };

    const vistas = {
        inicio: function (S) {
            const h = S.historia, fin = h.paso === "fin";
            if (h.cap) { return vistas.capitulo(S); }
            const hechos = h.pasos.filter(function (p) { return p.hecho; }).length;
            const actual = h.pasos.filter(function (p) { return p.id === h.paso; })[0];
            const b = h.boton;
            const izq = [titulo(fin ? "El Eifel es tuyo" : "Misión principal: " + actual.titulo)];
            if (fin && !h.inicial) { izq.push(nota("Elige qué hacer en las pestañas de arriba.")); } else { izq.push(habla([h.texto])); }
            if (!fin) {
                izq.push(el("ve-objetivo", null, [el("ve-objetivo-n", "Objetivo"), el("ve-objetivo-t", actual.objetivo),
                    h.euros ? el("ve-eur", eur(h.euros)) : null]));
                izq.push(el("ve-linea", null, [
                    b ? b[1] === "ver" ? boton(b[0], function () { ui.tab = b[2]; alCambiar(true); }, { si: true })
                        : accion(b[0], b[1], b[2], { si: true, no: enMarcha(S) || !S.mapa.ok }) : null,
                    h.paso === "volante" ? accion("Elegir otro coche", "otro_coche") : null,
                    boton("Ver ayuda", verTema("inicio")),
                    accion("Saltar presentación", "saltar_historia", {}, { confirma: "¿Seguro?" })]));
            } else {
                const falta = S.carnet < 4 ? S.carnets[S.carnet + 1] : null;
                izq.push(titulo("Siguiente meta"));
                izq.push(nota(falta ? "Consigue: " + falta.nombre + ". " + (falta.tope ? "Podrás conducir coches de hasta " + eur(falta.tope) + "." : "Podrás conducir cualquier coche.")
                    : "Tienes todos los carnets. Ve a por los oros y llena el garaje."));
                izq.push(el("ve-linea", null, [boton("Buscar trabajo", function () { ui.tab = "encargos"; alCambiar(true); }, { si: true }),
                    boton("Ver carnets", function () { ui.tab = "carnets"; alCambiar(true); })]));
            }
            return [el("ve-columnas", null, [el("ve-columna ve-ancha", null, izq),
                el("ve-columna ve-estrecha", null, [titulo(hechos + " de " + h.pasos.length + " lecciones")].concat(h.pasos.map(function (p) {
                    const c = p.hecho ? " ve-hecho" : p.id === h.paso ? " ve-actual" : "";
                    return el("ve-paso" + c, null, [el("ve-paso-m"), el("ve-paso-t", p.titulo)]);
                })))])];
        },
        ayuda: function () {
            const id = ui.sub.ayuda || T.ayuda[0][0];
            const t = T.ayuda.filter(function (x) { return x[0] === id; })[0];
            return [titulo("Ayuda"), elegir("ayuda", T.ayuda)].concat(t[2].map(function (x) { return fila(x[0], [x[1]]); }))
                .concat([accion("Volver a mostrar los consejos", "ver_consejos")]);
        },
        encargos: function (S) {
            if (hud.tarea) {
                const t = hud.tarea;
                return [titulo("En marcha")].concat([el("ve-tarea", null, [el("ve-grande", t.titulo)]
                    .concat(t.lineas.map(function (x) { return el("ve-fila-linea", x); }))
                    .concat([hud.resto !== null ? el("ve-fila-linea", "Quedan " + dist(hud.resto)) : null,
                        t.barra !== null ? barra(t.barra, t.mal) : null,
                        accion("Abandonar", "abandonar", {}, { confirma: "¿Seguro?" })]))]);
            }
            const cab = [titulo("Encargos cerca de ti")];
            if (S.online) { return cab.concat([nota("La carrera está en pausa en las sesiones online.")]); }
            if (!S.coche) { return cab.concat([nota("Entra en el free roam y conduce un momento.")]); }
            if (!S.permitido) { return cab.concat([nota("Tu carnet no cubre el " + S.coche + ". Coge otro más modesto o sube de carnet.")]); }
            if (!S.mapa.ok && !S.mapa.fallo) { return cab.concat([nota("Situándote en el mapa: conduce alrededor de un kilómetro por carretera y aparecerán los encargos.")]); }
            if (!S.ofertas.length) { return cab.concat([nota("Buscando clientes. Conduce un poco más.")]); }
            if (S.ofertas[0].parada) { cab.push(nota("Estás en la parada de taxis de " + S.ofertas[0].parada + ": los tres primeros viajes salen de aquí y no necesitas carnet para el taxi normal.")); }
            return cab.concat(paginar("encargos", S.ofertas, 5, function (o) {
                return fila(o.nombre, [o.texto, o.lugares, num(o.km) + " km. " + (o.parada && !o.a_recogida ? "Te espera aquí" : "Recogida a " + num(o.a_recogida) + " km") +
                    (o.marcas ? ". Oro en " + num(o.marcas[2]) + " s" : ". Tiempo " + minutos(o.limite))],
                [el("ve-eur", eur(o.pago)), accion("Aceptar", "aceptar", { id: o.id }, { si: true })]);
            })).concat([accion("Buscar otros", "renovar")]);
        },
        rally: function (S) {
            const libre = !enMarcha(S);
            const cab = [titulo("Rally"),
                nota("Primero reconoces el tramo sin prisa. Después lo corres contra cinco rivales, con coche propio y neumáticos mixtos. Cada golpe suma 5 s."),
                S.grabando !== null ? accion("Terminar grabación (" + dist(S.grabando) + ")", "grabar_tramo", {}, { si: true })
                    : accion("Grabar un tramo nuevo desde aquí", "grabar_tramo", {}, { no: !libre })];
            if (!S.rally.length) { return cab.concat([nota("Los tramos aparecen cuando el juego te sitúa en el mapa.")]); }
            const l = S.rally.slice().sort(function (a, b) {
                return Math.min.apply(null, a.salidas.map(metrosA)) - Math.min.apply(null, b.salidas.map(metrosA));
            });
            return cab.concat(paginar("rally", l, 5, function (t) {
                return fila(t.nombre, [num(t.km) + " km. Salida a " + dist(Math.min.apply(null, t.salidas.map(metrosA))),
                    t.puesto ? "Mejor puesto: " + t.puesto + ".º en " + num(t.mejor) + " s" : t.visto ? "Reconocido, sin correr" : "Sin reconocer",
                    t.tabla ? t.tabla.map(function (x, i) { return (i + 1) + ". " + x[0] + " " + num(x[1]); }).join("   ") : null],
                [t.visto ? accion("Correr", "rally", { id: t.id }, { si: true, no: !libre })
                    : accion("Reconocer", "rally", { id: t.id, reconocer: true }, { si: true, no: !libre }),
                t.propio ? accion("Borrar", "borrar_tramo", { id: t.id }, { confirma: "¿Borrar?" })
                    : accion("Está cortado", "tramo_cortado", { id: t.id }, { confirma: "¿Quitarlo?" })]);
            }));
        },
        garaje: function (S) {
            const donde = enGaraje() ? "Estás en el garaje: aquí puedes reparar y cambiar las ruedas de la carrera." : S.aqui ? "Estás en " + S.aqui.nombre + "." : "Las reparaciones y las ruedas se hacen parado en un taller.";
            const modo = ui.sub.garaje || "coches";
            const sub = elegir("garaje", [["coches", "Coches"], ["seguros", "Seguros"], ["plazas", "Garajes"]]);
            if (modo !== "coches") { return [titulo("Tu garaje"), sub].concat(vistas.garaje_sub(S, modo)); }
            if (!S.garaje.length) {
                return [titulo("Tu garaje"), sub, nota("Aún no tienes coche. Mientras, puedes trabajar con cualquiera que cubra tu carnet: es de alquiler y te quedas con el 60 % de cada encargo.")];
            }
            const ruedas = ui.sub.ruedas;
            const c = S.garaje.filter(function (x) { return x.nombre === ruedas; })[0];
            if (c) {
                return [titulo("Neumáticos para " + c.nombre), nota("Montas " + c.ruedas + " al " + c.vida + " %. " + donde)]
                    .concat(Object.keys(S.neumaticos).map(function (k) {
                        const n = S.neumaticos[k];
                        return fila(n.nombre, [n.texto + " Vida aproximada: " + n.vida + " km."],
                            [el("ve-eur", eur(c.precios[k])), accion("Montar", "ruedas", { coche: c.nombre, tipo: k }, { si: true, confirma: "¿Montar?" })]);
                    })).concat([boton("Volver al garaje", function () { ui.sub.ruedas = null; alCambiar(true); })]);
            }
            return [titulo("Tu garaje"), sub, nota(donde), el("ve-linea", null, [
                accion("Ir al taller más cercano", "ir", { servicio: "taller" }, { no: enMarcha(S) }),
                accion("Ir a la gasolinera más cercana", "ir", { servicio: "gasolinera" }, { no: enMarcha(S) }),
                S.grua !== null ? accion("Llamar a la grúa (" + eur(S.grua) + ")", "grua", {}, { confirma: "¿Llamar?" }) : null])]
                .concat(paginar("garaje", S.garaje, 4, function (x) {
                    return fila(x.nombre + (x.nombre === S.coche ? " (lo conduces)" : ""),
                        [miles(x.km) + " km contigo" + (x.km0 ? ", y " + miles(x.km0) + " de antes" : "") + ". Depósito: " + x.deposito + " litros",
                            "Ruedas: " + x.ruedas + ", al " + x.vida + " %. " + (x.sed ? "Motor cascado. " : "") + (x.taller ? "Reparar cuesta " + eur(x.taller) : "Sin daños")],
                        [x.taller ? accion("Reparar", "reparar", { coche: x.nombre }, { si: true }) : null,
                            (S.libre || S.mapa.fallo || (S.aqui && S.aqui.tipo === "gasolinera")) && x.lleno > 1
                                ? accion("Llenar " + eur(x.lleno), "repostar", { coche: x.nombre }, { si: true }) : null,
                            boton("Cambiar ruedas", function () { ui.sub.ruedas = x.nombre; alCambiar(true); }, { si: x.vida <= 20 }),
                            x.regalo ? null : accion("Vender " + eur(x.venta), "vender", { coche: x.nombre }, { confirma: "¿Vender?" })]);
                }));
        },
        tienda: function (S) {
            const mios = S.garaje.map(function (g) { return g.nombre; });
            const aqui = S.aqui && S.aqui.marcas ? S.aqui : null;
            const modo = ui.sub.tienda || "puedo";
            const l = S.coches.filter(function (c) {
                if (mios.indexOf(c.nombre) >= 0) { return false; }
                return modo === "aqui" ? aqui && c.tienda === aqui.id : modo === "todos" || (c.permitido && c.precio <= S.dinero);
            });
            const sub = elegir("tienda", [["puedo", "A tu alcance"], ["aqui", "En este local"], ["todos", "Todos"], ["ocasion", "Ocasión"]]);
            if (modo === "ocasion") { return [titulo("Coches de ocasión"), sub].concat(vistas.ocasion(S)); }
            return [titulo("Concesionarios"),
                nota(aqui ? "Estás en " + aqui.nombre + "." : "Cada marca se vende en su concesionario: ve hasta allí y para el coche para comprar."),
                sub]
                .concat(l.length ? paginar("tienda", l, 6, function (c) {
                    const s = sitio(c.tienda);
                    const puede = c.permitido && S.dinero >= c.precio;
                    const cerca = S.libre || S.mapa.fallo || (aqui && aqui.id === c.tienda);
                    return fila(c.nombre, [!c.permitido ? "Necesitas un carnet superior"
                        : S.dinero < c.precio ? "Te faltan " + eur(c.precio - S.dinero) : null,
                    s ? s.nombre + ", " + s.pueblo + ", a " + dist(metrosA([s.x, s.z])) : null],
                    [el("ve-eur", eur(c.precio)), cerca ? accion("Comprar", "comprar", { coche: c.nombre }, { si: true, no: !puede, confirma: "¿Comprar?" })
                        : accion("Ir", "ir", { id: c.tienda }, { no: enMarcha(S) })]);
                }) : [nota(modo === "aqui" ? "No estás en un concesionario." : "Nada por ahora: trabaja un poco más.")]);
        },
        lugares: function (S) {
            const modo = ui.sub.lugares || "taller";
            const l = ((mapa && mapa.sitios) || []).filter(function (s) {
                return modo === "otros" ? ["taller", "concesionario", "gasolinera", "encuentro"].indexOf(s.tipo) < 0
                    : s.tipo === modo || (modo === "taller" && (s.taller || s.ruedas));
            }).sort(function (a, b) { return metrosA([a.x, a.z]) - metrosA([b.x, b.z]); });
            return [titulo("Lugares"), elegir("lugares", SERVICIOS)].concat(paginar("lugares", l, 6, function (s) {
                const que = [s.taller ? "Reparaciones" : null, s.ruedas ? (s.ruedas < 1 ? "Neumáticos con un 15 % de descuento" : "Neumáticos") : null,
                    s.marcas ? "Vende " + (s.marcas[0] === "*" ? "el resto de marcas" : s.marcas.join(", ")) : null].filter(Boolean).join(". ");
                return fila(s.nombre, [s.pueblo + ", a " + dist(metrosA([s.x, s.z])), que || null],
                    [accion("Ir", "ir", { id: s.id }, { si: true, no: enMarcha(S) || !S.mapa.ok })]);
            }));
        },
        carnets: function (S) {
            const n = ui.sub.carnets || String(Math.min(4, S.carnet + 1));
            const c = S.carnets[Number(n)];
            const abierto = Number(n) <= S.carnet + 1;
            const sub = elegir("carnets", S.carnets.slice(1).map(function (x, i) { return [String(i + 1), x.nombre]; }), n);
            return [titulo("Carnets"), sub,
                nota((c.tope ? "Coches de hasta " + eur(c.tope) + ". " : "Cualquier coche. ") + (Number(n) <= S.carnet ? "Conseguido."
                    : abierto ? "Consigue al menos bronce en las tres pruebas." : "Se abre con el carnet anterior.")), vistas.puntos(S)]
                .concat(S.pruebas.filter(function (p) { return p.carnet === Number(n); }).map(function (p) {
                    const m = p.logro ? p.logro.medalla : 0;
                    return fila(p.titulo, [p.texto, "Bronce " + num(p.marcas[0]) + ", plata " + num(p.marcas[1]) + ", oro " + num(p.marcas[2]) + " " + p.unidad,
                        p.logro ? "Tu marca: " + num(p.logro.valor) + " " + p.unidad : null],
                    [el("ve-medalla ve-m" + m, MEDALLAS[m]), accion("Empezar", "prueba", { id: p.id }, { si: !m, no: !abierto || enMarcha(S) })]);
                }));
        },
        mapa: function () {
            const c = document.createElement("canvas");
            c.className = "ve-mapa";
            setTimeout(function () { dibujar(c); }, 0);
            const z = function (k) { return function () { ui.zoom = Math.max(0.03, Math.min(0.6, ui.zoom * k)); alCambiar(true); }; };
            return [el("ve-linea", null, [boton("Acercar", z(1.6)), boton("Alejar", z(1 / 1.6)),
                el("ve-nota", "Amarillo: destino. Rojo: radar. Azul: taller. Verde: concesionario. Naranja: gasolinera. Turquesa: parada de taxis. Morado: zona de velocidad.")]), c];
        },
        carrera: function (S) {
            const t = S.stats;
            const total = S.multas.reduce(function (a, m) { return a + m.eur; }, 0);
            const dato = function (a, b) { return el("ve-dato", null, [el("ve-dato-n", a), el("ve-dato-v", b)]); };
            const dif = el("ve-linea", null, [el("ve-dato-n", "Dificultad")].concat([["relajado", "Relajado"], ["normal", "Normal"], ["duro", "Duro"]].map(function (d) {
                const b = accion(d[1], "dificultad", { valor: d[0] });
                if (S.dificultad === d[0]) { b.className += " ve-activo"; }
                return b;
            })));
            const teclas = el("ve-linea", null, [el("ve-dato-n", "Tecla para abrir")].concat(TECLAS.map(function (k) {
                const b = boton(nombreTecla(k), function () { me.remember("tecla", k); alCambiar(true); });
                if (tecla() === k) { b.className += " ve-activo"; }
                return b;
            })));
            const sub = elegir("carrera", [["numeros", "Tus números"], ["ajustes", "Ajustes"]]);
            if (ui.sub.carrera !== "ajustes") { return [sub, el("ve-columnas", null, [
                el("ve-columna", null, [titulo("Tu carrera"), dato("Nivel", S.nivel + " (" + miles(S.xp) + " de " + miles(S.xp_nivel[1]) + " XP)"),
                    dato("Kilómetros", miles(t.km)), dato("Encargos", t.encargos + " hechos, " + t.fallidos + " fallidos"), dato("Rallys", t.rallys || 0),
                    dato("Dinero ganado", eur(t.ganado)), dato("Velocidad máxima", num(t.vmax) + " km/h"), dato("Multas recibidas", t.multas || 0)]),
                el("ve-columna", null, [titulo("Últimos movimientos")].concat(S.historial.slice(0, 8).map(function (h) { return dato(h.por, eur(h.eur)); })))]),
            titulo("Multas pendientes"),
            total ? el("ve-linea", null, [el("ve-dato-n", S.multas.length + " por " + eur(total) + ". A los 40 km se embargan con un 50 % de recargo."),
                accion("Pagar", "pagar", {}, { si: true, no: S.dinero < total })]) : nota("Ninguna.")]; }
            return [sub, titulo("Ajustes"), dif, teclas,
            el("ve-linea", null, [accion(S.libre ? "Servicios: en cualquier sitio" : "Servicios: solo en su lugar", "libre"),
                accion("Voltear mapa y flecha", "espejo")]), el("ve-linea", null, [accion("Grabar diagnóstico (3 min)", "diagnostico"),
                accion("Empezar de cero", "nueva", {}, { confirma: "¿Borrar la carrera?" })])];
        }
    };

    // ------------------------------------------------------------ otros ficheros de la app
    // calle.js y los demás se cargan antes y reciben estas piezas: así cada uno pone lo suyo sin tocar este.
    const extra = { el: el, eur: eur, num: num, dist: dist, miles: miles, minutos: minutos, boton: boton, accion: accion, fila: fila,
        nota: nota, titulo: titulo, barra: barra, paginar: paginar, elegir: elegir, enMarcha: enMarcha, metrosA: metrosA, sitio: sitio,
        habla: habla, pulsable: pulsable, ui: ui, vistas: vistas, textos: T, marcas: [], firma: [],
        me: me, EN_HUD: EN_HUD, hud: function () { return hud; }, dibujos: [],     // dibujos: se llaman en cada lectura
        tapa: function () { return null; },                                         // lo que ocupa la pantalla entera
        cambiar: function () { alCambiar(true); },
        pestana: function (id, nombre, tras) {
            let i = 0;
            while (i < PESTANAS.length && PESTANAS[i][0] !== tras) { i += 1; }
            PESTANAS.splice(i + 1, 0, [id, nombre]);
        } };
    (window.VidaEifelExtra || []).forEach(function (f) { f(extra); });

    const dibujar = function (c) {
        const x = c.getContext && c.getContext("2d");
        if (!x || !mapa || !hud) { return; }
        const caja = c.getBoundingClientRect();
        c.width = Math.round(caja.width) || 1100; c.height = Math.round(caja.height) || 560;
        const A = c.width / 2, B = c.height / 2, k = ui.zoom, s = hud.signo || 1;
        const pt = function (a, b) { return [A + (a - hud.x) * k * s, B + (b - hud.z) * k]; };
        const fuera = function (p) { return p[0] < -50 || p[1] < -50 || p[0] > c.width + 50 || p[1] > c.height + 50; };
        x.fillStyle = "#0e1010"; x.fillRect(0, 0, c.width, c.height);
        [[true, "#6b5a3e", 1.5], [false, "#c9cfcf", 2.5]].forEach(function (q) {
            x.strokeStyle = q[1]; x.lineWidth = q[2]; x.beginPath();
            mapa.aristas.forEach(function (e) {
                if (Boolean(e[3] & 1) !== q[0]) { return; }
                const a = pt(mapa.nudos[e[0]][0], mapa.nudos[e[0]][1]);
                if (fuera(a)) { return; }
                const b = pt(mapa.nudos[e[1]][0], mapa.nudos[e[1]][1]);
                x.moveTo(a[0], a[1]); x.lineTo(b[0], b[1]);
            });
            x.stroke();
        });
        if (estado && estado.ruta) {                                   // el camino hasta el destino
            x.strokeStyle = "#ffdb4a"; x.lineWidth = 6; x.beginPath();
            estado.ruta.forEach(function (q, i) {
                const p = pt(q[0], q[1]);
                if (i) { x.lineTo(p[0], p[1]); } else { x.moveTo(p[0], p[1]); }
            });
            x.stroke();
        }
        const punto = function (a, b, color, r) {
            const p = pt(a, b);
            if (fuera(p)) { return p; }
            x.fillStyle = color; x.beginPath(); x.arc(p[0], p[1], r, 0, 6.3); x.fill();
            return p;
        };
        mapa.sitios.forEach(function (q) {
            const col = q.marcas ? "#5fd98f" : q.taller || q.ruedas ? "#4aa3ff" : q.tipo === "gasolinera" ? "#ff9d3b" : q.tipo === "encuentro" ? "#45d6d6" : null;
            if (!col) { return; }
            const p = punto(q.x, q.z, col, 6);
            if (k > 0.12 && !fuera(p)) { x.font = "16px sans-serif"; x.fillText(q.nombre, p[0] + 10, p[1] + 5); }
        });
        if (estado) { extra.marcas.forEach(function (f) { f(estado, punto); }); }
        mapa.camaras.forEach(function (q) { punto(q.x, q.z, "#ff4a3b", 4); });
        if (estado && estado.guia) { punto(estado.guia.punto[0], estado.guia.punto[1], "#ffdb4a", 9); }
        const r = hud.rumbo ? Math.atan2(hud.rumbo[1], hud.rumbo[0] * s) : -1.57;
        x.fillStyle = "#ffffff"; x.beginPath();
        x.moveTo(A + 13 * Math.cos(r), B + 13 * Math.sin(r));
        x.lineTo(A + 9 * Math.cos(r + 2.5), B + 9 * Math.sin(r + 2.5));
        x.lineTo(A + 9 * Math.cos(r - 2.5), B + 9 * Math.sin(r - 2.5));
        x.fill();
    };

    // ------------------------------------------------------------ montaje
    const tecla = function () { const t = me.recall("tecla", TECLAS[0]); return TECLAS.indexOf(t) >= 0 ? t : TECLAS[0]; };

    const attach = function (root) {
        const st = { vivo: true, quitar: [] };
        const pantalla = el("ve-pantalla");
        const cabecera = el("ve-cabecera"), pestanas = el("ve-pestanas"), cuerpo = el("ve-cuerpo");
        [cabecera, pestanas, cuerpo].forEach(function (n) { pantalla.appendChild(n); });
        cajaAvisos = el("ve-avisos" + (EN_HUD ? " ve-avisos-hud" : ""));
        document.body.appendChild(pantalla);
        document.body.appendChild(cajaAvisos);
        st.quitar.push(function () {
            [pantalla, cajaAvisos].forEach(function (n) { if (n.parentNode) { n.parentNode.removeChild(n); } });
            cajaAvisos = null;
        });

        const ver = function (n, si) { const d = si ? "flex" : "none"; if (n.style.display !== d) { n.style.display = d; } };
        let firma = "", nav = null;
        const abrir = function (si) {
            abierta = si;
            pantalla.style.display = si ? "flex" : "none";
            cajaAvisos.className = "ve-avisos" + (EN_HUD && !si ? " ve-avisos-hud" : "");
            tEstado = 0; firma = "";
            if (si && !mapa && !pidiendoMapa) {
                pidiendoMapa = true;
                leer("mapa.json", function (d) { mapa = d; pidiendoMapa = false; firma = ""; pintar(); });
            }
            if (nav) { nav.leave(); nav = null; }
            if (si && L.nav && L.nav.section) {     // mando: solo en versiones nuevas del cargador
                nav = L.nav.section("vidaeifel", { selector: ".ve-pantalla .focusable", restrict: "self-only",
                    onCancel: function () { abrir(false); return true; } });
                nav.focus();
            }
            pintar();
        };
        st.quitar.push(function () { abierta = false; if (nav) { nav.leave(); } });

        const pintar = function () {
            if (!abierta || !st.vivo) { return; }
            const S = estado;
            const vista = S && hud && enLinea();
            // Repintar cambia el elemento bajo el cursor y se pierden clics: solo si algo cambia.
            const f = JSON.stringify([ui, tecla(), Boolean(mapa), vista ? [ui.tab === "mapa" ? [hud.x, hud.z] : [Math.round(hud.x / 100), Math.round(hud.z / 100)],
                hud.tarea, S.pausa, S.ruta, S.dinero, S.xp, S.ofertas, S.rally, S.garaje, S.aqui, S.grua, S.grabando, S.multas, S.carnet, S.pruebas,
                S.radares, extra.firma.map(function (f) { return f(S); }), S.historia, S.mapa.ok, S.libre, S.dificultad, S.coche, S.historial[0]] : 0]);
            if (f === firma) { return; }
            firma = f;
            cabecera.innerHTML = ""; pestanas.innerHTML = ""; cuerpo.innerHTML = "";
            cabecera.appendChild(el("ve-marca", "VIDA EIFEL"));
            if (vista) {
                cabecera.appendChild(el("ve-cab-dato", "Nivel " + S.nivel + ", " + S.carnets[S.carnet].nombre));
                cabecera.appendChild(el("ve-cab-dinero", "Dinero: " + eur(S.dinero)));
            }
            const nuevo = Boolean(vista) && S.historia.paso === "bienvenida";
            if (vista && !nuevo && S.pausa !== "modo") { cabecera.appendChild(accion(S.pausa ? "Reanudar" : "Pausar", "pausa", {}, { si: Boolean(S.pausa) })); }
            cabecera.appendChild(boton(nuevo ? "Ahora no" : "Cerrar", function () { abrir(false); }));
            const tapa = vista && !nuevo ? extra.tapa(S) : null;
            ver(pestanas, !nuevo && !tapa);
            cuerpo.className = "ve-cuerpo" + (nuevo || tapa ? " ve-centro" : "");
            if (!nuevo && ui.hoja) { ui.hoja = 0; ui.inicial = null; ui.tab = "inicio"; }
            const mitad = Math.ceil(PESTANAS.length / 2), filas = [el("ve-pestanas-f"), el("ve-pestanas-f")];
            filas.forEach(function (f) { pestanas.appendChild(f); });
            (nuevo ? [] : PESTANAS).forEach(function (p, i) {
                const b = boton(p[1], function () { ui.tab = p[0]; pintar(); });
                b.className = "ve-pestana focusable" + (ui.tab === p[0] ? " ve-activo" : "");
                filas[i < mitad ? 0 : 1].appendChild(b);
            });
            const nodos = nuevo ? bienvenida(S) : tapa ? tapa : vista ? parada(S).concat(consejo(S), vistas[ui.tab](S)) : [titulo("Esperando a Vida Eifel"),
                nota("El programa que lleva la carrera no está en marcha. Arranca solo con Windows: si lo has cerrado, ábrelo otra vez y espera unos segundos.")];
            nodos.forEach(function (n) { if (n) { cuerpo.appendChild(n); } });
            if (nav && nav.refresh) { nav.refresh(); }
        };
        const parada = function (S) {
            return S.pausa ? [el("ve-consejo", null, [el("ve-consejo-t", S.pausa === "modo" ? "Esto no es el free roam: la carrera está parada y nada de lo que hagas cuenta."
                : "Carrera en pausa: no hay desgaste, multas ni ingresos, y el panel de conducción no se ve.")])] : [];
        };
        const leidos = {};
        const consejo = function (S) {
            const id = ui.tab;
            if (S.historia.consejos.indexOf(id) >= 0) { leidos[id] = false; return []; }
            if (!T.consejos[id] || leidos[id]) { return []; }
            return [el("ve-consejo", null, [el("ve-consejo-t", T.consejos[id]),
                boton("Entendido", function () { leidos[id] = true; pedir("consejo", { id: id }); alCambiar(true); })])];
        };
        alCambiar = function () { firma = ""; pintar(); };

        // ---- panel de conducción
        const W = {};
        if (EN_HUD) {
            root.className = "ve-hud";
            const parte = function (nombre, clase, dentro) { W[nombre] = el(clase); dentro.appendChild(W[nombre]); return W[nombre]; };
            parte("dinero", "ve-h-dinero", root);
            const arriba = parte("arriba", "ve-h-arriba", root);
            parte("limite", "ve-limite", arriba);
            const textos = parte("textos", "ve-h-textos", arriba);
            parte("titulo", "ve-h-titulo", textos);
            for (let i = 0; i < 3; i++) { parte("l" + i, "ve-h-linea", textos); }
            const guia = parte("guia", "ve-h-guia", arriba);
            const flecha = parte("flecha", "ve-flecha", guia);
            flecha.appendChild(el("ve-flecha-p"));
            parte("resto", "ve-h-resto", guia);
            const b = parte("barra", "ve-barra", root);
            W.barraI = el("ve-barra-i"); b.appendChild(W.barraI);
            parte("taller", "ve-h-taller", root);
            parte("pie", "ve-h-pie", root);
            const panel = me.panel(root, function () {});
            st.quitar.push(function () { panel.stop(); });
        }
        // ---- Lola habla mientras conduces: una vez por misión y sin tapar la carretera
        let dialogo = null;
        const callar = function () { if (dialogo) { if (dialogo.parentNode) { dialogo.parentNode.removeChild(dialogo); } dialogo = null; } };
        st.quitar.push(callar);
        const hablar = function () {
            const M = enLinea() && hud.vivo && !hud.online && !hud.pausa ? hud.mision : null;
            if (abierta) { callar(); }
            if (!M || !M.texto || abierta || me.recall("dialogo", "") === M.id) { return; }
            me.remember("dialogo", M.id);
            callar();
            const n = el("ve-dialogo", null, [habla([M.texto], M.objetivo ? [el("ve-dialogo-o", "Objetivo: " + M.objetivo)] : [])]);
            document.body.appendChild(n);
            dialogo = n;
            setTimeout(function () { if (dialogo === n) { callar(); } }, 15000);
        };
        const poner = function (n, t) { if (n.textContent !== t) { n.textContent = t; } };
        const clase = function (n, c) { if (n.className !== c) { n.className = c; } };
        const pintarHud = function () {
            const h = hud, on = enLinea();
            // En pausa, antes de empezar la carrera o en un circuito, el panel no estorba.
            const oculto = modo() === "timing" || (on && Boolean(h.pausa));
            const v = oculto ? "hidden" : "visible";
            if (root.style.visibility !== v) { root.style.visibility = v; }
            if (oculto) { return; }
            poner(W.dinero, on ? "Dinero: " + eur(h.dinero) : "");
            ver(W.dinero, Boolean(on));
            const M = on && !h.online && h.mision && h.mision.objetivo ? h.mision : null;
            const t = on && (h.tarea || (M && { titulo: M.titulo, lineas: [M.objetivo, h.aqui || ""], mal: false, barra: null }));
            ver(W.limite, Boolean(on && h.limite));
            if (on && h.limite) {
                poner(W.limite, String(h.limite));
                clase(W.limite, "ve-limite" + (h.kmh > h.limite + 6 ? " ve-exceso" : ""));
            }
            poner(W.titulo, !on ? "Vida Eifel" : h.online ? "Carrera en pausa" : t ? t.titulo : "Sin tarea");
            clase(W.titulo, "ve-h-titulo" + (t && t.mal ? " ve-h-mal" : ""));
            const l = !on ? ["Esperando al programa"] : h.online ? ["Sesión online"] : t ? t.lineas : [h.aqui ? h.aqui : "", ""];
            for (let i = 0; i < 3; i++) { poner(W["l" + i], l[i] || ""); ver(W["l" + i], Boolean(l[i])); }
            const g = on && h.angulo !== null && h.resto !== null;
            ver(W.guia, g);
            if (g) { W.flecha.style.transform = "rotate(" + h.angulo + "deg)"; poner(W.resto, dist(h.resto)); }
            const conBarra = Boolean(t) && t.barra !== null;
            ver(W.barra, conBarra);
            if (conBarra) { W.barraI.style.width = Math.round(t.barra) + "%"; }
            const T1 = on && h.taller;
            ver(W.taller, Boolean(T1));
            if (T1) { poner(W.taller, "Taller más cercano: " + T1.nombre + ", a " + dist(T1.dist)); }
            const pie = on && h.extra ? [h.extra] : [];
            if (on && h.coche && h.coche.gas <= h.coche.reserva) { pie.push("Gasolina " + h.coche.gas + " litros"); }
            if (on && h.puntos <= 6) { pie.push("Puntos " + h.puntos); }
            if (on && h.radar) { pie.push("Radar a " + dist(h.radar.dist) + ", límite " + h.radar.limite); }
            if (on && h.coche && h.coche.vida < 40) { pie.push("Ruedas al " + h.coche.vida + " %"); }
            if (on && h.coche && h.coche.dano > 20) { pie.push("Daños " + h.coche.dano); }
            if (on && h.multas) { pie.push("Multas " + eur(h.multas)); }
            pie.push(nombreTecla(tecla()) + ": abrir carrera");
            poner(W.pie, pie.join("  |  "));
            clase(W.pie, "ve-h-pie" + (on && ((h.radar && h.kmh > h.radar.limite) || (h.coche && h.coche.mal)) ? " ve-h-mal" : ""));
        };

        // ---- lectura periódica
        let reloj = 0;
        // "timing" en los circuitos y "freeroam" en el mundo abierto; el juego tarda un momento en decirlo.
        const modo = function () {
            const M = window.ModelUIState;
            return EN_HUD && M && typeof M.gamemode === "string" ? M.gamemode : null;
        };
        let tModo = 0;
        const decirModo = function () {
            const m = modo();
            if ((m !== "timing" && m !== "freeroam") || !hud || !enLinea() || (hud.pausa === "modo") === (m === "timing") || Date.now() - tModo < 5000) { return; }
            tModo = Date.now();
            pedir("modo", { libre: m === "freeroam" }, true);
        };
        const ciclo = function () {
            leer("hud.json", function (d) {
                if (!st.vivo) { return; }
                if (d && d.t) { hud = d; respuestas(); eventos(); }
                if (EN_HUD && hud) { pintarHud(); hablar(); }
                if (hud) { extra.dibujos.forEach(function (f) { f(hud, abierta || Boolean(hud.pausa), enLinea()); }); }
                decirModo();
                const viejo = Date.now() - tEstado > 3000;
                if (abierta && hud && (viejo || hud.v !== vEstado)) {
                    const v = hud.v;
                    tEstado = Date.now();
                    leer("estado.json", function (e) { if (e && st.vivo) { estado = e; vEstado = v; pintar(); } });
                }
                pintar();
                reloj = setTimeout(ciclo, EN_HUD && hud && hud.vivo ? 200 : abierta ? 400 : 1000);
            });
        };
        st.quitar.push(function () { clearTimeout(reloj); });

        // ---- entradas: menú principal, menú de pausa y tecla
        if (L.page === "ingame.html") {
            st.quitar.push(L.pages.after("ks-pausemenu", "onTemplateLoaded", function (menu) {
                const salir = menu.querySelector("#btnExit");
                if (!salir) { me.log("el menú de pausa ha cambiado: no encuentro dónde poner el botón"); return null; }
                const b = L.pages.button({ label: "VIDA EIFEL", onPress: function () { abrir(true); }, owner: "vidaeifel" });
                salir.parentNode.insertBefore(b, salir);
                return function () { if (b.parentNode) { b.parentNode.removeChild(b); } };
            }, { owner: "vidaeifel" }));
        }
        if (!EN_HUD) {
            const caja = el("ve-entrada");
            caja.appendChild(L.pages.button({ label: L.page === "menu.html" ? "VIDA EIFEL" : "VIDA EIFEL: RUEDAS Y TALLER", owner: "vidaeifel",
                onPress: function () { if (enGaraje()) { ui.tab = "garaje"; } abrir(true); } }));
            document.body.appendChild(caja);
            if (L.page !== "menu.html") {
                let antes = null;
                const mirar = function () {
                    const si = enGaraje();
                    if (si !== antes) {
                        antes = si;
                        ver(caja, si);
                        if (si) { me.log("garaje del juego encontrado en " + L.page); }
                        if (!CONOCIDA) { if (si) { ciclo(); } else { clearTimeout(reloj); } }
                    }
                };
                mirar();
                const t = setInterval(mirar, 1000);
                st.quitar.push(function () { clearInterval(t); });
            }
            st.quitar.push(function () { if (caja.parentNode) { caja.parentNode.removeChild(caja); } });
        }
        if (EN_HUD) { st.quitar.push(L.keys.bind(tecla, function () { if (abierta || modo() !== "timing") { abrir(!abierta); } })); }
        const escape = function (e) {
            if (abierta && L.keys.is(e, "Escape")) { e.stopPropagation(); e.preventDefault(); abrir(false); }
        };
        document.addEventListener("keydown", escape, true);
        st.quitar.push(function () { document.removeEventListener("keydown", escape, true); });
        abrir(false);
        if (CONOCIDA) { ciclo(); }
        return st;
    };
    const detach = function (st) {
        st.vivo = false;
        st.quitar.forEach(function (f) { if (typeof f === "function") { f(); } });
    };
    me.mount(attach, detach);
}());
