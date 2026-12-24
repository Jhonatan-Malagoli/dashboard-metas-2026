"""Aba Finanças: patrimônio líquido e investimento na empresa."""

import streamlit as st

import dados as bd
import graficos
import metas as m
import sessao
import ui


def cartao_de_patrimonio(registros, config, dia):
    """Patrimônio atual contra a meta. A barra anda do primeiro valor informado até a meta."""
    meta = config["meta_patrimonio"]
    situacao = m.patrimonio(registros)
    if situacao is None:
        ui.cartao("Patrimônio líquido", "sem valor", "", nota=f"Meta: {ui.reais(meta)}. Informe o valor de hoje na aba Finanças para começar.")
        return None
    atual, inicio = situacao["atual"], situacao["inicio"]
    previsto = m.patrimonio_esperado(situacao, meta, dia)
    caminho = meta - inicio
    if atual >= meta:
        nota, tom = "Meta batida.", "bom"
    elif atual >= previsto:
        nota, tom = f"No ritmo. O esperado para hoje é {ui.reais(previsto)}.", "bom"
    else:
        nota, tom = f"Atrasado em {ui.reais(previsto - atual)}. O esperado para hoje é {ui.reais(previsto)}.", "atrasado"
    fracao = (atual - inicio) / caminho if caminho > 0 else 1.0
    esperado = (previsto - inicio) / caminho if caminho > 0 else None
    ui.cartao("Patrimônio líquido", ui.reais(atual), f"de {ui.reais(meta)}", fracao, esperado, nota, tom)
    return situacao


def mostrar(d):
    registros, config = d["registros"], d["config"]
    dia = m.hoje()
    empresa = config["nome_empresa"]
    ui.titulo("Finanças", f"Patrimônio líquido e investimento na {empresa}")

    ui.tema("Patrimônio líquido")
    situacao = cartao_de_patrimonio(registros, config, dia)
    if situacao:
        meta = config["meta_patrimonio"]
        falta = max(meta - situacao["atual"], 0)
        meses = max((m.FIM.year - dia.year) * 12 + m.FIM.month - dia.month + 1, 1)
        if falta > 0 and dia <= m.FIM:
            st.caption(
                f"Faltam {ui.reais(falta)}. Para chegar lá até dezembro, o patrimônio precisa crescer "
                f"{ui.reais(falta / meses)} por mês. Última atualização em {ui.data_curta(situacao['dia'])}."
            )
        graficos.linha_com_ritmo(situacao["historico"], meta, "Patrimônio")

    with st.form("financas|patrimonio", clear_on_submit=True, border=False):
        st.caption("Some tudo o que você tem guardado e investido hoje e informe o total. Uma vez por mês já basta.")
        valor = st.number_input("Patrimônio líquido hoje (R$)", min_value=0.0, step=1000.0, format="%.2f")
        if st.form_submit_button("Atualizar patrimônio", type="primary", use_container_width=True):
            if valor <= 0:
                st.warning("Informe o valor total.")
            else:
                sessao.gravar(bd.salvar_dia, dia, {m.ITEM_PATRIMONIO: (valor, "")}, aviso="Patrimônio atualizado.")

    ui.tema(f"Investimento na {empresa}")
    ano = m.do_ano(registros)
    investido = m.total_lancado(ano, m.ITEM_INVESTIMENTO)
    if config["meta_investimento_empresa"] > 0:
        ui.cartao_de_meta("Investido no ano", investido, config["meta_investimento_empresa"], dia, ui.reais, "")
    else:
        ui.cartao("Investido no ano", ui.reais(investido), "", nota="Sem meta definida. Para criar uma, preencha meta_investimento_empresa na planilha.")
    with st.form("financas|investimento", clear_on_submit=True, border=False):
        coluna_valor, coluna_motivo = st.columns([1, 2])
        valor = coluna_valor.number_input("Valor (R$)", min_value=0.0, step=100.0, format="%.2f")
        motivo = coluna_motivo.text_input("Em quê?", placeholder="Ex.: ferramentas, treinamento")
        if st.form_submit_button("Lançar investimento", use_container_width=True):
            if valor <= 0:
                st.warning("Informe o valor.")
            else:
                sessao.gravar(bd.lancar, dia, m.ITEM_INVESTIMENTO, valor, motivo.strip(), aviso=f"{ui.reais(valor)} lançados.")
    ui.lancamentos_recentes(registros, {m.ITEM_INVESTIMENTO: "Investimento"}, chave="financas")
