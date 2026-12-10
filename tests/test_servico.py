"""Testes automatizados das regras de negócio.

Rodar com:  python -m unittest
"""

import unittest

from chamados import banco, servico
from chamados.servico import ErroChamado


class TestChamados(unittest.TestCase):
    def setUp(self):
        # Cada teste começa com um banco novo, só na memória
        self.conexao = banco.conectar(":memory:")
        banco.criar_banco(self.conexao)
        self.tecnico_id = servico.cadastrar_tecnico(self.conexao, "Marcos Silva", "N1")

    def tearDown(self):
        self.conexao.close()

    def abrir_exemplo(self, prioridade="Média"):
        return servico.abrir_chamado(
            self.conexao, "Ana Souza", "ana@exemplo.com", "Saúde",
            "Impressora", "Impressora não imprime", prioridade,
        )

    def test_abrir_chamado_entra_na_fila(self):
        numero = self.abrir_exemplo()
        fila = servico.listar_chamados(self.conexao)
        self.assertEqual(len(fila), 1)
        self.assertEqual(fila[0]["id"], numero)
        self.assertEqual(fila[0]["status"], "Aberto")
        self.assertEqual(fila[0]["tecnico"], "(sem técnico)")

    def test_mesmo_email_reaproveita_usuario(self):
        self.abrir_exemplo()
        self.abrir_exemplo()
        total = self.conexao.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
        self.assertEqual(total, 1)

    def test_fila_ordenada_por_prioridade(self):
        self.abrir_exemplo("Baixa")
        urgente = self.abrir_exemplo("Crítica")
        fila = servico.listar_chamados(self.conexao)
        self.assertEqual(fila[0]["id"], urgente)

    def test_prioridade_invalida(self):
        with self.assertRaises(ErroChamado):
            self.abrir_exemplo("Urgentíssima")

    def test_atribuir_muda_status(self):
        numero = self.abrir_exemplo()
        servico.atribuir_chamado(self.conexao, numero, self.tecnico_id)
        fila = servico.listar_chamados(self.conexao)
        self.assertEqual(fila[0]["status"], "Em andamento")
        self.assertEqual(fila[0]["tecnico"], "Marcos Silva")

    def test_nao_fecha_sem_tecnico(self):
        numero = self.abrir_exemplo()
        with self.assertRaises(ErroChamado):
            servico.fechar_chamado(self.conexao, numero, "Resolvido")

    def test_fechar_tira_da_fila_e_entra_no_relatorio(self):
        numero = self.abrir_exemplo()
        servico.atribuir_chamado(self.conexao, numero, self.tecnico_id)
        servico.fechar_chamado(self.conexao, numero, "Fila de impressão reiniciada")

        self.assertEqual(servico.listar_chamados(self.conexao), [])
        dados = servico.relatorio(self.conexao)
        self.assertEqual(dados["por_status"], {"Fechado": 1})
        self.assertEqual(dados["tempo_por_categoria"][0]["categoria"], "Impressora")

    def test_nao_fecha_duas_vezes(self):
        numero = self.abrir_exemplo()
        servico.atribuir_chamado(self.conexao, numero, self.tecnico_id)
        servico.fechar_chamado(self.conexao, numero, "Resolvido")
        with self.assertRaises(ErroChamado):
            servico.fechar_chamado(self.conexao, numero, "De novo")

    def test_chamado_inexistente(self):
        with self.assertRaises(ErroChamado):
            servico.atribuir_chamado(self.conexao, 999, self.tecnico_id)


if __name__ == "__main__":
    unittest.main()
