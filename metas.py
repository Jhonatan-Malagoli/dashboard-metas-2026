"""Contas das metas de 2027: totais, ritmo esperado e sequências."""

from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

ANO = 2027
INICIO = date(ANO, 1, 1)
FIM = date(ANO, 12, 31)
DIAS_NO_ANO = (FIM - INICIO).days + 1

# Marcas de um toque da tela Hoje, por tema: item gravado na planilha e texto na tela.
HABITOS_POR_TEMA = {
    "Saúde": {
        "Treino": "Treinei",
        "Dieta": "Segui a dieta",
        "Sono": "Dormi e acordei no horário",
    },
    "Autocontrole": {
        "Sem iFood": "Não pedi iFood",
        "Sem cigarro": "Não fumei",
        "Tela": "Fiquei dentro do limite de tela",
    },
}
HABITOS = {item: texto for tema in HABITOS_POR_TEMA.values() for item, texto in tema.items()}
TIPOS_DE_ESTUDO = ["Livros", "Cursos", "Inglês", "Audiobooks", "Palestras"]
TIPOS_DE_TERAPIA = ["Psicanálise", "TCC"]

ITEM_PESO = "Peso (kg)"
ITEM_GORDURA = "Gordura (%)"
ITEM_FRASE = "Frase do dia"
ITEM_LIVRO = "Livro concluído"
ITEM_ECONOMIA = "Economia"
ITEM_PATRIMONIO = "Patrimônio"
ITEM_INVESTIMENTO = "Investimento na empresa"
ITEM_FATURAMENTO = "Faturamento"
GASTOS = {"Compras": "Gasto: Compras", "Farmácia": "Gasto: Farmácia"}

FONTES_DE_ECONOMIA = ["iFood", "Cigarro", "Descontos e compras evitadas"]
MESES_CURTOS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

ESPERANDO, COMPRADO, DESISTIU = "Esperando", "Comprado", "Desistiu"


def item_estudo(tipo):
    return f"Estudo: {tipo}"


def item_terapia(tipo):
    return f"Terapia: {tipo}"


def hoje():
    """A data de hoje no Brasil. O servidor do site roda em outro fuso."""
    return datetime.now(ZoneInfo("America/Sao_Paulo")).date()


def agora():
    """Hora atual no Brasil, como 'HH:MM'."""
    return datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%H:%M")


def dias_decorridos(dia):
    """Quantos dias de 2027 já passaram até `dia`, contando o próprio dia."""
    return min(max((dia - INICIO).days + 1, 0), DIAS_NO_ANO)


def do_ano(registros):
    """Só os registros de 2027. Lançamentos de teste feitos antes não contam."""
    if registros.empty:
        return registros
    return registros[(registros["Data"] >= INICIO) & (registros["Data"] <= FIM)]


def por_dia(registros, item):
    """{dia: (valor, obs)} de um item. Se houver linha repetida, vale a última."""
    linhas = registros[registros["Item"] == item]
    return {l.Data: (l.Valor, l.Obs) for l in linhas.itertuples()}


def dias_cumpridos(registros, item):
    return sum(1 for valor, _ in por_dia(registros, item).values() if valor >= 1)


def dias_registrados(registros, item):
    return len(por_dia(registros, item))


def total(registros, item):
    """Soma de um item que só tem um valor por dia (horas de estudo, sessões)."""
    return sum(valor for valor, _ in por_dia(registros, item).values())


def total_lancado(registros, item):
    """Soma de lançamentos avulsos, que podem se repetir no mesmo dia."""
    return float(registros.loc[registros["Item"] == item, "Valor"].sum())


def sequencia(registros, item, dia):
    """Dias seguidos cumpridos até `dia`. Se `dia` ainda não foi marcado, conta até a véspera."""
    marcados = por_dia(registros, item)
    cumpridos = {d for d, (valor, _) in marcados.items() if valor >= 1}
    cursor = dia if dia in marcados else dia - timedelta(days=1)
    seguidos = 0
    while cursor in cumpridos:
        seguidos += 1
        cursor -= timedelta(days=1)
    return seguidos


def esperado(meta, dia):
    """Quanto da meta anual deveria estar feito até `dia`, em ritmo constante."""
    return meta * dias_decorridos(dia) / DIAS_NO_ANO


def horas_de_estudo(registros):
    return {tipo: total(registros, item_estudo(tipo)) for tipo in TIPOS_DE_ESTUDO}


