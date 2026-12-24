"""Aba Autocontrole: dinheiro economizado, hábitos, tetos de gasto e lista de desejos."""

from datetime import timedelta

import pandas as pd
import streamlit as st

import dados as bd
import graficos
import metas as m
import sessao
import ui

HABITOS = {"Sem iFood": "Dias sem iFood", "Sem cigarro": "Dias sem cigarro", "Tela": "Tela dentro do limite"}


def mostrar(d):
    registros, config, desejos = d["registros"], d["config"], d[bd.ABA_DESEJOS]
    ano = m.do_ano(registros)
    dia = m.hoje()
    ui.titulo("Autocontrole", "iFood, cigarro, tela e compras")

    _economia(ano, config, desejos, dia)
    _habitos(ano, config, dia)
    _tetos(registros, config, desejos, dia)
    _lista_de_desejos(desejos, config, dia)
    ui.lancamentos_recentes(
        registros,
        {m.ITEM_ECONOMIA: "Economia", m.GASTOS["Compras"]: "Compra", m.GASTOS["Farmácia"]: "Farmácia"},
        chave="autocontrole",
    )


def _economia(ano, config, desejos, dia):
    ui.tema("Dinheiro economizado")
    por_mes = m.economia_por_mes(ano, config, desejos)
    partes = {fonte: sum(mes[fonte] for mes in por_mes.values()) for fonte in m.FONTES_DE_ECONOMIA}
    ui.cartao_de_meta("Economizado no ano", sum(partes.values()), config["meta_economia"], dia, ui.reais, "")
    ui.cartao_de_linhas([(fonte, ui.reais(valor)) for fonte, valor in partes.items()])
    if sum(partes.values()) > 0:
        st.caption("Economia por mês, por origem")
        graficos.barras_empilhadas_por_mes(por_mes, m.FONTES_DE_ECONOMIA)


def _habitos(ano, config, dia):
    ui.tema("Hábitos")
    nomes = dict(HABITOS, Tela=f"Tela dentro do limite de {ui.horas(config['limite_tela_horas'])}")
    for item, nome in nomes.items():
        ui.cartao_de_habito(nome, ano, item, dia)
    escolhido = st.pills(
        "Calendário do ano", list(HABITOS), format_func=HABITOS.get, default="Sem iFood", required=True, key="autocontrole|calendario"
    )
    graficos.calendario(m.por_dia(ano, escolhido), dia)


def _tetos(registros, config, desejos, dia):
    ui.tema(f"Gastos de {ui.MESES[dia.month - 1]}")
    for categoria, chave in (("Compras", "teto_compras"), ("Farmácia", "teto_farmacia")):
        teto = config[chave]
        gasto = m.gasto_no_mes(registros, desejos, categoria, dia.year, dia.month)
        if teto <= 0:
            ui.cartao(categoria, ui.reais(gasto), "no mês")
        elif gasto > teto:
            ui.cartao(categoria, ui.reais(gasto), f"de {ui.reais(teto)}", 1.0, nota=f"Passou do teto em {ui.reais(gasto - teto)}.",
                      tom="atrasado", falta=True)
        else:
            ui.cartao(categoria, ui.reais(gasto), f"de {ui.reais(teto)}", gasto / teto, nota=f"Ainda pode gastar {ui.reais(teto - gasto)} neste mês.",
                      tom="bom")
    st.caption("Os gastos são lançados na tela Hoje. Compras feitas pela lista de desejos entram em Compras.")


def _lista_de_desejos(desejos, config, dia):
    ui.tema("Lista de desejos")
    espera = int(config["espera_compras_dias"])
    st.caption(
        f"Quis comprar algo fora do essencial? Anote aqui e espere {ui.plural(espera, 'dia', 'dias')}. "
        "Se a vontade passar, o valor entra como dinheiro economizado."
    )

    esperando = desejos[desejos["Situação"] == m.ESPERANDO]
    if not esperando.empty:
        linhas = []
        for desejo in esperando.itertuples(index=False):
            liberado = desejo[1] + timedelta(days=espera) if desejo[1] else dia
            situacao = "pode decidir" if liberado <= dia else f"espere até {ui.data_curta(liberado)}"
            linhas.append((f"{desejo[2]} · {ui.reais(desejo[3])}", situacao))
        ui.cartao_de_linhas(linhas)

        with st.form("desejo|resolver", clear_on_submit=True, border=False):
            nomes = {f"{desejo[2]} · {ui.reais(desejo[3])}": desejo[0] for desejo in esperando.itertuples(index=False)}
            escolhido = st.selectbox("Decidir sobre", list(nomes))
            decisao = st.radio("Decisão", ["Desisti de comprar", "Comprei"], horizontal=True, label_visibility="collapsed")
            pago = st.number_input("Se comprou, quanto pagou? (R$)", min_value=0.0, step=10.0, format="%.2f")
            if st.form_submit_button("Registrar decisão", use_container_width=True):
                comprou = decisao == "Comprei"
                if comprou and pago <= 0:
                    st.warning("Informe quanto pagou.")
                else:
                    novo = desejos.copy()
                    linha = novo["Id"].astype(str) == str(nomes[escolhido])
                    novo.loc[linha, "Situação"] = m.COMPRADO if comprou else m.DESISTIU
                    novo.loc[linha, "Resolvido em"] = dia
                    novo.loc[linha, "Preço pago"] = pago if comprou else 0.0
                    sessao.gravar(bd.gravar_tabela, bd.ABA_DESEJOS, novo, aviso="Decisão registrada.")

    with st.form("desejo|novo", clear_on_submit=True, border=False):
        coluna_item, coluna_preco = st.columns([2, 1])
        item = coluna_item.text_input("O que você quer comprar?", placeholder="Ex.: relógio")
        preco = coluna_preco.number_input("Preço (R$)", min_value=0.0, step=10.0, format="%.2f")
        if st.form_submit_button("Colocar na lista", use_container_width=True):
            if not item.strip() or preco <= 0:
                st.warning("Informe o item e o preço.")
            else:
                proximo = int(pd.to_numeric(desejos["Id"], errors="coerce").max() or 0) + 1 if not desejos.empty else 1
                linha = {"Id": proximo, "Criado em": dia, "Item": item.strip(), "Preço cheio": preco, "Situação": m.ESPERANDO,
                         "Resolvido em": None, "Preço pago": 0.0}
                novo = pd.concat([desejos, pd.DataFrame([linha])], ignore_index=True)
                sessao.gravar(bd.gravar_tabela, bd.ABA_DESEJOS, novo, aviso="Item na lista de desejos.")

    resolvidos = sorted(m.desejos_resolvidos(desejos, dia.year), key=lambda r: r["Data"], reverse=True)
    if resolvidos:
        with st.expander(f"Decididos neste ano ({len(resolvidos)})"):
            ui.cartao_de_linhas(
                [
                    (
                        f"{ui.data_curta(r['Data'])} · {r['Item']}",
                        f"desistiu, economizou {ui.reais(r['Economia'])}" if r["Situação"] == m.DESISTIU
                        else f"pagou {ui.reais(r['Pago'])}, economizou {ui.reais(r['Economia'])}",
                    )
                    for r in resolvidos
                ]
            )
