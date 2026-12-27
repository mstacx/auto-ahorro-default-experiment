"""
Bots: juegan sesiones completas y revisan la contabilidad.

    otree test ahorro_tres_grupos 30 --export datos/simulados
"""

import random

from otree.api import Bot, Submission, SubmissionMustFail, expect
from otree.database import db

from . import *
from . import modelo


def decidir(p, tipo, rng):
    """Conductas artificiales. Solo sirven para probar el código y el análisis."""
    sugerido = p.fondo_inicial + p.aporte_sugerido
    if tipo == "sigue_pantalla" and p.tratamiento == "default":
        f = sugerido
    elif tipo == "al_dia":
        f = 0
    else:
        f = modelo.fondo_optimo(p.round_number, p.disponible) + rng.randint(-12, 12)
    return min(max(f, p.fondo_minimo), p.disponible)


class PlayerBot(Bot):
    def play_round(self):
        p = self.player
        n = p.round_number
        rng = random.Random(p.participant.id_in_session * 100 + n)
        tipo = ("ruido", "sigue_pantalla", "al_dia")[p.bloque % 3]

        if n == 1:
            yield SubmissionMustFail(Consentimiento, dict(acepta=''), check_html=False)
            yield Consentimiento, dict(acepta=True)
            yield Instrucciones
            bien = {k: v[0] for k, v in RESPUESTAS.items()}
            yield SubmissionMustFail(Comprension, dict(bien, q_fondo="crece"))
            yield Comprension, bien
            yield Submission(Practica, check_html=False)

        if n < C.NUM_ROUNDS:
            base = dict(movio_control=True, ms_decision=4000)
            for malo in (p.disponible + 1, p.fondo_minimo - 1):
                yield SubmissionMustFail(
                    Decision, dict(base, fondo_final=malo), check_html=False
                )
            f = decidir(p, tipo, rng)
            yield Submission(Decision, dict(base, fondo_final=f), check_html=False)
            db.expire_all()  # vuelve a leer lo que guardó el servidor
            p = self.player
            expect(p.gasto + p.fondo_final, p.fondo_inicial + p.ingreso - p.emergencia)
            expect(p.in_round(n + 1).fondo_inicial, p.fondo_final)
            return

        yield UltimaRonda
        db.expire_all()
        p = self.player
        expect(p.in_round(1).errores_comprension, 1)
        # Todo el dinero recibido terminó en gasto o en emergencias
        vida = p.in_all_rounds()
        expect(
            sum(r.gasto for r in vida),
            sum(r.ingreso - r.emergencia for r in vida),
        )
        total = sum(modelo.puntos(r.gasto) for r in vida)
        expect(abs(total - p.puntos_acumulados) < 1e-6, True)
        expect(p.payoff, max(0, round(total) - p.session.config["puntos_base"]))
        yield Encuesta, dict(
            estrategia="colchon",
            riesgo=5,
            edad=21,
            genero="no_dice",
            universidad="up",
            carrera="economia",
            trabaja=False,
            uso_wardaditos=False,
        )
        yield Submission(Pago, check_html=False)
