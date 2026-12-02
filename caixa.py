from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Optional, Tuple

from Gestao import conectar


@dataclass
class ItemCaixa:
    produto: str
    quantidade: int
    preco_unitario_centavos: int

    @property
    def subtotal_centavos(self) -> int:
        return self.quantidade * self.preco_unitario_centavos


@dataclass
class VendaCaixa:
    id_venda: int
    hora: str
    pagamento_exibicao: str
    categoria_pagamento: str  # "DINHEIRO", "PIX", "CARTAO", "OUTROS"
    total_centavos: int
    itens: List[ItemCaixa]


def categorizar_pagamento(forma: Optional[str]) -> str:
    texto = (forma or "").strip().lower()
    if "dinheiro" in texto:
        return "DINHEIRO"
    if "pix" in texto:
        return "PIX"
    if "cart" in texto or "débito" in texto or "debito" in texto or "crédito" in texto or "credito" in texto:
        return "CARTAO"
    return "OUTROS"


class CaixaService:
    """Consulta vendas e itens_venda em comercio.db (valores em centavos)."""

    def _buscar_itens_venda(self, conc, venda_id: int) -> List[ItemCaixa]:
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
            ItemCaixa(
                produto=row[0],
                quantidade=int(row[1]),
                preco_unitario_centavos=int(row[2]),
            )
            for row in cur.fetchall()
        ]

    def listar_vendas_por_data(
        self, data_ref: date, filtro_categoria: str = "TODOS"
    ) -> List[VendaCaixa]:
        data_iso = data_ref.strftime("%Y-%m-%d")

        conc = conectar()
        try:
            cur = conc.cursor()
            cur.execute(
                """
                SELECT id, data_hora, total, forma_pagamento
                FROM vendas
                WHERE substr(data_hora, 1, 10) = ?
                ORDER BY id DESC
                """,
                (data_iso,),
            )
            linhas = cur.fetchall()

            vendas: List[VendaCaixa] = []
            for venda_id, data_hora, total, forma_pagamento in linhas:
                forma_str = str(forma_pagamento or "Não informado")
                categoria = categorizar_pagamento(forma_str)

                if filtro_categoria and filtro_categoria.upper() != "TODOS":
                    if categoria != filtro_categoria.upper():
                        continue

                dh_str = str(data_hora or "").strip()
                hora_str = dh_str[11:16] if len(dh_str) >= 16 else "--:--"

                itens = self._buscar_itens_venda(conc, int(venda_id))
                vendas.append(
                    VendaCaixa(
                        id_venda=int(venda_id),
                        hora=hora_str,
                        pagamento_exibicao=forma_str,
                        categoria_pagamento=categoria,
                        total_centavos=int(total or 0),
                        itens=itens,
                    )
                )

            return vendas
        finally:
            conc.close()

    @staticmethod
    def calcular_resumo(vendas: List[VendaCaixa]) -> Dict[str, Tuple[int, int]]:
        """Retorna {'TOTAL': (centavos, qtd), 'DINHEIRO': ..., 'PIX': ..., 'CARTAO': ...}."""
        resumo: Dict[str, List[int]] = {
            "TOTAL": [0, 0],
            "DINHEIRO": [0, 0],
            "PIX": [0, 0],
            "CARTAO": [0, 0],
        }

        for v in vendas:
            resumo["TOTAL"][0] += v.total_centavos
            resumo["TOTAL"][1] += 1

            if v.categoria_pagamento in ("DINHEIRO", "PIX", "CARTAO"):
                resumo[v.categoria_pagamento][0] += v.total_centavos
                resumo[v.categoria_pagamento][1] += 1

        return {k: (val[0], val[1]) for k, val in resumo.items()}