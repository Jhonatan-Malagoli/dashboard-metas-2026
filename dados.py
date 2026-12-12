"""Leitura e gravação dos registros de 2027.

Os dados ficam em duas abas da planilha do Google: uma com os registros
(uma linha por dia e item) e outra com os números das metas. Para testar
no computador sem a planilha, `PastaLocal` guarda as mesmas abas em CSV.
"""

from __future__ import annotations

import csv
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

ABA_REGISTROS = "Registros_2027"
ABA_CONFIG = "Config_2027"
CABECALHO_REGISTROS = ["Data", "Item", "Valor", "Obs"]
CABECALHO_CONFIG = ["Chave", "Valor", "Descrição"]

# Números das metas. Ficam na aba Config_2027 e podem ser trocados direto
# na planilha, sem mexer no código.
CONFIG_PADRAO = {
    "meta_treino": (250, "Dias de treino no ano"),
    "peso_meta": (95, "Peso desejado, em kg"),
    "gordura_meta": (15, "Percentual de gordura desejado"),
    "meta_estudo_horas": (300, "Horas de estudo no ano"),
    "meta_livros": (12, "Livros concluídos no ano"),
    "meta_psicanalise": (24, "Sessões de psicanálise no ano"),
    "meta_tcc": (24, "Sessões de TCC no ano"),
    "economia_ifood_dia": (60, "Reais economizados em cada dia sem iFood"),
    "economia_cigarro_dia": (20, "Reais economizados em cada dia sem cigarro"),
    "limite_tela_horas": (2, "Limite diário de tela de lazer no celular, em horas"),
    "hora_dormir": ("23:00", "Horário de dormir"),
    "hora_acordar": ("06:00", "Horário de acordar"),
}


# --------------------------------------------------------------------------
# Onde os dados ficam
# --------------------------------------------------------------------------
class PlanilhaGoogle:
    """Abas de uma planilha do Google Sheets (objeto Spreadsheet do gspread)."""

    def __init__(self, planilha):
        self._planilha = planilha
        self._abas = {}

    def _aba(self, nome):
        if nome not in self._abas:
            existentes = {ws.title: ws for ws in self._planilha.worksheets()}
            if nome not in existentes:
                return None
            self._abas[nome] = existentes[nome]
        return self._abas[nome]

    def ler(self, nome):
        aba = self._aba(nome)
        if aba is None:
            return []
        # Sem formatação: os números chegam como números, e não como texto
        # no formato brasileiro ("1,5").
        return aba.get_all_values(value_render_option="UNFORMATTED_VALUE")

    def criar(self, nome, cabecalho):
        aba = self._planilha.add_worksheet(title=nome, rows=1000, cols=len(cabecalho))
        aba.update(values=[cabecalho], range_name="A1", value_input_option="RAW")
        self._abas[nome] = aba

    def anexar(self, nome, linhas):
        self._aba(nome).append_rows(linhas, value_input_option="RAW", table_range="A1")

    def atualizar(self, nome, linhas_por_numero):
        self._aba(nome).batch_update(
            [
                {"range": f"A{numero}:{chr(64 + len(linha))}{numero}", "values": [linha]}
                for numero, linha in linhas_por_numero.items()
            ],
            value_input_option="RAW",
        )


class PastaLocal:
    """As mesmas abas, em arquivos CSV de uma pasta. Serve para testar."""

    def __init__(self, pasta):
        self._pasta = Path(pasta)
        self._pasta.mkdir(parents=True, exist_ok=True)

    def _arquivo(self, nome):
        return self._pasta / f"{nome}.csv"

    def _gravar(self, nome, linhas):
        with self._arquivo(nome).open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(linhas)

    def ler(self, nome):
        if not self._arquivo(nome).exists():
            return []
        with self._arquivo(nome).open(newline="", encoding="utf-8") as f:
            return list(csv.reader(f))

    def criar(self, nome, cabecalho):
        self._gravar(nome, [cabecalho])

    def anexar(self, nome, linhas):
        self._gravar(nome, self.ler(nome) + [list(l) for l in linhas])

    def atualizar(self, nome, linhas_por_numero):
        linhas = self.ler(nome)
        for numero, linha in linhas_por_numero.items():
            linhas[numero - 1] = list(linha)
        self._gravar(nome, linhas)


