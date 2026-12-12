"""Site de metas 2027: tela Hoje para registrar o dia e painel de progresso."""

import hmac
import json
import os
from datetime import timedelta
from html import escape

import streamlit as st

import dados as bd
import metas as m

st.set_page_config(page_title="Metas 2027", page_icon="🎯", layout="centered", initial_sidebar_state="collapsed")

PLANILHA_PADRAO = "Banco de Dados - Metas 2026"
DIAS_DA_SEMANA = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado", "Domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]

ESTILO = """
<style>
.block-container { padding-top: 2.6rem; padding-bottom: 4rem; max-width: 720px; }
.titulo { font-size: 1.7rem; font-weight: 700; line-height: 1.2; margin: 0; }
.subtitulo { color: #5F6F6D; margin: .1rem 0 1rem; }
.fichas { display: flex; flex-wrap: wrap; gap: .4rem; margin: 0 0 1rem; }
.ficha { background: #FFFFFF; border: 1px solid #E4E1D8; border-radius: 999px; padding: .25rem .7rem; font-size: .85rem; color: #5F6F6D; }
.ficha b { color: #1C2B2A; }
.ficha.acesa { border-color: #0F766E; background: #E7F3F1; }
.area { font-size: .8rem; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: #5F6F6D; margin: 1.2rem 0 .4rem; }
.cartao { background: #FFFFFF; border: 1px solid #E4E1D8; border-radius: 14px; padding: .85rem 1rem; margin-bottom: .6rem; }
.cartao .topo { display: flex; justify-content: space-between; align-items: baseline; gap: .75rem; }
.cartao .nome { font-weight: 600; }
.cartao .valor { font-weight: 700; font-size: 1.15rem; white-space: nowrap; }
.cartao .valor small { font-weight: 400; font-size: .8rem; color: #5F6F6D; }
.barra { position: relative; height: 10px; border-radius: 999px; background: #ECEAE3; margin: .55rem 0 .45rem; }
.barra .feito { height: 100%; border-radius: 999px; background: #0F766E; }
.barra .feito.falta { background: #B45309; }
.barra .esperado { position: absolute; top: -4px; width: 2px; height: 18px; background: #1C2B2A; border-radius: 2px; }
.cartao .nota { font-size: .85rem; color: #5F6F6D; }
.cartao .nota.bom { color: #0F766E; }
.cartao .nota.atrasado { color: #B45309; }
</style>
"""


# --------------------------------------------------------------------------
# Formatação
# --------------------------------------------------------------------------
def numero(valor, casas=0):
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def reais(valor):
    return f"R$ {numero(valor)}"


def horas(valor):
    return f"{numero(valor, 0 if float(valor).is_integer() else 1)} h"


def plural(quantidade, singular, plural_):
    return f"{numero(quantidade)} {singular if quantidade == 1 else plural_}"


def data_por_extenso(dia):
    return f"{DIAS_DA_SEMANA[dia.weekday()]}, {dia.day} de {MESES[dia.month - 1]} de {dia.year}"


def hora_curta(texto):
    """'23:00' vira '23h' e '06:30' vira '6h30'."""
    partes = str(texto).split(":")
    try:
        hora, minuto = int(partes[0]), int(partes[1]) if len(partes) > 1 else 0
    except ValueError:
        return str(texto)
    return f"{hora}h{minuto:02d}" if minuto else f"{hora}h"


# --------------------------------------------------------------------------
# Dados
# --------------------------------------------------------------------------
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
    planilha = conectar()
    return bd.carregar_registros(planilha), bd.carregar_config(planilha)


def gravar(funcao, *argumentos):
    """Grava na planilha e descarta a cópia em memória, para a tela mostrar o dado novo."""
    try:
        funcao(conectar(), *argumentos)
    except Exception as erro:
        st.error(f"Não consegui salvar. Tente de novo em instantes. Detalhe: {erro}")
        st.stop()
    carregar.clear()


