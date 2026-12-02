from dataclasses import dataclass
from datetime import date
from typing import List, Optional

from Gestao import conectar


@dataclass
class ItemHistorico:
    produto: str
    quantidade: int
    preco_unitario_centavos: int

    @property
    def subtotal_centavos(self) -> int:
        return self.quantidade * self.preco_unitario_centavos


@dataclass
class VendaHistorico:
    id_venda: int
    data_hora: str
    forma_pagamento: str
    total_centavos: int
    status: str
    itens: List[ItemHistorico]


@dataclass
class MovimentacaoHistorico:
    data_hora: str
    produto: str
    tipo: str  # "ENTRADA" ou "SAIDA"
    quantidade: int
    observacao: str


class HistoricoService:
    """Consulta histórico de vendas e movimentações de estoque no SQLite."""

    @staticmethod
    def _tem_coluna_status(conc) -> bool:
        cur = conc.cursor()
        cur.execute("PRAGMA table_info(vendas)")
        return any(row[1] == "status" for row in cur.fetchall())

    def _buscar_itens(self, conc, venda_id: int) -> List[ItemHistorico]:
        cur = conc.cursor()
        cur.execute(
            """
            SELECT p.nome, i.quantidade, i.preco_unitario
            FROM itens_venda i
            JOIN produtos p ON p.id = i.produto_id
            WHERE i.venda_id = ?
            ORDER BY i.id ASC
            """,
            (venda_id,),
        )
        return [
            ItemHistorico(
                produto=str(row[0]),
                quantidade=int(row[1]),
                preco_unitario_centavos=int(row[2]),
            )
            for row in cur.fetchall()
        ]

    def listar_vendas(
        self,
        data_inicio: date,
        data_fim: date,
        forma_pagamento: str = "TODAS",
    ) -> List[VendaHistorico]:
        ini_str = f"{data_inicio.strftime('%Y-%m-%d')} 00:00:00"
        fim_str = f"{data_fim.strftime('%Y-%m-%d')} 23:59:59"

        conc = conectar()
        try:
            cur = conc.cursor()
            expr_status = "COALESCE(status, 'CONCLUIDA')" if self._tem_coluna_status(conc) else "'CONCLUIDA'"

            sql = f"""
                SELECT id, data_hora, total, forma_pagamento, {expr_status}
                FROM vendas
                WHERE data_hora BETWEEN ? AND ?
            """
            params: List[object] = [ini_str, fim_str]

            if forma_pagamento and forma_pagamento.upper() != "TODAS":
                sql += " AND LOWER(COALESCE(forma_pagamento, '')) = LOWER(?)"
                params.append(forma_pagamento.strip())

            sql += " ORDER BY id DESC"
            linhas = cur.execute(sql, params).fetchall()

            vendas: List[VendaHistorico] = []
            for venda_id, data_hora, total, pagamento, status in linhas:
                status_str = str(status or "CONCLUIDA").upper()
                itens = self._buscar_itens(conc, int(venda_id))
                vendas.append(
                    VendaHistorico(
                        id_venda=int(venda_id),
                        data_hora=str(data_hora or ""),
                        forma_pagamento=str(pagamento or "Não informado"),
                        total_centavos=int(total or 0),
                        status=status_str,
                        itens=itens,
                    )
                )
            return vendas
        finally:
            conc.close()

    def listar_movimentacoes(
        self,
        data_inicio: Optional[date] = None,
        data_fim: Optional[date] = None,
        tipo: str = "TODOS",
        limite: int = 200,
    ) -> List[MovimentacaoHistorico]:
        conc = conectar()
        try:
            cur = conc.cursor()
            sql = """
                SELECT m.data_hora, p.nome, m.tipo, m.quantidade, COALESCE(m.observacao, '')
                FROM movimentacoes_estoque m
                JOIN produtos p ON p.id = m.produto_id
                WHERE 1=1
            """
            params: List[object] = []

            if data_inicio is not None:
                sql += " AND m.data_hora >= ?"
                params.append(f"{data_inicio.strftime('%Y-%m-%d')} 00:00:00")

            if data_fim is not None:
                sql += " AND m.data_hora <= ?"
                params.append(f"{data_fim.strftime('%Y-%m-%d')} 23:59:59")

            if tipo and tipo.upper() != "TODOS":
                sql += " AND UPPER(m.tipo) = ?"
                params.append(tipo.strip().upper())

            sql += " ORDER BY m.id DESC LIMIT ?"
            params.append(int(limite))

            linhas = cur.execute(sql, params).fetchall()
            return [
                MovimentacaoHistorico(
                    data_hora=str(r[0] or ""),
                    produto=str(r[1] or ""),
                    tipo=str(r[2] or ""),
                    quantidade=int(r[3] or 0),
                    observacao=str(r[4] or ""),
                )
                for r in linhas
            ]
        finally:
            conc.close()