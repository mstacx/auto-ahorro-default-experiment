import random

from otree.api import (
    BaseConstants,
    BaseGroup,
    BasePlayer,
    BaseSubsession,
    Page,
    models,
    widgets,
)

from . import modelo

doc = """
Ahorro por default en una billetera digital.

Cada participante administra una billetera durante 12 rondas. En cada ronda
recibe un ingreso, puede sufrir una emergencia y reparte su dinero entre gastar
ahora y dejarlo en un fondo. Gastar da puntos con rendimientos decrecientes y
los puntos se pagan en soles: esa es la función que el participante maximiza
(ver modelo.py y docs/diseno_experimental.md).

Tratamientos (config `tratamientos`):
  control      el reparto empieza vacío
  default      el 10% del ingreso aparece marcado para el fondo; se cambia sin costo
  obligatorio  el 10% del ingreso pasa al fondo y no se puede sacar en esa ronda
"""

TRATAMIENTOS = ("control", "default", "obligatorio")


class C(BaseConstants):
    NAME_IN_URL = "billetera"
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = modelo.RONDAS

    INGRESO_MIN = modelo.INGRESO_MIN
    INGRESO_MAX = modelo.INGRESO_MAX
    EMERGENCIA_MONTO = modelo.EMERGENCIA_MONTO
    TASA_PORCENTAJE = round(modelo.TASA_DEFAULT * 100)

    # Rondas ficticias de la práctica: (ingreso, emergencia). Iguales para todos.
    PRACTICA = ((95, 0), (110, modelo.EMERGENCIA_MONTO), (88, 0))
    # Gastos que aparecen en la tabla de puntos de las instrucciones
    GASTOS_TABLA = (0, 20, 40, 60, 80, 100, 120, 160)


class Subsession(BaseSubsession):
    pass


class Group(BaseGroup):
    pass


def opciones(label, choices):
    return models.StringField(label=label, choices=choices, widget=widgets.RadioSelect)


def si_no(label):
    return models.BooleanField(
        label=label, choices=[[True, "Sí"], [False, "No"]], widget=widgets.RadioSelect
    )


