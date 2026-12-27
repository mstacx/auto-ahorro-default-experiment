"""
Genera informe/informe.html (autocontenido, sin internet).

    python analisis/informe.py
"""

import random
import sys
from pathlib import Path
from statistics import mean

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "auto_ahorro_default"), str(RAIZ / "analisis")]
import modelo as m  # noqa: E402
import piloto  # noqa: E402

FIJO, POR_PUNTO, BASE = 5.0, 0.05, 700  # iguales a settings.py


# ── SVG ───────────────────────────────────────────────────────────────────────


class Grafico:
    def __init__(self, ancho, alto, x, y, izq=44, der=16, sup=16, inf=40):
        self.w, self.h = ancho, alto
        self.x0, self.x1, self.y0, self.y1 = izq, ancho - der, alto - inf, sup
        self.xd, self.yd = x, y
        self.s = []

    def x(self, v):
        a, b = self.xd
        return round(self.x0 + (v - a) / (b - a) * (self.x1 - self.x0), 1)

    def y(self, v):
        a, b = self.yd
        return round(self.y0 - (v - a) / (b - a) * (self.y0 - self.y1), 1)

    def texto(self, x, y, t, ancla="start", clase=""):
        self.s.append(f'<text x="{x}" y="{y}" text-anchor="{ancla}" class="{clase}">{t}</text>')

    def eje_y(self, marcas):
        for v in marcas:
            self.s.append(f'<line class="rejilla" x1="{self.x0}" x2="{self.x1}" y1="{self.y(v)}" y2="{self.y(v)}"/>')
            self.texto(self.x0 - 8, self.y(v) + 4, v, "end")

    def eje_x(self, marcas, titulo):
        for v in marcas:
            self.texto(self.x(v), self.y0 + 18, str(v).replace("-", "−"), "middle")
        self.texto((self.x0 + self.x1) / 2, self.h - 4, titulo, "middle")

    def linea(self, puntos, clase):
        d = "M" + "L".join(f"{self.x(a)} {self.y(b)}" for a, b in puntos)
        self.s.append(f'<path class="linea {clase}" d="{d}"/>')

    def punto(self, a, b, clase, titulo, r=4.5, dy=0):
        self.s.append(
            f'<circle class="punto {clase}" cx="{self.x(a)}" cy="{self.y(b) + dy}" r="{r}">'
            f"<title>{titulo}</title></circle>"
        )

    def ref(self, v, texto, dx=5):
        self.s.append(f'<line class="ref" x1="{self.x(v)}" x2="{self.x(v)}" y1="{self.y1}" y2="{self.y0}"/>')
        self.texto(self.x(v) + dx, self.y1 + 4, texto, "start" if dx > 0 else "end")

    def html(self, desc):
        return f'<svg viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{desc}">{"".join(self.s)}</svg>'



def fig_intervalos(tabla, auto):
    g = Grafico(720, 190, (-32, 16), (0, 2), izq=130, sup=22)
    g.ref(0, "sin efecto")
    g.ref(-auto, f"el manual cae todo lo automático (−{auto:.1f})", dx=-5)
    for fila, (var, nombre) in enumerate([("total", "Ahorro total"), ("manual", "Ahorro manual")]):
        r = tabla.loc[var]
        y = 1.45 - fila * 0.95
        g.texto(0, g.y(y) + 4, nombre, clase="fuerte")
        g.s.append(f'<line class="linea uno" x1="{g.x(r.ic_bajo)}" x2="{g.x(r.ic_alto)}" y1="{g.y(y)}" y2="{g.y(y)}"/>')
        g.punto(r.dif, y, "uno", f"{nombre}: {r.dif:.1f}, IC 95% de {r.ic_bajo:.1f} a {r.ic_alto:.1f}", 6)
        g.texto(g.x(r.dif), g.y(y) - 12, f"{r.dif:.1f}".replace("-", "−"), "middle", "fuerte")
    g.eje_x([-30, -20, -10, 0, 10], "Tratamiento menos control, puntos por ronda")
    return g.html("Diferencias entre grupos con intervalos de confianza al 95%")


