from os import environ

SESSION_CONFIG_DEFAULTS = dict(
    # Pago = fijo + S/ 0.05 por cada punto sobre `puntos_base`.
    # Restar una base no cambia la decisión óptima, solo hace que decidir bien
    # o mal se note en el pago.
    real_world_currency_per_point=0.05,
    participation_fee=5.00,
    puntos_base=700,
    # None = semilla al azar (queda guardada en la sesión)
    semilla=None,
)

SESSION_CONFIGS = [
    dict(
        name="ahorro_default",
        display_name="Ahorro por default: control vs. 10% premarcado",
        app_sequence=["auto_ahorro_default"],
        num_demo_participants=4,
        tratamientos="control,default",
    ),
    dict(
        name="ahorro_tres_grupos",
        display_name="Ahorro por default: control vs. premarcado vs. obligatorio",
        app_sequence=["auto_ahorro_default"],
        num_demo_participants=6,
        tratamientos="control,default,obligatorio",
    ),
]

ROOMS = [dict(name="leel", display_name="Laboratorio LEEL")]

PARTICIPANT_FIELDS = ["tratamiento", "bloque", "ingresos", "emergencias"]
SESSION_FIELDS = ["semilla_usada"]

LANGUAGE_CODE = "es"
REAL_WORLD_CURRENCY_CODE = "PEN"
USE_POINTS = True
THOUSAND_SEPARATOR = ""
DEMO_PAGE_INTRO_HTML = ""

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = environ.get("OTREE_ADMIN_PASSWORD")

# En producción define OTREE_SECRET_KEY; el valor de respaldo es solo local.
SECRET_KEY = environ.get("OTREE_SECRET_KEY", "solo-para-desarrollo-local")

INSTALLED_APPS = ["otree"]
