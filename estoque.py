from datetime import datetime

from Gestao import conectar


def registrar_entrada(produto_id, quantidade, observacao=""):
    """Soma a quantidade ao estoque e registra a ENTRADA, tudo na mesma transação."""
    if quantidade <= 0:
        raise ValueError("A quantidade deve ser maior que zero.")

    conc = conectar()
    try:
        cur = conc.cursor()
        cur.execute(
            "UPDATE produtos SET estoque_atual = estoque_atual + ? WHERE id = ?",
            (quantidade, produto_id))
        if cur.rowcount == 0:
            raise ValueError("Produto não encontrado.")

        data_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            """INSERT INTO movimentacoes_estoque
               (produto_id, tipo, quantidade, observacao, data_hora)
               VALUES (?, 'ENTRADA', ?, ?, ?)""",
            (produto_id, quantidade, observacao, data_hora))
        conc.commit()
    except Exception:
        conc.rollback()
        raise
    finally:
        conc.close()


def estoque_do_produto(produto_id):
    conc = conectar()
    cur = conc.cursor()
    cur.execute("SELECT estoque_atual FROM produtos WHERE id = ?", (produto_id,))
    linha = cur.fetchone()
    conc.close()
    return linha[0] if linha else None


def listar_movimentacoes(limite=50):
    conc = conectar()
    cur = conc.cursor()
    cur.execute(
        """SELECT m.data_hora, p.nome, m.tipo, m.quantidade, m.observacao
           FROM movimentacoes_estoque m
           JOIN produtos p ON p.id = m.produto_id
           ORDER BY m.id DESC
           LIMIT ?""", (limite,))
    movimentos = cur.fetchall()
    conc.close()
    return movimentos