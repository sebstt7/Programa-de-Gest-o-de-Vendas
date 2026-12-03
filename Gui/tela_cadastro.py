import sys
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QDoubleSpinBox, QSpinBox, QPushButton, QCheckBox,
    QLabel, QTableWidget, QTableWidgetItem, QMessageBox, QAbstractItemView,
    QAbstractSpinBox, QGroupBox, QHeaderView
)

from produtos import (
    salvar_produto, listar_produtos, buscar_produto_por_id,
    atualizar_produto, inativar_produto, listar_produtos_inativos, reativar_produto
)
from estoque import listar_produtos_estoque_baixo

try:
    from Gui.consulta_ean import buscar_produto_por_ean
except ImportError:
    from Gui.consulta_ean import buscar_produto_por_ean

try:
    from Gui.tema import PALETAS, aplicar_tema, carregar_tema_salvo
except ImportError:
    from tema import PALETAS, aplicar_tema, carregar_tema_salvo


class TelaCadastro(QWidget):
    def __init__(self):
        super().__init__()
        self.produto_em_edicao = None
        self._ultimo_codigo_consultado = None
        self.tema_atual = carregar_tema_salvo()
        self.setWindowTitle("Cadastro de Produtos")
        self.resize(980, 550)

        self._montar_ui()
        self.campo_codigo.setFocus()
        self.carregar_tabela()
        self.atualizar_alerta_estoque()

    def _configurar_spin(self, widget, altura: int = 34):
        widget.setMinimumHeight(altura)
        widget.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.UpDownArrows)
        widget.setStyleSheet(
            "QSpinBox::up-arrow, QDoubleSpinBox::up-arrow, "
            "QSpinBox::down-arrow, QDoubleSpinBox::down-arrow { image: none; }"
        )

    def _montar_ui(self):
        self.check_inativos = QCheckBox("Mostrar produtos inativos")
        self.check_inativos.stateChanged.connect(self.alternar_inativos)

        self.botao_tema = QPushButton()
        self.botao_tema.setProperty("estilo", "secundario")
        self.botao_tema.clicked.connect(self.alternar_tema)
        self._atualizar_texto_botao_tema()

        self.campo_codigo = QLineEdit()
        self.campo_codigo.setMinimumHeight(34)
        self.campo_codigo.setPlaceholderText("Ex.: 7891234567890")
        self.campo_codigo.returnPressed.connect(self.buscar_nome_pelo_codigo)
        self.campo_codigo.editingFinished.connect(self.buscar_nome_pelo_codigo)

        self.campo_nome = QLineEdit()
        self.campo_nome.setMinimumHeight(34)
        self.campo_nome.setPlaceholderText("Nome do produto")

        self.campo_preco_venda = QDoubleSpinBox()
        self.campo_preco_venda.setDecimals(2)
        self.campo_preco_venda.setMaximum(99999)
        self.campo_preco_venda.setPrefix("R$ ")
        self._configurar_spin(self.campo_preco_venda)

        self.campo_preco_custo = QDoubleSpinBox()
        self.campo_preco_custo.setDecimals(2)
        self.campo_preco_custo.setMaximum(99999)
        self.campo_preco_custo.setPrefix("R$ ")
        self._configurar_spin(self.campo_preco_custo)

        self.campo_estoque = QSpinBox()
        self.campo_estoque.setMaximum(99999)
        self._configurar_spin(self.campo_estoque)

        self.campo_minimo = QSpinBox()
        self.campo_minimo.setMaximum(99999)
        self._configurar_spin(self.campo_minimo)

        formulario = QFormLayout()
        formulario.setSpacing(10)
        formulario.addRow("Código de barras:", self.campo_codigo)
        formulario.addRow("Nome:", self.campo_nome)
        formulario.addRow("Preço de venda:", self.campo_preco_venda)
        formulario.addRow("Preço de custo:", self.campo_preco_custo)
        formulario.addRow("Estoque atual:", self.campo_estoque)
        formulario.addRow("Estoque mínimo:", self.campo_minimo)

        grupo_form = QGroupBox("Dados do Produto")
        layout_form = QVBoxLayout(grupo_form)
        layout_form.addLayout(formulario)

        self.botao_salvar = QPushButton("Salvar")
        self.botao_salvar.setMinimumHeight(38)
        self.botao_salvar.clicked.connect(self.salvar)

        self.botao_novo = QPushButton("Novo")
        self.botao_novo.setMinimumHeight(38)
        self.botao_novo.setProperty("estilo", "secundario")
        self.botao_novo.clicked.connect(self.limpar_campos)

        self.botao_inativar = QPushButton("Inativar")
        self.botao_inativar.setMinimumHeight(36)
        self.botao_inativar.setProperty("estilo", "secundario")
        self.botao_inativar.clicked.connect(self.inativar)

        linha_botoes = QHBoxLayout()
        linha_botoes.setSpacing(8)
        linha_botoes.addWidget(self.botao_salvar)
        linha_botoes.addWidget(self.botao_novo)

        esquerda = QVBoxLayout()
        esquerda.setSpacing(10)
        esquerda.addWidget(grupo_form)
        esquerda.addLayout(linha_botoes)
        esquerda.addWidget(self.botao_inativar)
        esquerda.addWidget(self.check_inativos)
        esquerda.addStretch()

        self.label_alerta_estoque = QLabel("")
        self.label_alerta_estoque.setStyleSheet("font-weight: 600;")

        self.botao_ver_alertas = QPushButton("Ver itens")
        self.botao_ver_alertas.setProperty("estilo", "secundario")
        self.botao_ver_alertas.clicked.connect(self.mostrar_alertas_estoque)

        barra_topo = QHBoxLayout()
        barra_topo.setSpacing(8)
        barra_topo.addWidget(self.label_alerta_estoque)
        barra_topo.addStretch()
        barra_topo.addWidget(self.botao_ver_alertas)
        barra_topo.addWidget(self.botao_tema)

        self.tabela = QTableWidget()
        self.tabela.setColumnCount(6)
        self.tabela.setHorizontalHeaderLabels(
            ["ID", "Código", "Produto", "Preço", "Estoque", "Mínimo"]
        )
        self.tabela.setAlternatingRowColors(True)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.horizontalHeader().setStretchLastSection(True)
        self.tabela.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.tabela.cellDoubleClicked.connect(self.carregar_produto_para_edicao)

        grupo_tabela = QGroupBox("Produtos Cadastrados")
        layout_tabela = QVBoxLayout(grupo_tabela)
        layout_tabela.addWidget(self.tabela)

        direita = QVBoxLayout()
        direita.setSpacing(10)
        direita.addLayout(barra_topo)
        direita.addWidget(grupo_tabela)

        principal = QHBoxLayout(self)
        principal.setContentsMargins(18, 18, 18, 18)
        principal.setSpacing(16)
        principal.addLayout(esquerda, 1)
        principal.addLayout(direita, 2)

    def buscar_nome_pelo_codigo(self):
        if self.produto_em_edicao is not None:
            return

        codigo = self.campo_codigo.text().strip()
        if not codigo or codigo == self._ultimo_codigo_consultado:
            return

        self._ultimo_codigo_consultado = codigo
        nome_encontrado = buscar_produto_por_ean(codigo)
        if nome_encontrado:
            self.campo_nome.setText(nome_encontrado)
            self.campo_preco_venda.setFocus()
        elif not self.campo_nome.text().strip():
            self.campo_nome.setFocus()

    def _atualizar_texto_botao_tema(self):
        if self.tema_atual == "dia":
            self.botao_tema.setText("Modo Escuro")
        else:
            self.botao_tema.setText("Modo Dia")

    def alternar_tema(self):
        self.tema_atual = "escuro" if self.tema_atual == "dia" else "dia"
        aplicar_tema(self.tema_atual)
        self._atualizar_texto_botao_tema()
        self.atualizar_alerta_estoque()

    def atualizar_alerta_estoque(self):
        paleta = PALETAS[self.tema_atual]
        baixos = listar_produtos_estoque_baixo()
        if not baixos:
            self.label_alerta_estoque.setText("Estoque em dia: nenhum produto abaixo do mínimo.")
            self.label_alerta_estoque.setStyleSheet(f"color: {paleta['sucesso']}; font-weight: 600;")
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
        self.label_alerta_estoque.setStyleSheet(f"color: {paleta['alerta']}; font-weight: 600;")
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

    def salvar(self):
        codigo = self.campo_codigo.text().strip()
        nome = self.campo_nome.text().strip()
        preco_venda = round(self.campo_preco_venda.value() * 100)
        preco_custo = round(self.campo_preco_custo.value() * 100)

        if not codigo or not nome:
            QMessageBox.warning(self, "Atenção", "Código e nome são obrigatórios.")
            return
        if preco_venda <= 0:
            QMessageBox.warning(self, "Atenção", "O preço de venda deve ser maior que zero.")
            return

        try:
            if self.produto_em_edicao is None:
                salvar_produto(codigo, nome, preco_venda, preco_custo,
                               self.campo_estoque.value(), self.campo_minimo.value())
            else:
                atualizar_produto(self.produto_em_edicao, codigo, nome, preco_venda,
                                  preco_custo, self.campo_estoque.value(),
                                  self.campo_minimo.value())
        except Exception as erro:
            QMessageBox.critical(self, "Erro", f"Falha ao salvar produto: {erro}")
            return

        self.limpar_campos()
        self.carregar_tabela()
        self.atualizar_alerta_estoque()

    def limpar_campos(self):
        self.produto_em_edicao = None
        self._ultimo_codigo_consultado = None
        self.botao_salvar.setText("Salvar")
        self.campo_codigo.clear()
        self.campo_nome.clear()
        self.campo_preco_venda.setValue(0)
        self.campo_preco_custo.setValue(0)
        self.campo_estoque.setValue(0)
        self.campo_minimo.setValue(0)
        self.campo_codigo.setFocus()

    def carregar_tabela(self):
        if self.check_inativos.isChecked():
            produtos = listar_produtos_inativos()
        else:
            produtos = listar_produtos()
        self.tabela.setRowCount(len(produtos))
        for linha, (id_, codigo, nome, preco, estoque, minimo) in enumerate(produtos):
            valores = [id_, codigo, nome,
                       f"R$ {preco / 100:.2f}".replace(".", ","),
                       estoque, minimo]
            for coluna, valor in enumerate(valores):
                self.tabela.setItem(linha, coluna, QTableWidgetItem(str(valor)))

    def carregar_produto_para_edicao(self, linha, coluna):
        produto_id = int(self.tabela.item(linha, 0).text())
        produto = buscar_produto_por_id(produto_id)
        if produto is None:
            return

        (id_, codigo, nome, preco_venda, preco_custo,
         estoque_atual, estoque_minimo) = produto

        self.produto_em_edicao = id_
        self._ultimo_codigo_consultado = codigo
        self.campo_codigo.setText(codigo)
        self.campo_nome.setText(nome)
        self.campo_preco_venda.setValue(preco_venda / 100)
        self.campo_preco_custo.setValue(preco_custo / 100)
        self.campo_estoque.setValue(estoque_atual)
        self.campo_minimo.setValue(estoque_minimo)
        self.botao_salvar.setText("Salvar alterações")

    def inativar(self):
        reativando = self.check_inativos.isChecked()
        acao = "reativar" if reativando else "inativar"

        if self.produto_em_edicao is None:
            QMessageBox.warning(self, "Atenção", f"Selecione um produto para {acao}.")
            return
        resposta = QMessageBox.question(self, "Confirmação",
            f"Tem certeza que deseja {acao} o produto selecionado?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if resposta == QMessageBox.StandardButton.Yes:
            try:
                if reativando:
                    reativar_produto(self.produto_em_edicao)
                else:
                    inativar_produto(self.produto_em_edicao)
            except Exception as erro:
                QMessageBox.critical(self, "Erro", f"Falha ao {acao} produto: {erro}")
                return
            self.limpar_campos()
            self.carregar_tabela()
            self.atualizar_alerta_estoque()

    def alternar_inativos(self, estado):
        self.limpar_campos()
        if self.check_inativos.isChecked():
            self.botao_inativar.setText("Reativar")
            self.botao_salvar.setEnabled(False)
        else:
            self.botao_inativar.setText("Inativar")
            self.botao_salvar.setEnabled(True)
        self.carregar_tabela()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    aplicar_tema(carregar_tema_salvo(), app, persistir=False)
    janela = TelaCadastro()
    janela.show()
    sys.exit(app.exec())