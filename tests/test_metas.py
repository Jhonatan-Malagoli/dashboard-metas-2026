from datetime import date

import dados as bd
import metas as m


def pasta(tmp_path):
    return bd.PastaLocal(tmp_path)


def test_salvar_duas_vezes_no_mesmo_dia_nao_conta_em_dobro(tmp_path):
    d = pasta(tmp_path)
    dia = date(2027, 1, 5)
    bd.salvar_dia(d, dia, {"Treino": (1, ""), "Sem iFood": (1, "")})
    bd.salvar_dia(d, dia, {"Treino": (1, ""), "Sem iFood": (0, "")})
    registros = bd.carregar_registros(d)
    assert len(registros) == 2
    assert m.dias_cumpridos(registros, "Treino") == 1
    assert m.dias_cumpridos(registros, "Sem iFood") == 0


def test_corrigir_um_dia_nao_mexe_nos_outros(tmp_path):
    d = pasta(tmp_path)
    bd.salvar_dia(d, date(2027, 1, 1), {"Treino": (1, "")})
    bd.salvar_dia(d, date(2027, 1, 2), {"Treino": (1, "")})
    bd.salvar_dia(d, date(2027, 1, 1), {"Treino": (0, "")})
    marcados = m.por_dia(bd.carregar_registros(d), "Treino")
    assert marcados[date(2027, 1, 1)][0] == 0
    assert marcados[date(2027, 1, 2)][0] == 1


def test_lancamentos_avulsos_se_acumulam_no_mesmo_dia(tmp_path):
    d = pasta(tmp_path)
    dia = date(2027, 2, 1)
    bd.lancar(d, dia, m.ITEM_ECONOMIA, 50, "calça")
    bd.lancar(d, dia, m.ITEM_ECONOMIA, 30.5, "desconto")
    assert m.total_lancado(bd.carregar_registros(d), m.ITEM_ECONOMIA) == 80.5


def test_economia_soma_dias_cumpridos_e_lancamentos(tmp_path):
    d = pasta(tmp_path)
    config = bd.carregar_config(d)
    for dia in (1, 2, 3):
        bd.salvar_dia(d, date(2027, 1, dia), {"Sem iFood": (1, ""), "Sem cigarro": (1 if dia < 3 else 0, "")})
    bd.lancar(d, date(2027, 1, 3), m.ITEM_ECONOMIA, 100, "")
    partes = m.economia(bd.carregar_registros(d), config)
    assert partes["iFood"] == 3 * config["economia_ifood_dia"]
    assert partes["Cigarro"] == 2 * config["economia_cigarro_dia"]
    assert partes["Descontos e compras evitadas"] == 100


def test_sequencia_conta_ate_a_vespera_quando_hoje_nao_foi_marcado(tmp_path):
    d = pasta(tmp_path)
    for dia in (1, 2, 3):
        bd.salvar_dia(d, date(2027, 3, dia), {"Treino": (1, "")})
    registros = bd.carregar_registros(d)
    assert m.sequencia(registros, "Treino", date(2027, 3, 3)) == 3
    assert m.sequencia(registros, "Treino", date(2027, 3, 4)) == 3
    assert m.sequencia(registros, "Treino", date(2027, 3, 5)) == 0
    bd.salvar_dia(d, date(2027, 3, 4), {"Treino": (0, "")})
    assert m.sequencia(bd.carregar_registros(d), "Treino", date(2027, 3, 4)) == 0


def test_registros_de_fora_de_2027_nao_entram_na_conta(tmp_path):
    d = pasta(tmp_path)
    bd.salvar_dia(d, date(2026, 12, 20), {"Treino": (1, "")})
    bd.salvar_dia(d, date(2027, 1, 1), {"Treino": (1, "")})
    assert m.dias_cumpridos(m.do_ano(bd.carregar_registros(d)), "Treino") == 1


def test_ritmo_esperado():
    assert m.esperado(250, date(2026, 12, 31)) == 0
    assert m.esperado(365, date(2027, 1, 10)) == 10
    assert m.esperado(250, date(2027, 12, 31)) == 250
    assert m.esperado(250, date(2028, 1, 15)) == 250


