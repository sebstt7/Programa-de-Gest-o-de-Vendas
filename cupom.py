from datetime import datetime

from PySide6.QtGui import QFont, QTextDocument
from PySide6.QtPrintSupport import QPrinter, QPrintDialog

import config


def reais(centavos):
    return f"R$ {centavos / 100:.2f}".replace(".", ",")


def montar_cupom(venda_id, itens, total, forma_pagamento, recebido=None, troco=None):
    L = max(20, int(config.largura_cupom))
    linhas = []

    def centro(texto):
        for parte in str(texto).splitlines() or [""]:
            linhas.append(parte[:L].center(L))

    def separador():
        linhas.append("-" * L)

    def esq_dir(esq, dir):
        esq = str(esq)
        dir = str(dir)
        if len(esq) + len(dir) + 1 > L:
            linhas.append(esq[:L])
            linhas.append(dir[:L].rjust(L))
        else:
            linhas.append(esq + (" " * (L - len(esq) - len(dir))) + dir)

    centro(config.loja_nome)
    endereco = getattr(config, "loja_endereco", None) or getattr(config, "loja_endereço", None)
    if endereco:
        centro(endereco)
    if getattr(config, "loja_telefone", None):
        centro(config.loja_telefone)
    if getattr(config, "loja_cnpj", None):
        centro(f"CNPJ: {config.loja_cnpj}")

    separador()
    centro("COMPROVANTE NAO FISCAL")
    separador()
    linhas.append(f"Venda: {venda_id}")
    linhas.append(datetime.now().strftime("Data: %d/%m/%y %H:%M"))

    for item in itens:
        linhas.append(str(item["nome"])[:L])
        detalhe = f"{item['quantidade']} X {reais(item['preco'])}"
        subtotal = reais(item["preco"] * item["quantidade"])
        esq_dir(detalhe, subtotal)

    separador()
    esq_dir("TOTAL", reais(total))
    linhas.append(f"Pagamento: {forma_pagamento}")

    if recebido is not None:
        troco_calc = troco if troco is not None else max(0, recebido - total)
        esq_dir("Recebido", reais(recebido))
        esq_dir("Troco", reais(troco_calc))

    separador()
    centro("Obrigado pela preferencia")
    centro("Este comprovante nao tem valor fiscal")

    return "\n".join(linhas)


def imprimir_cupom(texto, parent=None):
    impressora = QPrinter()
    dialogo = QPrintDialog(impressora, parent)
    if dialogo.exec() != QPrintDialog.DialogCode.Accepted:
        return False

    documento = QTextDocument()
    fonte = QFont("Consolas", 8)
    documento.setDefaultFont(fonte)
    documento.setDocumentMargin(4)
    documento.setPlainText(texto)
    documento.print_(impressora)
    return True