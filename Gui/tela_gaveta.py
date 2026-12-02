import sys
from datetime import date
from typing import Optional

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from caixa_gaveta import (
    listar_movimentos_caixa_por_data,
    registrar_movimento_caixa,
    resumo_gaveta_por_data,
)


def formatar_reais(centavos: int) -> str:
    sinal = "-" if centavos < 0 else ""
    valor = abs(centavos) / 100
    txt = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sinal}R$ {txt}"


class TelaGaveta(QWidget):
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Controle de Caixa - Gaveta e Troco")
        self.resize(860, 660)
        self._saldo_estimado_centavos = 0
        self._montar_ui()
        self.atualizar()

    def _montar_ui(self) -> None:
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(14, 14, 14, 14)
        raiz.setSpacing(12)

        topo = QHBoxLayout()
        topo.addWidget(QLabel("Data:"))
        self.date_edit = QDateEdit(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("dd/MM/yyyy")
        topo.addWidget(self.date_edit)

        btn_att = QPushButton("Atualizar")
        btn_att.clicked.connect(self.atualizar)
        topo.addWidget(btn_att)
        topo.addStretch()
        raiz.addLayout(topo)

        grupo_resumo = QGroupBox("Resumo do Dinheiro no Dia")
        form_res = QFormLayout(grupo_resumo)
        self.lbl_abertura = QLabel("R$ 0,00")
        self.lbl_vendas_din = QLabel("R$ 0,00")
        self.lbl_reforco = QLabel("R$ 0,00")
        self.lbl_sangria = QLabel("R$ 0,00")
        self.lbl_saldo = QLabel("R$ 0,00")
        self.lbl_saldo.setStyleSheet("font-size: 16px; font-weight: bold;")

        form_res.addRow("Abertura de Caixa:", self.lbl_abertura)
        form_res.addRow("Vendas em Dinheiro:", self.lbl_vendas_din)
        form_res.addRow("Reforços (+):", self.lbl_reforco)
        form_res.addRow("Retirada (-):", self.lbl_sangria)
        form_res.addRow("Saldo Estimado na Gaveta:", self.lbl_saldo)
        raiz.addWidget(grupo_resumo)

        grupo_fech = QGroupBox("Fechamento / Conferência do Caixa")
        form_fech = QFormLayout(grupo_fech)

        self.lbl_esperado_fech = QLabel("R$ 0,00")
        self.lbl_esperado_fech.setStyleSheet("font-weight: bold;")

        self.spin_contado = QDoubleSpinBox()
        self.spin_contado.setDecimals(2)
        self.spin_contado.setMaximum(999999.99)
        self.spin_contado.setPrefix("R$ ")
        self.spin_contado.valueChanged.connect(self._atualizar_diferenca)

        self.lbl_diferenca = QLabel("R$ 0,00 (Sem diferença)")
        self.lbl_diferenca.setStyleSheet("font-weight: bold; color: #1b5e20;")

        form_fech.addRow("Saldo Estimado:", self.lbl_esperado_fech)
        form_fech.addRow("Valor Contado na Gaveta:", self.spin_contado)
        form_fech.addRow("Diferença (Contado - Estimado):", self.lbl_diferenca)
        raiz.addWidget(grupo_fech)

        grupo_lanc = QGroupBox("Novo Lançamento")
        layout_lanc = QHBoxLayout(grupo_lanc)

        self.combo_tipo = QComboBox()
        self.combo_tipo.addItems(["Abertura de Caixa", "Retirada", "Reforço de Troco"])

        self.spin_valor = QDoubleSpinBox()
        self.spin_valor.setDecimals(2)
        self.spin_valor.setMaximum(999999.99)
        self.spin_valor.setPrefix("R$ ")

        self.campo_obs = QLineEdit()
        self.campo_obs.setPlaceholderText("Ex.: Fundo inicial, retirada p/ troco, etc.")

        btn_registrar = QPushButton("Registrar")
        btn_registrar.clicked.connect(self._registrar)

        layout_lanc.addWidget(QLabel("Tipo:"))
        layout_lanc.addWidget(self.combo_tipo)
        layout_lanc.addWidget(QLabel("Valor:"))
        layout_lanc.addWidget(self.spin_valor)
        layout_lanc.addWidget(QLabel("Obs.:"))
        layout_lanc.addWidget(self.campo_obs, 1)
        layout_lanc.addWidget(btn_registrar)
        raiz.addWidget(grupo_lanc)

        self.tabela = QTableWidget(0, 4)
        self.tabela.setHorizontalHeaderLabels(["Hora", "Tipo", "Valor", "Observação"])
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela.setEditTriggers(QTableWidget.NoEditTriggers)
        raiz.addWidget(self.tabela)

    def _data_selecionada(self) -> date:
        qd = self.date_edit.date()
        return date(qd.year(), qd.month(), qd.day())

    def _atualizar_diferenca(self) -> None:
        contado_centavos = round(self.spin_contado.value() * 100)
        diferenca = contado_centavos - self._saldo_estimado_centavos
        texto = formatar_reais(diferenca)

        if diferenca == 0:
            self.lbl_diferenca.setText(f"{texto} (Sem diferença)")
            self.lbl_diferenca.setStyleSheet("font-weight: bold; color: #1b5e20;")
        elif diferenca > 0:
            self.lbl_diferenca.setText(f"+{texto} (Sobra)")
            self.lbl_diferenca.setStyleSheet("font-weight: bold; color: #0d47a1;")
        else:
            self.lbl_diferenca.setText(f"{texto} (Falta)")
            self.lbl_diferenca.setStyleSheet("font-weight: bold; color: #b71c1c;")

    def _registrar(self) -> None:
        centavos = round(self.spin_valor.value() * 100)
        if centavos <= 0:
            QMessageBox.warning(self, "Atenção", "Informe um valor maior que zero.")
            return

        tipo = self.combo_tipo.currentText()
        obs = self.campo_obs.text().strip()

        if tipo.upper() in ("RETIRADA", "SANGRIA") and not obs:
            QMessageBox.warning(
                self,
                "Observação obrigatória",
                "Informe o motivo da retirada no campo Obs.",
            )
            self.campo_obs.setFocus()
            return

        try:
            registrar_movimento_caixa(tipo, centavos, obs)
            self.spin_valor.setValue(0.0)
            self.campo_obs.clear()
            self.atualizar()
        except Exception as erro:
            QMessageBox.critical(self, "Erro", str(erro))

    def atualizar(self) -> None:
        data_ref = self._data_selecionada()
        res = resumo_gaveta_por_data(data_ref)

        self._saldo_estimado_centavos = int(res["saldo_estimado"])

        self.lbl_abertura.setText(formatar_reais(res["abertura"]))
        self.lbl_vendas_din.setText(formatar_reais(res["vendas_dinheiro"]))
        self.lbl_reforco.setText(formatar_reais(res["reforco"]))
        self.lbl_sangria.setText(formatar_reais(res["sangria"]))
        self.lbl_saldo.setText(formatar_reais(self._saldo_estimado_centavos))
        self.lbl_esperado_fech.setText(formatar_reais(self._saldo_estimado_centavos))
        self._atualizar_diferenca()

        movs = listar_movimentos_caixa_por_data(data_ref)
        self.tabela.setRowCount(0)
        for idx, m in enumerate(movs):
            self.tabela.insertRow(idx)
            hora = m.data_hora[11:16] if len(m.data_hora) >= 16 else m.data_hora
            vals = [hora, m.tipo, formatar_reais(m.valor_centavos), m.observacao]
            for col, txt in enumerate(vals):
                cel = QTableWidgetItem(txt)
                if col in (0, 1):
                    cel.setTextAlignment(Qt.AlignCenter)
                elif col == 2:
                    cel.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.tabela.setItem(idx, col, cel)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    janela = TelaGaveta()
    janela.show()
    sys.exit(app.exec())