def test_medida_de_peso_diminui_o_que_falta(tmp_path):
    d = pasta(tmp_path)
    bd.salvar_dia(d, date(2027, 1, 1), {m.ITEM_PESO: (115, "")})
    bd.salvar_dia(d, date(2027, 2, 1), {m.ITEM_PESO: (105, "")})
    bd.salvar_dia(d, date(2027, 2, 2), {m.ITEM_PESO: (0, "")})  # campo apagado não vale como medida
    medida = m.medidas(bd.carregar_registros(d), m.ITEM_PESO)
    assert medida["inicio"] == 115 and medida["atual"] == 105
    assert m.falta_perder(medida, 95) == 0.5


def test_config_cria_padrao_e_respeita_valor_trocado_na_planilha(tmp_path):
    d = pasta(tmp_path)
    assert bd.carregar_config(d)["meta_treino"] == 250
    linhas = d.ler(bd.ABA_CONFIG)
    numero = next(n for n, l in enumerate(linhas, start=1) if l[0] == "meta_treino")
    d.atualizar(bd.ABA_CONFIG, {numero: ["meta_treino", "200", ""]})
    config = bd.carregar_config(d)
    assert config["meta_treino"] == 200
    assert config["hora_dormir"] == "23:00"
    assert len(d.ler(bd.ABA_CONFIG)) == len(linhas)


def test_leitura_aceita_formatos_da_planilha():
    assert bd._para_data(46388) == date(2027, 1, 1)
    assert bd._para_data("01/01/2027") == date(2027, 1, 1)
    assert bd._para_data("texto") is None
    assert bd._para_numero("1.234,5") == 1234.5
    assert bd._para_numero("82.4") == 82.4


class AbaFalsa:
    """Imita o que o app usa de uma aba do gspread."""

    def __init__(self, title):
        self.title, self.linhas, self.chamadas = title, [], []

    def get_all_values(self, value_render_option=None):
        assert value_render_option == "UNFORMATTED_VALUE"
        return [list(l) for l in self.linhas]

    def update(self, values, range_name, value_input_option):
        self.linhas[:1] = [list(values[0])]

    def append_rows(self, linhas, value_input_option, table_range):
        self.chamadas.append("append")
        self.linhas += [list(l) for l in linhas]

    def batch_update(self, dados, value_input_option):
        self.chamadas.append("batch")
        for pedaco in dados:
            numero = int(pedaco["range"].split(":")[0][1:])
            assert pedaco["range"] == f"A{numero}:D{numero}"
            self.linhas[numero - 1] = list(pedaco["values"][0])


class PlanilhaFalsa:
    def __init__(self):
        self.abas = [AbaFalsa("Dados")]

    def worksheets(self):
        return self.abas

    def add_worksheet(self, title, rows, cols):
        self.abas.append(AbaFalsa(title))
        return self.abas[-1]


def test_planilha_google_cria_abas_novas_e_corrige_a_linha_certa():
    planilha = PlanilhaFalsa()
    d = bd.PlanilhaGoogle(planilha)
    dia = date(2027, 1, 5)
    bd.salvar_dia(d, date(2027, 1, 4), {"Treino": (1, "")})
    bd.salvar_dia(d, dia, {"Treino": (1, ""), "Dieta": (1, "")})
    bd.salvar_dia(d, dia, {"Treino": (0, ""), "Dieta": (1, ""), "Sono": (1, "")})
    aba = next(a for a in planilha.abas if a.title == bd.ABA_REGISTROS)
    assert aba.linhas == [
        bd.CABECALHO_REGISTROS,
        ["2027-01-04", "Treino", 1, ""],
        ["2027-01-05", "Treino", 0, ""],
        ["2027-01-05", "Dieta", 1, ""],
        ["2027-01-05", "Sono", 1, ""],
    ]
    assert [a.title for a in planilha.abas] == ["Dados", bd.ABA_REGISTROS]
    assert planilha.abas[0].linhas == []  # a aba de 2026 não é tocada
