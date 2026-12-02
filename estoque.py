from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from Gestao import conectar


@dataclass
class ProdutoEstoqueBaixo:
    id_produto: int
    nome: str
    estoque_atual: int
    estoque_minimo: int


def _garantir_coluna_estoque_minimo(conc) -> None:
    cur = conc.cursor()
    cur.execute("PRAGMA table_info(produtos)")
    colunas = [row[1] for row in cur.fetchall()]
    if "estoque_minimo" not in colunas:
        cur.execute(
            "ALTER TABLE produtos ADD COLUMN estoque_minimo INTEGER NOT NULL DEFAULT 5"
        )
        conc.commit()


def registrar_entrada(produto_id, quantidade, observacao=""):
    """Soma a quantidade ao estoque e registra a ENTRADA, tudo na mesma transação."""
    if quantidade <= 0:
        raise ValueError("A quantidade deve ser maior que zero.")

    conc = conectar()
    try:
        _garantir_coluna_estoque_minimo(conc)
        cur = conc.cursor()
        cur.execute(
            "UPDATE produtos SET estoque_atual = estoque_atual + ? WHERE id = ?",
            (quantidade, produto_id),
        )
        if cur.rowcount == 0:
            raise ValueError("Produto não encontrado.")

        data_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            """INSERT INTO movimentacoes_estoque
               (produto_id, tipo, quantidade, observacao, data_hora)
               VALUES (?, 'ENTRADA', ?, ?, ?)""",
            (produto_id, quantidade, observacao, data_hora),
        )
        conc.commit()
    except Exception:
        conc.rollback()
        raise
    finally:
        conc.close()


def estoque_do_produto(produto_id):
    conc = conectar()
    try:
        cur = conc.cursor()
        cur.execute("SELECT estoque_atual FROM produtos WHERE id = ?", (produto_id,))
        linha = cur.fetchone()
        return linha[0] if linha else None
    finally:
        conc.close()


def listar_movimentacoes(limite=50):
    conc = conectar()
    try:
        cur = conc.cursor()
        cur.execute(
            """SELECT m.data_hora, p.nome, m.tipo, m.quantidade, m.observacao
               FROM movimentacoes_estoque m
               JOIN produtos p ON p.id = m.produto_id
               ORDER BY m.id DESC
               LIMIT ?""",
            (limite,),
        )
        return cur.fetchall()
    finally:
        conc.close()


def listar_produtos_estoque_baixo() -> List[ProdutoEstoqueBaixo]:
    """Retorna produtos com estoque_atual menor ou igual ao estoque_minimo."""
    conc = conectar()
    try:
        _garantir_coluna_estoque_minimo(conc)
        cur = conc.cursor()
        rows = cur.execute(
            """SELECT id, nome, COALESCE(estoque_atual, 0), COALESCE(estoque_minimo, 5)
               FROM produtos
               WHERE COALESCE(estoque_atual, 0) <= COALESCE(estoque_minimo, 5)
               ORDER BY estoque_atual ASC, nome ASC"""
        ).fetchall()
        return [
            ProdutoEstoqueBaixo(
                id_produto=int(r[0]),
                nome=str(r[1]),
                estoque_atual=int(r[2]),
                estoque_minimo=int(r[3]),
            )
            for r in rows
        ]
    finally:
        conc.close()


def definir_estoque_minimo(produto_id: int, estoque_minimo: int) -> None:
    if estoque_minimo < 0:
        raise ValueError("O estoque mínimo não pode ser negativo.")

    conc = conectar()
    try:
        _garantir_coluna_estoque_minimo(conc)
        cur = conc.cursor()
        cur.execute(
            "UPDATE produtos SET estoque_minimo = ? WHERE id = ?",
            (int(estoque_minimo), int(produto_id)),
        )
        if cur.rowcount == 0:
            raise ValueError("Produto não encontrado.")
        conc.commit()
    except Exception:
        conc.rollback()
        raise
    finally:
        conc.close()