# Diseño experimental

Borrador de plan de análisis. Regístralo (OSF o AsPredicted) antes de recoger datos.

## Pregunta

¿Marcar por adelantado un 10% del ingreso para el ahorro cambia cuánto ahorra la gente, aunque pueda cambiarlo sin costo? ¿La acerca o la aleja de lo que le conviene?

## Qué maximiza el participante

En la ronda *t* de 12 la persona tiene `X_t = F_{t−1} + y_t − z_t` y elige su fondo final `F_t` entre 0 y `X_t`. Gasta el resto, `c_t = X_t − F_t`.

```
máx  E[ Σ u(c_t) ]        u(c) = 100 · (1 − e^(−c/40))
```

| Símbolo | Significado | Valor |
|---|---|---|
| `y_t` | ingreso | entero uniforme entre 80 y 120 |
| `z_t` | emergencia | 70 con probabilidad 1/4; 0 si no |
| `F_0` | fondo inicial | 0 |
| `F_12` | fondo final | 0: en la última ronda se gasta todo |

- **Pago:** S/ 5 + S/ 0.05 por cada punto sobre 700. Restar una constante no cambia el óptimo; hace que decidir bien o mal se note más. Solo se distorsiona si alguien cae por debajo de 700, donde el pago variable ya es cero.
- **Se pagan todas las rondas**, porque las decisiones están conectadas entre sí.
- **Siempre alcanza para la emergencia** (80 − 70 = 10), así que no hacen falta reglas de deuda.
- **El óptimo** se calcula por inducción hacia atrás en `auto_ahorro_default/modelo.py`.

### Relación con los juegos clásicos

| | Bienes públicos | Este experimento |
|---|---|---|
| Función | `π_i = e − g_i + m·Σg` | `E[Σ u(c_t)]` |
| Tipo | juego: importa lo que hacen los demás | decisión individual en el tiempo |
| Referencia | equilibrio de Nash y óptimo social | política óptima `F*_t(X_t)` |
| Tensión | yo contra el grupo | hoy contra mañana, con riesgo |

## Tratamientos

| Grupo | Al abrir la pantalla | Límite |
|---|---|---|
| `control` | reparto vacío; hay que elegir | ninguno |
| `default` | `F_{t−1}` + 10% del ingreso ya marcado | ninguno |
| `obligatorio` (opcional) | reparto vacío; se avisa que el 10% ya pasó al fondo | `F_t` ≥ 10% del ingreso |

El piloto de marzo de 2026 probó algo parecido a `obligatorio`, no un default.

Aleatorización por bloques: una persona por tratamiento, con los mismos ingresos y emergencias dentro del bloque.

## Hipótesis

La teoría estándar predice que `control` y `default` son iguales, porque el conjunto de opciones es el mismo.

| | Resultado (uno por persona) | Dirección esperada |
|---|---|---|
| **Primario** | proporción de rondas 1-11 en que guarda exactamente el 10% | mayor en `default` |
| Secundario | fondo promedio, rondas 1-11 | sin dirección: el 10% queda bajo el óptimo al inicio y sobre él al final |
| Secundario | puntos por debajo de la regla óptima con la misma suerte | mayor en `default` si hay inercia |
| Secundario | gasto en rondas con emergencia | sin dirección |

Con el grupo `obligatorio` se mide el desplazamiento comparando su fondo promedio con el del control. Ojo: aunque la gente compense todo lo que puede, el mínimo sube el fondo de forma mecánica. En el modelo, sube 2 monedas para quien sigue la regla óptima (de 49 a 52) y 10 para quien gasta todo en cada ronda (de 0 a 10). Una diferencia de hasta 2 monedas es compatible con desplazamiento total; una mayor hay que leerla junto con cuántas veces se quedaron justo en el mínimo.

## Análisis

- La unidad es la persona. Cada persona aporta un número por resultado.
- Se compara dentro de cada bloque, con prueba de permutación de signos (10 000 repeticiones, dos colas) e intervalo t al 95%.
- El primario se prueba al 5%. Los secundarios se corrigen con Holm.
- Se excluye a quien no terminó las 12 rondas, y con ello su bloque en esa comparación. Reportar los abandonos por grupo.
- Repetir el primario sin quienes tuvieron más de 4 errores de comprensión, como prueba de robustez.
- `analisis/nuevo.py` implementa todo menos esa última prueba.

## Tamaño de muestra

Con *n* bloques se detecta, con 80% de potencia, un efecto de `2.8 / √n` desviaciones estándar de la diferencia: 0.63 con 20 bloques, 0.44 con 40, 0.31 con 80. Recomendado: 40 bloques (80 personas con dos grupos). No hay todavía datos del nuevo diseño para fijar esa desviación; conviene una sesión de prueba.

## Limitaciones

- Las personas del laboratorio saben que participan en un estudio y deciden en minutos, no en meses.
- El fondo no paga intereses. Agregarlos cambia el óptimo y habría que recalibrar.
- La pantalla muestra la curva de puntos del gasto actual y no el valor futuro del fondo. Es igual en todos los grupos, así que no sesga la comparación, pero puede bajar el nivel de ahorro.
