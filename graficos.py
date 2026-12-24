"""Gráficos do site. Uma cor por série, linhas finas e a meta sempre como referência tracejada."""

from datetime import timedelta

import altair as alt
import pandas as pd
import streamlit as st

import metas as m
import ui

COR = "#0F766E"  # série única
REFERENCIA = "#6F7C7A"  # metas e ritmo esperado
GRADE = "#E4E1D8"
TEXTO = "#5F6F6D"
TINTA = "#1C2B2A"
FUNDO = "#F6F5F1"
# Séries categóricas, em ordem fixa (validada para daltonismo).
SERIES = ["#257de0", "#f47230", "#00b894"]
ESTADOS = {"Cumprido": COR, "Não cumprido": "#E9A86B", "Sem registro": "#E6E3DA"}
FONTE = "'Source Sans', 'Source Sans Pro', -apple-system, 'Segoe UI', sans-serif"


def _mostrar(grafico):
    grafico = (
        grafico.configure(background="transparent", font=FONTE)
        .configure_view(stroke=None)
        .configure_axis(
            gridColor=GRADE, domainColor=GRADE, tickColor=GRADE, labelColor=TEXTO, titleColor=TEXTO,
            labelFontSize=11, titleFontSize=11, titleFontWeight="normal",
        )
        .configure_legend(labelColor=TINTA, title=None, orient="top", symbolType="circle", labelFontSize=12)
    )
    st.altair_chart(grafico, use_container_width=True, theme=None)


def _eixo_reais():
    expressao = (
        "datum.value >= 1000000 ? 'R$ ' + replace(format(datum.value / 1000000, '.1~f'), '.', ',') + ' mi' : "
        "datum.value >= 1000 ? 'R$ ' + format(datum.value / 1000, '.0f') + ' mil' : 'R$ ' + format(datum.value, '.0f')"
    )
    return alt.Axis(title=None, labelExpr=expressao, tickCount=4)


def _regra_de_meta(valor, rotulo):
    """Linha tracejada de referência, com o nome escrito sobre ela."""
    dados = pd.DataFrame({"Valor": [valor], "Rotulo": [rotulo]})
    regra = alt.Chart(dados).mark_rule(color=REFERENCIA, strokeWidth=1.5, strokeDash=[5, 4]).encode(y="Valor:Q")
    texto = (
        alt.Chart(dados)
        .mark_text(align="right", baseline="bottom", dy=-4, color=TEXTO, fontSize=11)
        .encode(x=alt.value("width"), y="Valor:Q", text="Rotulo:N")
    )
    return regra + texto


def linha_com_meta(pontos, meta, nome, formato):
    """Uma medida ao longo do tempo (peso, gordura), com a meta como referência."""
    dados = pd.DataFrame(
        {
            "Data": pd.to_datetime([dia for dia, _ in pontos]),
            "Valor": [valor for _, valor in pontos],
            "Dia": [ui.data_curta(dia) for dia, _ in pontos],
            "Texto": [formato(valor) for _, valor in pontos],
        }
    )
    valores = list(dados["Valor"]) + [meta]
    folga = max((max(valores) - min(valores)) * 0.12, 1)
    base = alt.Chart(dados).encode(
        x=alt.X("Data:T", axis=alt.Axis(format="%d/%m", title=None, grid=False, tickCount=5)),
        y=alt.Y("Valor:Q", scale=alt.Scale(domain=[min(valores) - folga, max(valores) + folga]), axis=alt.Axis(title=None, tickCount=5)),
    )
    linha = base.mark_line(color=COR, strokeWidth=2)
    marcas = base.mark_point(color=COR, filled=True, size=64, opacity=1, stroke=FUNDO, strokeWidth=2).encode(
        tooltip=[alt.Tooltip("Dia:N", title="Dia"), alt.Tooltip("Texto:N", title=nome)]
    )
    _mostrar((linha + marcas + _regra_de_meta(meta, f"Meta: {formato(meta)}")).properties(height=220))


def linha_com_ritmo(historico, meta, nome):
    """Valor acumulado (patrimônio) contra a linha reta que leva do início até a meta em 31/12."""
    dados = pd.DataFrame(
        {
            "Data": pd.to_datetime([dia for dia, _ in historico]),
            "Valor": [valor for _, valor in historico],
            "Dia": [ui.data_curta(dia) for dia, _ in historico],
            "Texto": [ui.reais(valor) for _, valor in historico],
        }
    )
    inicio_dia, inicio_valor = historico[0]
    ritmo = pd.DataFrame({"Data": pd.to_datetime([inicio_dia, m.FIM]), "Valor": [inicio_valor, meta]})
    eixo_x = alt.X("Data:T", axis=alt.Axis(format="%d/%m", title=None, grid=False, tickCount=5))
    eixo_y = alt.Y("Valor:Q", axis=_eixo_reais(), scale=alt.Scale(zero=False, nice=True))
    referencia = alt.Chart(ritmo).mark_line(color=REFERENCIA, strokeWidth=1.5, strokeDash=[5, 4]).encode(x=eixo_x, y=eixo_y)
    rotulo = (
        alt.Chart(ritmo.tail(1).assign(Rotulo=f"Meta: {ui.reais_curto(meta)}"))
        .mark_text(align="right", baseline="bottom", dx=-2, dy=-6, color=TEXTO, fontSize=11)
        .encode(x="Data:T", y="Valor:Q", text="Rotulo:N")
    )
    base = alt.Chart(dados).encode(x=eixo_x, y=eixo_y)
    linha = base.mark_line(color=COR, strokeWidth=2)
    marcas = base.mark_point(color=COR, filled=True, size=64, opacity=1, stroke=FUNDO, strokeWidth=2).encode(
        tooltip=[alt.Tooltip("Dia:N", title="Dia"), alt.Tooltip("Texto:N", title=nome)]
    )
    _mostrar((referencia + rotulo + linha + marcas).properties(height=240))


