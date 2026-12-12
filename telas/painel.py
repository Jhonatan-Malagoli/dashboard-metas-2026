"""Painel: a semana em um olhar e todas as metas, por tema."""

import streamlit as st

import dados as bd
import metas as m
import padroes
import ui
from telas.empresa import cartao_de_time
from telas.financas import cartao_de_patrimonio

HABITOS_DA_SEMANA = {
    "Treino": "Treino",
    "Dieta": "Dieta",
    "Sono": "Sono",
    "Sem iFood": "Sem iFood",
    "Sem cigarro": "Sem cigarro",
    "Tela": "Tela no limite",
}


def mostrar(d):
    registros, config, marcos, desejos = d["registros"], d["config"], d[bd.ABA_MARCOS], d[bd.ABA_DESEJOS]
    dia = m.hoje()
    ano = m.do_ano(registros)
    ui.titulo("Painel", "Todas as metas de 2027")
    if dia < m.INICIO:
        st.info(
            f"As metas começam a contar em 1º de janeiro de 2027. Faltam {ui.plural((m.INICIO - dia).days, 'dia', 'dias')}."
        )
    else:
        st.caption(
            f"Dia {m.dias_decorridos(dia)} de {m.DIAS_NO_ANO}. "
            "O traço escuro em cada barra mostra onde você deveria estar hoje."
        )

    ui.tema("Últimos 7 dias")
    ui.semana(registros, HABITOS_DA_SEMANA, dia)

    ui.tema("Autocontrole")
    partes = m.economia(ano, config, desejos)
    ui.cartao_de_meta("Dinheiro economizado", sum(partes.values()), config["meta_economia"], dia, ui.reais, "")
    ui.cartao_de_habito("Dias sem iFood", ano, "Sem iFood", dia)
    ui.cartao_de_habito("Dias sem cigarro", ano, "Sem cigarro", dia)
    ui.cartao_de_habito(f"Tela dentro do limite de {ui.horas(config['limite_tela_horas'])}", ano, "Tela", dia)

    ui.tema("Finanças")
    cartao_de_patrimonio(registros, config, dia)

    ui.tema("Saúde")
    ui.cartao_de_meta("Treino", m.dias_cumpridos(ano, "Treino"), config["meta_treino"], dia, ui.numero, " dias")
    ui.cartao_de_habito("Dieta", ano, "Dieta", dia)
    ui.cartao_de_habito("Sono no horário", ano, "Sono", dia)
    ui.cartao_de_medida("Peso", ano, m.ITEM_PESO, config["peso_meta"], " kg")
    ui.cartao_de_medida("Gordura corporal", ano, m.ITEM_GORDURA, config["gordura_meta"], "%")

    ui.tema("Mente")
    for tipo, chave in zip(m.TIPOS_DE_TERAPIA, ["meta_psicanalise", "meta_tcc"]):
        ui.cartao_de_meta(f"Terapia: {tipo}", m.dias_cumpridos(ano, m.item_terapia(tipo)), config[chave], dia, ui.numero, " sessões")

    ui.tema("Estudo")
    ui.cartao_de_marcos("Entrar na faculdade", marcos, padroes.GRUPO_FACULDADE)
    ui.cartao_de_meta("Horas de estudo", sum(m.horas_de_estudo(ano).values()), config["meta_estudo_horas"], dia, ui.horas, "")
    ui.cartao_de_meta("Livros concluídos", m.dias_cumpridos(ano, m.ITEM_LIVRO), config["meta_livros"], dia, ui.numero, " livros")

    ui.tema(config["nome_empresa"])
    ui.cartao_de_meta("Faturamento", sum(m.faturamento_por_mes(registros).values()), config["meta_faturamento"], dia, ui.reais, "")
    cartao_de_time(marcos)
    ui.cartao_de_marcos("Adquirir um veículo", marcos, padroes.GRUPO_VEICULO)
