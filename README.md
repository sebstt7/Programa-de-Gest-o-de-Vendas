# Gestão de Vendas

Aplicação desktop para a operação diária de um pequeno comércio: cadastro de produtos, vendas no balcão, controle de estoque e caixa, tudo em uma interface simples e local.

![Tela inicial](docs/tela-inicial.png)

## O que o sistema faz

- **Vender (PDV):** registra vendas, com carrinho e cálculo de troco.
- **Produtos:** cadastra, edita e consulta o catálogo. Produtos podem ser inativados e reativados sem serem apagados.
- **Entrada de estoque:** lança reposições e entradas de itens.
- **Caixa / Relatório:** mostra resumo financeiro, totais e fechamento.
- **Histórico:** consulta vendas por período, estornos e movimentações.
- **Gaveta e Troco:** controla fundo de caixa, reforços e sangrias.
- **Tema claro e escuro**, alternável pelo botão no canto da tela inicial.
- **Backup automático** ao iniciar e ao encerrar o sistema.

## Pontos fortes

- **Simples e local:** interface desktop com banco SQLite, sem depender de servidor ou internet.
- **Dados protegidos por regras de validação:** código de barras único, preço de venda maior que zero e estoque nunca negativo.
- **Estrutura modular:** interface, regras de negócio e banco de dados ficam separados, o que facilita a manutenção e a evolução.
- **Segurança dos dados:** backup automático a cada abertura e fechamento.

## Tecnologias

Python · PySide6 · SQLite

## Como usar

### Pelo executável (recomendado)

1. Baixe o executável na seção de downloads do projeto.
2. Execute o arquivo. Não é necessário instalar Python nem bibliotecas.
3. Na primeira execução, o banco de dados local é criado automaticamente.

## Uso de inteligência artificial

Claude foi usado como apoio para acelerar o desenvolvimento. O assistente do Replit ajudou a analisar os trechos de código e organizar esta documentação.
