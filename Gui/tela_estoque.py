import sys
from datetime import datetime

from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QSpinBox, QPushButton, QLabel, QTableWidget,
    QTableWidgetItem, QMessageBox, QAbstractItemView
)

from Gestao import criar_tabelas
from vendas import buscar_produto_por_codigo
from estoque import (
    registrar_entrada,
    listar_movimentacoes,
    listar_produtos_estoque_baixo,
)


class TelaEstoque(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Entrada de Estoque")
        self.resize(900, 500)
        self.produto_id = None

        self.campo_codigo = QLineEdit()
        self.campo_codigo.setPlaceholderText("Bipe ou digite o código e pressione Enter")
        self.campo_codigo.returnPressed.connect(self.buscar_produto)

        self.label_produto = QLabel("Nenhum produto selecionado")
        self.label_produto.setStyleSheet("font-size: 16px; font-weight: bold;")

        self.label_estoque = QLabel("")

        self.campo_quantidade = QSpinBox()
        self.campo_quantidade.setMinimum(1)
        self.campo_quantidade.setMaximum(99999)

        self.campo_obs = QLineEdit()
        self.campo_obs.setPlaceholderText("Ex.: compra do fornecedor X, nota 123")

        formulario = QFormLayout()
        formulario.addRow("Código de barras:", self.campo_codigo)
        formulario.addRow("Produto:", self.label_produto)
        formulario.addRow("Estoque atual:", self.label_estoque)
        formulario.addRow("Quantidade recebida:", self.campo_quantidade)
        formulario.addRow("Observação:", self.campo_obs)

        self.botao_registrar = QPushButton("Registrar entrada")
        self.botao_registrar.setEnabled(False)
        self.botao_registrar.clicked.connect(self.registrar)

        self.label_aviso = QLabel("")
        self.label_aviso.setStyleSheet("color: #e74c3c;")

        esquerda = QVBoxLayout()
        esquerda.addLayout(formulario)
        esquerda.addWidget(self.botao_registrar)
        esquerda.addWidget(self.label_aviso)
        esquerda.addStretch()

        self.label_alerta_estoque = QLabel("")
        self.label_alerta_estoque.setStyleSheet("font-weight: bold;")

        self.botao_ver_alertas = QPushButton("Ver itens")
        self.botao_ver_alertas.clicked.connect(self.mostrar_alertas_estoque)

        barra_alerta = QHBoxLayout()
        barra_alerta.addWidget(self.label_alerta_estoque)
        barra_alerta.addStretch()
        barra_alerta.addWidget(self.botao_ver_alertas)

        self.tabela = QTableWidget()
        self.tabela.setColumnCount(5)
        self.tabela.setHorizontalHeaderLabels(
            ["Data/hora", "Produto", "Tipo", "Qtd", "Observação"])
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela.horizontalHeader().setStretchLastSection(True)

        direita = QVBoxLayout()
        direita.addLayout(barra_alerta)
        direita.addWidget(self.tabela)

        principal = QHBoxLayout(self)
        principal.addLayout(esquerda, 1)
        principal.addLayout(direita, 2)

        self.campo_codigo.setFocus()
        self.carregar_movimentacoes()
        self.atualizar_alerta_estoque()

    def atualizar_alerta_estoque(self):
        baixos = listar_produtos_estoque_baixo()
        if not baixos:
            self.label_alerta_estoque.setText("Estoque em dia: nenhum produto abaixo do mínimo.")
            self.label_alerta_estoque.setStyleSheet("color: #27ae60; font-weight: bold;")
            self.botao_ver_alertas.setEnabled(False)
            return

        qtd = len(baixos)
        preview = ", ".join(
            f"{p.nome} ({p.estoque_atual}/{p.estoque_minimo})" for p in baixos[:3]
        )
        extra = f" e mais {qtd - 3}" if qtd > 3 else ""
        self.label_alerta_estoque.setText(
            f"Alerta ({qtd}): estoque baixo em {preview}{extra}."
        )
        self.label_alerta_estoque.setStyleSheet("color: #e74c3c; font-weight: bold;")
        self.botao_ver_alertas.setEnabled(True)

    def mostrar_alertas_estoque(self):
        baixos = listar_produtos_estoque_baixo()
        if not baixos:
            QMessageBox.information(
                self, "Estoque Baixo", "Nenhum produto está abaixo do estoque mínimo."
            )
            return

        linhas = [
            f"• {p.nome}: atual {p.estoque_atual} | mínimo {p.estoque_minimo}"
            for p in baixos
        ]
        QMessageBox.warning(self, "Produtos com Estoque Baixo", "\n".join(linhas))

    def buscar_produto(self):
        codigo = self.campo_codigo.text().strip()
        self.label_aviso.setText("")
        if not codigo:
            return

        produto = buscar_produto_por_codigo(codigo)
        if produto is None:
            self.produto_id = None
            self.label_produto.setText("Nenhum produto selecionado")
            self.label_estoque.setText("")
            self.botao_registrar.setEnabled(False)
            self.label_aviso.setText(f"Produto não encontrado: {codigo}")
            self.campo_codigo.selectAll()
            return

        produto_id, _codigo, nome, _preco, estoque = produto
        self.produto_id = produto_id
        self.label_produto.setText(nome)
        self.label_estoque.setText(str(estoque))
        self.botao_registrar.setEnabled(True)
        self.campo_quantidade.setFocus()
        self.campo_quantidade.selectAll()

    def registrar(self):
        if self.produto_id is None:
            return

        quantidade = self.campo_quantidade.value()
        observacao = self.campo_obs.text().strip()

        try:
            registrar_entrada(self.produto_id, quantidade, observacao)
        except Exception as erro:
            QMessageBox.critical(self, "Erro", f"Falha ao registrar entrada:\n{erro}")
            return

        self.limpar()
        self.carregar_movimentacoes()
        self.atualizar_alerta_estoque()
        self.label_aviso.setStyleSheet("color: #27ae60;")
        self.label_aviso.setText("Entrada registrada com sucesso.")

    def limpar(self):
        self.produto_id = None
        self.campo_codigo.clear()
        self.campo_obs.clear()
        self.campo_quantidade.setValue(1)
        self.label_produto.setText("Nenhum produto selecionado")
        self.label_estoque.setText("")
        self.botao_registrar.setEnabled(False)
        self.label_aviso.setStyleSheet("color: #e74c3c;")
        self.campo_codigo.setFocus()

    def carregar_movimentacoes(self):
        movimentos = listar_movimentacoes()
        self.tabela.setRowCount(len(movimentos))
        for linha, (data_hora, nome, tipo, qtd, obs) in enumerate(movimentos):
            try:
                data_txt = datetime.fromisoformat(data_hora).strftime("%d/%m/%Y %H:%M")
            except ValueError:
                data_txt = data_hora
            valores = [data_txt, nome, tipo, qtd, obs or ""]
            for coluna, valor in enumerate(valores):
                self.tabela.setItem(linha, coluna, QTableWidgetItem(str(valor)))
        self.tabela.resizeColumnsToContents()


if __name__ == "__main__":
    criar_tabelas()
    app = QApplication(sys.argv)
    janela = TelaEstoque()
    janela.show()
    sys.exit(app.exec())