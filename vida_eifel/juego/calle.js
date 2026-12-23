/*
 * Retos, ocasión, seguros, garajes y puntos del carnet. Se añade a vida.js por VidaEifelExtra:
 * cada función de esa lista recibe las piezas de la interfaz y pone sus pestañas.
 */
(function () {
    "use strict";
    window.VidaEifelExtra = window.VidaEifelExtra || [];
    window.VidaEifelExtra.push(function (A) {
        const el = A.el, eur = A.eur, num = A.num, dist = A.dist, miles = A.miles, fila = A.fila, nota = A.nota;
        const titulo = A.titulo, boton = A.boton, accion = A.accion, paginar = A.paginar, elegir = A.elegir, ui = A.ui;
        const MEDALLAS = ["Sin medalla", "Bronce", "Plata", "Oro"];
        const medalla = function (m) { return el("ve-medalla ve-m" + m, MEDALLAS[m]); };
        const marcas = function (m) { return "Bronce " + m[0] + ", plata " + m[1] + ", oro " + m[2] + " km/h"; };
        const cerca = function (S, id) { return S.libre || S.mapa.fallo || (S.aqui && S.aqui.id === id); };
        const irA = function (S, id) { return accion("Ir", "ir", { id: id }, { no: A.enMarcha(S) || !S.mapa.ok }); };

        A.pestana("retos", "Retos", "rally");
        A.firma.push(function (S) { return [S.calle, S.mercado]; });

        A.vistas.retos = function (S) {
            const modo = ui.sub.retos || "zonas";
            const cab = [titulo("Retos"), elegir("retos", [["zonas", "Velocidad media"], ["radares", "Velocidad punta"], ["graneros", "Coches abandonados"]])];
            if (modo === "graneros") { return cab.concat(graneros(S)); }
            if (modo === "radares") {
                cab.push(nota("Aparecen al descubrir carreteras. Pasa por el punto a la mayor velocidad que puedas."));
                return cab.concat(S.radares.length ? paginar("radares", S.radares, 6, function (r) {
                    return fila("Reto a " + dist(A.metrosA(r.punto)), [marcas(r.marcas), r.mejor ? "Tu marca: " + r.mejor + " km/h" : null], [medalla(r.medalla)]);
                }) : [nota("Aún no has encontrado ninguno. Explora carreteras nuevas.")]);
            }
            cab.push(nota("Cruza la zona de punta a punta, en cualquier sentido. Cuenta la media; un golpe la anula. Los radares y la policía siguen multando."));
            const l = S.calle.zonas.slice().sort(function (a, b) { return lejos(a) - lejos(b); });
            return cab.concat(l.length ? paginar("zonas", l, 5, function (z) {
                return fila(z.nombre, [num(z.m / 1000) + " km, a " + dist(lejos(z)), marcas(z.marcas), z.mejor ? "Tu mejor media: " + z.mejor + " km/h" : null],
                    [medalla(z.medalla), accion("Ir", "ir_zona", { id: z.id }, { si: !z.medalla, no: A.enMarcha(S) })]);
            }) : [nota("Aparecen cuando el juego te sitúa en el mapa.")]);
        };
        const lejos = function (z) { return Math.min(A.metrosA(z.puntas[0]), A.metrosA(z.puntas[1])); };

        const graneros = function (S) {
            const l = S.mercado.graneros;
            const n = l.filter(function (g) { return g.estado && g.estado !== "pista"; }).length;
            return [nota("Hay " + l.length + " coches olvidados en el monte y has encontrado " + n + ". Las pistas llegan al descubrir carreteras. Ve despacio por la zona marcada.")]
                .concat(l.map(function (g) {
                    if (!g.estado) { return fila("Sin pistas", ["Te faltan " + num(g.falta) + " km de carretera nueva"]); }
                    if (g.estado === "pista") { return fila("Un coche abandonado", [g.texto], [accion("Ir a la zona", "ir_pista", { n: g.n }, { si: true, no: A.enMarcha(S) })]); }
                    if (g.estado !== "abandonado") { return fila(g.coche, [g.estado === "restaurado" ? "Restaurado: está en tu garaje" : "Lo vendiste como estaba"]); }
                    return fila(g.coche, ["Restaurarlo cuesta " + eur(g.restaurar) + ", en un taller", g.permitido ? null : "Necesitas un carnet superior para quedártelo"],
                        [accion("Restaurar", "restaurar", { n: g.n }, { si: true, no: !g.permitido || S.dinero < g.restaurar, confirma: "¿Restaurar?" }),
                            accion("Vender " + eur(g.chatarra), "chatarra", { n: g.n }, { confirma: "¿Vender?" })]);
                }));
        };

        A.vistas.ocasion = function (S) {
            const M = S.mercado, aqui = cerca(S, M.campa), s = A.sitio(M.campa);
            const cab = [nota("Coches usados, más baratos y con sorpresa: págales una revisión antes de comprar. La lista cambia cada semana, o en " + M.ocasion_km + " km."),
                aqui ? null : el("ve-linea", null, [el("ve-dato-n", "Están en " + (s ? s.nombre + ", a " + dist(A.metrosA([s.x, s.z])) : "Motor Milk")), irA(S, M.campa)])];
            return cab.concat(M.ocasion.length ? M.ocasion.map(function (o) {
                return fila(o.coche, [miles(o.km) + " km", o.visto ? o.tara : "Estado desconocido", o.permitido ? null : "Necesitas un carnet superior"],
                    [el("ve-eur", eur(o.precio)), o.visto ? null : accion("Revisar " + eur(M.revisar), "revisar", { id: o.id }, { no: !aqui || S.dinero < M.revisar }),
                        accion("Comprar", "ocasion", { id: o.id }, { si: true, no: !aqui || !o.permitido || S.dinero < o.precio, confirma: "¿Comprar?" })]);
            }) : [nota("Ahora mismo no queda ninguno. Vuelve más adelante.")]);
        };

        A.vistas.garaje_sub = function (S, modo) {
            const M = S.mercado;
            if (modo === "seguros") {
                return [nota("Cada seguro cubre un coche durante " + M.seguro_km + " km. No admiten coches averiados. " +
                    M.seguros.map(function (s) { return s.nombre + ": " + s.texto; }).join(" "))]
                    .concat(S.garaje.length ? paginar("seguros", S.garaje, 6, function (c) {
                        return fila(c.nombre, [c.seguro ? c.seguro.nombre + ", quedan " + c.seguro.km + " km" : "Sin seguro"], c.seguro ? [] :
                            M.seguros.map(function (s) {
                                return accion(s.nombre + " " + eur(c.primas[s.id]), "seguro", { coche: c.nombre, tipo: s.id }, { no: S.dinero < c.primas[s.id], confirma: "¿Contratar?" });
                            }));
                    }) : [nota("Aún no tienes coches.")]);
            }
            return [nota("Tienes " + S.garaje.length + " coches y " + M.plazas + " plazas, " + M.base + " de ellas en el patio de Lola. Los garajes se compran en persona.")]
                .concat(M.garajes.map(function (g) {
                    const s = A.sitio(g.id), aqui = cerca(S, g.id);
                    return fila(g.nombre, [g.plazas + " plazas" + (s ? ", a " + dist(A.metrosA([s.x, s.z])) : "")], g.mio ? [el("ve-medalla ve-m3", "Tuyo")] :
                        [el("ve-eur", eur(g.precio)), aqui ? accion("Comprar", "garaje", { id: g.id }, { si: true, no: S.dinero < g.precio, confirma: "¿Comprar?" }) : irA(S, g.id)]);
                }));
        };

        A.vistas.puntos = function (S) {
            const p = S.calle.puntos;
            const texto = p.retirado ? "Sin pasajeros ni compras de coches hasta llegar a " + p.vuelta + " puntos."
                : p.n === p.tope ? "Los pierdes al correr mucho o al saltarte un control." : "Recuperas uno cada " + p.km_punto + " km sin infracciones.";
            return fila("Puntos: " + p.n + " de " + p.tope, [texto], [p.n === p.tope ? null : p.curso !== null ? el("ve-medalla ve-m3", "Curso en marcha")
                : accion("Curso " + eur(p.precio), "curso", {}, { si: p.retirado, no: S.dinero < p.precio || !S.mapa.ok, confirma: "¿Pagar?" })]);
        };

        A.marcas.push(function (S, punto) {
            S.calle.zonas.forEach(function (z) { punto(z.puntas[0][0], z.puntas[0][1], "#c58bff", 5); punto(z.puntas[1][0], z.puntas[1][1], "#c58bff", 5); });
            S.mercado.graneros.forEach(function (g) { if (g.zona) { punto(g.zona[0], g.zona[1], "rgba(255, 219, 74, 0.3)", Math.max(8, 270 * ui.zoom)); } });
        });
    });
}());
