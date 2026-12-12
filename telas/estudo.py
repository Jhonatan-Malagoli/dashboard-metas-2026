"""Aba Estudo: faculdade, horas de estudo e livros."""

import streamlit as st

import dados as bd
import graficos
import metas as m
import padroes
import ui
from telas.empresa import formulario_de_marcos


def mostrar(d):
    registros, config, marcos = d["registros"], d["config"], d[bd.ABA_MARCOS]
    ano = m.do_ano(registros)
    dia = m.hoje()
    ui.titulo("Estudo", "Faculdade, horas de estudo e livros")

    ui.tema("Faculdade")
    ui.cartao_de_marcos("Entrar na faculdade", marcos, padroes.GRUPO_FACULDADE)
    formulario_de_marcos(marcos, padroes.GRUPO_FACULDADE, dia)

    ui.tema("Horas de estudo")
    por_tipo = m.horas_de_estudo(ano)
    ui.cartao_de_meta("Horas de estudo", sum(por_tipo.values()), config["meta_estudo_horas"], dia, ui.horas, "")
    if sum(por_tipo.values()) > 0:
        st.caption("Horas no ano, por tipo")
        graficos.barras_horizontais(por_tipo, ui.horas)
    st.caption("As horas são lançadas na tela Hoje.")

    ui.tema("Livros")
    livros = sorted(
        ((d_, titulo) for d_, (valor, titulo) in m.por_dia(ano, m.ITEM_LIVRO).items() if valor >= 1), reverse=True
    )
    ui.cartao_de_meta("Livros concluídos", len(livros), config["meta_livros"], dia, ui.numero, " livros")
    if livros:
        ui.cartao_de_linhas([(titulo or "Livro sem título", ui.data_curta(d_)) for d_, titulo in livros])