class Player(BasePlayer):
    # ── Asignación (se repite en cada ronda para que el export quede listo)
    tratamiento = models.StringField()
    bloque = models.IntegerField()

    # ── Estado de la ronda
    ingreso = models.IntegerField()
    emergencia = models.IntegerField()
    fondo_inicial = models.IntegerField()
    disponible = models.IntegerField()
    aporte_sugerido = models.IntegerField()  # 10% del ingreso, en todos los grupos
    fondo_minimo = models.IntegerField()  # > 0 solo en "obligatorio"

    # ── Decisión
    fondo_final = models.IntegerField()
    movio_control = models.BooleanField(initial=False)
    ms_decision = models.IntegerField(min=0)

    # ── Resultado de la ronda
    gasto = models.IntegerField()
    puntos = models.FloatField()
    puntos_acumulados = models.FloatField()
    fondo_optimo = models.IntegerField()  # óptimo dado el dinero que tenía
    eligio_sugerido = models.BooleanField()  # guardó exactamente el 10%

    # ── Consentimiento y comprensión (ronda 1)
    acepta = models.BooleanField(
        label="He leído la información y acepto participar.",
        widget=widgets.CheckboxInput,
    )
    errores_comprension = models.IntegerField(initial=0)
    q_reparto = opciones(
        "Tienes 120 para gastar entre dos rondas. ¿Qué reparto te da más puntos en total?",
        [
            ["parejo", "60 en una ronda y 60 en la otra"],
            ["junto", "120 en una ronda y 0 en la otra"],
            ["igual", "Los dos dan lo mismo"],
        ],
    )
    q_fondo = opciones(
        "Dejas 30 en el fondo. ¿Qué pasa con ese dinero en la siguiente ronda?",
        [
            ["disponible", "Tengo esos 30 disponibles, ni más ni menos"],
            ["crece", "Se convierte en más de 30"],
            ["bloqueado", "Queda bloqueado hasta el final"],
        ],
    )
    q_emergencia = opciones(
        "En esta ronda te tocó una emergencia. ¿Qué tan probable es otra en la siguiente?",
        [
            ["menos", "Menos de 1 en 4, porque ya me tocó"],
            ["cuarto", "1 en 4, como siempre"],
            ["mas", "Más de 1 en 4"],
        ],
    )
    q_final = opciones(
        "¿Qué pasa con el dinero que tengas en la última ronda?",
        [
            ["pierde", "Se pierde"],
            ["gasta", "Se gasta todo en esa ronda y me da puntos"],
            ["soles", "Se convierte directamente en soles"],
        ],
    )

    # ── Encuesta final (última ronda)
    edad = models.IntegerField(label="¿Cuántos años tienes?", min=18, max=99)
    genero = opciones(
        "¿Con qué género te identificas?",
        [
            ["femenino", "Femenino"],
            ["masculino", "Masculino"],
            ["otro", "Otro"],
            ["no_dice", "Prefiero no decirlo"],
        ],
    )
    universidad = models.StringField(
        label="¿En qué universidad estudias?",
        choices=[
            ["pucp", "PUCP"],
            ["up", "UP"],
            ["upc", "UPC"],
            ["udep", "UDEP"],
            ["unmsm", "UNMSM"],
            ["unsa", "UNSA"],
            ["unsaac", "UNSAAC"],
            ["uarm", "UARM"],
            ["ucsur", "UCSUR"],
            ["otra", "Otra"],
            ["ninguna", "No estudio en una universidad"],
        ],
    )
    carrera = models.StringField(
        label="¿Qué estudias o estudiaste?",
        choices=[
            ["economia", "Economía"],
            ["negocios", "Administración, negocios, finanzas o contabilidad"],
            ["ingenieria", "Ingeniería o computación"],
            ["ciencias_sociales", "Ciencias sociales o psicología"],
            ["derecho", "Derecho"],
            ["salud", "Ciencias de la salud"],
            ["ciencias_naturales", "Ciencias naturales"],
            ["educacion", "Educación"],
            ["arte_diseno", "Arte, diseño o arquitectura"],
            ["otra", "Otra"],
        ],
    )
    trabaja = si_no("¿Trabajas actualmente?")
    uso_wardaditos = si_no("¿Has usado alguna vez Wardaditos del BCP?")
    riesgo = models.IntegerField(
        label="En general, ¿qué tan dispuesto o dispuesta estás a tomar riesgos? "
        "(0 = nada, 10 = totalmente)",
        choices=list(range(11)),
        widget=widgets.RadioSelectHorizontal,
    )
    estrategia = models.StringField(
        label="¿Qué describe mejor cómo decidiste cuánto dejar en el fondo?",
        widget=widgets.RadioSelect,
    )


RESPUESTAS = dict(
    q_reparto=("parejo", "Mira la tabla: 60 y 60 suman más puntos que 120 y 0."),
    q_fondo=("disponible", "El fondo no gana ni pierde: lo que dejas, lo tienes luego."),
    q_emergencia=("cuarto", "Cada ronda se sortea aparte: siempre es 1 en 4."),
    q_final=("gasta", "En la última ronda se gasta todo lo que tengas y te da puntos."),
)


# ── Asignación ────────────────────────────────────────────────────────────────


def tratamientos_de(session):
    lista = [t.strip() for t in session.config["tratamientos"].split(",")]
    for t in lista:
        if t not in TRATAMIENTOS:
            raise ValueError(f"Tratamiento desconocido: {t!r}. Usa {TRATAMIENTOS}.")
    return lista


def creating_session(subsession: Subsession):
    if subsession.round_number == 1:
        asignar(subsession)
    for p in subsession.get_players():
        v = p.participant
        i = p.round_number - 1
        p.tratamiento = v.tratamiento
        p.bloque = v.bloque
        p.ingreso = v.ingresos[i]
        p.emergencia = v.emergencias[i]
        p.aporte_sugerido = modelo.aporte_sugerido(p.ingreso)
        if p.round_number == 1:
            abrir_ronda(p, fondo_inicial=0)