def barras_por_mes(valores, nome, meta_mensal=None, formato=ui.reais, em_reais=True, teto=None):
    """Um valor por mês, com a meta mensal como referência. `teto` fixa o alto do eixo."""
    dados = pd.DataFrame(
        {
            "Mês": m.MESES_CURTOS,
            "Valor": [valores[mes] for mes in range(1, 13)],
            "Texto": [formato(valores[mes]) for mes in range(1, 13)],
        }
    )
    escala = alt.Scale(domain=[0, teto]) if teto else alt.Undefined
    eixo = _eixo_reais() if em_reais else alt.Axis(title=None, tickCount=4)
    barras = (
        alt.Chart(dados)
        .mark_bar(color=COR, cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("Mês:N", sort=m.MESES_CURTOS, axis=alt.Axis(title=None, labelAngle=0, grid=False), scale=alt.Scale(paddingInner=0.3)),
            y=alt.Y("Valor:Q", axis=eixo, scale=escala),
            tooltip=[alt.Tooltip("Mês:N"), alt.Tooltip("Texto:N", title=nome)],
        )
    )
    grafico = barras
    if meta_mensal:
        rotulo = ui.reais_curto(meta_mensal) if em_reais else formato(meta_mensal)
        grafico = barras + _regra_de_meta(meta_mensal, f"Meta mensal: {rotulo}")
    _mostrar(grafico.properties(height=220))


def acumulado_com_ritmo(serie, meta, nome, formato, em_reais=False):
    """O total do ano crescendo dia a dia, contra a linha reta que leva de zero até a meta em 31/12.

    `serie` é [(dia, total até o dia)]. O eixo mostra sempre o ano inteiro, para o
    que falta ficar à vista.
    """
    ritmo = pd.DataFrame({"Data": pd.to_datetime([m.INICIO, m.FIM]), "Valor": [0.0, float(meta)]})
    alto = max(meta, serie[-1][1] if serie else 0) * 1.1
    meses = [alt.DateTime(year=m.ANO, month=mes, date=1) for mes in range(1, 13)]
    nomes = "['" + "','".join(m.MESES_CURTOS) + "'][month(datum.value)]"
    eixo_x = alt.X(
        "Data:T",
        scale=alt.Scale(domain=[alt.DateTime(year=m.ANO, month=1, date=1), alt.DateTime(year=m.ANO, month=12, date=31)]),
        axis=alt.Axis(title=None, grid=False, values=meses, labelExpr=nomes, labelAlign="left"),
    )
    eixo_y = alt.Y(
        "Valor:Q", scale=alt.Scale(domain=[0, alto]), axis=_eixo_reais() if em_reais else alt.Axis(title=None, tickCount=4)
    )
    referencia = alt.Chart(ritmo).mark_line(color=REFERENCIA, strokeWidth=1.5, strokeDash=[5, 4]).encode(x=eixo_x, y=eixo_y)
    rotulo = (
        alt.Chart(ritmo.tail(1).assign(Rotulo=f"Meta: {ui.reais_curto(meta) if em_reais else formato(meta)}"))
        .mark_text(align="right", baseline="bottom", dx=-2, dy=-6, color=TEXTO, fontSize=11)
        .encode(x=eixo_x, y=eixo_y, text="Rotulo:N")
    )
    camadas = referencia + rotulo
    if serie:
        dados = pd.DataFrame(
            {
                "Data": pd.to_datetime([dia for dia, _ in serie]),
                "Valor": [total for _, total in serie],
                "Dia": [ui.data_curta(dia) for dia, _ in serie],
                "Texto": [formato(total) for _, total in serie],
                "Esperado": [formato(m.esperado(meta, dia)) for dia, _ in serie],
            }
        )
        base = alt.Chart(dados).encode(x=eixo_x, y=eixo_y)
        linha = base.mark_line(color=COR, strokeWidth=2)
        # Pontos invisíveis, um por dia, só para o toque mostrar o valor do dia.
        toque = base.mark_point(opacity=0, size=140).encode(
            tooltip=[alt.Tooltip("Dia:N"), alt.Tooltip("Texto:N", title=nome), alt.Tooltip("Esperado:N", title="Esperado")]
        )
        ponta = alt.Chart(dados.tail(1)).mark_point(color=COR, filled=True, size=64, opacity=1, stroke=FUNDO, strokeWidth=2).encode(x=eixo_x, y=eixo_y)
        camadas = camadas + linha + ponta + toque
    _mostrar(camadas.properties(height=220))


