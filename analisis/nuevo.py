"""
Análisis del experimento rediseñado, según docs/diseno_experimental.md.

Entrada: el CSV "per-app" de oTree (Data > auto_ahorro_default), que trae una
fila por persona y ronda.

    python analisis/nuevo.py ruta/al/auto_ahorro_default.csv
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "auto_ahorro_default"))
import modelo  # noqa: E402

RESULTADOS = {
    "sigue_10": "Proporción de rondas en que guarda exactamente el 10%",  # primario
    "fondo_medio": "Fondo promedio, rondas 1-11",
    "puntos_perdidos": "Puntos por debajo de la regla óptima",
    "gasto_emergencia": "Gasto promedio en rondas con emergencia",
}
PRIMARIO = "sigue_10"


def cargar(ruta):
    d = pd.read_csv(ruta)
    d.columns = [c.replace("player.", "").replace("subsession.", "") for c in d.columns]
    d = d.rename(columns={"participant.code": "id", "round_number": "ronda"})
    d["bloque"] = d["session.code"] + "-" + d["bloque"].astype(str)
    completas = d.dropna(subset=["gasto"]).groupby("id").size()
    return d[d["id"].isin(completas.index[completas == modelo.RONDAS])]


def por_persona(d):
    filas = []
    for pid, g in d.sort_values("ronda").groupby("id"):
        optimo, _, _ = modelo.simular(
            g["ingreso"].astype(int), g["emergencia"].astype(int), modelo.REGLAS["optima"]
        )
        con_decision = g[g["ronda"] < modelo.RONDAS]
        filas.append(
            dict(
                id=pid,
                bloque=g["bloque"].iloc[0],
                tratamiento=g["tratamiento"].iloc[0],
                sigue_10=con_decision["eligio_sugerido"].mean(),
                fondo_medio=con_decision["fondo_final"].mean(),
                puntos_perdidos=optimo - g["puntos"].sum(),
                gasto_emergencia=con_decision.loc[
                    con_decision["emergencia"] > 0, "gasto"
                ].mean(),
            )
        )
    return pd.DataFrame(filas)


def comparar_bloques(p, tratamiento, var, rng, reps=10_000):
    """
    Diferencia tratamiento − control dentro de cada bloque (mismos ingresos y
    emergencias). El valor p es de permutación: bajo la hipótesis nula, el signo
    de cada diferencia es una moneda al aire, igual que en la asignación.
    """
    ancho = p.pivot(index="bloque", columns="tratamiento", values=var)
    dif = (ancho[tratamiento] - ancho["control"]).dropna().to_numpy()
    n = len(dif)
    if n < 2:
        return dict(bloques=n)
    signos = rng.choice([-1, 1], size=(reps, n))
    nulos = np.abs((signos * dif).mean(axis=1))
    pval = (1 + (nulos >= abs(dif.mean()) - 1e-12).sum()) / (reps + 1)
    margen = stats.t.ppf(0.975, n - 1) * dif.std(ddof=1) / np.sqrt(n)
    return dict(
        bloques=n,
        control=ancho["control"].mean(),
        tratamiento=ancho[tratamiento].mean(),
        dif=dif.mean(),
        ic_bajo=dif.mean() - margen,
        ic_alto=dif.mean() + margen,
        p=pval,
    )


def holm(ps):
    orden = np.argsort(ps)
    ajustado, previo = np.empty(len(ps)), 0.0
    for i, k in enumerate(orden):
        previo = max(previo, min(1.0, (len(ps) - i) * ps[k]))
        ajustado[k] = previo
    return ajustado


def analizar(ruta):
    p = por_persona(cargar(ruta))
    rng = np.random.default_rng(2026)
    tablas = {}
    for t in ("default", "obligatorio"):
        if t not in set(p["tratamiento"]):
            continue
        tabla = pd.DataFrame(
            {v: comparar_bloques(p, t, v, rng) for v in RESULTADOS}
        ).T
        if "p" in tabla:
            sec = [v for v in RESULTADOS if v != PRIMARIO]
            tabla.loc[sec, "p_holm"] = holm(tabla.loc[sec, "p"].to_numpy(float))
        tablas[t] = tabla
    return p, tablas


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    personas, tablas = analizar(sys.argv[1])
    print("Personas por grupo:", personas["tratamiento"].value_counts().to_dict())
    for t, tabla in tablas.items():
        print(f"\n{t} − control (resultado primario: {PRIMARIO})")
        print(tabla.astype(float).round(3).to_string())
