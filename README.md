# Metas 2027

Site pessoal de acompanhamento de metas, feito em Streamlit, com os dados no Google Sheets.

## Como funciona

- **Hoje**: registra o dia em uma tela. Salvar de novo no mesmo dia corrige o registro, sem contar em dobro.
- **Painel**: mostra cada meta com o que já foi feito e o esperado para a data.

Os dados de 2027 ficam em duas abas da planilha, criadas sozinhas no primeiro acesso:

| Aba | Conteúdo |
| --- | --- |
| `Registros_2027` | Uma linha por dia e item |
| `Config_2027` | Os números das metas. Troque um valor aqui e o site passa a usar o novo |

A aba `Dados`, de 2026, não é alterada.

## Segredos do Streamlit

| Chave | Obrigatória | Para quê |
| --- | --- | --- |
| `gcp_service_account` | Sim | Conta de serviço com acesso à planilha |
| `planilha` | Não | Nome da planilha. Padrão: `Banco de Dados - Metas 2026` |
| `senha` | Não | Se existir, o site pede esta senha para abrir |

## Rodar no computador, sem a planilha

```bash
pip install -r requirements.txt
METAS_PASTA_LOCAL=./dados_locais streamlit run metas_app.py
```

Os registros ficam em arquivos CSV na pasta indicada.

## Testes

```bash
pip install pytest
python -m pytest tests
```
