# 💰 Controle de Gastos Pessoais

Aplicação web feita com **Python, Streamlit e Pandas** para registrar despesas,
compará-las com um orçamento mensal e visualizar para onde o dinheiro está indo.

Projeto acadêmico com três etapas obrigatórias: **entrada de dados**,
**tratamento/processamento** e **saída de dados**, tudo em uma interface web.

## Funcionalidades

**Entrada**
- Formulário de nova despesa (data, categoria, descrição, valor)
- Definição do orçamento mensal
- Importação de arquivo CSV (com modelo para download)

**Tratamento com pandas**
- Leitura do CSV com detecção automática de separador (`,` ou `;`) e codificação
- Padronização dos nomes de colunas (ignora acentos e maiúsculas)
- Conversão de datas (`15/11/2026` e `2026-11-15`) e valores (`R$ 1.250,50`)
- Validação: remove linhas sem data ou valor, valores ≤ 0 e duplicatas
- Normalização de categorias (desconhecidas viram "Outros")
- Filtros por mês e categoria; `groupby`, `pivot_table`, médias e percentuais

**Saída**
- Indicadores, barra de progresso e alerta de orçamento (verde, amarelo, vermelho)
- Gráficos por categoria e evolução acumulada
- Tabelas de resumo estatístico e comparativo mensal
- Download do relatório em CSV (compatível com Excel BR)

## Como executar

```bash
git clone https://github.com/SEU_USUARIO/gastos-streamlit.git
cd gastos-streamlit
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

O app abre em `http://localhost:8501`. Para testar o tratamento de dados,
importe o arquivo `exemplos/gastos_exemplo.csv`: ele traz linhas com erros de
propósito (data inválida, valor inválido, valor negativo e duplicata) para
mostrar a limpeza em ação.

## Estrutura do repositório

```
gastos-streamlit/
├── app.py                      # aplicação (interface + tratamento + saída)
├── requirements.txt            # dependências
├── README.md
├── .gitignore
├── LICENSE
└── exemplos/
    └── gastos_exemplo.csv      # CSV de teste com erros propositais
```

## Ferramentas utilizadas

| Ferramenta | Uso |
|---|---|
| Python | Linguagem do projeto |
| Streamlit | Interface web |
| Pandas | Leitura, limpeza, validação e análise dos dados |
| OneCompiler | Ambiente online de execução usado no trabalho |
| Claude (Anthropic) | Assistente de IA usado no desenvolvimento (veja abaixo) |
| Git e GitHub | Versionamento e registro do projeto |

## Uso de inteligência artificial

Este projeto foi desenvolvido com o auxílio do **Claude**, assistente de IA da
Anthropic. O Claude gerou o código inicial a partir do enunciado do trabalho,
propôs melhorias de interface e escreveu o tratamento de dados com pandas.
A função de limpeza foi testada com um CSV contendo dados sujos, e esse teste
revelou e corrigiu um erro na leitura de datas no formato `AAAA-MM-DD`.

**Minha participação:** fui responsável pela escolha do tema, criação do prompt, 
análise dos resultados, correção de erros dentro do streamlit e testes.

## O que estou aprendendo com este projeto

- Fluxo de uma aplicação de dados: entrada, processamento e saída
- Desenvolvimento com IA
- Manipulação de dados com pandas (`groupby`, `pivot_table`, conversão de tipos)
- **Validação de entrada:** a aplicação não confia no arquivo recebido, checa
  tipos, descarta dados inválidos e trata erros. É uma base de segurança de
  aplicações, relevante para minha formação em cibersegurança.

## Limitações

- Os dados ficam apenas na sessão do navegador: ao recarregar a página, voltam
  os dados de exemplo.
- Não há login nem banco de dados.
- O orçamento é um limite único por mês, igual para todas as categorias.

## Próximos passos

- Persistência dos dados (SQLite ou arquivo)
- Orçamento por categoria
- Limite de tamanho e verificação mais rigorosa do arquivo enviado
- Testes automatizados da função de tratamento

## Licença

Projeto acadêmico distribuído sob a licença MIT. Veja o arquivo LICENSE.
