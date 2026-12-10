-- =============================================================
-- Central de Chamados de TI — estrutura do banco (SQLite)
-- =============================================================
-- Modela o fluxo de um help desk: um usuário de um setor abre um
-- chamado, um técnico assume, resolve e fecha.

PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS vw_chamados_abertos;
DROP VIEW  IF EXISTS vw_tempo_medio_por_categoria;
DROP TABLE IF EXISTS chamados;
DROP TABLE IF EXISTS categorias;
DROP TABLE IF EXISTS tecnicos;
DROP TABLE IF EXISTS usuarios;
DROP TABLE IF EXISTS setores;

-- Setores da organização (ex.: Saúde, Educação, Financeiro)
CREATE TABLE setores (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT    NOT NULL UNIQUE
);

-- Quem abre os chamados
CREATE TABLE usuarios (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    nome     TEXT    NOT NULL,
    email    TEXT    NOT NULL UNIQUE,
    setor_id INTEGER NOT NULL REFERENCES setores (id)
);

-- Quem atende os chamados (N1 = primeiro nível, N2 = casos mais complexos)
CREATE TABLE tecnicos (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    nome  TEXT    NOT NULL,
    nivel TEXT    NOT NULL CHECK (nivel IN ('N1', 'N2'))
);

-- Tipo do problema (Hardware, Rede, Impressora...)
CREATE TABLE categorias (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT    NOT NULL UNIQUE
);

CREATE TABLE chamados (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id   INTEGER NOT NULL REFERENCES usuarios (id),
    tecnico_id   INTEGER          REFERENCES tecnicos (id),  -- NULL até alguém assumir
    categoria_id INTEGER NOT NULL REFERENCES categorias (id),
    titulo       TEXT    NOT NULL,
    descricao    TEXT,
    prioridade   TEXT    NOT NULL DEFAULT 'Média'
                 CHECK (prioridade IN ('Baixa', 'Média', 'Alta', 'Crítica')),
    status       TEXT    NOT NULL DEFAULT 'Aberto'
                 CHECK (status IN ('Aberto', 'Em andamento', 'Fechado')),
    aberto_em    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    fechado_em   TEXT,
    solucao      TEXT,
    -- Um chamado fechado precisa ter data de fechamento
    CHECK (status <> 'Fechado' OR fechado_em IS NOT NULL)
);

-- Índices para as buscas mais comuns
CREATE INDEX idx_chamados_status  ON chamados (status);
CREATE INDEX idx_chamados_tecnico ON chamados (tecnico_id);

-- -------------------------------------------------------------
-- Views (consultas salvas)
-- -------------------------------------------------------------

-- Fila de atendimento: tudo que ainda não foi fechado, do mais urgente ao menos urgente
CREATE VIEW vw_chamados_abertos AS
SELECT c.id,
       c.titulo,
       c.prioridade,
       c.status,
       u.nome            AS usuario,
       s.nome            AS setor,
       cat.nome          AS categoria,
       COALESCE(t.nome, '(sem técnico)') AS tecnico,
       c.aberto_em
FROM chamados c
JOIN usuarios   u   ON u.id   = c.usuario_id
JOIN setores    s   ON s.id   = u.setor_id
JOIN categorias cat ON cat.id = c.categoria_id
LEFT JOIN tecnicos t ON t.id  = c.tecnico_id
WHERE c.status <> 'Fechado'
ORDER BY CASE c.prioridade
             WHEN 'Crítica' THEN 1
             WHEN 'Alta'    THEN 2
             WHEN 'Média'   THEN 3
             ELSE 4
         END,
         c.aberto_em;

-- Tempo médio de solução (em horas) por categoria
CREATE VIEW vw_tempo_medio_por_categoria AS
SELECT cat.nome AS categoria,
       COUNT(*) AS chamados_fechados,
       ROUND(AVG((julianday(c.fechado_em) - julianday(c.aberto_em)) * 24), 1) AS horas_em_media
FROM chamados c
JOIN categorias cat ON cat.id = c.categoria_id
WHERE c.status = 'Fechado'
GROUP BY cat.nome
ORDER BY horas_em_media DESC;
