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

# Tabelas pequenas, regravadas inteiras a cada alteração.
ABA_DESEJOS = "Desejos_2027"
ABA_DIETA = "Dieta_2027"
ABA_CRONOGRAMA = "Cronograma_2027"
ABA_MARCOS = "Marcos_2027"
TABELAS = {
    ABA_DESEJOS: ["Id", "Criado em", "Item", "Preço cheio", "Situação", "Resolvido em", "Preço pago"],
    ABA_DIETA: ["Dia", "Refeição", "Plano"],
    ABA_CRONOGRAMA: ["Dia", "Início", "Fim", "Atividade"],
    ABA_MARCOS: ["Grupo", "Marco", "Feito", "Data", "Obs"],
}

# Números das metas. Ficam na aba Config_2027 e podem ser trocados direto
# na planilha, sem mexer no código.
CONFIG_PADRAO = {
    "meta_treino": (220, "Dias de treino no ano"),
    "peso_meta": (100, "Peso desejado, em kg"),
    "gordura_meta": (15, "Percentual de gordura desejado"),
    "meta_estudo_horas": (300, "Horas de estudo no ano"),
    "meta_livros": (12, "Livros concluídos no ano"),
    "meta_psicanalise": (24, "Sessões de psicanálise no ano"),
    "meta_tcc": (24, "Sessões de TCC no ano"),
    "meta_patrimonio": (200000, "Patrimônio líquido desejado no fim do ano, em reais"),
    "meta_investimento_empresa": (0, "Investimento na empresa no ano, em reais (0 = sem meta)"),
    "meta_faturamento": (1000000, "Faturamento da empresa no ano, em reais"),
    "meta_economia": (40000, "Dinheiro economizado no ano, em reais"),
    "teto_compras": (500, "Teto mensal de compras fora do essencial, em reais"),
    "teto_farmacia": (400, "Teto mensal de farmácia, em reais"),
    "espera_compras_dias": (7, "Dias de espera antes de comprar algo da lista de desejos"),
    "economia_ifood_dia": (60, "Reais economizados em cada dia sem iFood"),
    "economia_cigarro_dia": (20, "Reais economizados em cada dia sem cigarro"),
    "limite_tela_horas": (2, "Limite diário de tela de lazer no celular, em horas"),
    "nome_empresa": ("By Eletro", "Nome da empresa, como aparece no site"),
    "hora_dormir": ("23:00", "Horário de dormir"),
    "hora_acordar": ("06:00", "Horário de acordar"),
    "versao_config": (2, "Controle interno do site. Não altere"),
}

# Metas que mudaram depois que a planilha já existia. Cada troca é aplicada uma
# vez só, e apenas onde o valor antigo ainda está lá: um número que a pessoa
# ajustou por conta própria na planilha nunca é sobrescrito.
VERSAO_CONFIG = 2
TROCAS_DE_PADRAO = {2: {"meta_treino": (250, 220), "peso_meta": (95, 100)}}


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

    def ler_varias(self, nomes):
        """Lê várias abas em uma chamada só. Aba que não existe volta vazia."""
        self._abas = {ws.title: ws for ws in self._planilha.worksheets()}
        resultado = {nome: [] for nome in nomes}
        presentes = [nome for nome in nomes if nome in self._abas]
        if presentes:
            resposta = self._planilha.values_batch_get(
                [f"'{nome}'" for nome in presentes], params={"valueRenderOption": "UNFORMATTED_VALUE"}
            )
            for nome, faixa in zip(presentes, resposta.get("valueRanges", [])):
                resultado[nome] = faixa.get("values", [])
        return resultado

    def criar(self, nome, cabecalho):
        aba = self._planilha.add_worksheet(title=nome, rows=1000, cols=len(cabecalho))
        aba.update(values=[cabecalho], range_name="A1", value_input_option="RAW")
        self._abas[nome] = aba

    def substituir(self, nome, linhas):
        aba = self._aba(nome)
        aba.clear()
        aba.update(values=linhas, range_name="A1", value_input_option="RAW")

    def apagar_linha(self, nome, numero):
        self._aba(nome).delete_rows(numero)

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

    def ler_varias(self, nomes):
        return {nome: self.ler(nome) for nome in nomes}

    def criar(self, nome, cabecalho):
        self._gravar(nome, [cabecalho])

    def substituir(self, nome, linhas):
        self._gravar(nome, [list(l) for l in linhas])

    def apagar_linha(self, nome, numero):
        linhas = self.ler(nome)
        del linhas[numero - 1]
        self._gravar(nome, linhas)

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


def _para_hora(valor):
    """Aceita '06:00' ou a fração de dia que o Sheets usa para horários."""
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        minutos = round((float(valor) % 1) * 24 * 60)
        return f"{minutos // 60:02d}:{minutos % 60:02d}"
    texto = str(valor).strip()
    partes = texto.split(":")
    if len(partes) >= 2 and partes[0].isdigit() and partes[1].isdigit():
        return f"{int(partes[0]):02d}:{int(partes[1]):02d}"
    return texto


# --------------------------------------------------------------------------
# Registros
# --------------------------------------------------------------------------
def _garantir_aba(dados, nome, cabecalho):
    valores = dados.ler(nome)
    if not valores:
        dados.criar(nome, cabecalho)
        valores = [cabecalho]
    return valores


