import os
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from backup_db import fazer_backup_banco
from Gestao import criar_tabelas
from Gui.tela_cadastro import TelaCadastro
from Gui.tela_caixa import TelaCaixa
from Gui.tela_estoque import TelaEstoque
from Gui.tela_gaveta import TelaGaveta
from Gui.tela_historico import TelaHistorico
from Gui.telas_pdv import TelaPDV

try:
    from Gui.tema import PALETAS, aplicar_tema, carregar_tema_salvo
except ImportError:
    from tema import PALETAS, aplicar_tema, carregar_tema_salvo


def _caminho_recurso(relativo: str) -> str:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return str(base / relativo)


def _executar_backup():
    try:
        fazer_backup_banco()
    except Exception as erro:
        print(f"Aviso: não foi possível criar o backup do banco: {erro}")


class MenuPrincipal(QWidget):
    def __init__(self):
        super().__init__()
        self.tema_atual = carregar_tema_salvo()
        self.setWindowTitle("Gestão de Vendas")
        caminho_icone = _caminho_recurso("icone.ico")
        if os.path.exists(caminho_icone):
            self.setWindowIcon(QIcon(caminho_icone))
        self.resize(860, 520)
        self.setMinimumSize(660, 420)

        self.janelas = {}
        self._cartoes = []
        self._montar_ui()
        self._aplicar_estilo_cartoes()

    def _montar_ui(self):
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(28, 20, 28, 18)
        raiz.setSpacing(12)

        # Cabeçalho com título, subtítulo/data e botão de tema
        topo = QHBoxLayout()
        bloco_titulo = QVBoxLayout()
        bloco_titulo.setSpacing(2)

        titulo = QLabel("Gestão de Vendas")
        titulo.setStyleSheet(
            'font-family: "Georgia", "Times New Roman", serif; '
            'font-size: 27px; font-weight: 700; letter-spacing: 0.4px;'
        )

        data_hoje = datetime.now().strftime("%d/%m/%Y")
        subtitulo = QLabel(f"Operação diária, estoque e caixa  •  {data_hoje}")
        subtitulo.setStyleSheet("font-size: 12px; opacity: 0.72;")

        bloco_titulo.addWidget(titulo)
        bloco_titulo.addWidget(subtitulo)

        self.botao_tema = QPushButton()
        self.botao_tema.setProperty("estilo", "secundario")
        self.botao_tema.setFixedSize(44, 38)
        self.botao_tema.setStyleSheet("font-size: 18px; padding: 0;")
        self.botao_tema.clicked.connect(self.alternar_tema)
        self._atualizar_botao_tema()

        topo.addLayout(bloco_titulo)
        topo.addStretch()
        topo.addWidget(self.botao_tema)
        raiz.addLayout(topo)

        linha_divisoria = QFrame()
        linha_divisoria.setFrameShape(QFrame.Shape.HLine)
        linha_divisoria.setStyleSheet("opacity: 0.16;")
        raiz.addWidget(linha_divisoria)

        raiz.addStretch(1)

        grade = QGridLayout()
        grade.setHorizontalSpacing(18)
        grade.setVerticalSpacing(18)

        # Linha 0: Vender (PDV) | Produtos | Entrada de estoque
        grade.addWidget(
            self.criar_cartao(
                "Vender (PDV)",
                "Registrar vendas, carrinho e troco",
                TelaPDV,
            ),
            0,
            0,
        )
        grade.addWidget(
            self.criar_cartao(
                "Produtos",
                "Cadastrar, editar e consultar catálogo",
                TelaCadastro,
            ),
            0,
            1,
        )
        grade.addWidget(
            self.criar_cartao(
                "Entrada de estoque",
                "Lançar reposições e entradas de itens",
                TelaEstoque,
            ),
            0,
            2,
        )

        # Linha 1: Caixa / Relatório (embaixo de Entrada de estoque) | Histórico | Gaveta e Troco
        grade.addWidget(
            self.criar_cartao(
                "Caixa / Relatório",
                "Resumo financeiro, totais e fechamento",
                TelaCaixa,
            ),
            1,
            0,
        )
        grade.addWidget(
            self.criar_cartao(
                "Histórico",
                "Vendas por período, estornos e movimentos",
                TelaHistorico,
            ),
            1,
            1,
        )
        grade.addWidget(
            self.criar_cartao(
                "Gaveta e Troco",
                "Fundo de caixa, reforços e sangrias",
                TelaGaveta,
            ),
            1,
            2,
        )

        for col in range(3):
            grade.setColumnStretch(col, 1)

        raiz.addLayout(grade)
        raiz.addStretch(1)

        rodape = QHBoxLayout()
        info_rodape = QLabel("Backup automático executado ao iniciar e encerrar o sistema.")
        info_rodape.setStyleSheet("font-size: 11px; opacity: 0.65;")
        rodape.addWidget(info_rodape)
        rodape.addStretch()
        raiz.addLayout(rodape)

    def _aplicar_estilo_cartoes(self):
        paleta = PALETAS.get(self.tema_atual, PALETAS["dia"])

        if self.tema_atual == "dia":
            fundo = "#f4f1ea"
            fundo_hover = "#eae5da"
            contorno = "#b8b09e"
            contorno_hover = "#8e8572"
            cor_titulo = paleta["texto"]
            cor_desc = paleta["texto_fraco"]
        else:
            fundo = "#1b1f24"
            fundo_hover = "#232830"
            contorno = "#343b46"
            contorno_hover = "#525c6b"
            cor_titulo = paleta["texto"]
            cor_desc = paleta["texto_fraco"]

        for botao, lbl_titulo, lbl_desc in self._cartoes:
            botao.setStyleSheet(
                f"""
                QPushButton {{
                    background-color: {fundo};
                    color: {cor_titulo};
                    border: 1.5px solid {contorno};
                    border-radius: 14px;
                }}
                QPushButton:hover {{
                    background-color: {fundo_hover};
                    border: 1.5px solid {contorno_hover};
                }}
                """
            )
            lbl_titulo.setStyleSheet(
                f"background: transparent; color: {cor_titulo}; "
                "font-size: 17px; font-weight: 600;"
            )
            lbl_desc.setStyleSheet(
                f"background: transparent; color: {cor_desc}; "
                "font-size: 12px; font-weight: 400;"
            )

    def _atualizar_botao_tema(self):
        if self.tema_atual == "dia":
            self.botao_tema.setText("☾")
            self.botao_tema.setToolTip("Ativar Modo Escuro")
        else:
            self.botao_tema.setText("☀")
            self.botao_tema.setToolTip("Ativar Modo Dia")

    def alternar_tema(self):
        self.tema_atual = "escuro" if self.tema_atual == "dia" else "dia"
        aplicar_tema(self.tema_atual)
        self._atualizar_botao_tema()
        self._aplicar_estilo_cartoes()

    def criar_cartao(self, titulo, descricao, classe_tela):
        botao = QPushButton()
        botao.setMinimumHeight(104)
        botao.setMaximumHeight(152)
        botao.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        botao.setCursor(Qt.CursorShape.PointingHandCursor)

        layout_interno = QVBoxLayout(botao)
        layout_interno.setContentsMargins(18, 14, 18, 14)
        layout_interno.setSpacing(4)
        layout_interno.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_titulo = QLabel(titulo)
        lbl_titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_titulo.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        lbl_desc = QLabel(descricao)
        lbl_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_desc.setWordWrap(True)
        lbl_desc.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        layout_interno.addWidget(lbl_titulo)
        layout_interno.addWidget(lbl_desc)
        self._cartoes.append((botao, lbl_titulo, lbl_desc))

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
        _executar_backup()
        evento.accept()


if __name__ == "__main__":
    criar_tabelas()
    _executar_backup()
    app = QApplication(sys.argv)
    aplicar_tema(carregar_tema_salvo(), app, persistir=False)
    menu = MenuPrincipal()
    menu.show()
    sys.exit(app.exec())