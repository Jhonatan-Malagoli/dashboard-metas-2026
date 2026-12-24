"""Aba Gráficos: a evolução de cada meta que se mede em números, contra o ritmo esperado."""

import streamlit as st

import dados as bd
import graficos
import metas as m
import ui
from telas.financas import cartao_de_patrimonio
from telas.saude import evolucao

HABITOS = {
    "Sem iFood": "Sem iFood",
    "Sem cigarro": "Sem cigarro",
    "Tela": "Tela no limite",
    "Dieta": "Dieta",
    "Sono": "Sono no horário",
}


def _acumulado(nome, valores_por_dia, meta, dia, formato, unidade="", em_reais=False):
    """Cartão com a situação da meta e, embaixo, o total do ano crescendo contra o ritmo."""
    if meta <= 0:
        return
    serie = m.acumulado(valores_por_dia, dia)
    ui.cartao_de_meta(nome, serie[-1][1] if serie else 0, meta, dia, formato, unidade)
    graficos.acumulado_com_ritmo(serie, meta, nome, formato, em_reais)


def mostrar(d):
    registros, config, desejos = d["registros"], d["config"], d[bd.ABA_DESEJOS]
    ano = m.do_ano(registros)
    dia = m.hoje()
    ui.titulo("Gráficos", "A evolução de cada meta ao longo de 2027")
    if dia < m.INICIO:
        st.info(
            "Os gráficos começam a andar em 1º de janeiro de 2027. Até lá aparece só a linha tracejada, "
            "que é o caminho de zero até a meta."
        )
    else:
        st.caption("Linha cheia: o que você fez. Linha tracejada: o ritmo necessário para bater a meta em dezembro.")

    ui.tema("Finanças")
    situacao = cartao_de_patrimonio(registros, config, dia)
    if situacao:
        graficos.linha_com_ritmo(situacao["historico"], config["meta_patrimonio"], "Patrimônio")
    _acumulado(
        "Dinheiro economizado", m.economia_por_dia(ano, config, desejos), config["meta_economia"], dia, ui.reais, em_reais=True
    )

    ui.tema("Saúde")
    _acumulado("Treino", m.soma_por_dia(ano, ["Treino"]), config["meta_treino"], dia, ui.numero, " dias")
    evolucao(ano, m.ITEM_PESO, config["peso_meta"], "Peso", " kg")
    evolucao(ano, m.ITEM_GORDURA, config["gordura_meta"], "Gordura corporal", "%")

    ui.tema("Hábitos de todo dia")
    escolhido = st.pills("Hábito", list(HABITOS), format_func=HABITOS.get, default="Sem iFood", required=True,
                         label_visibility="collapsed", key="graficos|habito")
    st.caption(f"{HABITOS[escolhido]}: dias cumpridos em cada mês")
    graficos.barras_por_mes(
        m.cumpridos_por_mes(ano, escolhido), "Dias cumpridos", formato=lambda v: ui.plural(v, "dia", "dias"), em_reais=False, teto=31
    )

    ui.tema("Mente")
    sessoes = m.soma_por_dia(ano, [m.item_terapia(tipo) for tipo in m.TIPOS_DE_TERAPIA])
    _acumulado("Sessões de terapia", sessoes, config["meta_psicanalise"] + config["meta_tcc"], dia, ui.numero, " sessões")

    ui.tema("Estudo")
    horas_por_dia = m.soma_por_dia(ano, [m.item_estudo(tipo) for tipo in m.TIPOS_DE_ESTUDO])
    _acumulado("Horas de estudo", horas_por_dia, config["meta_estudo_horas"], dia, ui.horas)
    _acumulado("Livros concluídos", m.soma_por_dia(ano, [m.ITEM_LIVRO]), config["meta_livros"], dia, ui.numero, " livros")

    ui.tema(config["nome_empresa"])
    meta = config["meta_faturamento"]
    por_mes = m.faturamento_por_mes(registros)
    ui.cartao_de_meta("Faturamento", sum(por_mes.values()), meta, dia, ui.reais, "")
    graficos.barras_por_mes(por_mes, "Faturamento", meta / 12 if meta > 0 else None)
