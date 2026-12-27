# Auto-ahorro por default en billeteras digitales

Experimento en [oTree](https://www.otree.org) para el Laboratorio de Economía Experimental de Lima (LEEL). Mide si marcar por adelantado un 10% del ingreso para el ahorro cambia lo que la gente decide, aunque pueda cambiarlo sin costo.

Cada participante administra una billetera durante 12 rondas. Recibe un ingreso, puede sufrir una emergencia y reparte su dinero entre gastar ahora y dejarlo en un fondo. Gastar da puntos con rendimientos decrecientes, y los puntos se pagan en soles.

- [Informe](informe/informe.html): reanálisis del piloto de marzo de 2026 y razones del rediseño (ábrelo en el navegador)
- [Diseño experimental](docs/diseno_experimental.md): función de pagos, hipótesis y plan de análisis

## Correrlo en tu computadora

Requiere Python 3.13. En PowerShell, desde esta carpeta:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
otree devserver
```

Abre http://localhost:8000. El entorno tiene que estar activado, porque `devserver` vuelve a llamar a `otree`.

Hay dos configuraciones: `ahorro_default` (control y default) y `ahorro_tres_grupos` (agrega el ahorro obligatorio). Usa un número de participantes que sea múltiplo del número de grupos.

## Probarlo

```powershell
python -m unittest discover pruebas
pip install requests
otree test ahorro_tres_grupos 6
```

## Analizar

Con otro entorno que tenga `analisis/requirements.txt` instalado:

```powershell
python analisis/piloto.py
python analisis/informe.py
python analisis/nuevo.py ruta/al/auto_ahorro_default.csv
```

Los dos primeros necesitan `datos/piloto_marzo_2026.csv`. Los datos de los participantes no se publican; pídelos a los autores. El informe solo muestra resultados anónimos.

El último usa el CSV que oTree entrega en Data, en la descarga de la app `auto_ahorro_default`.

## En el servidor

Define estas variables: `OTREE_ADMIN_PASSWORD`, `OTREE_SECRET_KEY`, `OTREE_AUTH_LEVEL=STUDY`, `OTREE_PRODUCTION=1` y `DATABASE_URL`.

## Estructura

| Ruta | Contenido |
|---|---|
| `auto_ahorro_default/__init__.py` | páginas, asignación y contabilidad |
| `auto_ahorro_default/modelo.py` | función de puntos y política óptima |
| `auto_ahorro_default/tests.py` | bots |
| `_static/` | estilos y panel de decisión |
| `analisis/` | reanálisis del piloto, análisis nuevo e informe |
| `datos/` | datos de participantes; solo local, git la ignora |

El código del piloto está en el historial de git (commit `ae21cfa`).

## Autores

Isabella Agurto (UDEP), Heidi Alpiste (UPC), Diego Fernandez (UDEP) y Manuel Taco (UP). Taller LEEL 2026.