def desejos_resolvidos(desejos, ano=ANO):
    """Itens da lista de desejos comprados ou abandonados no ano, com o que cada um economizou."""
    resolvidos = []
    for d in desejos.itertuples(index=False):
        dia = d[5]
        if d[4] not in (COMPRADO, DESISTIU) or dia is None or dia.year != ano:
            continue
        cheio, pago = float(d[3]), float(d[6]) if d[4] == COMPRADO else 0.0
        resolvidos.append(
            {"Data": dia, "Item": d[2], "Situação": d[4], "Preço cheio": cheio, "Pago": pago, "Economia": max(cheio - pago, 0.0)}
        )
    return resolvidos


def economia_por_mes(registros, config, desejos=None):
    """{mês: {fonte: reais}} do dinheiro economizado, para os 12 meses."""
    meses = {mes: dict.fromkeys(FONTES_DE_ECONOMIA, 0.0) for mes in range(1, 13)}
    for item, fonte, chave in (("Sem iFood", "iFood", "economia_ifood_dia"), ("Sem cigarro", "Cigarro", "economia_cigarro_dia")):
        for dia, (valor, _) in por_dia(registros, item).items():
            if valor >= 1:
                meses[dia.month][fonte] += config[chave]
    for linha in registros[registros["Item"] == ITEM_ECONOMIA].itertuples():
        meses[linha.Data.month]["Descontos e compras evitadas"] += linha.Valor
    if desejos is not None:
        for resolvido in desejos_resolvidos(desejos):
            meses[resolvido["Data"].month]["Descontos e compras evitadas"] += resolvido["Economia"]
    return meses


def economia(registros, config, desejos=None):
    """Dinheiro economizado no ano, separado por origem."""
    meses = economia_por_mes(registros, config, desejos)
    return {fonte: sum(mes[fonte] for mes in meses.values()) for fonte in FONTES_DE_ECONOMIA}


def gasto_no_mes(registros, desejos, categoria, ano, mes):
    """Gasto do mês em uma categoria. Compras da lista de desejos entram em Compras."""
    linhas = registros[registros["Item"] == GASTOS[categoria]]
    total_ = sum(l.Valor for l in linhas.itertuples() if l.Data.year == ano and l.Data.month == mes)
    if categoria == "Compras" and desejos is not None:
        total_ += sum(r["Pago"] for r in desejos_resolvidos(desejos, ano) if r["Data"].month == mes)
    return total_


def patrimonio(registros):
    """Primeiro e último valor informado de patrimônio, em qualquer data, ou None."""
    marcados = {d: valor for d, (valor, _) in por_dia(registros, ITEM_PATRIMONIO).items() if valor > 0}
    if not marcados:
        return None
    dias = sorted(marcados)
    return {
        "inicio": marcados[dias[0]],
        "dia_inicio": dias[0],
        "atual": marcados[dias[-1]],
        "dia": dias[-1],
        "historico": [(d, marcados[d]) for d in dias],
    }


def patrimonio_esperado(situacao, meta, dia):
    """Onde o patrimônio deveria estar em `dia`, em linha reta do primeiro valor até a meta em 31/12."""
    prazo = (FIM - situacao["dia_inicio"]).days
    if prazo <= 0:
        return meta
    passado = min(max((dia - situacao["dia_inicio"]).days, 0), prazo)
    return situacao["inicio"] + (meta - situacao["inicio"]) * passado / prazo


def faturamento_por_mes(registros):
    """Faturamento informado em cada mês de 2027 (0 onde ainda não há valor)."""
    meses = dict.fromkeys(range(1, 13), 0.0)
    for dia, (valor, _) in por_dia(registros, ITEM_FATURAMENTO).items():
        if dia.year == ANO:
            meses[dia.month] = valor
    return meses


def marcos_do_grupo(marcos, grupo):
    return marcos[marcos["Grupo"] == grupo]


def marcos_feitos(marcos, grupo):
    """(feitos, total) dos marcos de um grupo."""
    do_grupo = marcos_do_grupo(marcos, grupo)
    return int(do_grupo["Feito"].sum()), len(do_grupo)


