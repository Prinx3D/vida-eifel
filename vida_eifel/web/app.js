"use strict";
const $ = (id) => document.getElementById(id);
const eur = (n) => Math.round(n).toLocaleString("es-ES", { useGrouping: "always" }) + " €";
const num = (n) => n.toLocaleString("es-ES", { maximumFractionDigits: 1 });
const MED = ["Sin medalla", "Bronce", "Plata", "Oro"];
let S = null, tab = "ruta", visto = -1, escala = 0.12, caidas = 0;
let red = { nudos: [], aristas: [] };

// Crea elementos sin innerHTML: los nombres de coche vienen del juego (mods incluidos).
function el(tag, props = {}, ...hijos) {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...hijos.filter((h) => h !== null && h !== undefined && h !== false));
  return e;
}
const boton = (texto, accion, datos, opc = {}) =>
  el("button", { textContent: texto, className: opc.si ? "si" : "", disabled: !!opc.no, onclick: () => {
    if (!opc.confirma || confirm(opc.confirma)) hacer(accion, datos);
  } });

async function hacer(accion, datos = {}) {
  try {
    const r = await fetch("/api/" + accion, { method: "POST", headers: { "X-Vida-Eifel": "1" }, body: JSON.stringify(datos) });
    if (!r.ok) aviso((await r.json()).error, "mal");
  } catch { aviso("Vida Eifel no responde", "mal"); }
  refrescar();
}
function aviso(texto, tipo) {
  const d = el("div", { textContent: texto, className: tipo });
  $("avisos").append(d);
  setTimeout(() => d.remove(), 6000);
}
// Solo repinta si cambia el contenido, para no perder el foco ni los clics.
const firmas = {};
function pintar(id, datos, hijos) {
  const f = JSON.stringify(datos);
  if (firmas[id] === f) return;
  firmas[id] = f;
  $(id).replaceChildren(...hijos().filter(Boolean));
}
const reloj = (s) => (s < 0 ? "−" : "") + Math.floor(Math.abs(s) / 60) + ":" + String(Math.floor(Math.abs(s) % 60)).padStart(2, "0");
const dist = (m) => (m >= 1000 ? num(m / 1000) + " km" : Math.round(m / 10) * 10 + " m");

function tablon() {
  const a = S.encargo, p = S.prueba;
  if (p) return pintar("tablon", p, () => [el("div", { className: "activo" },
    el("h2", { textContent: p.titulo }), el("p", { textContent: p.guia }),
    el("div", { className: "grande", textContent: p.valor === null ? "–" : num(p.valor) + " " + p.unidad }),
    el("p", { textContent: `Bronce ${num(p.marcas[0])} · Plata ${num(p.marcas[1])} · Oro ${num(p.marcas[2])}` }),
    boton("Cancelar prueba", "abandonar"))]);
  if (a) {
    const datos = [a.fase, a.texto, a.resto, Math.floor(a.t * 2), Math.round(a.sat)];
    return pintar("tablon", datos, () => {
      const barra = el("i", { className: a.sat < 40 ? "mal" : "" });
      barra.style.width = a.sat + "%";
      return [el("div", { className: "activo" },
        el("h2", { textContent: a.nombre }), el("p", { textContent: a.texto }),
        el("div", { className: "grande", textContent: dist(a.resto) }),
        el("p", { textContent: a.fase === "recogida" ? "Ve al punto de recogida y detén el coche."
          : a.marcas ? `${num(a.t)} s (oro ${num(a.marcas[2])} · plata ${num(a.marcas[1])} · bronce ${num(a.marcas[0])})`
          : `Tiempo restante ${reloj(a.limite - a.t)}` }),
        el("p", { textContent: `Satisfacción ${Math.round(a.sat)} % · ${eur(a.pago)}` }),
        el("div", { className: "barra" }, barra), boton("Abandonar", "abandonar", {}, { confirma: "¿Abandonar el encargo?" }))];
    });
  }
  pintar("tablon", [S.ofertas, S.km_red, S.vivo, S.permitido], () => {
    const cab = el("h2", { textContent: "Encargos cerca de ti" });
    if (S.km_red < S.km_min) return [cab, el("p", { className: "nota", textContent:
      `Primero conoce la zona: llevas ${num(S.km_red)} de ${num(S.km_min)} km. Los encargos usan solo carreteras por las que ya has pasado, así que cuanto más explores, más variados serán.` })];
    if (!S.ofertas.length) return [cab, el("p", { className: "nota", textContent: S.coche && !S.permitido
      ? "Tu carnet no cubre este coche. Coge otro más modesto o sube de carnet." : "Conduce un momento y aparecerán clientes." })];
    return [cab, ...S.ofertas.map((o, i) => el("div", { className: "fila" },
      el("div", {}, el("b", { textContent: `${i + 1}. ${o.nombre}` }), el("p", { textContent: o.texto }),
        el("p", { textContent: `${num(o.km)} km · recogida a ${num(o.a_recogida)} km` + (o.marcas ? "" : ` · ${reloj(o.limite)} min`) })),
      el("div", {}, el("div", { className: "eur", textContent: eur(o.pago) }), boton("Aceptar", "aceptar", { id: o.id }, { si: true })))),
      boton("Buscar otros", "renovar")];
  });
}