def carregar_registros(dados, valores=None):
    """Todos os registros, com o número da linha de cada um na planilha."""
    if not valores:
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


def apagar_lancamento(dados, linha, dia, item, valor):
    """Apaga um lançamento, conferindo antes se a linha ainda é a mesma na planilha."""
    valores = dados.ler(ABA_REGISTROS)
    atual = list(valores[linha - 1]) + [""] * 4 if 1 < linha <= len(valores) else None
    if (
        atual is None
        or _para_data(atual[0]) != dia
        or str(atual[1]).strip() != item
        or abs(_para_numero(atual[2]) - valor) > 0.005
    ):
        raise ValueError("A planilha mudou desde que a tela foi carregada. Atualize a página e tente de novo.")
    dados.apagar_linha(ABA_REGISTROS, linha)


# --------------------------------------------------------------------------
# Números das metas
# --------------------------------------------------------------------------
def carregar_config(dados, valores=None):
    """Lê os números das metas. Cria a aba, ou as chaves que faltam, com o padrão."""
    if not valores:
        valores = _garantir_aba(dados, ABA_CONFIG, CABECALHO_CONFIG)
    config, linha_da_chave = {}, {}
    for numero, linha in enumerate(valores[1:], start=2):
        if len(linha) >= 2 and str(linha[0]).strip():
            config[str(linha[0]).strip()] = linha[1]
            linha_da_chave[str(linha[0]).strip()] = numero

    if config:
        versao = int(_para_numero(config.get("versao_config", 1)))
        corrigir = {}
        for passo in range(versao + 1, VERSAO_CONFIG + 1):
            for chave, (antigo, novo) in TROCAS_DE_PADRAO.get(passo, {}).items():
                if chave in config and _para_numero(config[chave]) == antigo:
                    config[chave] = novo
                    corrigir[linha_da_chave[chave]] = [chave, novo, CONFIG_PADRAO[chave][1]]
        if versao < VERSAO_CONFIG and "versao_config" in config:
            config["versao_config"] = VERSAO_CONFIG
            corrigir[linha_da_chave["versao_config"]] = ["versao_config", VERSAO_CONFIG, CONFIG_PADRAO["versao_config"][1]]
        if corrigir:
            dados.atualizar(ABA_CONFIG, corrigir)

    faltando = [[chave, valor, descricao] for chave, (valor, descricao) in CONFIG_PADRAO.items() if chave not in config]
    if faltando:
        dados.anexar(ABA_CONFIG, faltando)

    resultado = {}
    for chave, (padrao, _) in CONFIG_PADRAO.items():
        valor = config.get(chave, padrao)
        resultado[chave] = str(valor).strip() if isinstance(padrao, str) else _para_numero(valor)
    return resultado


# --------------------------------------------------------------------------
# Tabelas pequenas: lista de desejos, dieta, cronograma e marcos
# --------------------------------------------------------------------------
def _tabela(cabecalho, valores):
    largura = len(cabecalho)
    linhas = [(list(linha) + [""] * largura)[:largura] for linha in valores[1:]]
    linhas = [linha for linha in linhas if any(str(celula).strip() for celula in linha)]
    return pd.DataFrame(linhas, columns=cabecalho)


def _para_celula(valor):
    if valor is None or (isinstance(valor, float) and valor != valor):
        return ""
    if isinstance(valor, bool):
        return 1 if valor else 0
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()[:10]
    if hasattr(valor, "item"):  # números do numpy
        return valor.item()
    return valor


def gravar_tabela(dados, aba, tabela):
    """Regrava a tabela inteira. `tabela` é um DataFrame com as colunas da aba."""
    cabecalho = TABELAS[aba]
    linhas = [[_para_celula(valor) for valor in linha] for linha in tabela.reindex(columns=cabecalho).values.tolist()]
    if not dados.ler(aba):
        dados.criar(aba, cabecalho)
    dados.substituir(aba, [cabecalho] + linhas)


def carregar_tudo(dados, padroes=None):
    """Lê todas as abas de 2027 de uma vez. Cria as que faltam, com o conteúdo padrão."""
    padroes = padroes or {}
    lido = dados.ler_varias([ABA_REGISTROS, ABA_CONFIG, *TABELAS])
    tudo = {
        "registros": carregar_registros(dados, lido[ABA_REGISTROS]),
        "config": carregar_config(dados, lido[ABA_CONFIG]),
    }
    for aba, cabecalho in TABELAS.items():
        valores = lido[aba]
        if not valores:
            valores = [cabecalho] + [list(linha) for linha in padroes.get(aba, [])]
            dados.criar(aba, cabecalho)
            if len(valores) > 1:
                dados.anexar(aba, valores[1:])
        tudo[aba] = _tabela(cabecalho, valores)

    cronograma = tudo[ABA_CRONOGRAMA]
    for coluna in ("Início", "Fim"):
        cronograma[coluna] = cronograma[coluna].map(_para_hora)
    desejos = tudo[ABA_DESEJOS]
    for coluna in ("Preço cheio", "Preço pago"):
        desejos[coluna] = desejos[coluna].map(_para_numero)
    for coluna in ("Criado em", "Resolvido em"):
        desejos[coluna] = desejos[coluna].map(_para_data)
    marcos = tudo[ABA_MARCOS]
    marcos["Feito"] = marcos["Feito"].map(_para_numero) >= 1
    marcos["Data"] = marcos["Data"].map(_para_data)
    return tudo
