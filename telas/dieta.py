"""Aba Dieta: o plano alimentar da semana e o quanto ele foi seguido."""

from html import escape

import streamlit as st

import dados as bd
import metas as m
import padroes
import sessao
import ui


def mostrar(d):
    registros, dieta = d["registros"], d[bd.ABA_DIETA]
    ano = m.do_ano(registros)
    hoje = m.hoje()
    ui.titulo("Dieta", "Seu plano alimentar da semana")

    ui.cartao_de_habito("Dias seguindo a dieta", ano, "Dieta", hoje)
    ui.cartao_de_habito("Dias sem iFood", ano, "Sem iFood", hoje)

    ui.tema("Plano da semana")
    dia = st.pills(
        "Dia", padroes.DIAS_DA_SEMANA, default=padroes.DIAS_DA_SEMANA[hoje.weekday()], required=True,
        label_visibility="collapsed", key="dieta|dia",
    )
    do_dia = dieta[dieta["Dia"] == dia]
    plano = {linha["Refeição"]: str(linha["Plano"]).strip() for _, linha in do_dia.iterrows()}
    refeicoes = list(dict.fromkeys(padroes.REFEICOES + list(plano)))

    if any(plano.values()):
        linhas = "".join(
            f'<div class="horario"><span class="hora">{escape(refeicao)}</span>'
            f'<span>{escape(plano.get(refeicao) or "sem plano")}</span></div>'
            for refeicao in refeicoes
        )
        ui.html(f'<div class="cartao">{linhas}</div>')
    else:
        st.info("Ainda não há plano para este dia. Preencha abaixo com o que você combinou com seu nutricionista ou com o que pretende comer.")

    with st.expander(f"Editar o plano de {dia.lower()}", expanded=not any(plano.values())):
        with st.form(f"dieta|editar|{dia}", border=False):
            textos = {
                refeicao: st.text_area(refeicao, value=plano.get(refeicao, ""), height=80, key=f"dieta|{dia}|{refeicao}")
                for refeicao in refeicoes
            }
            todos = st.checkbox("Usar este plano em todos os dias da semana", key=f"dieta|todos|{dia}")
            if st.form_submit_button("Salvar plano", type="primary", use_container_width=True):
                dias = padroes.DIAS_DA_SEMANA if todos else [dia]
                novo = dieta[~dieta["Dia"].isin(dias)].values.tolist()
                novo += [[um_dia, refeicao, texto.strip()] for um_dia in dias for refeicao, texto in textos.items()]
                import pandas as pd

                tabela = pd.DataFrame(novo, columns=bd.TABELAS[bd.ABA_DIETA])
                ordem = {nome: posicao for posicao, nome in enumerate(padroes.DIAS_DA_SEMANA)}
                tabela = tabela.sort_values("Dia", key=lambda coluna: coluna.map(ordem), kind="stable")
                sessao.gravar(bd.gravar_tabela, bd.ABA_DIETA, tabela, aviso="Plano salvo.")