function carnets() {
  pintar("carnets", [S.pruebas, S.carnet, !!S.prueba, S.vivo], () => S.carnets.slice(1).flatMap((c, i) => {
    const n = i + 1, abierto = n <= S.carnet + 1;
    return [el("h2", { textContent: c.nombre + (n <= S.carnet ? " · conseguido" : "") }),
      el("p", { className: "nota", textContent: (c.tope ? `Coches de hasta ${eur(c.tope)}.` : "Cualquier coche.") +
        (abierto ? " Bronce en las tres pruebas para conseguirlo." : " Se abre con el carnet anterior.") }),
      el("div", { className: "rejilla" }, ...S.pruebas.filter((p) => p.carnet === n).map((p) => {
        const m = p.logro ? p.logro.medalla : 0;
        return el("div", { className: "fila" }, el("div", {}, el("b", { textContent: p.titulo }), el("p", { textContent: p.texto }),
          el("p", { textContent: p.marcas.map(num).join(" / ") + " " + p.unidad + (p.logro ? ` · tu marca ${num(p.logro.valor)}` : "") })),
          el("div", { className: "acc" }, el("span", { className: "med m" + m, textContent: MED[m] }),
            boton("Empezar", "prueba", { id: p.id }, { si: !m, no: !abierto || !S.vivo })));
      }))];
  }));
}

function coches() {
  // El kilometraje cambia sin parar: se redondea para no repintar mientras se conduce.
  const g = S.garaje.map((c) => ({ ...c, km: Math.round(c.km), venta: Math.round(c.venta / 10) * 10 }));
  pintar("coches", [g, S.coches, S.dinero, S.coche], () => [
    el("h2", { textContent: "Tu garaje" }),
    g.length ? el("div", { className: "rejilla" }, ...g.map((c) => el("div", { className: "fila" },
      el("div", {}, el("b", { textContent: c.nombre }), el("p", { textContent: `${num(c.km)} km contigo · ` + (c.taller ? `taller ${eur(c.taller)}` : "sin daños") })),
      el("div", { className: "acc" }, c.taller > 0 && boton("Reparar", "reparar", { coche: c.nombre }, { si: true }),
        boton("Vender por " + eur(c.venta), "vender", { coche: c.nombre }, { confirma: `¿Vender ${c.nombre}?` })))))
      : el("p", { className: "nota", textContent: "Aún no tienes coche. Mientras, puedes trabajar con cualquiera que cubra tu carnet: es de alquiler y te quedas con el 60 % de cada encargo." }),
    el("h2", { textContent: "Concesionario" }),
    el("div", { className: "rejilla" }, ...S.coches.filter((c) => !S.garaje.some((x) => x.nombre === c.nombre)).map((c) => el("div", { className: "fila" },
      el("div", {}, el("b", { textContent: c.nombre }), el("p", { textContent: !c.permitido ? "Necesitas un carnet superior"
        : S.dinero < c.precio ? "Te faltan " + eur(c.precio - S.dinero) : "Disponible" }),
        !c.catalogo && el("p", {}, "Coche fuera del catálogo. ", el("button", { textContent: "Poner precio", onclick: () => {
          const v = prompt("Precio en euros para " + c.nombre, c.precio);
          if (v && Number(v) > 0) hacer("precio", { coche: c.nombre, euros: Number(v) });
        } }))),
      el("div", {}, el("div", { className: "eur", textContent: eur(c.precio) }),
        boton("Comprar", "comprar", { coche: c.nombre }, { si: true, no: !c.permitido || S.dinero < c.precio, confirma: `¿Comprar ${c.nombre} por ${eur(c.precio)}?` })))))]);
}

