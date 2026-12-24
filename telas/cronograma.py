"""Aba Cronograma: a rotina de segunda a sexta, de sábado e de domingo."""

from html import escape

import pandas as pd
import streamlit as st

import dados as bd
import metas as m
import padroes
import sessao
import ui


def _acontecendo(inicio, fim, agora):
    if inicio <= fim:
        return inicio <= agora < fim
    return agora >= inicio or agora < fim  # bloco que atravessa a meia-noite


def blocos(cronograma, tipo, agora=None):
    """Mostra os horários de um tipo de dia. Com `agora`, destaca o bloco em andamento."""
    do_tipo = cronograma[cronograma["Dia"] == tipo].sort_values("Início")
    if do_tipo.empty:
        st.caption("Nenhum horário cadastrado para este dia.")
        return
    linhas = []
    for bloco in do_tipo.itertuples(index=False):
        _, inicio, fim, atividade = bloco
        classe = "horario agora" if agora and _acontecendo(inicio, fim, agora) else "horario"
        linhas.append(
            f'<div class="{classe}"><span class="hora">{escape(inicio)} às {escape(fim)}</span>'
            f"<span>{escape(str(atividade))}</span></div>"
        )
    ui.html(f'<div class="cartao">{"".join(linhas)}</div>')


def mostrar(d):
    cronograma = d[bd.ABA_CRONOGRAMA]
    hoje = m.hoje()
    tipo_de_hoje = padroes.tipo_do_dia(hoje)
    ui.titulo("Cronograma", "Sua rotina da semana e do fim de semana")

    tipo = st.pills("Dia", padroes.TIPOS_DE_DIA, default=tipo_de_hoje, required=True, label_visibility="collapsed", key="cronograma|tipo")
    blocos(cronograma, tipo, m.agora() if tipo == tipo_de_hoje else None)
    if tipo == tipo_de_hoje:
        st.caption("Em destaque, o que está previsto para agora.")

    with st.expander(f"Editar a rotina de {tipo.lower()}"):
        st.caption("Altere os horários e as atividades, acrescente linhas no fim ou apague as que não servem.")
        do_tipo = cronograma[cronograma["Dia"] == tipo].sort_values("Início")[["Início", "Fim", "Atividade"]].reset_index(drop=True)
        editado = st.data_editor(
            do_tipo,
            num_rows="dynamic",
            hide_index=True,
            use_container_width=True,
            column_config={
                "Início": st.column_config.TextColumn("Início", help="Formato 06:30", validate=r"^\d{1,2}:\d{2}$", width="small"),
                "Fim": st.column_config.TextColumn("Fim", help="Formato 07:30", validate=r"^\d{1,2}:\d{2}$", width="small"),
                "Atividade": st.column_config.TextColumn("Atividade", width="large"),
            },
            key=f"cronograma|editor|{tipo}",
        )
        if st.button("Salvar rotina", type="primary", key=f"cronograma|salvar|{tipo}"):
            novo = editado.dropna(subset=["Início", "Fim", "Atividade"]).copy()
            novo = novo[novo["Atividade"].astype(str).str.strip() != ""]
            for coluna in ("Início", "Fim"):
                novo[coluna] = novo[coluna].map(bd._para_hora)
            novo.insert(0, "Dia", tipo)
            outros = cronograma[cronograma["Dia"] != tipo]
            sessao.gravar(bd.gravar_tabela, bd.ABA_CRONOGRAMA, pd.concat([outros, novo], ignore_index=True), aviso="Rotina salva.")