def asignar(subsession):
    """
    Aleatorización por bloques. Cada bloque tiene un participante por
    tratamiento y todos en el bloque enfrentan los mismos ingresos y
    emergencias. Así los grupos quedan balanceados, la suerte no se confunde con
    el tratamiento, y la emergencia no cae en la misma ronda para toda la sala.
    """
    session = subsession.session
    grupos = tratamientos_de(session)
    semilla = session.config.get("semilla") or random.randrange(1, 10**9)
    session.semilla_usada = semilla
    rng = random.Random(semilla)

    jugadores = subsession.get_players()
    for b, inicio in enumerate(range(0, len(jugadores), len(grupos)), start=1):
        ingresos, emergencias = modelo.sortear_trayectoria(rng)
        orden = rng.sample(grupos, len(grupos))
        for jugador, tratamiento in zip(jugadores[inicio:], orden):
            v = jugador.participant
            v.tratamiento = tratamiento
            v.bloque = b
            v.ingresos = ingresos
            v.emergencias = emergencias


# ── Contabilidad de cada ronda ────────────────────────────────────────────────


def abrir_ronda(player, fondo_inicial):
    player.fondo_inicial = fondo_inicial
    player.disponible = fondo_inicial + player.ingreso - player.emergencia
    ultima = player.round_number == C.NUM_ROUNDS
    obliga = player.tratamiento == "obligatorio" and not ultima
    player.fondo_minimo = player.aporte_sugerido if obliga else 0


def cerrar_ronda(player):
    """Calcula el resultado y abre la ronda siguiente con el fondo que quedó."""
    n = player.round_number
    player.gasto = player.disponible - player.fondo_final
    player.puntos = modelo.puntos(player.gasto)
    previos = player.in_round(n - 1).puntos_acumulados if n > 1 else 0
    player.puntos_acumulados = previos + player.puntos
    player.fondo_optimo = modelo.fondo_optimo(n, player.disponible)
    player.eligio_sugerido = (
        player.fondo_final - player.fondo_inicial == player.aporte_sugerido
    )
    if n < C.NUM_ROUNDS:
        abrir_ronda(player.in_round(n + 1), fondo_inicial=player.fondo_final)
    else:
        base = player.session.config["puntos_base"]
        player.payoff = max(0, round(player.puntos_acumulados) - base)


def fondo_final_error_message(player, value):
    if value is None or not player.fondo_minimo <= value <= player.disponible:
        return (
            f"Deja en el fondo entre {player.fondo_minimo} y {player.disponible}."
        )


def estrategia_choices(player):
    lista = [
        ["colchon", "Mantuve un colchón para las emergencias"],
        ["porcentaje", "Aparté más o menos el mismo porcentaje siempre"],
        ["al_dia", "Gasté casi todo en cada ronda"],
        ["sin_regla", "No seguí ninguna regla"],
    ]
    if player.tratamiento == "default":
        lista.insert(3, ["pantalla", "Dejé lo que ya venía marcado"])
    return lista


def preseleccion(player):
    """Fondo que aparece marcado al abrir la pantalla; None = reparto vacío."""
    if player.tratamiento == "default":
        return player.fondo_inicial + player.aporte_sugerido
    return None


def js_comunes(player):
    return dict(
        tratamiento=player.tratamiento,
        tasa=modelo.TASA_DEFAULT,
        rondas=C.NUM_ROUNDS,
        puntosMax=modelo.PUNTOS_MAX,
        curvatura=modelo.CURVATURA,
    )


# ── Páginas ───────────────────────────────────────────────────────────────────


class SoloPrimera(Page):
    @staticmethod
    def is_displayed(player):
        return player.round_number == 1


class Consentimiento(SoloPrimera):
    form_model = "player"
    form_fields = ["acepta"]  # oTree exige marcarla para avanzar


