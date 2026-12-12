"""Contas das metas de 2027: totais, ritmo esperado e sequências."""

from __future__ import annotations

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


def item_estudo(tipo):
    return f"Estudo: {tipo}"


def item_terapia(tipo):
    return f"Terapia: {tipo}"


def hoje():
    """A data de hoje no Brasil. O servidor do site roda em outro fuso."""
    return datetime.now(ZoneInfo("America/Sao_Paulo")).date()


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


def economia(registros, config):
    """Dinheiro economizado, separado por origem."""
    return {
        "iFood": dias_cumpridos(registros, "Sem iFood") * config["economia_ifood_dia"],
        "Cigarro": dias_cumpridos(registros, "Sem cigarro") * config["economia_cigarro_dia"],
        "Descontos e compras evitadas": total_lancado(registros, ITEM_ECONOMIA),
    }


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