def fig_personas(ap):
    g = Grafico(720, 230, (0, 110), (0, 2), izq=100, sup=10)
    for fila, (t, nombre, clase) in enumerate([(0, "Control", "dos"), (1, "Tratamiento", "uno")]):
        base = 1.5 - fila
        g.texto(0, g.y(base) + 4, nombre, clase="fuerte")
        g.s.append(f'<line class="rejilla" x1="{g.x0}" x2="{g.x1}" y1="{g.y(base)}" y2="{g.y(base)}"/>')
        ocupados = {}
        for v in sorted(ap.loc[ap["T"] == t, "total"]):
            caja = round(v / 3)
            k = ocupados.get(caja, 0)
            ocupados[caja] = k + 1
            dy = (k + 1) // 2 * 12 * (1 if k % 2 else -1)
            g.punto(v, base, clase, f"{nombre}: ahorra {v:.0f} por ronda en promedio", 5.5, dy)
    g.eje_x(range(0, 101, 20), "Ahorro total promedio por ronda (el ingreso promedio fue 106)")
    return g.html("Ahorro promedio de cada participante, por grupo")


def fig_ingreso(pr):
    g = Grafico(720, 260, (1, 12), (0, 120), der=130)
    g.eje_y([0, 40, 80, 120])
    for col, clase, nombre in [("ingreso", "gris", "Ingreso"), ("total", "uno", "Ahorro promedio")]:
        g.linea(list(pr[col].items()), clase)
        for r, v in pr[col].items():
            g.punto(r, v, clase, f"Ronda {r}: {nombre.lower()} {v:.0f}")
        g.texto(g.x(12) + 12, g.y(pr[col].iloc[-1]) + 4, nombre, clase="fuerte")
    g.ref(8, "shock (ronda 8)")
    g.eje_x(range(1, 13), "Ronda")
    return g.html("Ingreso y ahorro promedio por ronda en el piloto")


def fig_curva():
    g = Grafico(720, 260, (0, 200), (0, 100), sup=24)
    g.eje_y([0, 50, 100])
    g.linea([(c, m.puntos(c)) for c in range(0, 201, 4)], "dos")
    for c in (20, 60, 120):
        g.punto(c, m.puntos(c), "dos", f"Gastar {c} da {m.puntos(c):.0f} puntos", 5.5)
        g.texto(g.x(c) + 10, g.y(m.puntos(c)) + 18, f"gastar {c}: {m.puntos(c):.0f} puntos", clase="fuerte")
    g.eje_x(range(0, 201, 50), "Gasto en la ronda (monedas)")
    return g.html("Puntos que da cada nivel de gasto")


def fig_fondo(caminos):
    g = Grafico(720, 280, (1, 11), (0, 120), der=130)
    g.eje_y([0, 40, 80, 120])
    for clave, clase, nombre in [("aceptar_10", "gris", "Aceptar el 10%"), ("optima", "uno", "Regla óptima")]:
        c = caminos[clave][:11]  # en la ronda 12 se gasta todo
        g.linea(list(enumerate(c, 1)), clase)
        for r, v in enumerate(c, 1):
            g.punto(r, v, clase, f"{nombre}, ronda {r}: fondo de {v:.0f}")
        g.texto(g.x(11) + 14, g.y(c[10]) + 4, nombre, clase="fuerte")
    g.eje_x(range(1, 12), "Ronda (en la 12 se gasta todo)")
    return g.html("Fondo promedio por ronda según la regla que se siga")


# ── Contenido ─────────────────────────────────────────────────────────────────


def fmt_p(p):
    return "&lt;0.001" if p < 0.001 else f"{p:.3f}"


def con_signo(v):
    return f"{v:+.1f}".replace("-", "−")