def barras_empilhadas_por_mes(meses, fontes):
    """Reais por mês, empilhados por origem. A cor acompanha a origem, sempre na mesma ordem."""
    linhas = [
        {"Mês": m.MESES_CURTOS[mes - 1], "Origem": fonte, "Ordem": posicao, "Valor": meses[mes][fonte], "Texto": ui.reais(meses[mes][fonte])}
        for mes in range(1, 13)
        for posicao, fonte in enumerate(fontes)
    ]
    grafico = (
        alt.Chart(pd.DataFrame(linhas))
        .mark_bar(stroke=FUNDO, strokeWidth=1.5)
        .encode(
            x=alt.X("Mês:N", sort=m.MESES_CURTOS, axis=alt.Axis(title=None, labelAngle=0, grid=False), scale=alt.Scale(paddingInner=0.3)),
            y=alt.Y("Valor:Q", axis=_eixo_reais()),
            color=alt.Color("Origem:N", scale=alt.Scale(domain=fontes, range=SERIES[: len(fontes)])),
            order=alt.Order("Ordem:Q"),
            tooltip=[alt.Tooltip("Mês:N"), alt.Tooltip("Origem:N"), alt.Tooltip("Texto:N", title="Economizado")],
        )
    )
    _mostrar(grafico.properties(height=240))


def barras_horizontais(valores, formato):
    """Poucas categorias comparadas entre si, com o valor escrito ao lado de cada barra."""
    dados = pd.DataFrame({"Nome": list(valores), "Valor": list(valores.values()), "Texto": [formato(v) for v in valores.values()]})
    base = alt.Chart(dados).encode(
        y=alt.Y("Nome:N", sort=list(valores), axis=alt.Axis(title=None, grid=False, ticks=False, labelColor=TINTA, labelFontSize=12)),
        x=alt.X("Valor:Q", axis=None, scale=alt.Scale(domain=[0, max(max(valores.values()), 1) * 1.18])),
    )
    barras = base.mark_bar(color=COR, cornerRadiusTopRight=4, cornerRadiusBottomRight=4, height=16).encode(
        tooltip=[alt.Tooltip("Nome:N", title="Tipo"), alt.Tooltip("Texto:N", title="Total")]
    )
    rotulos = base.mark_text(align="left", dx=6, color=TINTA, fontSize=12).encode(text="Texto:N")
    _mostrar((barras + rotulos).properties(height=30 * len(valores) + 10))


def calendario(situacoes, ate):
    """O ano em quadradinhos, um por dia, em duas faixas de seis meses.

    `situacoes` é {dia: (valor, obs)} de um hábito; `ate` é o último dia que já passou.
    """
    deslocamento = m.INICIO.weekday()
    linhas, dia = [], m.INICIO
    while dia <= m.FIM:
        if dia in situacoes:
            estado = "Cumprido" if situacoes[dia][0] >= 1 else "Não cumprido"
        else:
            estado = "Sem registro"
        linhas.append(
            {
                "Semana": ((dia - m.INICIO).days + deslocamento) // 7,
                "DiaDaSemana": dia.weekday(),
                "Estado": estado,
                "Dia": ui.data_curta(dia),
                "Situação": estado if dia <= ate else "Ainda não chegou",
                "Semestre": 1 if dia.month <= 6 else 2,
                "Mes": dia.month,
                "PrimeiroDoMes": dia.day == 1,
            }
        )
        dia += timedelta(days=1)
    dados = pd.DataFrame(linhas)

    def faixa(semestre):
        parte = dados[dados["Semestre"] == semestre]
        inicios = parte[parte["PrimeiroDoMes"]]
        nomes = "{" + ",".join(f"{int(l.Semana)}:'{m.MESES_CURTOS[l.Mes - 1]}'" for l in inicios.itertuples()) + "}"
        return (
            alt.Chart(parte)
            .mark_rect(cornerRadius=2, stroke=FUNDO, strokeWidth=1.5)
            .encode(
                x=alt.X(
                    "Semana:O",
                    axis=alt.Axis(
                        title=None, orient="top", domain=False, ticks=False, labelAngle=0, labelAlign="left",
                        values=[int(v) for v in inicios["Semana"]], labelExpr=f"{nomes}[datum.value]",
                    ),
                ),
                y=alt.Y(
                    "DiaDaSemana:O",
                    axis=alt.Axis(title=None, domain=False, ticks=False, labelExpr="['S','T','Q','Q','S','S','D'][datum.value]"),
                ),
                color=alt.Color("Estado:N", scale=alt.Scale(domain=list(ESTADOS), range=list(ESTADOS.values()))),
                tooltip=[alt.Tooltip("Dia:N"), alt.Tooltip("Situação:N")],
            )
            .properties(height=112)
        )

    _mostrar(alt.vconcat(faixa(1), faixa(2), spacing=14).resolve_scale(x="independent"))
