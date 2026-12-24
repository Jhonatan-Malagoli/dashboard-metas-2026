"""Peças de tela usadas por todas as abas: formatação, cartões e estilo."""

from datetime import timedelta
from html import escape

import streamlit as st

import metas as m

DIAS_DA_SEMANA = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado", "Domingo"]
INICIAIS = ["S", "T", "Q", "Q", "S", "S", "D"]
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
.linha { display: flex; justify-content: space-between; gap: .75rem; padding: .3rem 0; border-top: 1px solid #F0EEE7; }
.linha:first-child { border-top: 0; }
.linha .apoio { color: #5F6F6D; font-size: .85rem; white-space: nowrap; }
.semana { display: grid; grid-template-columns: 1fr repeat(7, 1.45rem); gap: .3rem .25rem; align-items: center; }
.semana .cab { font-size: .7rem; color: #5F6F6D; text-align: center; }
.semana .ponto { width: 1.15rem; height: 1.15rem; border-radius: 50%; margin: 0 auto; background: #ECEAE3; }
.semana .ponto.sim { background: #0F766E; }
.semana .ponto.nao { background: #FFFFFF; border: 2px solid #B45309; }
.semana .rotulo { font-size: .9rem; }
.horario { display: grid; grid-template-columns: 6.2rem 1fr; gap: .75rem; padding: .45rem 0; border-top: 1px solid #F0EEE7; }
.horario:first-child { border-top: 0; }
.horario .hora { color: #5F6F6D; font-variant-numeric: tabular-nums; font-size: .9rem; }
.horario.agora { font-weight: 700; }
.horario.agora .hora { color: #0F766E; }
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


def reais_curto(valor):
    """R$ 83 mil, R$ 1,2 mi: para eixos e rótulos apertados."""
    if abs(valor) >= 1_000_000:
        return f"R$ {numero(valor / 1_000_000, 0 if valor % 1_000_000 == 0 else 1)} mi"
    if abs(valor) >= 1_000:
        return f"R$ {numero(valor / 1_000, 0 if valor % 1_000 == 0 else 1)} mil"
    return reais(valor)


def horas(valor):
    return f"{numero(valor, 0 if float(valor).is_integer() else 1)} h"


def plural(quantidade, singular, plural_):
    return f"{numero(quantidade)} {singular if quantidade == 1 else plural_}"


def data_curta(dia):
    return f"{dia.day:02d}/{dia.month:02d}"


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
# Peças
# --------------------------------------------------------------------------
def html(conteudo):
    st.markdown(conteudo, unsafe_allow_html=True)


def tema(nome):
    html(f'<p class="area">{escape(nome)}</p>')


def titulo(texto, subtitulo=""):
    html(f'<p class="titulo">{escape(texto)}</p><p class="subtitulo">{escape(subtitulo)}</p>')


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
    html(
        f'<div class="cartao"><div class="topo"><span class="nome">{escape(nome)}</span>'
        f'<span class="valor">{escape(valor)} <small>{escape(detalhe)}</small></span></div>'
        f'{barra}<div class="nota {tom}">{escape(nota)}</div></div>'
    )


def cartao_de_linhas(linhas, rodape=None):
    """Cartão com uma lista de (texto, apoio). `rodape` é um (texto, valor) em destaque."""
    corpo = "".join(
        f'<div class="linha"><span>{escape(str(texto))}</span><span class="apoio">{escape(str(apoio))}</span></div>'
        for texto, apoio in linhas
    )
    if rodape:
        corpo += (
            f'<div class="topo" style="margin-top:.4rem"><span class="nome">{escape(rodape[0])}</span>'
            f'<span class="valor">{escape(rodape[1])}</span></div>'
        )
    html(f'<div class="cartao">{corpo}</div>')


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


def cartao_de_marcos(nome, marcos, grupo):
    """Meta feita de etapas: quantas já foram concluídas e qual é a próxima."""
    feitos, total = m.marcos_feitos(marcos, grupo)
    if total == 0:
        return
    pendentes = m.marcos_do_grupo(marcos, grupo)
    pendentes = pendentes[~pendentes["Feito"]]
    nota = "Todas as etapas concluídas." if pendentes.empty else f"Próxima etapa: {pendentes.iloc[0]['Marco']}."
    cartao(nome, numero(feitos), f"de {plural(total, 'etapa', 'etapas')}", feitos / total, nota=nota,
           tom="bom" if pendentes.empty else "")


def semana(registros, itens, dia):
    """Grade dos últimos 7 dias: um ponto por hábito e por dia."""
    dias = [dia - timedelta(days=atras) for atras in range(6, -1, -1)]
    celulas = ['<span></span>'] + [f'<span class="cab">{INICIAIS[d.weekday()]}<br>{d.day}</span>' for d in dias]
    for item, rotulo in itens.items():
        celulas.append(f'<span class="rotulo">{escape(rotulo)}</span>')
        for d, situacao in m.ultimos_dias(registros, item, dia):
            classe, texto = {True: ("sim", "cumprido"), False: ("nao", "não cumprido"), None: ("", "sem registro")}[situacao]
            celulas.append(f'<span class="ponto {classe}" title="{data_curta(d)}: {texto}"></span>')
    html(f'<div class="cartao"><div class="semana">{"".join(celulas)}</div></div>')
    st.caption("Cheio: cumprido. Contorno: não cumprido. Cinza: sem registro.")


def lancamentos_recentes(registros, itens, quantidade=5, chave=""):
    """Lista os últimos lançamentos avulsos de alguns itens, com a opção de apagar um deles."""
    import dados as bd
    import sessao

    linhas = registros[registros["Item"].isin(itens)].sort_values(["Data", "Linha"], ascending=False).head(quantidade)
    if linhas.empty:
        return
    with st.expander("Últimos lançamentos"):
        opcoes = {
            f"{data_curta(l.Data)} · {itens[l.Item]} · {reais(l.Valor)}" + (f" · {l.Obs}" if l.Obs else ""): l
            for l in linhas.itertuples()
        }
        escolhido = st.radio("Lançamentos", list(opcoes), label_visibility="collapsed", key=f"recentes|{chave}")
        if st.button("Apagar o lançamento selecionado", key=f"apagar|{chave}"):
            l = opcoes[escolhido]
            sessao.gravar(bd.apagar_lancamento, int(l.Linha), l.Data, l.Item, float(l.Valor), aviso="Lançamento apagado.")
