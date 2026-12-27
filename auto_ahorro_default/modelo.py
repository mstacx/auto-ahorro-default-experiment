"""
Modelo económico del experimento: la función que el participante maximiza.

    max   E[ Σ_{t=1..T} u(c_t) ]          u(c) = A · (1 − e^(−c/K))
    s.a.  X_t = F_{t−1} + y_t − z_t       dinero disponible en la ronda
          c_t = X_t − F_t                 lo que no va al fondo se gasta
          0 ≤ F_t ≤ X_t,  F_0 = 0         no hay deuda
          F_T = 0                         en la última ronda se gasta todo

    y_t ~ Uniforme{80, ..., 120}   ingreso
    z_t = 70 con prob. 1/4, 0 si no   emergencia

Como u es cóncava, conviene repartir el gasto entre rondas; como hay
emergencias, conviene tener un colchón. Por eso existe un ahorro óptimo
interior, que se calcula por inducción hacia atrás.

Solo usa la biblioteca estándar: el servidor de oTree no necesita numpy.
"""

from functools import lru_cache
from math import exp

RONDAS = 12
INGRESO_MIN = 80
INGRESO_MAX = 120
EMERGENCIA_MONTO = 70
EMERGENCIA_PROB = 0.25
TASA_DEFAULT = 0.10

PUNTOS_MAX = 100  # A: tope de puntos por ronda
CURVATURA = 40  # K: mientras más bajo, más rápido se "satura" el gasto


def puntos(gasto):
    """u(c): puntos que da gastar `gasto` en una ronda."""
    return PUNTOS_MAX * (1 - exp(-gasto / CURVATURA))


def aporte_sugerido(ingreso):
    """10% del ingreso, redondeado al entero más cercano (0.5 hacia arriba)."""
    return int(ingreso * TASA_DEFAULT + 0.5)


@lru_cache(maxsize=None)
def politica_optima():
    """
    Devuelve una lista `pol` donde pol[t][X] es el fondo óptimo F*_t al cerrar
    la ronda t si el dinero disponible es X (enteros).

    Aprovecha que el problema es cóncavo: F*(X) nunca baja al subir X, y sube
    como máximo 1 por cada unidad. Basta comparar dos candidatos por estado.
    """
    ingresos = range(INGRESO_MIN, INGRESO_MAX + 1)
    n = len(ingresos)
    tope = INGRESO_MAX * RONDAS
    u = [puntos(c) for c in range(tope + 1)]

    valor = u[:]  # V_T(X) = u(X)
    pol = [None] * (RONDAS + 1)
    pol[RONDAS] = [0] * (tope + 1)

    for t in range(RONDAS - 1, 0, -1):
        x_max = INGRESO_MAX * t
        # Sumas acumuladas para promediar V sobre los ingresos en O(1)
        acum = [0.0]
        for v in valor:
            acum.append(acum[-1] + v)

        def media(desde):
            return (acum[desde + n] - acum[desde]) / n

        espera = [
            (1 - EMERGENCIA_PROB) * media(f + INGRESO_MIN)
            + EMERGENCIA_PROB * media(f + INGRESO_MIN - EMERGENCIA_MONTO)
            for f in range(x_max + 1)
        ]
        nuevo, fondo_opt = [], []
        f = 0
        for x in range(x_max + 1):
            if f < x and u[x - f - 1] + espera[f + 1] > u[x - f] + espera[f]:
                f += 1
            nuevo.append(u[x - f] + espera[f])
            fondo_opt.append(f)
        valor, pol[t] = nuevo, fondo_opt
    return pol


def fondo_optimo(ronda, disponible):
    """F*_t: cuánto dejar en el fondo si se juega de forma óptima desde aquí."""
    return politica_optima()[ronda][disponible]


def simular(ingresos, emergencias, regla):
    """
    Juega una vida completa con `regla(ronda, disponible, fondo_previo, ingreso)`,
    que devuelve el fondo al cierre. Retorna (puntos_totales, fondos, gastos).
    """
    fondo, total, fondos, gastos = 0, 0.0, [], []
    for t, (y, z) in enumerate(zip(ingresos, emergencias), start=1):
        x = fondo + y - z
        nuevo = 0 if t == RONDAS else min(max(regla(t, x, fondo, y), 0), x)
        gastos.append(x - nuevo)
        total += puntos(x - nuevo)
        fondo = nuevo
        fondos.append(fondo)
    return total, fondos, gastos


# Reglas de referencia para comparar con lo que hace la gente
REGLAS = {
    "optima": lambda t, x, f, y: fondo_optimo(t, x),
    "vivir_al_dia": lambda t, x, f, y: 0,
    "aceptar_10": lambda t, x, f, y: f + aporte_sugerido(y),
    "ahorrar_mitad": lambda t, x, f, y: f + y // 2,
}


def sortear_trayectoria(rng):
    """Sortea ingresos y emergencias de una vida completa con el generador dado."""
    ingresos = [rng.randint(INGRESO_MIN, INGRESO_MAX) for _ in range(RONDAS)]
    emergencias = [
        EMERGENCIA_MONTO if rng.random() < EMERGENCIA_PROB else 0
        for _ in range(RONDAS)
    ]
    return ingresos, emergencias
