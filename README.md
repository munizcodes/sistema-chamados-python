# Sistema de Chamados de TI em Python

Sistema de linha de comando para um **help desk**: abrir chamados, atribuir a um técnico, fechar com a solução aplicada e gerar relatórios. Os dados ficam num banco **SQLite** com a mesma estrutura do projeto [central-de-chamados-sql](https://github.com/munizcodes/central-de-chamados-sql).

Feito só com a biblioteca padrão do Python: não precisa instalar nada além do Python 3.10+.

## Exemplo de uso

```text
$ python main.py iniciar
Banco criado.

$ python main.py tecnico "Marcos Silva"
Técnico cadastrado com id 1.

$ python main.py abrir --nome "Ana Souza" --email ana@exemplo.com --setor Saúde \
                       --categoria Impressora --titulo "Impressora não imprime" --prioridade Alta
Chamado 1 aberto.

$ python main.py abrir --nome "Bruno Lima" --email bruno@exemplo.com --setor Financeiro \
                       --categoria Rede --titulo "Sem internet" --prioridade Crítica
Chamado 2 aberto.

$ python main.py listar
ID  PRIORIDADE  STATUS  TITULO                  SETOR       TECNICO        ABERTO_EM
--  ----------  ------  ----------------------  ----------  -------------  ----------------
2   Crítica     Aberto  Sem internet            Financeiro  (sem técnico)  2026-12-10 19:23
1   Alta        Aberto  Impressora não imprime  Saúde       (sem técnico)  2026-12-10 19:23

$ python main.py atribuir 1 1
Chamado 1 atribuído.

$ python main.py fechar 1 "Fila de impressão reiniciada"
Chamado 1 fechado.

$ python main.py fechar 2 "Resolvido"
Erro: Chamado 2 não tem técnico. Atribua antes de fechar.
```

## Comandos

| Comando | O que faz |
|---|---|
| `iniciar` | Cria o banco de dados (apaga os dados existentes) |
| `tecnico NOME [--nivel N1/N2]` | Cadastra um técnico |
| `tecnicos` | Lista os técnicos |
| `abrir --nome --email --setor --categoria --titulo [--prioridade] [--descricao]` | Abre um chamado |
| `listar [--status]` | Mostra a fila, da prioridade mais alta para a mais baixa |
| `atribuir CHAMADO TECNICO` | Coloca o técnico no chamado (status vira *Em andamento*) |
| `fechar CHAMADO "SOLUÇÃO"` | Fecha o chamado registrando a solução |
| `relatorio` | Totais por status e tempo médio de solução por categoria |

## Regras de negócio

- A fila é ordenada por prioridade (Crítica → Alta → Média → Baixa) e depois por data de abertura.
- Só dá para fechar um chamado que tenha técnico e uma solução descrita.
- Um chamado fechado não pode ser atribuído nem fechado de novo.
- Se o mesmo e-mail abrir outro chamado, o usuário é reaproveitado (sem cadastro duplicado).

## Estrutura

```text
sistema-chamados-python/
├── main.py              # linha de comando (argparse)
├── chamados/
│   ├── banco.py         # conexão com o SQLite e criação das tabelas
│   ├── servico.py       # regras de negócio
│   └── schema.sql       # estrutura do banco
└── tests/
    └── test_servico.py  # testes automatizados (unittest)
```

A separação entre `main.py` (entrada e saída) e `servico.py` (regras) permite testar as regras sem depender do terminal.

## Testes

```bash
python -m unittest -v
```

## Próximos passos

- Interface web com Flask
- Exportar os chamados para CSV e montar um dashboard no Power BI
- Login para técnicos
