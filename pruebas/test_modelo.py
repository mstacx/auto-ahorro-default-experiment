"""Pruebas del modelo. Correr con:  python -m unittest discover pruebas"""

import random
import sys
import unittest
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

# Se carga por ruta para no importar oTree
ruta = Path(__file__).resolve().parents[1] / "auto_ahorro_default" / "modelo.py"
spec = spec_from_file_location("modelo", ruta)
m = module_from_spec(spec)
sys.modules["modelo"] = m
spec.loader.exec_module(m)


class TestModelo(unittest.TestCase):
    def test_siempre_alcanza_para_pagar(self):
        peor = m.INGRESO_MIN - m.EMERGENCIA_MONTO
        self.assertGreaterEqual(peor, m.aporte_sugerido(m.INGRESO_MIN))

    def test_puntos_concavos_y_crecientes(self):
        u = [m.puntos(c) for c in range(500)]
        d = [b - a for a, b in zip(u, u[1:])]
        self.assertEqual(u[0], 0)
        self.assertTrue(all(x > 0 for x in d))
        self.assertTrue(all(b < a for a, b in zip(d, d[1:])))

    def test_politica_coincide_con_busqueda_exhaustiva(self):
        """Resuelve el mismo problema a fuerza bruta en los estados relevantes."""
        X, T = 400, m.RONDAS
        ys = range(m.INGRESO_MIN, m.INGRESO_MAX + 1)
        fmax = X - m.INGRESO_MAX
        V = [m.puntos(x) for x in range(X + 1)]
        for t in range(T - 1, 0, -1):
            E = [
                sum(
                    (1 - m.EMERGENCIA_PROB) * V[f + y]
                    + m.EMERGENCIA_PROB * V[f + y - m.EMERGENCIA_MONTO]
                    for y in ys
                ) / len(ys)
                for f in range(fmax + 1)
            ]
            nuevo = []
            for x in range(X + 1):
                valores = [m.puntos(x - f) + E[f] for f in range(min(x, fmax) + 1)]
                mejor = max(valores)
                nuevo.append(mejor)
                if x <= min(200, m.INGRESO_MAX * t):
                    self.assertAlmostEqual(valores[m.fondo_optimo(t, x)], mejor, places=9)
            V = nuevo

    def test_optimo_supera_a_las_reglas_simples(self):
        rng = random.Random(1)
        vidas = [m.sortear_trayectoria(rng) for _ in range(3000)]
        medias = {
            k: sum(m.simular(y, z, r)[0] for y, z in vidas) / len(vidas)
            for k, r in m.REGLAS.items()
        }
        print("\n", {k: round(v, 1) for k, v in medias.items()})
        for k, v in medias.items():
            if k != "optima":
                self.assertGreater(medias["optima"], v)


if __name__ == "__main__":
    unittest.main()
