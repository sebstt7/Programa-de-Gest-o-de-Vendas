import json
from pathlib import Path
from typing import Dict, Literal

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QApplication

TemaNome = Literal["dia", "escuro"]

_PASTA_TEMA = Path(__file__).resolve().parent
_CAMINHO_CONFIG = _PASTA_TEMA / "tema_config.json"

PALETAS: Dict[TemaNome, Dict[str, str]] = {
    "dia": {
        "bg_app": "#e6e3da",
        "bg_card": "#efede6",
        "bg_input": "#f7f6f2",
        "bg_btn_sec": "#dcd8ce",
        "bg_btn_sec_hover": "#cfc9bc",
        "bg_header": "#e2ded4",
        "bg_hover": "#e9e6dd",
        "bg_selecao": "#cfe5e0",
        "texto": "#18181b",
        "texto_fraco": "#52525b",
        "borda": "#c8c2b4",
        "borda_forte": "#aea796",
        "primaria": "#134e4a",
        "primaria_hover": "#0f3d3a",
        "primaria_texto": "#ffffff",
        "sucesso": "#15803d",
        "alerta": "#b91c1c",
    },
    "escuro": {
        "bg_app": "#101214",
        "bg_card": "#171a1e",
        "bg_input": "#121518",
        "bg_btn_sec": "#22272e",
        "bg_btn_sec_hover": "#2c323b",
        "bg_header": "#1e2228",
        "bg_hover": "#1c2026",
        "bg_selecao": "#163835",
        "texto": "#f4f4f5",
        "texto_fraco": "#a1a1aa",
        "borda": "#272c35",
        "borda_forte": "#383f4b",
        "primaria": "#2dd4bf",
        "primaria_hover": "#14b8a6",
        "primaria_texto": "#091514",
        "sucesso": "#4ade80",
        "alerta": "#f87171",
    },
}


def carregar_tema_salvo() -> TemaNome:
    try:
        if _CAMINHO_CONFIG.exists():
            dados = json.loads(_CAMINHO_CONFIG.read_text(encoding="utf-8"))
            tema = dados.get("tema")
            if tema in ("dia", "escuro"):
                return tema
    except Exception:
        pass
    return "dia"


