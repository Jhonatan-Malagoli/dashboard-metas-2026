"""Aba Diário: as frases escritas em cada dia."""

import streamlit as st

import metas as m
import ui


def mostrar(d):
    registros = d["registros"]
    ui.titulo("Diário", "Uma frase por dia")
    frases = sorted(
        ((dia, texto) for dia, (valor, texto) in m.por_dia(registros, m.ITEM_FRASE).items() if valor >= 1 and texto.strip()),
        reverse=True,
    )
    if not frases:
        st.info("Nenhuma frase ainda. Escreva a primeira no campo Uma frase sobre o dia, na tela Hoje.")
        return
    st.caption(f"{ui.plural(len(frases), 'dia com frase', 'dias com frase')}. As mais recentes aparecem primeiro.")
    mes_atual = None
    grupo = []

    def fechar():
        if grupo:
            ui.cartao_de_linhas(grupo)
            grupo.clear()

    for dia, texto in frases[:120]:
        if (dia.year, dia.month) != mes_atual:
            fechar()
            mes_atual = (dia.year, dia.month)
            ui.tema(f"{ui.MESES[dia.month - 1]} de {dia.year}")
        grupo.append((texto, ui.data_curta(dia)))
    fechar()
