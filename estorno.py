from datetime import datetime
from typing import Optional

from Gestao import conectar


def _garantir_coluna_status_vendas(conc) -> None:
    cur = conc.cursor()
    cur.execute("PRAGMA table_info(vendas)")
    colunas = [row[1] for row in cur.fetchall()]
    if "status" not in colunas:
        cur.execute("ALTER TABLE vendas ADD COLUMN status TEXT NOT NULL DEFAULT 'CONCLUIDA'")
        conc.commit()


def cancelar_venda(venda_id: int, motivo: Optional[str] = "") -> int:
    """
    Estorna uma venda concluída:
- Marca vendas.status como 'CANCELADA'
- Devolve as quantidades ao estoque de produtos
- Registra movimentação de ENTRADA em movimentacoes_estoque
    Retorna o valor estornado em centavos.
    """
    conc = conectar()
    try:
        _garantir_coluna_status_vendas(conc)
        cur = conc.cursor()

        cur.execute("SELECT total, COALESCE(status, 'CONCLUIDA') FROM vendas WHERE id = ?", (venda_id,))
        venda = cur.fetchone()
        if venda is None:
            raise ValueError(f"Venda #{venda_id} não encontrada.")

        total_centavos = int(venda[0] or 0)
        status_atual = str(venda[1] or "CONCLUIDA").upper()
        if status_atual == "CANCELADA":
            raise ValueError(f"A venda #{venda_id} já está cancelada.")

        itens = cur.execute(
            """
            SELECT i.produto_id, i.quantidade, p.nome
            FROM itens_venda i
            JOIN produtos p ON p.id = i.produto_id
            WHERE i.venda_id = ?
            """,
            (venda_id,),
        ).fetchall()

        agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        motivo_limpo = (motivo or "").strip()
        obs = f"Estorno da venda #{venda_id}"
        if motivo_limpo:
            obs += f" ({motivo_limpo})"

        for produto_id, quantidade, _nome in itens:
            qtd_int = int(quantidade)
            cur.execute(
                "UPDATE produtos SET estoque_atual = estoque_atual + ? WHERE id = ?",
                (qtd_int, int(produto_id)),
            )
            cur.execute(
                """
                INSERT INTO movimentacoes_estoque (produto_id, tipo, quantidade, observacao, data_hora)
                VALUES (?, 'ENTRADA', ?, ?, ?)
                """,
                (int(produto_id), qtd_int, obs, agora),
            )

        cur.execute(
            "UPDATE vendas SET status = 'CANCELADA' WHERE id = ?",
            (venda_id,),
        )

        conc.commit()
        return total_centavos
    except Exception:
        conc.rollback()
        raise
    finally:
        conc.close()


def obter_status_venda(venda_id: int) -> Optional[str]:
    conc = conectar()
    try:
        _garantir_coluna_status_vendas(conc)
        cur = conc.cursor()
        cur.execute("SELECT COALESCE(status, 'CONCLUIDA') FROM vendas WHERE id = ?", (venda_id,))
        row = cur.fetchone()
        return str(row[0]) if row else None
    finally:
        conc.close()