"""
Reanálisis del piloto de marzo de 2026.

La unidad de análisis es la persona, no la ronda: el tratamiento se asignó por
persona y las 12 decisiones de alguien no son 12 observaciones independientes.

    python analisis/piloto.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

RUTA = Path(__file__).resolve().parents[1] / "datos" / "piloto_marzo_2026.csv"
APP = "auto_ahorro_default"
RONDAS = range(1, 13)
CAMPOS = {
    "treatment": "T",
    "income": "ingreso",
    "automatic_saving": "auto",
    "manual_saving": "manual",
    "consumption": "consumo",
    "liquid_balance": "liquido",
}


def cargar():
    """Una fila por persona y ronda, solo quienes completaron las 12 rondas."""
    if not RUTA.exists():
        raise SystemExit(f"Falta {RUTA}. Los datos del piloto no se publican; pídelos a los autores.")
    ancho = pd.read_csv(RUTA)
    partes = []
    for r in RONDAS:
        t = ancho[[f"{APP}.{r}.player.{c}" for c in CAMPOS]].copy()
        t.columns = list(CAMPOS.values())
        t.insert(0, "id", ancho["participant.code"])
        t.insert(1, "ronda", r)
        partes.append(t)
    d = pd.concat(partes, ignore_index=True)
    completas = d.dropna(subset=["manual", "consumo"]).groupby("id").size()
    d = d[d["id"].isin(completas.index[completas == len(RONDAS)])].copy()
    d["total"] = d["auto"] + d["manual"]
    d["sin_asignar"] = (d["ingreso"] - d["total"] - d["consumo"]).round(2)
    return d


def comparar(d, var):
    """Tratamiento − control, con la persona como unidad (y como lo hizo el informe)."""
    por_persona = d.groupby("id").agg(T=("T", "first"), y=(var, "mean"))
    c = por_persona.loc[por_persona["T"] == 0, "y"]
    t = por_persona.loc[por_persona["T"] == 1, "y"]
    welch = stats.ttest_ind(t, c, equal_var=False)
    ic = welch.confidence_interval()
    rondas = stats.ttest_ind(d.loc[d["T"] == 1, var], d.loc[d["T"] == 0, var])
    return dict(
        control=c.mean(),
        tratamiento=t.mean(),
        dif=t.mean() - c.mean(),
        ic_bajo=ic.low,
        ic_alto=ic.high,
        p_persona=welch.pvalue,
        p_mw=stats.mannwhitneyu(t, c).pvalue,
        p_ronda=rondas.pvalue,
        de=np.sqrt((c.var() + t.var()) / 2),
    )


def n_por_grupo(de, efecto, potencia=0.8, alfa=0.05):
    z = stats.norm.ppf(1 - alfa / 2) + stats.norm.ppf(potencia)
    return int(np.ceil(2 * (z * de / efecto) ** 2))


def resumen():
    d = cargar()
    tabla = pd.DataFrame(
        {v: comparar(d, v) for v in ["total", "manual", "consumo", "sin_asignar"]}
    ).T
    por_ronda = d.groupby("ronda").agg(
        ingreso=("ingreso", "first"), total=("total", "mean")
    )
    return dict(
        datos=d,
        tabla=tabla,
        por_ronda=por_ronda,
        n=d.drop_duplicates("id")["T"].value_counts().to_dict(),
        r_ingreso_ahorro=por_ronda.corr().iloc[0, 1],
        cuota_sin_asignar=(d["sin_asignar"] > 0.5).mean(),
        r8_en_rojo=(d.loc[d["ronda"] == 8, "liquido"] < 0).mean(),
        ahorro_persona=d.groupby("id").agg(T=("T", "first"), total=("total", "mean")),
        n_para_10=n_por_grupo(tabla.loc["total", "de"], 10),
    )


if __name__ == "__main__":
    r = resumen()
    print("Personas (0 = control, 1 = tratamiento):", r["n"])
    print(r["tabla"].round(3).to_string())
    print(f"Correlación ingreso-ahorro promedio por ronda: {r['r_ingreso_ahorro']:.2f}")
    print(f"Decisiones que dejan puntos sin asignar: {r['cuota_sin_asignar']:.0%}")
    print(f"Balance líquido negativo en la ronda 8: {r['r8_en_rojo']:.0%}")
    print(f"Personas por grupo para detectar 10 puntos: {r['n_para_10']}")
