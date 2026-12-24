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

    _mes(registros, config, desejos, dia)

    ui.tema("O ano: Autocontrole")
    partes = m.economia(ano, config, desejos)
    ui.cartao_de_meta("Dinheiro economizado", sum(partes.values()), config["meta_economia"], dia, ui.reais, "")
    ui.cartao_de_habito("Dias sem iFood", ano, "Sem iFood", dia)
    ui.cartao_de_habito("Dias sem cigarro", ano, "Sem cigarro", dia)
    ui.cartao_de_habito(f"Tela dentro do limite de {ui.horas(config['limite_tela_horas'])}", ano, "Tela", dia)

    ui.tema("O ano: Finanças")
    cartao_de_patrimonio(registros, config, dia)

    ui.tema("O ano: Saúde")
    ui.cartao_de_meta("Treino", m.dias_cumpridos(ano, "Treino"), config["meta_treino"], dia, ui.numero, " dias")
    ui.cartao_de_habito("Dieta", ano, "Dieta", dia)
    ui.cartao_de_habito("Sono no horário", ano, "Sono", dia)
    ui.cartao_de_medida("Peso", ano, m.ITEM_PESO, config["peso_meta"], " kg")
    ui.cartao_de_medida("Gordura corporal", ano, m.ITEM_GORDURA, config["gordura_meta"], "%")

    ui.tema("O ano: Mente")
    for tipo, chave in zip(m.TIPOS_DE_TERAPIA, ["meta_psicanalise", "meta_tcc"]):
        ui.cartao_de_meta(f"Terapia: {tipo}", m.dias_cumpridos(ano, m.item_terapia(tipo)), config[chave], dia, ui.numero, " sessões")

    ui.tema("O ano: Estudo")
    ui.cartao_de_marcos("Entrar na faculdade", marcos, padroes.GRUPO_FACULDADE)
    ui.cartao_de_meta("Horas de estudo", sum(m.horas_de_estudo(ano).values()), config["meta_estudo_horas"], dia, ui.horas, "")
    ui.cartao_de_meta("Livros concluídos", m.dias_cumpridos(ano, m.ITEM_LIVRO), config["meta_livros"], dia, ui.numero, " livros")

    ui.tema(f"O ano: {config['nome_empresa']}")
    ui.cartao_de_meta("Faturamento", sum(m.faturamento_por_mes(registros).values()), config["meta_faturamento"], dia, ui.reais, "")
    cartao_de_time(marcos)
    ui.cartao_de_marcos("Adquirir um veículo", marcos, padroes.GRUPO_VEICULO)


def _mes(registros, config, desejos, dia):
    """Resumo de um mês: o que foi feito e o que era esperado para ele."""
    ui.tema("O mês")
    meses = [(m.ANO, mes) for mes in range(1, 13)]
    if (dia.year, dia.month) not in meses:
        meses.insert(0, (dia.year, dia.month))  # antes de 2027 começar, o mês atual serve de teste
    ano, mes = st.selectbox(
        "Mês",
        meses,
        index=meses.index((dia.year, dia.month)),
        format_func=lambda escolha: f"{ui.MESES[escolha[1] - 1].capitalize()} de {escolha[0]}",
        label_visibility="collapsed",
        key="painel|mes",
    )
    resumo = m.resumo_do_mes(registros, config, desejos, ano, mes, dia)
    passados = resumo["passados"]
    if ano != m.ANO:
        st.caption("Este mês é anterior a 2027: os registros dele são de teste e não entram nas metas do ano.")
    elif passados == 0:
        st.caption("Este mês ainda não começou.")
    elif passados < resumo["dias"]:
        st.caption(f"{ui.plural(passados, 'dia passado', 'dias passados')} de {resumo['dias']}.")

    def previsto(chave):
        return m.previsto_no_mes(config[chave], ano, mes)

    def dias(item):
        return f"{resumo['habitos'][item]} de {ui.plural(passados, 'dia', 'dias')}"

    terapia_prevista = previsto("meta_psicanalise") + previsto("meta_tcc")
    ui.cartao_de_linhas(
        [
            ("Treino", f"{ui.plural(resumo['habitos']['Treino'], 'dia', 'dias')} · previsto {ui.numero(previsto('meta_treino'))}"),
            ("Dieta", dias("Dieta")),
            ("Sono no horário", dias("Sono")),
            ("Sem iFood", dias("Sem iFood")),
            ("Sem cigarro", dias("Sem cigarro")),
            ("Tela no limite", dias("Tela")),
            ("Horas de estudo", f"{ui.horas(resumo['estudo'])} · previsto {ui.horas(round(previsto('meta_estudo_horas')))}"),
            ("Sessões de terapia", f"{ui.numero(resumo['terapia'])} · previsto {ui.numero(terapia_prevista)}"),
            ("Livros concluídos", ui.numero(resumo["livros"])),
            ("Dinheiro economizado", ui.reais(resumo["economia"])),
            ("Compras", f"{ui.reais(resumo['gastos']['Compras'])} de {ui.reais(config['teto_compras'])}"),
            ("Farmácia", f"{ui.reais(resumo['gastos']['Farmácia'])} de {ui.reais(config['teto_farmacia'])}"),
        ]
    )
