# Metas 2027

Site pessoal de acompanhamento de metas, feito em Streamlit, com os dados no Google Sheets.

## Como funciona

| Aba | Para quê |
| --- | --- |
| Hoje | Registrar o dia em uma tela. Salvar de novo no mesmo dia corrige o registro, sem contar em dobro |
| Painel | Os últimos 7 dias, o resumo do mês e todas as metas do ano, por tema |
| Gráficos | A evolução de cada meta ao longo do ano, contra o ritmo esperado |
| Autocontrole | Dinheiro economizado, dias sem iFood e sem cigarro, limite de tela, tetos de gasto e lista de desejos |
| Finanças | Patrimônio líquido contra a meta e investimento na empresa |
| Saúde | Treino, dieta, sono, peso e gordura |
| Dieta | Plano alimentar da semana |
| Estudo | Etapas da faculdade, horas de estudo e livros |
| Empresa | Faturamento, time e veículo |
| Cronograma | Rotina de segunda a sexta, sábado e domingo |
| Diário | Uma frase por dia |

## Onde ficam os dados

Tudo fica em abas da planilha do Google, criadas sozinhas no primeiro acesso:

| Aba | Conteúdo |
| --- | --- |
| `Registros_2027` | Uma linha por dia e item |
| `Config_2027` | Os números das metas. Troque um valor aqui e o site passa a usar o novo |
| `Desejos_2027` | Lista de desejos |
| `Dieta_2027` | Plano alimentar |
| `Cronograma_2027` | Rotina da semana |
| `Marcos_2027` | Etapas da faculdade, do veículo e do time |

A aba `Dados`, de 2026, não é alterada.

## Organização do código

| Arquivo | Conteúdo |
| --- | --- |
| `metas_app.py` | Entrada do site e lista de abas |
| `telas/` | Uma aba por arquivo |
| `metas.py` | Contas das metas: totais, ritmo, sequências |
| `dados.py` | Leitura e gravação na planilha |
| `padroes.py` | Conteúdo inicial do cronograma, da dieta e das etapas |
| `ui.py`, `graficos.py` | Cartões, estilo e gráficos |
| `sessao.py` | Conexão, memória e gravação |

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