function perfil() {
  const t = S.stats;
  pintar("perfil", [S.historial, S.dificultad, S.signo, Math.round(t.km), t.encargos, S.xp], () => {
    const sel = el("select", { id: "dif", onchange: (e) => hacer("dificultad", { valor: e.target.value }) },
      ...[["relajado", "Relajado (pagan un 30 % más)"], ["normal", "Normal"], ["duro", "Duro (pagan un 20 % menos)"]]
        .map(([v, x]) => el("option", { value: v, textContent: x, selected: v === S.dificultad })));
    const tabla = (filas) => el("table", {}, ...filas.map(([a, b]) => el("tr", {}, el("td", { textContent: a }), el("td", { textContent: b }))));
    return [el("h2", { textContent: "Tu carrera" }), tabla([["Kilómetros conducidos", num(Math.round(t.km))], ["Carretera descubierta", num(S.km_red) + " km"],
      ["Encargos completados", t.encargos], ["Encargos fallidos", t.fallidos], ["Dinero ganado", eur(t.ganado)], ["Velocidad máxima", num(t.vmax) + " km/h"],
      ["Retos con oro", `${S.radares.filter((r) => r.medalla === 3).length} de ${S.radares.length}`]]),
      el("h2", { textContent: "Ajustes" }), el("p", {}, el("label", { htmlFor: "dif", textContent: "Dificultad " }), sel),
      el("p", { className: "nota" }, "¿El mapa sale en espejo o la flecha señala al revés? ", boton("Voltear mapa", "espejo")),
      el("h2", { textContent: "Últimos movimientos" }),
      S.historial.length ? tabla(S.historial.slice(0, 15).map((h) => [h.por, (h.eur > 0 ? "+" : "") + eur(h.eur)])) : el("p", { className: "nota", textContent: "Todavía no has ganado ni gastado nada." })];
  });
}

