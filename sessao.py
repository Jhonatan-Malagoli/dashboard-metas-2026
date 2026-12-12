"""Ligação do site com os dados: conexão, leitura em memória e gravação."""

import json
import os

import streamlit as st

import dados as bd
import padroes

PLANILHA_PADRAO = "Banco de Dados - Metas 2026"


def segredo(chave, padrao=None):
    try:
        return st.secrets[chave]
    except Exception:
        return padrao


@st.cache_resource(show_spinner=False)
def conectar():
    pasta = os.environ.get("METAS_PASTA_LOCAL")
    if pasta:
        return bd.PastaLocal(pasta)

    import gspread

    conta = st.secrets["gcp_service_account"]
    credenciais = json.loads(conta["json_key"]) if "json_key" in conta else dict(conta)
    cliente = gspread.service_account_from_dict(credenciais)
    return bd.PlanilhaGoogle(cliente.open(segredo("planilha", PLANILHA_PADRAO)))


@st.cache_data(ttl=300, show_spinner="Carregando seus dados...")
def carregar():
    return bd.carregar_tudo(conectar(), padroes.TABELAS)


def gravar(funcao, *argumentos, aviso=None):
    """Grava na planilha, descarta a cópia em memória e recarrega a tela com o dado novo."""
    try:
        funcao(conectar(), *argumentos)
    except Exception as erro:
        st.error(f"Não consegui salvar. Tente de novo em instantes. Detalhe: {erro}")
        st.stop()
    carregar.clear()
    if aviso:
        st.session_state["aviso"] = aviso
    st.rerun()