def pedir_senha():
    """Só pede senha se houver uma `senha` nos segredos do Streamlit."""
    senha = segredo("senha")
    if not senha or st.session_state.get("liberado"):
        return
    st.markdown('<p class="titulo">Metas 2027</p>', unsafe_allow_html=True)
    digitada = st.text_input("Senha", type="password")
    if digitada and hmac.compare_digest(digitada, str(senha)):
        st.session_state["liberado"] = True
        st.rerun()
    if digitada:
        st.error("Senha incorreta.")
    st.stop()


# --------------------------------------------------------------------------
# Tela Hoje
# --------------------------------------------------------------------------
def fichas_de_sequencia(registros, dia):
    fichas = []
    for item in m.HABITOS:
        seguidos = m.sequencia(registros, item, dia)
        classe = "ficha acesa" if seguidos else "ficha"
        fichas.append(f'<span class="{classe}">{escape(item)} <b>{plural(seguidos, "dia", "dias")}</b></span>')
    st.markdown(f'<div class="fichas">{"".join(fichas)}</div>', unsafe_allow_html=True)


def tela_hoje(registros, config):
    agora = m.hoje()
    dia = st.date_input("Dia do registro", value=agora, max_value=agora, format="DD/MM/YYYY")
    st.markdown(
        f'<p class="titulo">{"Hoje" if dia == agora else "Registro de outro dia"}</p>'
        f'<p class="subtitulo">{data_por_extenso(dia)}</p>',
        unsafe_allow_html=True,
    )
    if dia.year != m.ANO:
        st.info(
            "As metas começam a contar em 1º de janeiro de 2027. "
            "O que você registrar antes disso serve de teste e não entra na conta."
        )

    st.caption("Sequência atual de cada hábito")
    fichas_de_sequencia(registros, dia)

    do_dia = registros[registros["Data"] == dia]
    salvo = {linha.Item: (linha.Valor, linha.Obs) for linha in do_dia.itertuples()}

    def valor_salvo(item):
        return salvo.get(item, (0.0, ""))[0]

    def texto_salvo(item):
        return salvo.get(item, (0.0, ""))[1]

    with st.form("registro_do_dia", border=False):
        marcas = {}
        rotulos = {
            "Sono": f"Dormi às {hora_curta(config['hora_dormir'])} e acordei às {hora_curta(config['hora_acordar'])}",
            "Tela": f"Fiquei dentro do limite de tela ({horas(config['limite_tela_horas'])} de lazer no celular)",
        }
        for tema, habitos in m.HABITOS_POR_TEMA.items():
            st.markdown(f'<p class="area">{tema}</p>', unsafe_allow_html=True)
            for item, texto in habitos.items():
                marcas[item] = st.toggle(rotulos.get(item, texto), value=valor_salvo(item) >= 1, key=f"{item}|{dia}")

        st.markdown('<p class="area">Estudo, terapia e medidas</p>', unsafe_allow_html=True)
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

            gravar(bd.salvar_dia, dia, itens)
            st.session_state["aviso"] = "Dia salvo."
            st.rerun()

    if salvo:
        st.caption("Este dia já tem registro. Salvar de novo corrige o que foi marcado, sem contar em dobro.")

    economia_do_dia(do_dia, config, dia)


def economia_do_dia(do_dia, config, dia):
    st.markdown('<p class="area">Dinheiro economizado no dia</p>', unsafe_allow_html=True)

    def marcado(item):
        linhas = do_dia[do_dia["Item"] == item]
        return not linhas.empty and linhas.iloc[-1]["Valor"] >= 1

    linhas = []
    if marcado("Sem iFood"):
        linhas.append(("Dia sem iFood", config["economia_ifood_dia"]))
    if marcado("Sem cigarro"):
        linhas.append(("Dia sem cigarro", config["economia_cigarro_dia"]))
    for lancamento in do_dia[do_dia["Item"] == m.ITEM_ECONOMIA].itertuples():
        linhas.append((lancamento.Obs or "Economia", lancamento.Valor))

    if linhas:
        itens = "".join(
            f'<div class="topo"><span>{escape(str(nome))}</span><span>{reais(valor)}</span></div>'
            for nome, valor in linhas
        )
        total = sum(valor for _, valor in linhas)
        st.markdown(
            f'<div class="cartao">{itens}<div class="topo" style="margin-top:.4rem">'
            f'<span class="nome">Total do dia</span><span class="valor">{reais(total)}</span></div></div>',
            unsafe_allow_html=True,
        )

    with st.form("economia", clear_on_submit=True, border=False):
        st.caption("Conseguiu um desconto, achou preço melhor ou desistiu de uma compra? Lance aqui.")
        coluna_valor, coluna_motivo = st.columns([1, 2])
        valor = coluna_valor.number_input("Valor (R$)", min_value=0.0, step=10.0, format="%.2f")
        motivo = coluna_motivo.text_input("Com o quê?", placeholder="Ex.: não comprei a calça")
        if st.form_submit_button("Lançar economia", use_container_width=True):
            if valor <= 0:
                st.warning("Informe o valor economizado.")
            else:
                gravar(bd.lancar, dia, m.ITEM_ECONOMIA, valor, motivo.strip())
                st.session_state["aviso"] = f"{reais(valor)} lançados na economia."
                st.rerun()


