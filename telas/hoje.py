"""Tela Hoje: o registro do dia inteiro em uma tela."""

import streamlit as st

import dados as bd
import metas as m
import padroes
import sessao
import ui
from telas import cronograma as tela_cronograma

TIPOS_DE_LANCAMENTO = {
    "Economizei": (m.ITEM_ECONOMIA, "Ex.: não comprei a calça, desconto no mercado"),
    "Gastei em compras": (m.GASTOS["Compras"], "Ex.: tênis"),
    "Gastei na farmácia": (m.GASTOS["Farmácia"], "Ex.: vitaminas"),
}


def _fichas_de_sequencia(registros, dia):
    fichas = []
    for item in m.HABITOS:
        seguidos = m.sequencia(registros, item, dia)
        classe = "ficha acesa" if seguidos else "ficha"
        fichas.append(f'<span class="{classe}">{item} <b>{ui.plural(seguidos, "dia", "dias")}</b></span>')
    ui.html(f'<div class="fichas">{"".join(fichas)}</div>')


def mostrar(d):
    registros, config = d["registros"], d["config"]
    agora = m.hoje()
    dia = st.date_input("Dia do registro", value=agora, max_value=agora, format="DD/MM/YYYY", key="hoje|dia")
    ui.titulo("Hoje" if dia == agora else "Registro de outro dia", ui.data_por_extenso(dia))
    if dia.year != m.ANO:
        st.info(
            "As metas começam a contar em 1º de janeiro de 2027. "
            "O que você registrar antes disso serve de teste e não entra na conta."
        )

    st.caption("Sequência atual de cada hábito")
    _fichas_de_sequencia(registros, dia)

    if dia == agora:
        with st.expander("Cronograma de hoje"):
            tela_cronograma.blocos(d[bd.ABA_CRONOGRAMA], padroes.tipo_do_dia(dia), m.agora())

    do_dia = registros[registros["Data"] == dia]
    salvo = {linha.Item: (linha.Valor, linha.Obs) for linha in do_dia.itertuples()}

    def valor_salvo(item):
        return salvo.get(item, (0.0, ""))[0]

    def texto_salvo(item):
        return salvo.get(item, (0.0, ""))[1]

    with st.form("registro_do_dia", border=False):
        marcas = {}
        rotulos = {
            "Sono": f"Dormi às {ui.hora_curta(config['hora_dormir'])} e acordei às {ui.hora_curta(config['hora_acordar'])}",
            "Tela": f"Fiquei dentro do limite de tela ({ui.horas(config['limite_tela_horas'])} de lazer no celular)",
        }
        for tema, habitos in m.HABITOS_POR_TEMA.items():
            ui.tema(tema)
            for item, texto in habitos.items():
                marcas[item] = st.toggle(rotulos.get(item, texto), value=valor_salvo(item) >= 1, key=f"{item}|{dia}")

        ui.tema("Estudo, terapia e medidas")
        estudou = any(valor_salvo(m.item_estudo(tipo)) > 0 for tipo in m.TIPOS_DE_ESTUDO)
        with st.expander("Estudo (horas de hoje)", expanded=estudou or bool(texto_salvo(m.ITEM_LIVRO))):
            estudo = {}
            for tipo in m.TIPOS_DE_ESTUDO:
                estudo[tipo] = st.number_input(
                    tipo,
                    min_value=0.0,
                    max_value=24.0,
                    step=0.5,
                    format="%.1f",
                    value=float(valor_salvo(m.item_estudo(tipo))),
                    key=f"estudo {tipo}|{dia}",
                )
            livro = st.text_input(
                "Terminei um livro hoje",
                value=texto_salvo(m.ITEM_LIVRO) if valor_salvo(m.ITEM_LIVRO) >= 1 else "",
                placeholder="Título do livro",
                key=f"livro|{dia}",
            )

        opcoes_terapia = ["Não tive sessão"] + m.TIPOS_DE_TERAPIA
        feita = next((t for t in m.TIPOS_DE_TERAPIA if valor_salvo(m.item_terapia(t)) >= 1), opcoes_terapia[0])
        terapia = st.radio(
            "Terapia", opcoes_terapia, index=opcoes_terapia.index(feita), horizontal=True, key=f"terapia|{dia}"
        )

        coluna_peso, coluna_gordura = st.columns(2)
        peso = coluna_peso.number_input(
            "Peso (kg)",
            min_value=30.0,
            max_value=300.0,
            step=0.1,
            format="%.1f",
            value=valor_salvo(m.ITEM_PESO) or None,
            placeholder="Só quando pesar",
            key=f"peso|{dia}",
        )
        gordura = coluna_gordura.number_input(
            "Gordura (%)",
            min_value=3.0,
            max_value=70.0,
            step=0.1,
            format="%.1f",
            value=valor_salvo(m.ITEM_GORDURA) or None,
            placeholder="Só quando medir",
            key=f"gordura|{dia}",
        )

        frase = st.text_input(
            "Uma frase sobre o dia",
            value=texto_salvo(m.ITEM_FRASE) if valor_salvo(m.ITEM_FRASE) >= 1 else "",
            placeholder="Opcional",
            key=f"frase|{dia}",
        )

        if st.form_submit_button("Salvar o dia", type="primary", use_container_width=True):
            itens = {item: (1 if marcado else 0, "") for item, marcado in marcas.items()}

            # Campos opcionais só vão para a planilha quando preenchidos, ou
            # para corrigir um valor que já tinha sido salvo neste dia.
            def opcional(item, valor, obs=""):
                if valor or item in salvo:
                    itens[item] = (valor, obs)

            for tipo, quantidade in estudo.items():
                opcional(m.item_estudo(tipo), quantidade)
            opcional(m.ITEM_LIVRO, 1 if livro.strip() else 0, livro.strip())
            for tipo in m.TIPOS_DE_TERAPIA:
                opcional(m.item_terapia(tipo), 1 if terapia == tipo else 0)
            opcional(m.ITEM_PESO, peso or 0)
            opcional(m.ITEM_GORDURA, gordura or 0)
            opcional(m.ITEM_FRASE, 1 if frase.strip() else 0, frase.strip())

            sessao.gravar(bd.salvar_dia, dia, itens, aviso="Dia salvo.")

    if any(item in salvo for item in m.HABITOS):
        st.caption("Este dia já tem registro. Salvar de novo corrige o que foi marcado, sem contar em dobro.")

    _dinheiro_do_dia(d, do_dia, dia)


