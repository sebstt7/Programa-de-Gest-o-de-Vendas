import sys
from datetime import date
from typing import Dict, List, Optional

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDateEdit,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

try:
    from estorno import cancelar_venda
    from historico import HistoricoService, MovimentacaoHistorico, VendaHistorico
except ImportError:
    from Gestao.estorno import cancelar_venda
    from Gestao.historico import HistoricoService, MovimentacaoHistorico, VendaHistorico

try:
    from Gui.tema import PALETAS, aplicar_tema, carregar_tema_salvo
except ImportError:
    from tema import PALETAS, aplicar_tema, carregar_tema_salvo


FORMAS_PAGAMENTO = ["Dinheiro", "Pix", "Cartão de débito", "Cartão de crédito"]


def formatar_reais(centavos: int) -> str:
    valor = centavos / 100
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


class TelaHistorico(QWidget):
    def __init__(self, service: Optional[HistoricoService] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.service = service or HistoricoService()
        self.vendas_carregadas: List[VendaHistorico] = []
        self.labels_pagamento: Dict[str, QLabel] = {}
        self.tema_atual = carregar_tema_salvo()

        self.setWindowTitle("Histórico de Vendas e Movimentações")
        self.resize(1040, 680)
        self._montar_ui()
        self.buscar_vendas()
        self.buscar_movimentacoes()

    def _criar_campo_data(self) -> QDateEdit:
        campo = QDateEdit(QDate.currentDate())
        campo.setCalendarPopup(True)
        campo.setDisplayFormat("dd/MM/yyyy")
        campo.setMinimumWidth(145)
        return campo

    def _montar_ui(self) -> None:
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(14, 14, 14, 14)

        self.abas = QTabWidget()
        self.abas.addTab(self._criar_aba_vendas(), "Vendas por Período")
        self.abas.addTab(self._criar_aba_movimentacoes(), "Movimentações de Estoque")
        raiz.addWidget(self.abas)

    def _criar_aba_vendas(self) -> QWidget:
        aba = QWidget()
        layout = QVBoxLayout(aba)
        layout.setSpacing(10)

        filtros = QHBoxLayout()
        filtros.addWidget(QLabel("De:"))
        self.data_ini_vendas = self._criar_campo_data()
        filtros.addWidget(self.data_ini_vendas)

        filtros.addWidget(QLabel("Até:"))
        self.data_fim_vendas = self._criar_campo_data()
        filtros.addWidget(self.data_fim_vendas)

        filtros.addWidget(QLabel("Pagamento:"))
        self.combo_pag_hist = QComboBox()
        self.combo_pag_hist.addItems(["TODAS"] + FORMAS_PAGAMENTO)
        filtros.addWidget(self.combo_pag_hist)

        btn_buscar = QPushButton("Buscar Vendas")
        btn_buscar.clicked.connect(self.buscar_vendas)
        filtros.addWidget(btn_buscar)

        btn_estornar = QPushButton("Estornar Venda")
        btn_estornar.setProperty("estilo", "secundario")
        btn_estornar.clicked.connect(self._estornar_venda_selecionada)
        filtros.addWidget(btn_estornar)

        filtros.addStretch()
        self.lbl_resumo_periodo = QLabel("0 vendas | Total: R$ 0,00")
        self.lbl_resumo_periodo.setStyleSheet("font-weight: bold;")
        filtros.addWidget(self.lbl_resumo_periodo)

        layout.addLayout(filtros)

        grupo_pag = QGroupBox("Resumo por Forma de Pagamento (Vendas Válidas)")
        layout_pag = QHBoxLayout(grupo_pag)
        for forma in FORMAS_PAGAMENTO:
            lbl_valor = QLabel("R$ 0,00")
            lbl_valor.setStyleSheet("font-weight: bold;")
            self.labels_pagamento[forma] = lbl_valor
            layout_pag.addWidget(QLabel(f"{forma}:"))
            layout_pag.addWidget(lbl_valor)
            layout_pag.addSpacing(12)
        layout_pag.addStretch()
        layout.addWidget(grupo_pag)

        splitter = QSplitter(Qt.Vertical)

        grupo_v = QGroupBox("Vendas Encontradas")
        lv = QVBoxLayout(grupo_v)
        self.tabela_vendas_hist = QTableWidget(0, 6)
        self.tabela_vendas_hist.setHorizontalHeaderLabels(
            ["ID", "Data / Hora", "Pagamento", "Qtd. Itens", "Total", "Status"]
        )
        self.tabela_vendas_hist.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela_vendas_hist.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabela_vendas_hist.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabela_vendas_hist.itemSelectionChanged.connect(self._mostrar_itens_venda)
        lv.addWidget(self.tabela_vendas_hist)

        grupo_i = QGroupBox("Itens da Venda")
        li = QVBoxLayout(grupo_i)
        self.tabela_itens_hist = QTableWidget(0, 4)
        self.tabela_itens_hist.setHorizontalHeaderLabels(
            ["Produto", "Qtd.", "Valor Unit.", "Subtotal"]
        )
        self.tabela_itens_hist.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela_itens_hist.setEditTriggers(QTableWidget.NoEditTriggers)
        li.addWidget(self.tabela_itens_hist)

        splitter.addWidget(grupo_v)
        splitter.addWidget(grupo_i)
        splitter.setSizes([320, 160])
        layout.addWidget(splitter)

        return aba

    def _criar_aba_movimentacoes(self) -> QWidget:
        aba = QWidget()
        layout = QVBoxLayout(aba)
        layout.setSpacing(10)

        filtros = QHBoxLayout()
        filtros.addWidget(QLabel("De:"))
        self.data_ini_mov = self._criar_campo_data()
        filtros.addWidget(self.data_ini_mov)

        filtros.addWidget(QLabel("Até:"))
        self.data_fim_mov = self._criar_campo_data()
        filtros.addWidget(self.data_fim_mov)

        filtros.addWidget(QLabel("Tipo:"))
        self.combo_tipo_mov = QComboBox()
        self.combo_tipo_mov.addItems(["TODOS", "ENTRADA", "SAIDA"])
        filtros.addWidget(self.combo_tipo_mov)

        btn_mov = QPushButton("Atualizar Movimentações")
        btn_mov.clicked.connect(self.buscar_movimentacoes)
        filtros.addWidget(btn_mov)

        filtros.addStretch()
        layout.addLayout(filtros)

        self.tabela_mov = QTableWidget(0, 5)
        self.tabela_mov.setHorizontalHeaderLabels(
            ["Data / Hora", "Produto", "Tipo", "Quantidade", "Observação"]
        )
        self.tabela_mov.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela_mov.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.tabela_mov)

        return aba

    @staticmethod
    def _qdate_to_date(qd: QDate) -> date:
        return date(qd.year(), qd.month(), qd.day())

    @staticmethod
    def _normalizar_intervalo(
        campo_ini: QDateEdit, campo_fim: QDateEdit
    ) -> tuple[date, date]:
        d_ini = date(campo_ini.date().year(), campo_ini.date().month(), campo_ini.date().day())
        d_fim = date(campo_fim.date().year(), campo_fim.date().month(), campo_fim.date().day())
        if d_ini > d_fim:
            campo_fim.setDate(campo_ini.date())
            d_fim = d_ini
        return d_ini, d_fim

    def _cor_alerta_atual(self) -> QColor:
        tema = carregar_tema_salvo()
        self.tema_atual = tema
        return QColor(PALETAS[tema]["alerta"])

    def _atualizar_resumo_pagamentos(self) -> None:
        totais: Dict[str, int] = {forma: 0 for forma in FORMAS_PAGAMENTO}
        for v in self.vendas_carregadas:
            if v.status == "CANCELADA":
                continue
            forma = (v.forma_pagamento or "").strip()
            if forma in totais:
                totais[forma] += v.total_centavos

        for forma, lbl in self.labels_pagamento.items():
            lbl.setText(formatar_reais(totais.get(forma, 0)))

    def buscar_vendas(self) -> None:
        d_ini, d_fim = self._normalizar_intervalo(self.data_ini_vendas, self.data_fim_vendas)
        pag = self.combo_pag_hist.currentText()

        self.vendas_carregadas = self.service.listar_vendas(d_ini, d_fim, pag)
        self.tabela_vendas_hist.setRowCount(0)
        self.tabela_itens_hist.setRowCount(0)

        cor_cancelada = self._cor_alerta_atual()
        total_centavos = 0
        vendas_validas = 0
        for idx, v in enumerate(self.vendas_carregadas):
            cancelada = str(v.status).strip().upper() == "CANCELADA"
            if not cancelada:
                total_centavos += v.total_centavos
                vendas_validas += 1

            self.tabela_vendas_hist.insertRow(idx)
            qtd_itens = sum(i.quantidade for i in v.itens)
            valores = [
                str(v.id_venda),
                v.data_hora,
                v.forma_pagamento,
                str(qtd_itens),
                formatar_reais(v.total_centavos),
                v.status,
            ]
            for col, txt in enumerate(valores):
                item = QTableWidgetItem(txt)
                if col in (0, 3, 5):
                    item.setTextAlignment(Qt.AlignCenter)
                elif col == 4:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

                if col == 5 and cancelada:
                    item.setForeground(cor_cancelada)
                    fonte = item.font()
                    fonte.setBold(True)
                    item.setFont(fonte)

                self.tabela_vendas_hist.setItem(idx, col, item)

        rotulo = "1 venda" if vendas_validas == 1 else f"{vendas_validas} vendas"
        self.lbl_resumo_periodo.setText(f"{rotulo} | Total: {formatar_reais(total_centavos)}")
        self._atualizar_resumo_pagamentos()

        if self.vendas_carregadas:
            self.tabela_vendas_hist.selectRow(0)

    def _mostrar_itens_venda(self) -> None:
        sel = self.tabela_vendas_hist.selectionModel().selectedRows()
        self.tabela_itens_hist.setRowCount(0)
        if not sel:
            return
        idx = sel[0].row()
        if idx < 0 or idx >= len(self.vendas_carregadas):
            return

        venda = self.vendas_carregadas[idx]
        for r, item_v in enumerate(venda.itens):
            self.tabela_itens_hist.insertRow(r)
            cols = [
                item_v.produto,
                str(item_v.quantidade),
                formatar_reais(item_v.preco_unitario_centavos),
                formatar_reais(item_v.subtotal_centavos),
            ]
            for c, txt in enumerate(cols):
                cel = QTableWidgetItem(txt)
                if c == 1:
                    cel.setTextAlignment(Qt.AlignCenter)
                elif c in (2, 3):
                    cel.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.tabela_itens_hist.setItem(r, c, cel)

    def _estornar_venda_selecionada(self) -> None:
        sel = self.tabela_vendas_hist.selectionModel().selectedRows()
        if not sel:
            QMessageBox.warning(self, "Atenção", "Selecione uma venda na tabela para estornar.")
            return

        idx = sel[0].row()
        if idx < 0 or idx >= len(self.vendas_carregadas):
            return

        venda = self.vendas_carregadas[idx]
        if venda.status == "CANCELADA":
            QMessageBox.information(self, "Aviso", f"A venda #{venda.id_venda} já está cancelada.")
            return

        confirmar = QMessageBox.question(
            self,
            "Confirmar estorno",
            f"Deseja cancelar a venda #{venda.id_venda} no valor de {formatar_reais(venda.total_centavos)}?\n"
            "Os itens voltarão para o estoque.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirmar != QMessageBox.StandardButton.Yes:
            return

        motivo, ok = QInputDialog.getText(
            self,
            "Motivo do estorno",
            "Motivo (opcional):",
        )
        motivo = motivo.strip() if ok and motivo else ""

        try:
            cancelar_venda(venda.id_venda, motivo or None)
            QMessageBox.information(self, "Sucesso", f"Venda #{venda.id_venda} estornada com sucesso.")
            self.buscar_vendas()
            self.buscar_movimentacoes()
        except Exception as erro:
            QMessageBox.critical(self, "Erro ao estornar", str(erro))

    def buscar_movimentacoes(self) -> None:
        d_ini, d_fim = self._normalizar_intervalo(self.data_ini_mov, self.data_fim_mov)
        tipo = self.combo_tipo_mov.currentText()

        movs: List[MovimentacaoHistorico] = self.service.listar_movimentacoes(
            data_inicio=d_ini,
            data_fim=d_fim,
            tipo=tipo,
        )
        self.tabela_mov.setRowCount(0)
        for r, m in enumerate(movs):
            self.tabela_mov.insertRow(r)
            vals = [m.data_hora, m.produto, m.tipo, str(m.quantidade), m.observacao]
            for c, txt in enumerate(vals):
                cel = QTableWidgetItem(txt)
                if c in (2, 3):
                    cel.setTextAlignment(Qt.AlignCenter)
                self.tabela_mov.setItem(r, c, cel)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    aplicar_tema(carregar_tema_salvo(), app, persistir=False)
    janela = TelaHistorico()
    janela.show()
    sys.exit(app.exec())