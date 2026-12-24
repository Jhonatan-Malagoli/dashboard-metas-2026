"""Site de metas 2027. Cada aba fica em um arquivo da pasta `telas`."""

import hmac

import streamlit as st

import sessao
import ui
from telas import autocontrole, cronograma, diario, dieta, empresa, estudo, evolucao, financas, hoje, painel, saude

st.set_page_config(page_title="Metas 2027", page_icon="🎯", layout="centered", initial_sidebar_state="collapsed")
ui.html(ui.ESTILO)


def pedir_senha():
    """Só pede senha se houver uma `senha` nos segredos do Streamlit."""
    senha = sessao.segredo("senha")
    if not senha or st.session_state.get("liberado"):
        return
    ui.titulo("Metas 2027")
    digitada = st.text_input("Senha", type="password")
    if digitada and hmac.compare_digest(digitada.encode(), str(senha).encode()):
        st.session_state["liberado"] = True
        st.rerun()
    if digitada:
        st.error("Senha incorreta.")
    st.stop()


pedir_senha()

try:
    dados = sessao.carregar()
except Exception as erro:
    st.error(f"Não consegui abrir a planilha do Google. Detalhe: {erro}")
    st.stop()

if "aviso" in st.session_state:
    st.toast(st.session_state.pop("aviso"))

ABAS = {
    "Hoje": hoje,
    "Painel": painel,
    "Gráficos": evolucao,
    "Autocontrole": autocontrole,
    "Finanças": financas,
    "Saúde": saude,
    "Dieta": dieta,
    "Estudo": estudo,
    dados["config"]["nome_empresa"]: empresa,
    "Cronograma": cronograma,
    "Diário": diario,
}
for aba, tela in zip(st.tabs(list(ABAS), key="abas"), ABAS.values()):
    with aba:
        tela.mostrar(dados)
