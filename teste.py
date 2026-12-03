from cupom import montar_cupom, imprimir_cupom

itens = [
    {"nome": "Pão de queijo", "quantidade": 2, "preco": 400},
    {"nome": "Refrigerante lata 350 ml", "quantidade": 1, "preco": 650},
]
texto = montar_cupom(1, itens, 1450, "Dinheiro", recebido=2000)
print(texto)
print("Resultado:", imprimir_cupom(texto))
input("Enter para sair")