function mapa() {
  const c = $("mapa"), r = c.getBoundingClientRect(), k = devicePixelRatio || 1;
  if (!r.width) return;
  if (c.width !== Math.round(r.width * k)) c.width = Math.round(r.width * k);
  if (c.height !== Math.round(r.height * k)) c.height = Math.round(r.height * k);
  const x = c.getContext("2d"), css = getComputedStyle(document.documentElement), col = (n) => css.getPropertyValue(n).trim();
  x.setTransform(k, 0, 0, k, 0, 0);
  x.clearRect(0, 0, r.width, r.height);
  const pt = (p) => [r.width / 2 + (p[0] - S.x) * escala * S.signo, r.height / 2 + (p[1] - S.z) * escala];
  x.lineCap = x.lineJoin = "round";
  const trazo = (lista, color, ancho) => {
    x.beginPath();
    for (const [a, b] of lista) { if (!red.nudos[a] || !red.nudos[b]) continue; x.moveTo(...pt(red.nudos[a])); x.lineTo(...pt(red.nudos[b])); }
    x.strokeStyle = color; x.lineWidth = ancho; x.stroke();
  };
  trazo(red.aristas, col("--via-borde"), 6);
  trazo(red.aristas, col("--via"), 4);
  if (S.encargo && S.encargo.ruta) trazo(S.encargo.ruta.slice(1).map((n, i) => [S.encargo.ruta[i], n]), "#f5c518", 5);
  for (const q of S.radares) { const [a, b] = pt(q.punto); x.fillStyle = q.medalla === 3 ? col("--suave") : col("--mal"); x.fillRect(a - 5, b - 5, 10, 10); }
  const marca = (p, t) => { const [a, b] = pt(p); x.beginPath(); x.arc(a, b, 11, 0, 7); x.fillStyle = "#f5c518"; x.fill(); x.strokeStyle = "#17231d"; x.lineWidth = 2; x.stroke();
    x.fillStyle = "#17231d"; x.font = "600 13px Segoe UI,sans-serif"; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(t, a, b + 1); };
  if (S.encargo) marca(S.encargo.objetivo, S.encargo.fase === "recogida" ? "R" : "D");
  else S.ofertas.forEach((o, i) => marca(o.punto, String(i + 1)));
  if (S.coche) {
    x.save(); x.translate(r.width / 2, r.height / 2);
    if (S.rumbo) x.rotate(Math.atan2(S.rumbo[1], S.rumbo[0] * S.signo) + Math.PI / 2);
    x.beginPath(); x.moveTo(0, -13); x.lineTo(9, 11); x.lineTo(0, 6); x.lineTo(-9, 11); x.closePath();
    x.fillStyle = "#1c5fa8"; x.fill(); x.strokeStyle = "#fff"; x.lineWidth = 2; x.stroke(); x.restore();
  }
}

function cabecera() {
  $("dinero").textContent = eur(S.dinero);
  $("nivel").textContent = `Nivel ${S.nivel} · ${S.carnets[S.carnet].nombre}`;
  const e = $("estado");
  e.className = S.coche && !S.permitido ? "mal" : "";
  e.textContent = S.online ? "Sesión online: la carrera está en pausa." : !S.vivo ? "Esperando al juego. Abre Assetto Corsa EVO y entra en el free roam."
    : `${S.coche} (${S.propio ? "tuyo" : S.permitido ? "alquiler" : "tu carnet no lo cubre"}) · ${S.kmh} km/h · ${S.hora}`;
  for (const v of S.eventos) if (v.n > visto) { if (visto >= 0) aviso(v.texto, v.tipo); visto = v.n; }
  if (visto < 0) visto = 0;
}

function pintarTodo() {
  cabecera();
  ({ ruta: () => { tablon(); mapa(); }, carnets, coches, perfil })[tab]();
}
async function refrescar() {
  try {
    const n = await (await fetch("/api/estado")).json();
    if (caidas > 3) { visto = -1; red = { nudos: [], aristas: [] }; }
    S = n; caidas = 0;
    pintarTodo();
  } catch (e) {
    if (e instanceof TypeError && ++caidas > 3) { $("estado").className = "mal"; $("estado").textContent = "Vida Eifel está cerrado. Ábrelo de nuevo para continuar."; }
    else if (!(e instanceof TypeError)) console.error(e);
  }
}
async function pedirMapa(todo) {
  try {
    const d = await (await fetch("/api/mapa?desde=" + (todo ? 0 : red.nudos.length))).json();
    if (d.desde === 0) red = { nudos: d.nudos, aristas: d.aristas };
    else { red.nudos.push(...d.nudos); red.aristas.push(...d.aristas); }
  } catch { /* el estado ya avisa */ }
}
document.querySelectorAll("nav button").forEach((b) => b.addEventListener("click", () => {
  tab = b.dataset.tab;
  document.querySelectorAll("main > section").forEach((s) => (s.hidden = s.id !== tab));
  marcar(); if (S) pintarTodo();
}));
const marcar = () => document.querySelectorAll("nav button").forEach((b) => b.dataset.tab === tab ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current"));
$("mas").onclick = () => { escala = Math.min(1, escala * 1.4); };
$("menos").onclick = () => { escala = Math.max(0.015, escala / 1.4); };
marcar(); refrescar(); pedirMapa(true);
setInterval(refrescar, 250); setInterval(() => pedirMapa(false), 2000); setInterval(() => pedirMapa(true), 30000);
