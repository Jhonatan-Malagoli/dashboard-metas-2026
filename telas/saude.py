"""Aba Saúde: treino, dieta, sono, peso e gordura."""

import streamlit as st

import graficos
import metas as m
import ui

HABITOS = {"Treino": "Treino", "Dieta": "Dieta", "Sono": "Sono no horário"}


def _evolucao(ano, item, meta, nome, unidade):
    medida = m.medidas(ano, item)
    ui.cartao_de_medida(nome, ano, item, meta, unidade)
    if medida is None:
        return
    pontos = sorted((dia, valor) for dia, (valor, _) in m.por_dia(ano, item).items() if valor > 0)
    if len(pontos) >= 2:
        graficos.linha_com_meta(pontos, meta, nome, lambda valor: f"{ui.numero(valor, 1)}{unidade}")
    else:
        st.caption("O gráfico aparece a partir da segunda medida.")


def mostrar(d):
    registros, config = d["registros"], d["config"]
    ano = m.do_ano(registros)
    dia = m.hoje()
    ui.titulo("Saúde", "Treino, dieta, sono e peso")

    ui.tema("Hábitos")
    ui.cartao_de_meta("Treino", m.dias_cumpridos(ano, "Treino"), config["meta_treino"], dia, ui.numero, " dias")
    ui.cartao_de_habito("Dieta", ano, "Dieta", dia)
    ui.cartao_de_habito("Sono no horário", ano, "Sono", dia)
    escolhido = st.pills(
        "Calendário do ano", list(HABITOS), format_func=HABITOS.get, default="Treino", required=True, key="saude|calendario"
    )
    graficos.calendario(m.por_dia(ano, escolhido), dia)

    ui.tema("Peso")
    _evolucao(ano, m.ITEM_PESO, config["peso_meta"], "Peso", " kg")
    ui.tema("Gordura corporal")
    _evolucao(ano, m.ITEM_GORDURA, config["gordura_meta"], "Gordura corporal", "%")
    st.caption("Peso e gordura são lançados na tela Hoje, no dia em que você medir.")