def _dinheiro_do_dia(d, do_dia, dia):
    config = d["config"]
    ui.tema("Dinheiro do dia")

    def marcado(item):
        linhas = do_dia[do_dia["Item"] == item]
        return not linhas.empty and linhas.iloc[-1]["Valor"] >= 1

    economias = []
    if marcado("Sem iFood"):
        economias.append(("Dia sem iFood", config["economia_ifood_dia"]))
    if marcado("Sem cigarro"):
        economias.append(("Dia sem cigarro", config["economia_cigarro_dia"]))
    for lancamento in do_dia[do_dia["Item"] == m.ITEM_ECONOMIA].itertuples():
        economias.append((lancamento.Obs or "Economia", lancamento.Valor))
    for resolvido in m.desejos_resolvidos(d[bd.ABA_DESEJOS], dia.year):
        if resolvido["Data"] == dia and resolvido["Economia"] > 0:
            economias.append((f"Lista de desejos: {resolvido['Item']}", resolvido["Economia"]))
    if economias:
        ui.cartao_de_linhas(
            [(nome, ui.reais(valor)) for nome, valor in economias],
            rodape=("Economizado no dia", ui.reais(sum(valor for _, valor in economias))),
        )

    gastos = [
        (f"{categoria}: {l.Obs}" if l.Obs else categoria, l.Valor)
        for categoria, item in m.GASTOS.items()
        for l in do_dia[do_dia["Item"] == item].itertuples()
    ]
    if gastos:
        ui.cartao_de_linhas(
            [(nome, ui.reais(valor)) for nome, valor in gastos],
            rodape=("Gasto no dia", ui.reais(sum(valor for _, valor in gastos))),
        )

    with st.form("dinheiro_do_dia", clear_on_submit=True, border=False):
        st.caption("Conseguiu um desconto, desistiu de uma compra ou gastou fora do essencial? Lance aqui.")
        tipo = st.radio("Tipo", list(TIPOS_DE_LANCAMENTO), horizontal=True, label_visibility="collapsed")
        coluna_valor, coluna_motivo = st.columns([1, 2])
        valor = coluna_valor.number_input("Valor (R$)", min_value=0.0, step=10.0, format="%.2f")
        motivo = coluna_motivo.text_input("Com o quê?", placeholder="Ex.: não comprei a calça")
        if st.form_submit_button("Lançar", use_container_width=True):
            if valor <= 0:
                st.warning("Informe o valor.")
            else:
                item = TIPOS_DE_LANCAMENTO[tipo][0]
                sessao.gravar(bd.lancar, dia, item, valor, motivo.strip(), aviso=f"{ui.reais(valor)} lançados.")
