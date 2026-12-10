"""Regras de negócio: abrir, atribuir, fechar e consultar chamados.

Todas as funções recebem a conexão com o banco como primeiro parâmetro.
Assim o mesmo código funciona com o banco real e com o banco de teste.
"""

from datetime import datetime

PRIORIDADES = ("Baixa", "Média", "Alta", "Crítica")
NIVEIS = ("N1", "N2")


class ErroChamado(Exception):
    """Erro de regra de negócio (ex.: fechar um chamado que já está fechado)."""


def _agora():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _buscar_ou_criar(conexao, tabela, nome):
    """Devolve o id de um setor ou categoria pelo nome, criando se não existir."""
    linha = conexao.execute(f"SELECT id FROM {tabela} WHERE nome = ?", (nome,)).fetchone()
    if linha:
        return linha["id"]
    cursor = conexao.execute(f"INSERT INTO {tabela} (nome) VALUES (?)", (nome,))
    return cursor.lastrowid


# ---------------------------------------------------------------- cadastros

def cadastrar_tecnico(conexao, nome, nivel="N1"):
    if nivel not in NIVEIS:
        raise ErroChamado(f"Nível inválido: {nivel}. Use {', '.join(NIVEIS)}.")
    cursor = conexao.execute(
        "INSERT INTO tecnicos (nome, nivel) VALUES (?, ?)", (nome.strip(), nivel)
    )
    conexao.commit()
    return cursor.lastrowid


def _buscar_ou_criar_usuario(conexao, nome, email, setor):
    linha = conexao.execute("SELECT id FROM usuarios WHERE email = ?", (email,)).fetchone()
    if linha:
        return linha["id"]
    setor_id = _buscar_ou_criar(conexao, "setores", setor)
    cursor = conexao.execute(
        "INSERT INTO usuarios (nome, email, setor_id) VALUES (?, ?, ?)",
        (nome.strip(), email.strip().lower(), setor_id),
    )
    return cursor.lastrowid


# ---------------------------------------------------------------- chamados

def abrir_chamado(conexao, nome, email, setor, categoria, titulo, prioridade="Média", descricao=""):
    """Registra um novo chamado e devolve o número dele."""
    if prioridade not in PRIORIDADES:
        raise ErroChamado(f"Prioridade inválida: {prioridade}. Use {', '.join(PRIORIDADES)}.")
    if not titulo.strip():
        raise ErroChamado("O título do chamado não pode ficar vazio.")

    usuario_id = _buscar_ou_criar_usuario(conexao, nome, email, setor)
    categoria_id = _buscar_ou_criar(conexao, "categorias", categoria)
    cursor = conexao.execute(
        """INSERT INTO chamados (usuario_id, categoria_id, titulo, descricao, prioridade, aberto_em)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (usuario_id, categoria_id, titulo.strip(), descricao.strip(), prioridade, _agora()),
    )
    conexao.commit()
    return cursor.lastrowid


def _buscar_chamado(conexao, chamado_id):
    chamado = conexao.execute("SELECT * FROM chamados WHERE id = ?", (chamado_id,)).fetchone()
    if chamado is None:
        raise ErroChamado(f"Chamado {chamado_id} não encontrado.")
    return chamado


def atribuir_chamado(conexao, chamado_id, tecnico_id):
    """Coloca um técnico no chamado e muda o status para 'Em andamento'."""
    chamado = _buscar_chamado(conexao, chamado_id)
    if chamado["status"] == "Fechado":
        raise ErroChamado(f"Chamado {chamado_id} já está fechado.")
    tecnico = conexao.execute("SELECT id FROM tecnicos WHERE id = ?", (tecnico_id,)).fetchone()
    if tecnico is None:
        raise ErroChamado(f"Técnico {tecnico_id} não encontrado.")

    conexao.execute(
        "UPDATE chamados SET tecnico_id = ?, status = 'Em andamento' WHERE id = ?",
        (tecnico_id, chamado_id),
    )
    conexao.commit()


def fechar_chamado(conexao, chamado_id, solucao):
    """Fecha o chamado registrando a solução aplicada."""
    chamado = _buscar_chamado(conexao, chamado_id)
    if chamado["status"] == "Fechado":
        raise ErroChamado(f"Chamado {chamado_id} já está fechado.")
    if chamado["tecnico_id"] is None:
        raise ErroChamado(f"Chamado {chamado_id} não tem técnico. Atribua antes de fechar.")
    if not solucao.strip():
        raise ErroChamado("Descreva a solução para fechar o chamado.")

    conexao.execute(
        "UPDATE chamados SET status = 'Fechado', fechado_em = ?, solucao = ? WHERE id = ?",
        (_agora(), solucao.strip(), chamado_id),
    )
    conexao.commit()


# ---------------------------------------------------------------- consultas

def listar_chamados(conexao, status=None):
    """Lista os chamados. Sem status, mostra a fila (tudo que não foi fechado)."""
    if status is None:
        return conexao.execute("SELECT * FROM vw_chamados_abertos").fetchall()
    return conexao.execute(
        """SELECT c.id, c.titulo, c.prioridade, c.status, u.nome AS usuario,
                  s.nome AS setor, cat.nome AS categoria,
                  COALESCE(t.nome, '(sem técnico)') AS tecnico, c.aberto_em
           FROM chamados c
           JOIN usuarios u     ON u.id   = c.usuario_id
           JOIN setores s      ON s.id   = u.setor_id
           JOIN categorias cat ON cat.id = c.categoria_id
           LEFT JOIN tecnicos t ON t.id  = c.tecnico_id
           WHERE c.status = ?
           ORDER BY c.aberto_em""",
        (status,),
    ).fetchall()


def listar_tecnicos(conexao):
    return conexao.execute("SELECT id, nome, nivel FROM tecnicos ORDER BY nome").fetchall()


def relatorio(conexao):
    """Resumo para a gestão: totais por status e tempo médio por categoria."""
    por_status = {
        linha["status"]: linha["total"]
        for linha in conexao.execute("SELECT status, COUNT(*) AS total FROM chamados GROUP BY status")
    }
    tempo_por_categoria = conexao.execute("SELECT * FROM vw_tempo_medio_por_categoria").fetchall()
    return {"por_status": por_status, "tempo_por_categoria": tempo_por_categoria}
