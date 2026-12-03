import requests


def _consultar_open_facts(dominio: str, codigo: str, headers: dict) -> str | None:
    url = f"https://{dominio}/api/v2/product/{codigo}.json"
    try:
        resposta = requests.get(url, headers=headers, timeout=4)
        if resposta.status_code != 200:
            return None
        dados = resposta.json()
        if dados.get("status") == 1:
            produto = dados.get("product", {})
            nome = (
                produto.get("product_name_pt")
                or produto.get("product_name")
                or produto.get("product_name_en")
                or ""
            ).strip()
            marca = (produto.get("brands") or "").strip()
            if nome and marca:
                return f"{nome} ({marca})"
            if nome:
                return nome
    except requests.RequestException:
        pass
    return None


def _consultar_upcitemdb(codigo: str, headers: dict) -> str | None:
    url = f"https://api.upcitemdb.com/prod/trial/lookup?upc={codigo}"
    try:
        resposta = requests.get(url, headers=headers, timeout=4)
        if resposta.status_code != 200:
            return None
        dados = resposta.json()
        itens = dados.get("items") or []
        if itens:
            item = itens[0]
            titulo = (item.get("title") or "").strip()
            marca = (item.get("brand") or "").strip()
            if titulo and marca and marca.lower() not in titulo.lower():
                return f"{titulo} ({marca})"
            if titulo:
                return titulo
    except requests.RequestException:
        pass
    return None


def buscar_produto_por_ean(codigo_barras: str) -> str | None:
    codigo = codigo_barras.strip()
    if not codigo:
        return None

    headers = {"User-Agent": "SistemaGestaoVendas/1.0"}

    # 1. Bebidas e alimentos (Open Food Facts)
    resultado = _consultar_open_facts("world.openfoodfacts.org", codigo, headers)
    if resultado:
        return resultado

    # 2. Produtos gerais / tabacaria / descartáveis (Open Products Facts)
    resultado = _consultar_open_facts("world.openproductsfacts.org", codigo, headers)
    if resultado:
        return resultado

    # 3. Base geral internacional (UPCitemdb - limite gratuito diário)
    resultado = _consultar_upcitemdb(codigo, headers)
    if resultado:
        return resultado

    return None