import sys

from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton, QLabel
)
from PySide6.QtCore import Qt

from Gestao import criar_tabelas
from Gui.telas_pdv import TelaPDV
from Gui.tela_cadastro import TelaCadastro
from Gui.tela_estoque import TelaEstoque
from Gui.tela_caixa import TelaCaixa
from Gui.tela_historico import TelaHistorico
from Gui.tela_gaveta import TelaGaveta


class MenuPrincipal(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Gestão de Vendas")
        self.resize(320, 470)

        self.janelas = {}

        titulo = QLabel("Gestão de Vendas")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titulo.setStyleSheet("font-size: 22px; font-weight: bold;")

        botao_pdv = self.criar_botao("Vender (PDV)", TelaPDV)
        botao_produtos = self.criar_botao("Produtos", TelaCadastro)
        botao_estoque = self.criar_botao("Entrada de estoque", TelaEstoque)
        botao_caixa = self.criar_botao("Caixa / Relatório", TelaCaixa)
        botao_historico = self.criar_botao("Histórico", TelaHistorico)
        botao_gaveta = self.criar_botao("Gaveta e Troco", TelaGaveta)

        botao_sair = QPushButton("Sair")
        botao_sair.setMinimumHeight(40)
        botao_sair.clicked.connect(self.close)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.addWidget(titulo)
        layout.addWidget(botao_pdv)
        layout.addWidget(botao_produtos)
        layout.addWidget(botao_estoque)
        layout.addWidget(botao_caixa)
        layout.addWidget(botao_historico)
        layout.addWidget(botao_gaveta)
        layout.addStretch()
        layout.addWidget(botao_sair)

    def criar_botao(self, texto, classe_tela):
        botao = QPushButton(texto)
        botao.setMinimumHeight(50)
        botao.setStyleSheet("font-size: 16px;")
        botao.clicked.connect(lambda: self.abrir(classe_tela))
        return botao

    def abrir(self, classe_tela):
        janela = self.janelas.get(classe_tela)
        if janela is None or not janela.isVisible():
            janela = classe_tela()
            self.janelas[classe_tela] = janela
        janela.show()
        janela.raise_()
        janela.activateWindow()

    def closeEvent(self, evento):
        for janela in self.janelas.values():
            janela.close()
        evento.accept()


if __name__ == "__main__":
    criar_tabelas()
    app = QApplication(sys.argv)
    menu = MenuPrincipal()
    menu.show()
    sys.exit(app.exec())