def salvar_tema(tema: TemaNome) -> None:
    if tema not in ("dia", "escuro"):
        return
    try:
        _CAMINHO_CONFIG.write_text(
            json.dumps({"tema": tema}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def _gerar_png_seta(caminho: Path, direcao: str, cor_hex: str) -> None:
    largura, altura = 16, 12
    pm = QPixmap(largura, altura)
    pm.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    pena = QPen(QColor(cor_hex))
    pena.setWidthF(1.8)
    pena.setCapStyle(Qt.PenCapStyle.RoundCap)
    pena.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pena)

    if direcao == "cima":
        pontos = [QPointF(4.0, 8.5), QPointF(8.0, 3.5), QPointF(12.0, 8.5)]
    else:
        pontos = [QPointF(4.0, 3.5), QPointF(8.0, 8.5), QPointF(12.0, 3.5)]

    painter.drawPolyline(pontos)
    painter.end()
    pm.save(str(caminho), "PNG")


def _obter_urls_chevron(tema: TemaNome, cor_hex: str) -> tuple[str, str]:
    arq_cima = _PASTA_TEMA / f"_chevron_cima_{tema}.png"
    arq_baixo = _PASTA_TEMA / f"_chevron_baixo_{tema}.png"

    try:
        _gerar_png_seta(arq_cima, "cima", cor_hex)
        _gerar_png_seta(arq_baixo, "baixo", cor_hex)
    except Exception:
        pass

    return arq_cima.resolve().as_uri(), arq_baixo.resolve().as_uri()


def montar_qss(tema: TemaNome) -> str:
    p = PALETAS[tema]
    url_cima, url_baixo = _obter_urls_chevron(tema, p["texto"])

    return f"""
    QWidget {{
        background-color: {p["bg_app"]};
        color: {p["texto"]};
        font-family: "Segoe UI", Arial, sans-serif;
        font-size: 13px;
    }}

    QLabel, QCheckBox {{
        background-color: transparent;
        text-decoration: none;
    }}

    QGroupBox {{
        background-color: {p["bg_card"]};
        border: 1px solid {p["borda"]};
        border-radius: 10px;
        margin-top: 12px;
        padding: 14px;
        font-weight: 600;
    }}

    QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top left;
        left: 12px;
        padding: 0 6px;
        color: {p["texto_fraco"]};
        background-color: {p["bg_card"]};
        text-decoration: none;
    }}

    QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QDateEdit {{
        background-color: {p["bg_input"]};
        color: {p["texto"]};
        border: 1px solid {p["borda"]};
        border-radius: 7px;
        padding: 5px 10px;
        min-height: 22px;
        text-decoration: none;
        selection-background-color: {p["primaria"]};
        selection-color: {p["primaria_texto"]};
    }}

    QLineEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover, QComboBox:hover, QDateEdit:hover {{
        border-color: {p["borda_forte"]};
    }}

    QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QDateEdit:focus {{
        border: 1px solid {p["primaria"]};
        text-decoration: none;
    }}

    QSpinBox, QDoubleSpinBox {{
        padding-right: 26px;
    }}

    QSpinBox::up-button, QDoubleSpinBox::up-button {{
        subcontrol-origin: border;
        subcontrol-position: top right;
        width: 22px;
        background-color: transparent;
        border-left: 1px solid {p["borda"]};
        border-bottom: 1px solid {p["borda"]};
        border-top-right-radius: 7px;
    }}

    QSpinBox::down-button, QDoubleSpinBox::down-button {{
        subcontrol-origin: border;
        subcontrol-position: bottom right;
        width: 22px;
        background-color: transparent;
        border-left: 1px solid {p["borda"]};
        border-bottom-right-radius: 7px;
    }}

    QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
    QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {{
        background-color: {p["bg_btn_sec"]};
    }}

    QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
        image: url("{url_cima}");
        width: 12px;
        height: 8px;
    }}

    QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
        image: url("{url_baixo}");
        width: 12px;
        height: 8px;
    }}

    QDateEdit {{
        padding-right: 28px;
    }}

    QDateEdit::drop-down, QComboBox::drop-down {{
        subcontrol-origin: border;
        subcontrol-position: top right;
        width: 24px;
        border-left: 1px solid {p["borda"]};
        border-top-right-radius: 7px;
        border-bottom-right-radius: 7px;
        background-color: transparent;
    }}

    QDateEdit::drop-down:hover, QComboBox::drop-down:hover {{
        background-color: {p["bg_btn_sec"]};
    }}

    QDateEdit::down-arrow, QComboBox::down-arrow {{
        image: url("{url_baixo}");
        width: 12px;
        height: 8px;
    }}

    QComboBox QAbstractItemView, QCalendarWidget QWidget {{
        background-color: {p["bg_card"]};
        color: {p["texto"]};
        border: 1px solid {p["borda"]};
        selection-background-color: {p["bg_selecao"]};
        selection-color: {p["texto"]};
    }}

    QPushButton {{
        background-color: {p["primaria"]};
        color: {p["primaria_texto"]};
        border: 1px solid {p["primaria"]};
        border-radius: 7px;
        padding: 8px 14px;
        font-weight: 600;
    }}

    QPushButton:hover {{
        background-color: {p["primaria_hover"]};
        border-color: {p["primaria_hover"]};
    }}

    QPushButton:disabled {{
        background-color: {p["bg_btn_sec"]};
        color: {p["texto_fraco"]};
        border-color: {p["borda"]};
    }}

    QPushButton[estilo="secundario"] {{
        background-color: {p["bg_btn_sec"]};
        color: {p["texto"]};
        border: 1px solid {p["borda"]};
    }}

    QPushButton[estilo="secundario"]:hover {{
        background-color: {p["bg_btn_sec_hover"]};
        border-color: {p["borda_forte"]};
    }}

    QTableWidget {{
        background-color: {p["bg_card"]};
        alternate-background-color: {p["bg_hover"]};
        gridline-color: {p["borda"]};
        border: 1px solid {p["borda"]};
        border-radius: 8px;
        selection-background-color: {p["bg_selecao"]};
        selection-color: {p["texto"]};
    }}

    QHeaderView::section {{
        background-color: {p["bg_header"]};
        color: {p["texto_fraco"]};
        border: none;
        border-bottom: 1px solid {p["borda"]};
        border-right: 1px solid {p["borda"]};
        padding: 8px 10px;
        font-weight: 600;
    }}

    QTabWidget::pane {{
        border: 1px solid {p["borda"]};
        border-radius: 8px;
        background-color: {p["bg_card"]};
        top: -1px;
    }}

    QTabBar::tab {{
        background-color: {p["bg_header"]};
        color: {p["texto_fraco"]};
        border: 1px solid {p["borda"]};
        border-bottom: none;
        border-top-left-radius: 7px;
        border-top-right-radius: 7px;
        padding: 8px 14px;
        margin-right: 4px;
    }}

    QTabBar::tab:selected {{
        background-color: {p["bg_card"]};
        color: {p["texto"]};
        font-weight: 600;
    }}

    QCheckBox {{
        spacing: 7px;
        color: {p["texto_fraco"]};
    }}

    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border-radius: 4px;
        border: 1px solid {p["borda_forte"]};
        background-color: {p["bg_input"]};
    }}

    QCheckBox::indicator:checked {{
        background-color: {p["primaria"]};
        border-color: {p["primaria"]};
    }}
    """


def aplicar_tema(tema: TemaNome, app: QApplication | None = None, persistir: bool = True) -> TemaNome:
    if tema not in ("dia", "escuro"):
        tema = "dia"
    alvo = app or QApplication.instance()
    if alvo is not None:
        alvo.setStyle("Fusion")
        alvo.setStyleSheet(montar_qss(tema))
    if persistir:
        salvar_tema(tema)
    return tema