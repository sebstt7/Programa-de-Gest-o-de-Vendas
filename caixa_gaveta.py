from dataclasses import dataclass
from datetime import date, datetime
from typing import Dict, List

from Gestao import conectar


@dataclass
class LancamentoCaixa:
    id_lancamento: int
    data_hora: str
    tipo: str  # "ABERTURA", "SANGRIA" ou "REFORCO"
    valor_centavos: int
    observacao: str


def _garantir_tabela_caixa(conc) -> None:
    cur = conc.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS movimentacoes_caixa (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo TEXT NOT NULL CHECK (tipo IN ('ABERTURA', 'SANGRIA', 'REFORCO')),
            valor INTEGER NOT NULL CHECK (valor > 0),
            observacao TEXT,
            data_hora TEXT NOT NULL
        )
        """
    )


def registrar_movimento_caixa(tipo: str, valor_centavos: int, observacao: str = "") -> int:
    tipo_limpo = (tipo or "").strip().upper()
    if tipo_limpo not in ("ABERTURA", "SANGRIA", "REFORCO"):
        raise ValueError("Tipo inválido. Use ABERTURA, SANGRIA ou REFORCO.")
    if int(valor_centavos) <= 0:
        raise ValueError("O valor deve ser maior que zero.")

    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conc = conectar()
    try:
        _garantir_tabela_caixa(conc)
        cur = conc.cursor()
        cur.execute(
            """
            INSERT INTO movimentacoes_caixa (tipo, valor, observacao, data_hora)
            VALUES (?, ?, ?, ?)
            """,
            (tipo_limpo, int(valor_centavos), observacao.strip(), agora),
        )
        conc.commit()
        return int(cur.lastrowid)
    except Exception:
        conc.rollback()
        raise
    finally:
        conc.close()


def listar_movimentos_caixa_por_data(data_ref: date) -> List[LancamentoCaixa]:
    data_iso = data_ref.strftime("%Y-%m-%d")
    conc = conectar()
    try:
        _garantir_tabela_caixa(conc)
        cur = conc.cursor()
        linhas = cur.execute(
            """
            SELECT id, data_hora, tipo, valor, COALESCE(observacao, '')
            FROM movimentacoes_caixa
            WHERE substr(data_hora, 1, 10) = ?
            ORDER BY id DESC
            """,
            (data_iso,),
        ).fetchall()
        return [
            LancamentoCaixa(
                id_lancamento=int(r[0]),
                data_hora=str(r[1] or ""),
                tipo=str(r[2] or ""),
                valor_centavos=int(r[3] or 0),
                observacao=str(r[4] or ""),
            )
            for r in linhas
        ]
    finally:
        conc.close()


def resumo_gaveta_por_data(data_ref: date) -> Dict[str, int]:
    """Retorna totais em centavos: abertura, vendas_dinheiro, reforco, sangria, saldo_estimado."""
    data_iso = data_ref.strftime("%Y-%m-%d")
    conc = conectar()
    try:
        _garantir_tabela_caixa(conc)
        cur = conc.cursor()

        totais_mov = {"ABERTURA": 0, "REFORCO": 0, "SANGRIA": 0}
        for tipo, soma in cur.execute(
            """
            SELECT tipo, COALESCE(SUM(valor), 0)
            FROM movimentacoes_caixa
            WHERE substr(data_hora, 1, 10) = ?
            GROUP BY tipo
            """,
            (data_iso,),
        ).fetchall():
            if str(tipo).upper() in totais_mov:
                totais_mov[str(tipo).upper()] = int(soma or 0)

        cur.execute("PRAGMA table_info(vendas)")
        tem_status = any(col[1] == "status" for col in cur.fetchall())
        filtro_status = " AND COALESCE(status, 'CONCLUIDA') != 'CANCELADA'" if tem_status else ""

        vendas_dinheiro = int(
            cur.execute(
                f"""
                SELECT COALESCE(SUM(total), 0)
                FROM vendas
                WHERE substr(data_hora, 1, 10) = ?
                  AND LOWER(COALESCE(forma_pagamento, '')) LIKE '%dinheiro%'
                  {filtro_status}
                """,
                (data_iso,),
            ).fetchone()[0]
            or 0
        )

        saldo_estimado = (
            totais_mov["ABERTURA"]
            + vendas_dinheiro
            + totais_mov["REFORCO"]
            - totais_mov["SANGRIA"]
        )

        return {
            "abertura": totais_mov["ABERTURA"],
            "vendas_dinheiro": vendas_dinheiro,
            "reforco": totais_mov["REFORCO"],
            "sangria": totais_mov["SANGRIA"],
            "saldo_estimado": saldo_estimado,
        }
    finally:
        conc.close()