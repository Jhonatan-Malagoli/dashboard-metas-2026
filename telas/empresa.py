"""Aba Empresa: faturamento, time e veículo."""

import streamlit as st

import dados as bd
import graficos
import metas as m
import padroes
import sessao
import ui
from datetime import date


def cartao_de_time(marcos):
    treinados = int(marcos[(marcos["Grupo"] == padroes.GRUPO_TIME) & marcos["Marco"].str.endswith("treinado")]["Feito"].sum())
    contratados = int(marcos[(marcos["Grupo"] == padroes.GRUPO_TIME) & marcos["Marco"].str.endswith("contratado")]["Feito"].sum())
    total = padroes.TAMANHO_DO_TIME
    ui.cartao("Time treinado", ui.numero(treinados), f"de {total} profissionais", treinados / total,
              nota=f"{ui.plural(contratados, 'contratado', 'contratados')}, {ui.plural(treinados, 'treinado', 'treinados')}.",
              tom="bom" if treinados >= total else "")


def formulario_de_marcos(marcos, grupo, dia):
    """Etapas de uma meta como caixas de marcar."""
    do_grupo = m.marcos_do_grupo(marcos, grupo)
    with st.form(f"marcos|{grupo}", border=False):
        marcados = {
            indice: st.checkbox(linha["Marco"], value=bool(linha["Feito"]), key=f"marco|{grupo}|{indice}")
            for indice, linha in do_grupo.iterrows()
        }
        if st.form_submit_button("Salvar etapas", use_container_width=True):
            novo = marcos.copy()
            for indice, feito in marcados.items():
                if feito and not novo.at[indice, "Feito"]:
                    novo.at[indice, "Data"] = dia
                elif not feito:
                    novo.at[indice, "Data"] = None
                novo.at[indice, "Feito"] = feito
            sessao.gravar(bd.gravar_tabela, bd.ABA_MARCOS, novo, aviso="Etapas salvas.")


def mostrar(d):
    registros, config, marcos = d["registros"], d["config"], d[bd.ABA_MARCOS]
    dia = m.hoje()
    empresa = config["nome_empresa"]
    meta = config["meta_faturamento"]
    ui.titulo(empresa, "Faturamento, time e veículo")

    ui.tema("Faturamento")
    por_mes = m.faturamento_por_mes(registros)
    ui.cartao_de_meta("Faturamento", sum(por_mes.values()), meta, dia, ui.reais, "")
    graficos.barras_por_mes(por_mes, "Faturamento", meta / 12 if meta > 0 else None)
    with st.form("empresa|faturamento", border=False):
        coluna_mes, coluna_valor = st.columns(2)
        mes_padrao = dia.month if dia.year == m.ANO else 1
        mes = coluna_mes.selectbox("Mês", range(1, 13), index=mes_padrao - 1, format_func=lambda n: ui.MESES[n - 1].capitalize())
        valor = coluna_valor.number_input("Faturamento do mês (R$)", min_value=0.0, step=1000.0, format="%.2f")
        if st.form_submit_button("Salvar faturamento", type="primary", use_container_width=True):
            sessao.gravar(
                bd.salvar_dia, date(m.ANO, mes, 1), {m.ITEM_FATURAMENTO: (valor, "")},
                aviso=f"Faturamento de {ui.MESES[mes - 1]} salvo.",
            )
    st.caption("Informe o total do mês. Salvar de novo o mesmo mês corrige o valor.")

    ui.tema("Time")
    cartao_de_time(marcos)
    do_time = m.marcos_do_grupo(marcos, padroes.GRUPO_TIME)
    with st.form("empresa|time", border=False):
        campos = {}
        for numero in range(1, padroes.TAMANHO_DO_TIME + 1):
            contratado = do_time[do_time["Marco"] == f"Profissional {numero}: contratado"]
            treinado = do_time[do_time["Marco"] == f"Profissional {numero}: treinado"]
            if contratado.empty or treinado.empty:
                continue
            coluna_nome, coluna_contratado, coluna_treinado = st.columns([2, 1, 1], vertical_alignment="bottom")
            campos[numero] = (
                contratado.index[0],
                treinado.index[0],
                coluna_nome.text_input(f"Profissional {numero}", value=str(contratado.iloc[0]["Obs"]), placeholder="Nome ou função", key=f"time|nome|{numero}"),
                coluna_contratado.checkbox("Contratado", value=bool(contratado.iloc[0]["Feito"]), key=f"time|contratado|{numero}"),
                coluna_treinado.checkbox("Treinado", value=bool(treinado.iloc[0]["Feito"]), key=f"time|treinado|{numero}"),
            )
        if st.form_submit_button("Salvar time", use_container_width=True):
            novo = marcos.copy()
            for indice_contratado, indice_treinado, nome, contratado, treinado in campos.values():
                novo.at[indice_contratado, "Obs"] = nome.strip()
                for indice, feito in ((indice_contratado, contratado), (indice_treinado, treinado)):
                    if feito and not novo.at[indice, "Feito"]:
                        novo.at[indice, "Data"] = dia
                    elif not feito:
                        novo.at[indice, "Data"] = None
                    novo.at[indice, "Feito"] = feito
            sessao.gravar(bd.gravar_tabela, bd.ABA_MARCOS, novo, aviso="Time salvo.")

    ui.tema("Veículo")
    ui.cartao_de_marcos("Adquirir um veículo", marcos, padroes.GRUPO_VEICULO)
    formulario_de_marcos(marcos, padroes.GRUPO_VEICULO, dia)

    investido = m.total_lancado(m.do_ano(registros), m.ITEM_INVESTIMENTO)
    st.caption(f"Investimento na empresa neste ano: {ui.reais(investido)}. Os lançamentos ficam na aba Finanças.")