# --------------------------------------------------------------------------
# Conversões
# --------------------------------------------------------------------------
def _para_data(valor):
    """Aceita '2027-01-31', '31/01/2027' ou o número de série do Sheets."""
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return date(1899, 12, 30) + timedelta(days=int(valor))
    texto = str(valor).strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            pass
    return None


def _para_numero(valor):
    if isinstance(valor, bool):
        return float(valor)
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).strip()
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return 0.0


# --------------------------------------------------------------------------
# Registros
# --------------------------------------------------------------------------
def _garantir_aba(dados, nome, cabecalho):
    valores = dados.ler(nome)
    if not valores:
        dados.criar(nome, cabecalho)
        valores = [cabecalho]
    return valores


def carregar_registros(dados):
    """Todos os registros, com o número da linha de cada um na planilha."""
    valores = _garantir_aba(dados, ABA_REGISTROS, CABECALHO_REGISTROS)
    registros = []
    for numero, linha in enumerate(valores[1:], start=2):
        linha = list(linha) + [""] * 4
        dia = _para_data(linha[0])
        item = str(linha[1]).strip()
        if dia is None or not item:
            continue
        registros.append(
            {"Data": dia, "Item": item, "Valor": _para_numero(linha[2]), "Obs": str(linha[3]), "Linha": numero}
        )
    return pd.DataFrame(registros, columns=["Data", "Item", "Valor", "Obs", "Linha"])


def salvar_dia(dados, dia, itens):
    """Grava um registro por dia e item.

    `itens` é {item: (valor, obs)}. Se o item já foi registrado naquele dia,
    a linha é corrigida em vez de duplicada: salvar duas vezes não conta em dobro.
    """
    valores = _garantir_aba(dados, ABA_REGISTROS, CABECALHO_REGISTROS)
    linha_do_item = {}
    for numero, linha in enumerate(valores[1:], start=2):
        if len(linha) >= 2 and _para_data(linha[0]) == dia:
            linha_do_item[str(linha[1]).strip()] = numero

    corrigir, novas = {}, []
    for item, (valor, obs) in itens.items():
        linha = [dia.isoformat(), item, valor, obs]
        if item in linha_do_item:
            corrigir[linha_do_item[item]] = linha
        else:
            novas.append(linha)
    if corrigir:
        dados.atualizar(ABA_REGISTROS, corrigir)
    if novas:
        dados.anexar(ABA_REGISTROS, novas)


def lancar(dados, dia, item, valor, obs=""):
    """Acrescenta um lançamento avulso. Pode haver vários no mesmo dia."""
    _garantir_aba(dados, ABA_REGISTROS, CABECALHO_REGISTROS)
    dados.anexar(ABA_REGISTROS, [[dia.isoformat(), item, valor, obs]])


# --------------------------------------------------------------------------
# Números das metas
# --------------------------------------------------------------------------
def carregar_config(dados):
    """Lê os números das metas. Cria a aba, ou as chaves que faltam, com o padrão."""
    valores = _garantir_aba(dados, ABA_CONFIG, CABECALHO_CONFIG)
    config = {}
    for linha in valores[1:]:
        if len(linha) >= 2 and str(linha[0]).strip():
            config[str(linha[0]).strip()] = linha[1]

    faltando = [[chave, valor, descricao] for chave, (valor, descricao) in CONFIG_PADRAO.items() if chave not in config]
    if faltando:
        dados.anexar(ABA_CONFIG, faltando)

    resultado = {}
    for chave, (padrao, _) in CONFIG_PADRAO.items():
        valor = config.get(chave, padrao)
        resultado[chave] = str(valor).strip() if isinstance(padrao, str) else _para_numero(valor)
    return resultado