# --------------------------------------------------------------------------
# Painel
# --------------------------------------------------------------------------
def cartao(nome, valor, detalhe, fracao=None, esperado=None, nota="", tom="", falta=False):
    """Um cartão de meta: valor, barra de progresso e uma linha de situação."""
    barra = ""
    if fracao is not None:
        largura = min(max(fracao, 0.0), 1.0) * 100
        marca = ""
        if esperado is not None and 0 < esperado < 1:
            marca = f'<div class="esperado" style="left:{esperado * 100:.1f}%" title="Esperado para hoje"></div>'
        classe = "feito falta" if falta else "feito"
        barra = f'<div class="barra"><div class="{classe}" style="width:{largura:.1f}%"></div>{marca}</div>'
    st.markdown(
        f'<div class="cartao"><div class="topo"><span class="nome">{escape(nome)}</span>'
        f'<span class="valor">{escape(valor)} <small>{escape(detalhe)}</small></span></div>'
        f'{barra}<div class="nota {tom}">{escape(nota)}</div></div>',
        unsafe_allow_html=True,
    )


def cartao_de_meta(nome, feito, meta, dia, formato, unidade):
    """Meta que soma ao longo do ano, comparada com o ritmo esperado para a data."""
    if meta <= 0:
        return
    previsto = m.esperado(meta, dia)
    if feito >= meta:
        nota, tom = "Meta batida.", "bom"
    elif m.dias_decorridos(dia) == 0:
        nota, tom = "Começa a contar em 1º de janeiro.", ""
    elif feito >= previsto:
        nota, tom = f"No ritmo. O esperado para hoje é {formato(previsto)}.", "bom"
    else:
        nota, tom = f"Atrasado em {formato(previsto - feito)}. O esperado para hoje é {formato(previsto)}.", "atrasado"
    cartao(nome, formato(feito), f"de {formato(meta)}{unidade}", feito / meta, previsto / meta, nota, tom)


def cartao_de_habito(nome, registros, item, dia):
    """Hábito de todo dia: dias cumpridos sobre os dias do ano que já passaram."""
    # Enquanto o dia de hoje não foi marcado, a conta vai só até ontem.
    passados = m.dias_decorridos(dia if dia in m.por_dia(registros, item) else dia - timedelta(days=1))
    cumpridos = m.dias_cumpridos(registros, item)
    seguidos = m.sequencia(registros, item, dia)
    if passados == 0:
        nota = "Começa a contar em 1º de janeiro." if dia < m.INICIO else "Marque o primeiro dia na tela Hoje."
        cartao(nome, "0", "dias", 0.0, nota=nota)
        return
    perdidos = passados - cumpridos
    nota = f"Sequência atual: {plural(seguidos, 'dia', 'dias')}."
    if perdidos:
        nota += f" {plural(perdidos, 'dia', 'dias')} sem cumprir ou sem registro."
    cartao(nome, numero(cumpridos), f"de {plural(passados, 'dia', 'dias')}", cumpridos / passados, nota=nota,
           tom="bom" if not perdidos else "")