def construir():
    r = piloto.resumen()
    t, d = r["tabla"], r["datos"]
    auto = d.loc[d["T"] == 1, "auto"].mean()
    ap = r["ahorro_persona"]

    rng = random.Random(2026)
    vidas = [m.sortear_trayectoria(rng) for _ in range(5000)]
    sims = {k: [m.simular(y, z, regla) for y, z in vidas] for k, regla in m.REGLAS.items()}
    caminos = {k: [mean(s[1][i] for s in v) for i in range(m.RONDAS)] for k, v in sims.items()}
    pts = {k: mean(s[0] for s in v) for k, v in sims.items()}
    pago = {k: mean(FIJO + POR_PUNTO * max(0, round(s[0]) - BASE) for s in v) for k, v in sims.items()}

    nombres = dict(
        optima="Regla óptima",
        vivir_al_dia="Gastar todo en cada ronda",
        aceptar_10="Aceptar siempre el 10% y no tocar el fondo",
        ahorrar_mitad="Guardar la mitad del ingreso, como en el piloto",
    )
    filas_reglas = "".join(
        f"<tr><th scope='row'>{n}</th><td>{pts[k]:.0f}</td><td>S/ {pago[k]:.2f}</td></tr>"
        for k, n in nombres.items()
    )
    filas_piloto = "".join(
        f"<tr><th scope='row'>{n}</th><td>{t.loc[v, 'control']:.1f}</td><td>{t.loc[v, 'tratamiento']:.1f}</td>"
        f"<td>{con_signo(t.loc[v, 'dif'])}</td><td>{fmt_p(t.loc[v, 'p_ronda'])}</td><td>{fmt_p(t.loc[v, 'p_persona'])}</td></tr>"
        for v, n in [
            ("total", "Ahorro total"),
            ("manual", "Ahorro manual"),
            ("consumo", "Consumo"),
            ("sin_asignar", "Puntos sin asignar"),
        ]
    )
    man, tot = t.loc["manual"], t.loc["total"]

    cuerpo = f"""
<header>
<h1>Al experimento de auto-ahorro le faltaba una función que maximizar</h1>
<p class="entrada">El tema sí sirve para economía experimental. El piloto de marzo no podía responder su pregunta, porque ninguna decisión cambiaba el pago de nadie. Este informe explica qué faltaba, qué dicen de verdad los datos y cómo quedó el rediseño.</p>
</header>

<section>
<h2>La función que faltaba</h2>
<p>En un juego de bienes públicos la función es visible: cada persona gana <span class="f">π = e − g + m·Σg</span>, lo que se queda más su parte de lo que aportan todos. Esa fórmula dice qué conviene hacer, y el experimento mide cuánto se aleja la gente.</p>
<p>En el código del piloto, el pago (<code>payoff</code>) nunca se calculaba. La función era <span class="f">π = 0</span> para cualquier decisión. Ahorrar todo, no ahorrar nada o dejar puntos sin usar daba lo mismo, así que no existe un comportamiento "óptimo" contra el cual comparar.</p>
<p>Los datos son coherentes con eso. Sin una meta común, cada participante hizo algo distinto: el ahorro promedio va de {ap['total'].min():.0f} a {ap['total'].max():.0f} puntos por ronda, casi todo el rango posible.</p>
<figure>
<figcaption>Cada punto es una persona del piloto (n = {len(ap)})</figcaption>
{fig_personas(ap)}
</figure>
<p>El auto-ahorro no es un juego como los de bienes públicos: nadie depende de lo que hacen los demás. Es un problema de decisión individual en el tiempo, un tipo de experimento con literatura propia (<a href="https://econpapers.repec.org/RePEc:ecj:econjl:v:113:y:2003:i:490:p:920-947">Ballinger, Palumbo y Wilcox, 2003</a>; <a href="https://resolver.caltech.edu/CaltechAUTHORS:20110217-073614742">Brown, Chua y Camerer, 2009</a>). La idea de inducir preferencias con pagos viene de <a href="https://resolver.caltech.edu/CaltechAUTHORS:20171127-164410445">Smith (1976)</a>.</p>
</section>

<section>
<h2>Qué dicen los datos del piloto</h2>
<p>La presentación reportó que el tratamiento reduce el ahorro manual con p&lt;0.001. Ese valor trata las {len(d)} decisiones como si fueran {len(d)} personas distintas. Con las {len(ap)} personas como unidad, el resultado queda en el límite (p = {man.p_persona:.3f}; con Mann-Whitney, p = {man.p_mw:.3f}).</p>
<table>
<thead><tr><th>Promedio por ronda</th><th>Control</th><th>Tratamiento</th><th>Diferencia</th><th>p por ronda<br>(como se reportó)</th><th>p por persona<br>(correcto)</th></tr></thead>
<tbody>{filas_piloto}</tbody>
</table>
<figure>
<figcaption>Diferencia entre grupos, con intervalo de confianza al 95%</figcaption>
{fig_intervalos(t, auto)}
</figure>
<ul>
<li><b>Ahorro total (H1).</b> El intervalo va de {con_signo(tot.ic_bajo)} a {con_signo(tot.ic_alto)}. No se encontró diferencia, pero tampoco se puede afirmar que no la haya. Para detectar 10 puntos harían falta unas {r['n_para_10']} personas por grupo; hubo {r['n'][0]} y {r['n'][1]}.</li>
<li><b>Desplazamiento (H2).</b> Los datos son compatibles con que el ahorro automático desplace todo el ahorro manual y, por muy poco, también con que no desplace nada.</li>
<li><b>Resiliencia (H3).</b> No se podía medir. El shock se restaba de un saldo que no se acumulaba y que el ahorro no podía cubrir, así que el {r['r8_en_rojo']:.0%} terminó la ronda 8 en negativo, hiciera lo que hiciera.</li>
</ul>
<p>La caída del ahorro después del shock tampoco es una reacción al shock. Toda la sala recibía el mismo ingreso, y en las rondas 9 y 10 tocó bajo. El ahorro promedio sigue al ingreso ronda por ronda (correlación de {r['r_ingreso_ahorro']:.2f}).</p>
<figure>
<figcaption>Puntos por ronda en el piloto, promedio de toda la sala</figcaption>
{fig_ingreso(r['por_ronda'])}
</figure>
</section>

<section>
<h2>La nueva función y su óptimo</h2>
<p>Ahora gastar da puntos y los puntos se pagan en soles. Lo primero que se gasta en una ronda vale más que lo último:</p>
<p class="formula">puntos(c) = {m.PUNTOS_MAX} · (1 − e<sup>−c/{m.CURVATURA}</sup>)</p>
<figure>
<figcaption>Puntos que da cada nivel de gasto</figcaption>
{fig_curva()}
</figure>
<p>El participante maximiza la suma de puntos de las {m.RONDAS} rondas:</p>
<p class="formula">máx E [ Σ<sub>t</sub> puntos(c<sub>t</sub>) ]&emsp; con &emsp;c<sub>t</sub> + F<sub>t</sub> = F<sub>t−1</sub> + y<sub>t</sub> − z<sub>t</sub>, &ensp;F<sub>t</sub> ≥ 0</p>
<p>Aquí <i>c</i> es el gasto, <i>F</i> el fondo, <i>y</i> el ingreso ({m.INGRESO_MIN} a {m.INGRESO_MAX}) y <i>z</i> una emergencia de {m.EMERGENCIA_MONTO} que cae con probabilidad 1 en 4. Dos fuerzas crean una respuesta correcta: conviene gastar parejo, porque la curva se aplana, y conviene tener un colchón, porque una emergencia sin ahorro deja una ronda con muy poco gasto.</p>
<figure>
<figcaption>Fondo promedio al cerrar cada ronda ({len(vidas)} vidas simuladas con el modelo)</figcaption>
{fig_fondo(caminos)}
</figure>
<p>El óptimo arma el colchón al inicio y lo gasta al final. Aceptar siempre el 10% ahorra muy poco al comienzo y demasiado después. Por eso seguir el default por inercia ahora tiene un costo medible:</p>
<table>
<thead><tr><th>Si la persona decide…</th><th>Puntos</th><th>Pago promedio</th></tr></thead>
<tbody>{filas_reglas}</tbody>
</table>
<p>La teoría estándar predice que una cantidad premarcada que se cambia gratis no altera nada. Si los grupos difieren, la diferencia es el efecto del default.</p>
</section>

<section>
<h2>Qué cambió en el experimento</h2>
<table class="cambios">
<thead><tr><th>En el piloto</th><th>Ahora</th></tr></thead>
<tbody>
<tr><td>Nadie ganaba ni perdía por decidir bien o mal</td><td>Cada punto sobre {BASE} vale S/ {POR_PUNTO:.2f}, más S/ {FIJO:.0f} fijos</td></tr>
<tr><td>El 10% se descontaba sin opción a cambiarlo: era ahorro obligatorio, no un default</td><td>El 10% aparece marcado y se cambia sin costo. El obligatorio queda como tercer grupo opcional</td></tr>
<tr><td>Según el código publicado, la pantalla de resultados mostraba "Balance de ahorros acumulado: 0" en todas las rondas, porque el cálculo corría después</td><td>El servidor calcula al confirmar y los bots verifican la contabilidad en cada ronda</td></tr>
<tr><td>El {r['cuota_sin_asignar']:.0%} de las decisiones dejaba puntos sin asignar, que se perdían sin aviso</td><td>Una sola barra reparte todo: lo que no se gasta queda en el fondo</td></tr>
<tr><td>El ahorro no servía para nada, ni siquiera para cubrir el shock</td><td>El fondo se puede usar en cualquier ronda posterior</td></tr>
<tr><td>El shock era "inesperado" en el texto, pero las instrucciones anunciaban la ronda y el monto</td><td>La emergencia es un riesgo real, con probabilidad conocida e igual en cada ronda</td></tr>
<tr><td>Una moneda por persona decidía el grupo (19 y 23), y toda la sala vivía el mismo shock</td><td>Bloques con una persona por grupo y la misma suerte dentro del bloque</td></tr>
<tr><td>Sin preguntas de comprensión ni práctica; la encuesta iba primero</td><td>Cuatro preguntas, tres rondas de práctica y la encuesta al final</td></tr>
</tbody>
</table>
</section>

<section>
<h2>Lo que falta antes de volver a correrlo</h2>
<ul>
<li><b>Todavía no hay datos del nuevo diseño.</b> Todos los resultados de este informe vienen del piloto o de simulaciones del modelo.</li>
<li><b>Muestra.</b> Con dos grupos, 40 bloques (80 personas) detectan un efecto de unas 0.45 desviaciones estándar de la diferencia, con 80% de potencia.</li>
<li><b>Presupuesto.</b> Calcula cerca de S/ {pago['optima']:.0f} por persona como techo razonable del promedio, unos S/ {round(pago['optima'] * 80, -2):.0f} para 80 personas.</li>
<li><b>Permisos.</b> Hace falta la aprobación ética de la universidad y registrar el plan de análisis antes de recoger datos.</li>
</ul>
</section>
"""
    return PLANTILLA.replace("{{cuerpo}}", cuerpo)