class Instrucciones(SoloPrimera):
    @staticmethod
    def vars_for_template(player):
        cfg = player.session.config
        return dict(
            tabla=[(g, round(modelo.puntos(g))) for g in C.GASTOS_TABLA],
            soles_por_punto=f"{cfg['real_world_currency_per_point']:.2f}",
            puntos_base=cfg["puntos_base"],
        )


class Comprension(SoloPrimera):
    form_model = "player"
    form_fields = list(RESPUESTAS)

    @staticmethod
    def vars_for_template(player):
        return dict(tabla=[(g, round(modelo.puntos(g))) for g in C.GASTOS_TABLA])

    @staticmethod
    def error_message(player, values):
        errores = {
            campo: pista
            for campo, (correcta, pista) in RESPUESTAS.items()
            if values[campo] != correcta
        }
        if errores:
            player.errores_comprension += len(errores)
            return errores


class Practica(SoloPrimera):
    @staticmethod
    def js_vars(player):
        return dict(js_comunes(player), practica=C.PRACTICA)


class Decision(Page):
    form_model = "player"
    form_fields = ["fondo_final", "movio_control", "ms_decision"]

    @staticmethod
    def is_displayed(player):
        return player.round_number < C.NUM_ROUNDS

    @staticmethod
    def js_vars(player):
        return dict(
            js_comunes(player),
            ronda=player.round_number,
            ingreso=player.ingreso,
            emergencia=player.emergencia,
            fondoInicial=player.fondo_inicial,
            fondoMinimo=player.fondo_minimo,
            sugerido=player.aporte_sugerido,
            preseleccion=preseleccion(player),
            historial=historial(player),
        )

    @staticmethod
    def before_next_page(player, timeout_happened):
        cerrar_ronda(player)


class UltimaRonda(Page):
    @staticmethod
    def is_displayed(player):
        return player.round_number == C.NUM_ROUNDS

    @staticmethod
    def vars_for_template(player):
        return dict(puntos_ronda=f"{modelo.puntos(player.disponible):.1f}")

    @staticmethod
    def js_vars(player):
        return dict(js_comunes(player), historial=historial(player))

    @staticmethod
    def before_next_page(player, timeout_happened):
        player.fondo_final = 0
        cerrar_ronda(player)


class Encuesta(Page):
    form_model = "player"
    form_fields = [
        "estrategia",
        "riesgo",
        "edad",
        "genero",
        "universidad",
        "carrera",
        "trabaja",
        "uso_wardaditos",
    ]

    @staticmethod
    def is_displayed(player):
        return player.round_number == C.NUM_ROUNDS


class Pago(Page):
    @staticmethod
    def is_displayed(player):
        return player.round_number == C.NUM_ROUNDS

    @staticmethod
    def vars_for_template(player):
        cfg = player.session.config
        variable = float(player.payoff) * cfg["real_world_currency_per_point"]
        fijo = cfg["participation_fee"]
        return dict(
            total_puntos=round(player.puntos_acumulados),
            puntos_base=cfg["puntos_base"],
            puntos_pagados=int(player.payoff),
            soles_por_punto=f"{cfg['real_world_currency_per_point']:.2f}",
            fijo=f"{fijo:.2f}",
            variable=f"{variable:.2f}",
            total=f"{fijo + variable:.2f}",
        )

    @staticmethod
    def js_vars(player):
        return dict(js_comunes(player), historial=historial(player, incluir_actual=True))


def historial(player, incluir_actual=False):
    rondas = player.in_all_rounds() if incluir_actual else player.in_previous_rounds()
    return [
        dict(
            ronda=p.round_number,
            ingreso=p.ingreso,
            emergencia=p.emergencia,
            gasto=p.gasto,
            puntos=p.puntos,
            fondo=p.fondo_final,
        )
        for p in rondas
    ]


page_sequence = [
    Consentimiento,
    Instrucciones,
    Comprension,
    Practica,
    Decision,
    UltimaRonda,
    Encuesta,
    Pago,
]