def cartao_de_medida(nome, registros, item, meta, unidade, casas=1):
    """Peso e gordura: a barra mostra o que ainda falta e diminui a cada medida."""
    medida = m.medidas(registros, item)
    if medida is None:
        cartao(nome, "sem medida", "", nota=f"Meta: {numero(meta, casas)}{unidade}. Lance a primeira medida de 2027 na tela Hoje.")
        return
    falta = max(medida["atual"] - meta, 0.0)
    if falta == 0:
        nota, tom = "Meta batida.", "bom"
    else:
        perdido = medida["inicio"] - medida["atual"]
        nota = f"Começou em {numero(medida['inicio'], casas)}{unidade}, meta de {numero(meta, casas)}{unidade}."
        if perdido > 0:
            nota += f" Já baixou {numero(perdido, casas)}{unidade}."
        tom = ""
    cartao(nome, f"{numero(medida['atual'], casas)}{unidade}", f"faltam {numero(falta, casas)}{unidade}",
           m.falta_perder(medida, meta), nota=nota, tom=tom, falta=True)


def painel(registros, config):
    dia = m.hoje()
    ano = m.do_ano(registros)
    if dia < m.INICIO:
        st.info(
            f"As metas começam a contar em 1º de janeiro de 2027. Faltam {plural((m.INICIO - dia).days, 'dia', 'dias')}."
        )
    else:
        st.caption(
            f"Dia {m.dias_decorridos(dia)} de {m.DIAS_NO_ANO}. "
            "O traço escuro em cada barra mostra onde você deveria estar hoje."
        )

    st.markdown('<p class="area">Autocontrole</p>', unsafe_allow_html=True)
    partes = m.economia(ano, config)
    economizado = sum(partes.values())
    detalhe = " · ".join(f"{nome}: {reais(valor)}" for nome, valor in partes.items())
    cartao("Dinheiro economizado", reais(economizado), "no ano", nota=detalhe)
    cartao_de_habito("Dias sem iFood", ano, "Sem iFood", dia)
    cartao_de_habito("Dias sem cigarro", ano, "Sem cigarro", dia)
    cartao_de_habito(f"Tela dentro do limite de {horas(config['limite_tela_horas'])}", ano, "Tela", dia)

    st.markdown('<p class="area">Saúde</p>', unsafe_allow_html=True)
    cartao_de_meta("Treino", m.dias_cumpridos(ano, "Treino"), config["meta_treino"], dia, numero, " dias")
    cartao_de_habito("Dieta", ano, "Dieta", dia)
    cartao_de_habito("Sono no horário", ano, "Sono", dia)
    cartao_de_medida("Peso", ano, m.ITEM_PESO, config["peso_meta"], " kg")
    cartao_de_medida("Gordura corporal", ano, m.ITEM_GORDURA, config["gordura_meta"], "%")

    st.markdown('<p class="area">Mente</p>', unsafe_allow_html=True)
    for tipo, chave in zip(m.TIPOS_DE_TERAPIA, ["meta_psicanalise", "meta_tcc"]):
        cartao_de_meta(f"Terapia: {tipo}", m.dias_cumpridos(ano, m.item_terapia(tipo)), config[chave], dia, numero, " sessões")

    st.markdown('<p class="area">Estudo</p>', unsafe_allow_html=True)
    por_tipo = m.horas_de_estudo(ano)
    cartao_de_meta("Horas de estudo", sum(por_tipo.values()), config["meta_estudo_horas"], dia, horas, "")
    estudados = [f"{tipo}: {horas(valor)}" for tipo, valor in por_tipo.items() if valor > 0]
    if estudados:
        st.caption(" · ".join(estudados))
    cartao_de_meta("Livros concluídos", m.dias_cumpridos(ano, m.ITEM_LIVRO), config["meta_livros"], dia, numero, " livros")


# --------------------------------------------------------------------------
# Página
# --------------------------------------------------------------------------
st.markdown(ESTILO, unsafe_allow_html=True)
pedir_senha()

try:
    registros, config = carregar()
except Exception as erro:
    st.error(f"Não consegui abrir a planilha do Google. Detalhe: {erro}")
    st.stop()

if "aviso" in st.session_state:
    st.toast(st.session_state.pop("aviso"))

aba_hoje, aba_painel = st.tabs(["Hoje", "Painel"])
with aba_hoje:
    tela_hoje(registros, config)
with aba_painel:
    painel(registros, config)
