/* Billetera: panel de decisión, práctica e historial.
   La contabilidad oficial la hace el servidor (cerrar_ronda en __init__.py);
   aquí solo se muestra. */
(function () {
  const V = window.js_vars;
  const $ = (id) => document.getElementById(id);
  const puntos = (c) => V.puntosMax * (1 - Math.exp(-c / V.curvatura));
  const uno = (x) => x.toFixed(1);

  // ── Curva de puntos ────────────────────────────────────────────────────
  const G = { x0: 34, x1: 308, y0: 134, y1: 24, max: 200 };
  const cx = (c) => G.x0 + ((G.x1 - G.x0) * Math.min(c, G.max)) / G.max;
  const cy = (p) => G.y0 - ((G.y0 - G.y1) * p) / V.puntosMax;

  function dibujarCurva(gasto) {
    let d = "";
    for (let c = 0; c <= G.max; c += 4) d += (c ? "L" : "M") + cx(c) + " " + cy(puntos(c));
    let s = "";
    for (const p of [0, 50, 100])
      s += `<line x1="${G.x0}" x2="${G.x1}" y1="${cy(p)}" y2="${cy(p)}" stroke="#d9dee7"/>
            <text x="${G.x0 - 6}" y="${cy(p) + 4}" text-anchor="end">${p}</text>`;
    for (const c of [0, 50, 100, 150, 200])
      s += `<text x="${cx(c)}" y="${G.y0 + 16}" text-anchor="middle">${c}</text>`;
    s += `<text x="${G.x1}" y="${G.y0 + 33}" text-anchor="end">Gasto en la ronda</text>`;
    s += `<text x="0" y="10">Puntos</text>`;
    s += `<path d="${d}" fill="none" stroke="#566074" stroke-width="2"/>`;
    if (gasto !== null) {
      const x = cx(gasto), y = cy(puntos(gasto));
      s += `<path d="M${x} ${G.y0}V${y}H${G.x0}" fill="none" stroke="#eb6834" stroke-width="1.5"/>
            <circle cx="${x}" cy="${y}" r="6" fill="#eb6834" stroke="#fff" stroke-width="2"/>`;
    }
    $("curva").innerHTML = s;
  }

  // ── Panel de reparto ───────────────────────────────────────────────────
  let R; // ronda en pantalla
  let fondo = null;
  let movio = false;
  let inicio = performance.now();

  const tasa = Math.round(V.tasa * 100) + "%";

  function abrir(ronda) {
    R = ronda;
    R.disponible = R.fondoInicial + R.ingreso - R.emergencia;
    movio = false;
    inicio = performance.now();
    $("v-fondo").textContent = R.fondoInicial;
    $("v-ingreso").textContent = "+" + R.ingreso;
    $("t-emergencia").textContent = R.emergencia ? "Emergencia" : "Sin emergencia";
    $("v-emergencia").textContent = R.emergencia ? "−" + R.emergencia : "0";
    $("caja-emergencia").classList.toggle("hay-emergencia", R.emergencia > 0);
    $("v-disponible").textContent = R.disponible;

    const aviso = {
      default: `El ${tasa} de tu ingreso (${R.sugerido}) ya está marcado para tu fondo. Puedes cambiarlo sin costo.`,
      obligatorio: `El ${tasa} de tu ingreso (${R.sugerido}) ya pasó a tu fondo. No puedes sacarlo en esta ronda.`,
    }[V.tratamiento];
    $("aviso").hidden = !aviso;
    $("aviso").textContent = aviso || "";

    const d = $("deslizador");
    d.min = 0;
    d.max = R.disponible;
    d.value = Math.round(R.disponible / 2);
    fijar(R.preseleccion);
  }

  function fijar(valor, origen) {
    fondo = valor === null ? null : Math.min(Math.max(Math.round(valor), R.fondoMinimo), R.disponible);
    const vacio = fondo === null;
    $("reparto").classList.toggle("sin-elegir", vacio);
    $("confirmar").disabled = vacio;
    if (origen !== "in-fondo") $("in-fondo").value = vacio ? "" : fondo;
    if (origen !== "in-gasto") $("in-gasto").value = vacio ? "" : R.disponible - fondo;
    if (!vacio) {
      $("deslizador").value = fondo;
      // Alinea el borde de los tramos con el centro del control (14px de ancho)
      const f = R.disponible ? fondo / R.disponible : 0;
      $("tramo-fondo").style.width = `calc(${f * 100}% + ${(0.5 - f) * 14 - 2}px)`;
    }
    dibujarCurva(vacio ? null : R.disponible - fondo);
    $("lectura").innerHTML = vacio
      ? "La curva muestra cuántos puntos te da cada nivel de gasto en esta ronda."
      : `Gastar <b>${R.disponible - fondo}</b> te da <b>${uno(puntos(R.disponible - fondo))} puntos</b> en esta ronda.<br>
         Te quedan <b>${fondo}</b> en el fondo para las siguientes.`;
    if ($("f-fondo")) $("f-fondo").value = vacio ? "" : fondo;
  }

  function mover(valor, origen) {
    movio = true;
    fijar(valor, origen);
  }

  function activarPanel() {
    const d = $("deslizador");
    d.addEventListener("input", () => mover(+d.value));
    // Un clic justo en el centro no cambia el valor y no dispara "input"
    d.addEventListener("click", () => fondo === null && mover(+d.value));
    const numero = (id, aFondo) => {
      const el = $(id);
      el.addEventListener("input", () => mover(el.value === "" ? null : aFondo(+el.value), id));
      el.addEventListener("change", () => fijar(fondo));
      // Enter en el casillero no debe confirmar la ronda por accidente
      el.addEventListener("keydown", (e) => {
        if (e.key === "Enter") { e.preventDefault(); el.blur(); }
      });
    };
    numero("in-fondo", (v) => v);
    numero("in-gasto", (v) => R.disponible - v);
  }

  // ── Historial ──────────────────────────────────────────────────────────
  function dibujarHistorial(h) {
    const caja = $("historial");
    if (!caja || !h.length) return;
    const W = 720, H = 170, base = 140, paso = W / V.rondas;
    const tope = Math.max(120, ...h.map((r) => Math.max(r.gasto, r.fondo)));
    const alto = (v) => (v / tope) * 112;
    const col = (x, v, color, texto) => {
      const a = alto(v), r = Math.min(4, a);
      return `<path fill="${color}" d="M${x} ${base}v${-(a - r)}q0 ${-r} ${r} ${-r}h${18 - 2 * r}q${r} 0 ${r} ${r}v${a - r}z"><title>${texto}</title></path>`;
    };
    let s = `<line x1="0" x2="${W}" y1="${base}" y2="${base}" stroke="#d9dee7"/>`;
    for (let i = 1; i <= V.rondas; i++) {
      const m = (i - 0.5) * paso, r = h[i - 1];
      s += `<text x="${m}" y="${base + 18}" text-anchor="middle">${i}</text>`;
      if (!r) continue;
      s += col(m - 19, r.gasto, "#eb6834", `Ronda ${i}: gastaste ${r.gasto} y ganaste ${uno(r.puntos)} puntos`);
      s += col(m + 1, r.fondo, "#2a78d6", `Ronda ${i}: dejaste ${r.fondo} en el fondo`);
      if (r.emergencia)
        s += `<text x="${m}" y="${base - Math.max(alto(r.gasto), alto(r.fondo)) - 6}" text-anchor="middle" style="font-size:16px;font-weight:700;fill:#1c2433">!<title>Emergencia de ${r.emergencia}</title></text>`;
    }
    const total = h.reduce((a, r) => a + r.puntos, 0);
    const filas = h.map((r) => `<tr><td>${r.ronda}</td><td>${r.ingreso}</td><td>${r.emergencia || "–"}</td><td>${r.gasto}</td><td>${uno(r.puntos)}</td><td>${r.fondo}</td></tr>`).join("");
    caja.innerHTML = `<h3>${h.length < V.rondas ? "Llevas" : "Juntaste"} ${uno(total)} puntos</h3>
      <p class="leyenda"><span><i class="marca gasto"></i>Gasto</span><span><i class="marca fondo"></i>Fondo al cerrar la ronda</span><span><b>!</b> Hubo emergencia</span></p>
      <svg class="tira" viewBox="0 0 ${W} ${H}" role="img" aria-label="Gasto y fondo en cada ronda">${s}</svg>
      <details><summary>Ver los números</summary><table class="numeros"><thead><tr><th>Ronda</th><th>Ingreso</th><th>Emergencia</th><th>Gasto</th><th>Puntos</th><th>Fondo</th></tr></thead><tbody>${filas}</tbody></table></details>`;
  }

  // ── Arranque según la página ───────────────────────────────────────────
  if (V.practica) {
    let i = 0, guardado = 0;
    const abrirPractica = () => {
      const [ingreso, emergencia] = V.practica[i];
      const sugerido = Math.floor(ingreso * V.tasa + 0.5);
      $("ronda-practica").textContent = `Ronda de práctica ${i + 1} de ${V.practica.length}`;
      abrir({
        ingreso, emergencia, sugerido, fondoInicial: guardado,
        fondoMinimo: V.tratamiento === "obligatorio" ? sugerido : 0,
        preseleccion: V.tratamiento === "default" ? guardado + sugerido : null,
      });
    };
    activarPanel();
    abrirPractica();
    $("confirmar").addEventListener("click", () => {
      guardado = fondo;
      if (++i < V.practica.length) return abrirPractica();
      for (const id of ["panel", "confirmar", "ronda-practica"]) $(id).hidden = true;
      $("fin-practica").hidden = false;
    });
  } else {
    if ($("panel")) {
      activarPanel();
      abrir(V);
      $("form").addEventListener("submit", () => {
        $("f-movio").value = movio ? "1" : "0";
        $("f-ms").value = Math.round(performance.now() - inicio);
      });
    }
    dibujarHistorial(V.historial);
  }
})();
