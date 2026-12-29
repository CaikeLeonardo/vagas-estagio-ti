"""
Testes do robô. Rode com:  python -m unittest discover testes
Cada teste é uma perguntinha com resposta certa. Se o código mudar e errar, o teste avisa.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from buscar_vagas import e_estagio, e_de_ti, onde_fica  # noqa: E402

PALAVRAS_TI = ["software", "dados", "data", "desenvolv", "qa", "ti"]


class TestEstagio(unittest.TestCase):
    def test_palavras_em_portugues(self):
        self.assertTrue(e_estagio("Estágio em Desenvolvimento"))
        self.assertTrue(e_estagio("Estagiário(a) de Dados"))
        self.assertTrue(e_estagio("ESTAGIÁRIA DE TI"))

    def test_palavras_em_ingles(self):
        self.assertTrue(e_estagio("Software Engineering Intern"))
        self.assertTrue(e_estagio("Data Internship 2027"))

    def test_nao_confunde_parecidas(self):
        self.assertFalse(e_estagio("Software Engineer Intermediate"))
        self.assertFalse(e_estagio("International Sales Manager"))
        self.assertFalse(e_estagio("Internal Audit Analyst"))

    def test_tipo_de_contrato_do_lever(self):
        self.assertTrue(e_estagio("Developer", "Internship"))


class TestTI(unittest.TestCase):
    def test_e_de_ti(self):
        self.assertTrue(e_de_ti("Estágio em Desenvolvimento", PALAVRAS_TI))
        self.assertTrue(e_de_ti("Estágio de TI", PALAVRAS_TI))

    def test_nao_e_de_ti(self):
        self.assertFalse(e_de_ti("Estágio em Marketing", PALAVRAS_TI))
        self.assertFalse(e_de_ti("Estágio Contábil", PALAVRAS_TI))  # 'ti' não pode casar no meio de 'Contábil'


class TestLocal(unittest.TestCase):
    def test_bahia(self):
        self.assertEqual(onde_fica("Salvador, BA"), "bahia")
        self.assertEqual(onde_fica("Salvador - Bahia, Brasil"), "bahia")

    def test_remoto(self):
        self.assertEqual(onde_fica("Remoto"), "remoto")
        self.assertEqual(onde_fica("Remote", pais="BR", modelo="remote"), "remoto")

    def test_resto_do_brasil(self):
        self.assertEqual(onde_fica("Osasco, SP"), "brasil")
        self.assertEqual(onde_fica("São Paulo, Brazil"), "brasil")

    def test_fora_do_brasil(self):
        self.assertIsNone(onde_fica("Mexico City, Mexico"))
        self.assertIsNone(onde_fica("Remote", pais="US"))
        self.assertIsNone(onde_fica("Remote to anywhere"))


if __name__ == "__main__":
    unittest.main()