PLANTILLA = """<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Auto-ahorro por default: revisión y rediseño</title>
<style>
:root{color-scheme:light;--papel:#fff;--tinta:#1c2433;--tinta2:#566074;--linea:#d9dee7;--niebla:#f1f4f8;--uno:#2a78d6;--dos:#eb6834;--gris:#7d8799;--enlace:#1f5fae}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])){color-scheme:dark;--papel:#171b23;--tinta:#e8ebf1;--tinta2:#a5aebf;--linea:#343b49;--niebla:#212733;--uno:#3987e5;--dos:#d95926;--gris:#8590a3;--enlace:#7fb2f0}}
:root[data-theme="dark"]{color-scheme:dark;--papel:#171b23;--tinta:#e8ebf1;--tinta2:#a5aebf;--linea:#343b49;--niebla:#212733;--uno:#3987e5;--dos:#d95926;--gris:#8590a3;--enlace:#7fb2f0}
body{margin:0;background:var(--papel);color:var(--tinta);font:1.0625rem/1.6 "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif}
main{max-width:46rem;margin:0 auto;padding:3.5rem 1.25rem 5rem}
h1{font-size:clamp(1.9rem,5vw,2.7rem);line-height:1.12;letter-spacing:-.02em;font-weight:680;margin:0 0 1rem;text-wrap:balance}
h2{font-size:1.55rem;line-height:1.25;letter-spacing:-.01em;font-weight:660;margin:3.5rem 0 .75rem}
.entrada{font-size:1.22rem;line-height:1.5;color:var(--tinta2);margin:0}
a{color:var(--enlace)} li{margin-bottom:.5rem}
.f,.formula{font-family:Cambria,Georgia,serif}
.f{white-space:nowrap;font-size:1.08em}
.formula{font-size:1.25rem;background:var(--niebla);padding:.9rem 1.1rem;border-radius:6px;overflow-x:auto}
code{font-size:.92em;background:var(--niebla);padding:.1em .35em;border-radius:4px}
figure{margin:1.75rem 0} figcaption{font-weight:650;margin-bottom:.5rem}
svg{display:block;width:100%;height:auto}
svg text{font:13px "Segoe UI",system-ui,sans-serif;fill:var(--tinta2)} svg text.fuerte{fill:var(--tinta);font-weight:600}
.rejilla{stroke:var(--linea)} .ref{stroke:var(--tinta2);stroke-width:1.5;stroke-dasharray:6 4}
.linea{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}
.linea.uno{stroke:var(--uno)} .linea.dos{stroke:var(--dos)} .linea.gris{stroke:var(--gris)}
.punto{stroke:var(--papel);stroke-width:2} .punto:hover{stroke:var(--tinta)}
.punto.uno{fill:var(--uno)} .punto.dos{fill:var(--dos)} .punto.gris{fill:var(--gris)}
.tabla{overflow-x:auto;margin:1.25rem 0}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:.5rem .6rem;border-bottom:1px solid var(--linea);text-align:right;vertical-align:top}
th:first-child,.cambios th,.cambios td{text-align:left} th{font-weight:400} thead th{color:var(--tinta2);font-size:.93rem;vertical-align:bottom}
.cambios td{width:50%} .cambios td:first-child{color:var(--tinta2)}
</style></head><body><main>{{cuerpo}}</main></body></html>
"""


if __name__ == "__main__":
    html = construir().replace("<table", '<div class="tabla"><table').replace("</table>", "</table></div>")
    salida = RAIZ / "informe" / "informe.html"
    salida.write_text(html, encoding="utf-8", newline="\n")
    print("Escrito:", salida)
