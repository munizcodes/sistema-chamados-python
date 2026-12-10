"""Linha de comando do sistema de chamados.

Exemplos:
    python main.py iniciar
    python main.py tecnico "Marcos Silva" --nivel N1
    python main.py abrir --nome "Ana Souza" --email ana@exemplo.com --setor Saúde \
                         --categoria Impressora --titulo "Impressora não imprime" --prioridade Alta
    python main.py listar
    python main.py atribuir 1 1
    python main.py fechar 1 "Fila de impressão reiniciada"
    python main.py relatorio
"""

import argparse
import sys

from chamados import banco, servico


def imprimir_tabela(linhas, colunas):
    """Mostra uma lista de registros como tabela alinhada no terminal."""
    if not linhas:
        print("Nenhum registro encontrado.")
        return
    larguras = {c: max(len(c), *(len(str(l[c])) for l in linhas)) for c in colunas}
    print("  ".join(c.upper().ljust(larguras[c]) for c in colunas))
    print("  ".join("-" * larguras[c] for c in colunas))
    for linha in linhas:
        print("  ".join(str(linha[c]).ljust(larguras[c]) for c in colunas))


def criar_parser():
    parser = argparse.ArgumentParser(description="Sistema de chamados de suporte de TI")
    parser.add_argument("--banco", default="chamados.db", help="arquivo do banco (padrão: chamados.db)")
    sub = parser.add_subparsers(dest="comando", required=True)

    sub.add_parser("iniciar", help="cria o banco de dados (apaga os dados existentes)")

    p = sub.add_parser("tecnico", help="cadastra um técnico")
    p.add_argument("nome")
    p.add_argument("--nivel", choices=servico.NIVEIS, default="N1")

    sub.add_parser("tecnicos", help="lista os técnicos")

    p = sub.add_parser("abrir", help="abre um chamado")
    p.add_argument("--nome", required=True)
    p.add_argument("--email", required=True)
    p.add_argument("--setor", required=True)
    p.add_argument("--categoria", required=True)
    p.add_argument("--titulo", required=True)
    p.add_argument("--descricao", default="")
    p.add_argument("--prioridade", choices=servico.PRIORIDADES, default="Média")

    p = sub.add_parser("listar", help="lista a fila de chamados")
    p.add_argument("--status", choices=["Aberto", "Em andamento", "Fechado"])

    p = sub.add_parser("atribuir", help="atribui um chamado a um técnico")
    p.add_argument("chamado", type=int)
    p.add_argument("tecnico", type=int)

    p = sub.add_parser("fechar", help="fecha um chamado")
    p.add_argument("chamado", type=int)
    p.add_argument("solucao")

    sub.add_parser("relatorio", help="mostra o resumo dos chamados")
    return parser


def executar(args, conexao):
    if args.comando == "iniciar":
        banco.criar_banco(conexao)
        print("Banco criado.")
        return

    if not banco.banco_existe(conexao):
        raise servico.ErroChamado("Banco não encontrado. Rode primeiro: python main.py iniciar")

    if args.comando == "tecnico":
        novo_id = servico.cadastrar_tecnico(conexao, args.nome, args.nivel)
        print(f"Técnico cadastrado com id {novo_id}.")
    elif args.comando == "tecnicos":
        imprimir_tabela(servico.listar_tecnicos(conexao), ["id", "nome", "nivel"])
    elif args.comando == "abrir":
        numero = servico.abrir_chamado(
            conexao, args.nome, args.email, args.setor, args.categoria,
            args.titulo, args.prioridade, args.descricao,
        )
        print(f"Chamado {numero} aberto.")
    elif args.comando == "listar":
        imprimir_tabela(
            servico.listar_chamados(conexao, args.status),
            ["id", "prioridade", "status", "titulo", "setor", "tecnico", "aberto_em"],
        )
    elif args.comando == "atribuir":
        servico.atribuir_chamado(conexao, args.chamado, args.tecnico)
        print(f"Chamado {args.chamado} atribuído.")
    elif args.comando == "fechar":
        servico.fechar_chamado(conexao, args.chamado, args.solucao)
        print(f"Chamado {args.chamado} fechado.")
    elif args.comando == "relatorio":
        dados = servico.relatorio(conexao)
        print("Chamados por status:")
        for status, total in dados["por_status"].items():
            print(f"  {status}: {total}")
        print("\nTempo médio de solução por categoria:")
        imprimir_tabela(dados["tempo_por_categoria"], ["categoria", "chamados_fechados", "horas_em_media"])


def main():
    args = criar_parser().parse_args()
    conexao = banco.conectar(args.banco)
    try:
        executar(args, conexao)
    except servico.ErroChamado as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        sys.exit(1)
    finally:
        conexao.close()


if __name__ == "__main__":
    main()
