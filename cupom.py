import unicodedata
from datetime import datetime

import win32print

import config


def reais(centavos):
    return f"R$ {centavos / 100:.2f}".replace(".", ",")


def sem_acentos(txt):
    return "".join(
        c for c in unicodedata.normalize("NFD", str(txt))
        if unicodedata.category(c) != "Mn"
    )


def quebrar_linhas(texto, largura):
    """Quebra o texto sem cortar palavras no meio (quando possível)."""
    linhas_saida = []
    for linha_bruta in str(texto).splitlines() or [""]:
        palavras = linha_bruta.split()
        if not palavras:
            linhas_saida.append("")
            continue

        atual = ""
        for palavra in palavras:
            if len(palavra) > largura:
                if atual:
                    linhas_saida.append(atual)
                    atual = ""
                for i in range(0, len(palavra), largura):
                    linhas_saida.append(palavra[i : i + largura])
                continue

            candidato = f"{atual} {palavra}".strip() if atual else palavra
            if len(candidato) <= largura:
                atual = candidato
            else:
                linhas_saida.append(atual)
                atual = palavra

        if atual:
            linhas_saida.append(atual)

    return linhas_saida or [""]


def montar_cupom(venda_id, itens, total, forma_pagamento, recebido=None, troco=None):
    # Para bobina de 58 mm, 32 caracteres por linha (testado na Knup/POS-58)
    L = max(24, int(getattr(config, "largura_cupom", 32)))
    linhas = []

    def centro(texto):
        for parte in quebrar_linhas(texto, L):
            linhas.append(parte.center(L))

    def texto_normal(texto):
        for parte in quebrar_linhas(texto, L):
            linhas.append(parte)

    def separador():
        linhas.append("-" * L)

    def esq_dir(esq, dir):
        esq = str(esq)
        dir = str(dir)
        if len(esq) + len(dir) + 1 > L:
            for parte in quebrar_linhas(esq, L):
                linhas.append(parte)
            linhas.append(dir[:L].rjust(L))
        else:
            linhas.append(esq + (" " * (L - len(esq) - len(dir))) + dir)

    centro(getattr(config, "loja_nome", "LOJA"))
    endereco = getattr(config, "loja_endereco", None) or getattr(config, "loja_endereço", None)
    if endereco:
        centro(endereco)
    if getattr(config, "loja_telefone", None):
        centro(getattr(config, "loja_telefone"))
    if getattr(config, "loja_cnpj", None):
        centro(f"CNPJ: {getattr(config, 'loja_cnpj')}")

    separador()
    centro("COMPROVANTE NAO FISCAL")
    separador()
    texto_normal(datetime.now().strftime("Data: %d/%m/%y %H:%M"))
    separador()

    for item in itens:
        texto_normal(item["nome"])
        detalhe = f"{item['quantidade']} X {reais(item['preco'])}"
        subtotal = reais(item["preco"] * item["quantidade"])
        esq_dir(detalhe, subtotal)

    separador()
    esq_dir("TOTAL", reais(total))
    texto_normal(f"Pagamento: {forma_pagamento}")

    if recebido is not None:
        troco_calc = troco if troco is not None else max(0, recebido - total)
        esq_dir("Recebido", reais(recebido))
        esq_dir("Troco", reais(troco_calc))

    separador()
    centro("Obrigado pela preferencia")
    centro("Este comprovante nao tem valor fiscal")

    return "\n".join(linhas)


def imprimir_cupom(texto, parent=None):
    """Envia o texto direto (RAW) para a impressora térmica, sem acentos."""
    nome = getattr(config, "nome_impressora", None) or win32print.GetDefaultPrinter()

    texto = sem_acentos(texto)

    dados = b"\x1b@"                                   # reseta a impressora
    dados += texto.encode("ascii", errors="replace")   # só caracteres básicos
    dados += b"\n\n\n\n"                               # avança o papel
    dados += b"\x1dV\x00"                              # corte (ignorado se não tiver guilhotina)

    try:
        h = win32print.OpenPrinter(nome)
        try:
            win32print.StartDocPrinter(h, 1, ("Cupom", None, "RAW"))
            win32print.StartPagePrinter(h)
            win32print.WritePrinter(h, dados)
            win32print.EndPagePrinter(h)
            win32print.EndDocPrinter(h)
        finally:
            win32print.ClosePrinter(h)
    except Exception as e:
        print("Erro ao imprimir:", e)
        return False
    return True