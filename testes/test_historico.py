"""Testes do caderninho (histórico) e do gráfico."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from buscar_vagas import anotar_dia, grafico_svg  # noqa: E402

VAGAS = [{"lugar": "bahia"}, {"lugar": "remoto"}, {"lugar": "brasil"}, {"lugar": "brasil"}]


class TestHistorico(unittest.TestCase):
    def test_anota_dia_novo(self):
        h = anotar_dia([], "2026-12-30", VAGAS)
        self.assertEqual(h, [{"dia": "2026-12-30", "total": 4, "bahia": 1, "remoto": 1, "brasil": 2}])

    def test_corrige_o_mesmo_dia(self):
        h = anotar_dia([{"dia": "2026-12-30", "total": 9}], "2026-12-30", VAGAS[:1])
        self.assertEqual(len(h), 1)
        self.assertEqual(h[0]["total"], 1)

    def test_guarda_so_os_ultimos_dias(self):
        antigo = [{"dia": f"2026-11-{d:02d}", "total": d} for d in range(1, 31)]
        h = anotar_dia(antigo, "2026-12-01", VAGAS, dias_guardados=10)
        self.assertEqual(len(h), 10)
        self.assertEqual(h[-1]["dia"], "2026-12-01")


class TestGrafico(unittest.TestCase):
    def test_sem_dados_nao_desenha(self):
        self.assertEqual(grafico_svg([]), "")

    def test_uma_barra_por_dia(self):
        h = [{"dia": "2026-12-29", "total": 2}, {"dia": "2026-12-30", "total": 5}]
        self.assertEqual(grafico_svg(h).count("<rect"), 2)


if __name__ == "__main__":
    unittest.main()
