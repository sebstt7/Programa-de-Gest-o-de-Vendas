import sys
from datetime import date
from typing import List, Optional

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDateEdit,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from caixa import CaixaService, VendaCaixa


def formatar_reais(centavos: int) -> str:
    valor = centavos / 100
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


class _CardCaixa(QFrame):
    def __init__(self, titulo: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setFrameShape(QFrame.StyledPanel)
        self.setStyleSheet(
            """
            _CardCaixa {
                border: 1px solid #3a3f4b;
                border-radius: 8px;
                padding: 8px;
            }
            """
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(4)

        self.lbl_titulo = QLabel(titulo)
        self.lbl_titulo.setStyleSheet("font-size: 12px; opacity: 0.8;")

        self.lbl_valor = QLabel("R$ 0,00")
        fonte = QFont()
        fonte.setPointSize(15)
        fonte.setBold(True)
        self.lbl_valor.setFont(fonte)

        self.lbl_qtd = QLabel("0 vendas")
        self.lbl_qtd.setStyleSheet("font-size: 11px; opacity: 0.75;")

        layout.addWidget(self.lbl_titulo)
        layout.addWidget(self.lbl_valor)
        layout.addWidget(self.lbl_qtd)

    def definir_dados(self, total_centavos: int, qtd: int) -> None:
        self.lbl_valor.setText(formatar_reais(total_centavos))
        self.lbl_qtd.setText("1 venda" if qtd == 1 else f"{qtd} vendas")


class TelaCaixa(QWidget):
    def __init__(self, service: Optional[CaixaService] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.service = service or CaixaService()
        self.vendas_filtradas: List[VendaCaixa] = []

        self.setWindowTitle("Fechamento de Caixa e Relatório de Vendas")
        self.resize(960, 620)
        self._montar_interface()
        self.atualizar_relatorio()

    def _montar_interface(self) -> None:
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(16, 16, 16, 16)
        raiz.setSpacing(12)

        filtros = QHBoxLayout()
        filtros.addWidget(QLabel("Data:"))

        self.date_edit = QDateEdit(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("dd/MM/yyyy")
        filtros.addWidget(self.date_edit)

        filtros.addSpacing(12)
        filtros.addWidget(QLabel("Pagamento:"))

        self.combo_pagamento = QComboBox()
        self.combo_pagamento.addItems(["TODOS", "DINHEIRO", "PIX", "CARTAO"])
        filtros.addWidget(self.combo_pagamento)

        self.btn_atualizar = QPushButton("Atualizar Caixa")
        self.btn_atualizar.clicked.connect(self.atualizar_relatorio)
        filtros.addWidget(self.btn_atualizar)

        filtros.addStretch()
        raiz.addLayout(filtros)

        cards = QHBoxLayout()
        cards.setSpacing(10)

        self.card_total = _CardCaixa("Total Vendido no Dia")
        self.card_dinheiro = _CardCaixa("Dinheiro")
        self.card_pix = _CardCaixa("Pix")
        self.card_cartao = _CardCaixa("Cartão")

        for card in (self.card_total, self.card_dinheiro, self.card_pix, self.card_cartao):
            cards.addWidget(card)

        raiz.addLayout(cards)

        splitter = QSplitter(Qt.Vertical)

        grupo_vendas = QGroupBox("Vendas do Dia")
        layout_vendas = QVBoxLayout(grupo_vendas)
        self.tabela_vendas = QTableWidget(0, 5)
        self.tabela_vendas.setHorizontalHeaderLabels(
            ["ID Venda", "Hora", "Pagamento", "Qtd. Itens", "Total"]
        )
        self.tabela_vendas.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela_vendas.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabela_vendas.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabela_vendas.itemSelectionChanged.connect(self._carregar_itens_venda)
        layout_vendas.addWidget(self.tabela_vendas)

        grupo_itens = QGroupBox("Itens da Venda Selecionada")
        layout_itens = QVBoxLayout(grupo_itens)
        self.tabela_itens = QTableWidget(0, 4)
        self.tabela_itens.setHorizontalHeaderLabels(
            ["Produto", "Qtd.", "Valor Unit.", "Subtotal"]
        )
        self.tabela_itens.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela_itens.setEditTriggers(QTableWidget.NoEditTriggers)
        layout_itens.addWidget(self.tabela_itens)

        splitter.addWidget(grupo_vendas)
        splitter.addWidget(grupo_itens)
        splitter.setSizes([330, 180])

        raiz.addWidget(splitter)

    def atualizar_relatorio(self) -> None:
        qdate = self.date_edit.date()
        data_ref = date(qdate.year(), qdate.month(), qdate.day())
        filtro = self.combo_pagamento.currentText()

        todas_vendas = self.service.listar_vendas_por_data(data_ref, filtro_categoria="TODOS")
        resumo = self.service.calcular_resumo(todas_vendas)

        self.card_total.definir_dados(*resumo["TOTAL"])
        self.card_dinheiro.definir_dados(*resumo["DINHEIRO"])
        self.card_pix.definir_dados(*resumo["PIX"])
        self.card_cartao.definir_dados(*resumo["CARTAO"])

        if filtro == "TODOS":
            self.vendas_filtradas = todas_vendas
        else:
            self.vendas_filtradas = [v for v in todas_vendas if v.categoria_pagamento == filtro]

        self._preencher_tabela_vendas(self.vendas_filtradas)

    def _preencher_tabela_vendas(self, vendas: List[VendaCaixa]) -> None:
        self.tabela_vendas.setRowCount(0)
        self.tabela_itens.setRowCount(0)

        for linha, venda in enumerate(vendas):
            self.tabela_vendas.insertRow(linha)
            qtd_itens = sum(item.quantidade for item in venda.itens)

            valores = [
                str(venda.id_venda),
                venda.hora,
                venda.pagamento_exibicao,
                str(qtd_itens),
                formatar_reais(venda.total_centavos),
            ]
            for col, texto in enumerate(valores):
                celula = QTableWidgetItem(texto)
                if col in (0, 1, 3):
                    celula.setTextAlignment(Qt.AlignCenter)
                elif col == 4:
                    celula.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.tabela_vendas.setItem(linha, col, celula)

        if vendas:
            self.tabela_vendas.selectRow(0)

    def _carregar_itens_venda(self) -> None:
        selecionadas = self.tabela_vendas.selectionModel().selectedRows()
        self.tabela_itens.setRowCount(0)
        if not selecionadas:
            return

        idx = selecionadas[0].row()
        if idx < 0 or idx >= len(self.vendas_filtradas):
            return

        venda = self.vendas_filtradas[idx]
        for row_idx, item in enumerate(venda.itens):
            self.tabela_itens.insertRow(row_idx)
            colunas = [
                item.produto,
                str(item.quantidade),
                formatar_reais(item.preco_unitario_centavos),
                formatar_reais(item.subtotal_centavos),
            ]
            for col_idx, texto in enumerate(colunas):
                celula = QTableWidgetItem(texto)
                if col_idx == 1:
                    celula.setTextAlignment(Qt.AlignCenter)
                elif col_idx in (2, 3):
                    celula.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.tabela_itens.setItem(row_idx, col_idx, celula)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    janela = TelaCaixa()
    janela.show()
    sys.exit(app.exec())