def ultimos_dias(registros, item, dia, quantidade=7):
    """Situação do item em cada um dos últimos dias: True, False ou None (sem registro)."""
    marcados = por_dia(registros, item)
    situacoes = []
    for atras in range(quantidade - 1, -1, -1):
        d = dia - timedelta(days=atras)
        situacoes.append((d, marcados[d][0] >= 1 if d in marcados else None))
    return situacoes


def medidas(registros, item):
    """Primeira e última medida do ano (peso ou gordura), ou None se não há nenhuma."""
    marcados = {d: valor for d, (valor, _) in por_dia(registros, item).items() if valor > 0}
    if not marcados:
        return None
    dias = sorted(marcados)
    return {"inicio": marcados[dias[0]], "atual": marcados[dias[-1]], "dia": dias[-1]}


def falta_perder(medida, meta):
    """Fração do caminho que ainda falta, de 1 (no início) a 0 (meta batida)."""
    a_perder = medida["inicio"] - meta
    if a_perder <= 0:
        return 0.0
    return min(max((medida["atual"] - meta) / a_perder, 0.0), 1.0)


# --------------------------------------------------------------------------
# Evolução ao longo do ano e resumo de um mês
# --------------------------------------------------------------------------
def soma_por_dia(registros, itens):
    """{dia: soma} de itens que têm um valor por dia (treino, horas de estudo, sessões)."""
    soma = {}
    for item in itens:
        for dia, (valor, _) in por_dia(registros, item).items():
            if valor > 0:
                soma[dia] = soma.get(dia, 0.0) + valor
    return soma


def economia_por_dia(registros, config, desejos=None):
    """{dia: reais economizados}, somando iFood, cigarro, lançamentos e lista de desejos."""
    soma = {}
    for item, chave in (("Sem iFood", "economia_ifood_dia"), ("Sem cigarro", "economia_cigarro_dia")):
        for dia, (valor, _) in por_dia(registros, item).items():
            if valor >= 1:
                soma[dia] = soma.get(dia, 0.0) + config[chave]
    for linha in registros[registros["Item"] == ITEM_ECONOMIA].itertuples():
        soma[linha.Data] = soma.get(linha.Data, 0.0) + linha.Valor
    if desejos is not None:
        for resolvido in desejos_resolvidos(desejos):
            soma[resolvido["Data"]] = soma.get(resolvido["Data"], 0.0) + resolvido["Economia"]
    return soma


def acumulado(valores_por_dia, ate):
    """[(dia, total até o dia)] de 1º de janeiro até `ate`, um ponto por dia. Vazio antes de o ano começar."""
    serie, total_, dia = [], 0.0, INICIO
    fim = min(ate, FIM)
    while dia <= fim:
        total_ += valores_por_dia.get(dia, 0.0)
        serie.append((dia, total_))
        dia += timedelta(days=1)
    return serie


def cumpridos_por_mes(registros, item):
    """{mês: dias cumpridos} de um hábito em 2027."""
    meses = dict.fromkeys(range(1, 13), 0)
    for dia, (valor, _) in por_dia(registros, item).items():
        if dia.year == ANO and valor >= 1:
            meses[dia.month] += 1
    return meses


def resumo_do_mes(registros, config, desejos, ano, mes, ate):
    """O que foi feito em um mês e quanto dele já passou até `ate`."""
    total_de_dias = calendar.monthrange(ano, mes)[1]
    primeiro = date(ano, mes, 1)
    passados = min(max((ate - primeiro).days + 1, 0), total_de_dias)
    do_mes = registros[registros["Data"].map(lambda d: d.year == ano and d.month == mes)]
    economizado = sum(economia_por_mes(do_mes, config, desejos if ano == ANO else None)[mes].values())
    return {
        "dias": total_de_dias,
        "passados": passados,
        "habitos": {item: dias_cumpridos(do_mes, item) for item in HABITOS},
        "estudo": sum(horas_de_estudo(do_mes).values()),
        "terapia": sum(dias_cumpridos(do_mes, item_terapia(tipo)) for tipo in TIPOS_DE_TERAPIA),
        "livros": dias_cumpridos(do_mes, ITEM_LIVRO),
        "economia": economizado,
        "gastos": {categoria: gasto_no_mes(registros, desejos, categoria, ano, mes) for categoria in GASTOS},
    }


def previsto_no_mes(meta_anual, ano, mes):
    """A parte de uma meta anual que cabe em um mês, pelo número de dias dele."""
    return meta_anual * calendar.monthrange(ano, mes)[1] / DIAS_NO_ANO
