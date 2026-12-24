from datetime import date

import pandas as pd

import dados as bd
import metas as m
import padroes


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
    assert bd.carregar_config(d)["meta_treino"] == 220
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
        self.title, self.linhas = title, []

    def get_all_values(self, value_render_option=None):
        assert value_render_option == "UNFORMATTED_VALUE"
        return [list(l) for l in self.linhas]

    def update(self, values, range_name, value_input_option):
        assert range_name == "A1" and value_input_option == "RAW"
        self.linhas[: len(values)] = [list(l) for l in values]

    def clear(self):
        self.linhas = []

    def append_rows(self, linhas, value_input_option, table_range):
        self.linhas += [list(l) for l in linhas]

    def delete_rows(self, numero):
        del self.linhas[numero - 1]

    def batch_update(self, dados, value_input_option):
        for pedaco in dados:
            numero = int(pedaco["range"].split(":")[0][1:])
            assert pedaco["range"] == f"A{numero}:D{numero}"
            self.linhas[numero - 1] = list(pedaco["values"][0])


class PlanilhaFalsa:
    def __init__(self):
        self.abas = [AbaFalsa("Dados")]
        self.leituras_em_lote = 0

    def worksheets(self):
        return self.abas

    def add_worksheet(self, title, rows, cols):
        self.abas.append(AbaFalsa(title))
        return self.abas[-1]

    def values_batch_get(self, ranges, params):
        assert params == {"valueRenderOption": "UNFORMATTED_VALUE"}
        self.leituras_em_lote += 1
        por_nome = {f"'{aba.title}'": aba for aba in self.abas}
        # A API do Google devolve as linhas sem as células vazias do fim.
        return {"valueRanges": [{"values": [_sem_vazios_no_fim(l) for l in por_nome[faixa].linhas]} for faixa in ranges]}


def _sem_vazios_no_fim(linha):
    linha = list(linha)
    while linha and linha[-1] == "":
        linha.pop()
    return linha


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


def test_primeiro_acesso_cria_todas_as_abas_e_o_segundo_le_tudo_em_uma_chamada():
    planilha = PlanilhaFalsa()
    d = bd.PlanilhaGoogle(planilha)
    primeiro = bd.carregar_tudo(d, padroes.TABELAS)
    assert {a.title for a in planilha.abas} == {"Dados", bd.ABA_REGISTROS, bd.ABA_CONFIG, *bd.TABELAS}
    assert len(primeiro[bd.ABA_CRONOGRAMA]) == len(padroes.CRONOGRAMA)
    assert len(primeiro[bd.ABA_MARCOS]) == len(padroes.MARCOS)

    bd.salvar_dia(d, date(2027, 1, 5), {"Treino": (1, "")})
    planilha.leituras_em_lote = 0
    segundo = bd.carregar_tudo(d, padroes.TABELAS)
    assert planilha.leituras_em_lote == 1
    assert m.dias_cumpridos(segundo["registros"], "Treino") == 1
    assert segundo["config"] == primeiro["config"]
    assert segundo[bd.ABA_CRONOGRAMA].equals(primeiro[bd.ABA_CRONOGRAMA])
    assert not segundo[bd.ABA_MARCOS]["Feito"].any()


def test_tabela_regravada_volta_igual(tmp_path):
    d = pasta(tmp_path)
    tudo = bd.carregar_tudo(d, padroes.TABELAS)
    marcos = tudo[bd.ABA_MARCOS]
    marcos.at[0, "Feito"] = True
    marcos.at[0, "Data"] = date(2027, 2, 3)
    bd.gravar_tabela(d, bd.ABA_MARCOS, marcos)
    relido = bd.carregar_tudo(d, padroes.TABELAS)[bd.ABA_MARCOS]
    assert relido.at[0, "Feito"] and relido.at[0, "Data"] == date(2027, 2, 3)
    assert not relido.at[1, "Feito"] and relido.at[1, "Data"] is None
    assert m.marcos_feitos(relido, padroes.GRUPO_FACULDADE) == (1, 6)


def _desejos(*linhas):
    return pd.DataFrame(list(linhas), columns=bd.TABELAS[bd.ABA_DESEJOS])


def test_lista_de_desejos_entra_na_economia_e_nos_gastos(tmp_path):
    d = pasta(tmp_path)
    config = bd.carregar_config(d)
    bd.lancar(d, date(2027, 3, 3), m.GASTOS["Compras"], 180, "tênis")
    bd.lancar(d, date(2027, 4, 1), m.GASTOS["Compras"], 70, "")
    registros = bd.carregar_registros(d)
    desejos = _desejos(
        [1, date(2027, 2, 1), "Relógio", 1200.0, m.DESISTIU, date(2027, 2, 12), 0.0],
        [2, date(2027, 2, 20), "Fone", 600.0, m.COMPRADO, date(2027, 3, 2), 450.0],
        [3, date(2027, 3, 5), "Jaqueta", 380.0, m.ESPERANDO, None, 0.0],
    )
    partes = m.economia(registros, config, desejos)
    assert partes["Descontos e compras evitadas"] == 1200 + 150
    assert m.economia_por_mes(registros, config, desejos)[2]["Descontos e compras evitadas"] == 1200
    assert m.gasto_no_mes(registros, desejos, "Compras", 2027, 3) == 180 + 450
    assert m.gasto_no_mes(registros, desejos, "Compras", 2027, 4) == 70
    assert m.gasto_no_mes(registros, desejos, "Farmácia", 2027, 3) == 0


def test_patrimonio_parte_do_primeiro_valor_informado(tmp_path):
    d = pasta(tmp_path)
    assert m.patrimonio(bd.carregar_registros(d)) is None
    bd.salvar_dia(d, date(2026, 12, 31), {m.ITEM_PATRIMONIO: (100.0, "")})
    bd.salvar_dia(d, date(2027, 7, 1), {m.ITEM_PATRIMONIO: (140.0, "")})
    situacao = m.patrimonio(bd.carregar_registros(d))
    assert (situacao["inicio"], situacao["atual"]) == (100.0, 140.0)
    assert m.patrimonio_esperado(situacao, 200.0, date(2026, 12, 31)) == 100.0
    assert m.patrimonio_esperado(situacao, 200.0, date(2027, 12, 31)) == 200.0
    assert 149 < m.patrimonio_esperado(situacao, 200.0, date(2027, 7, 1)) < 151


def test_faturamento_do_mes_e_corrigido_ao_salvar_de_novo(tmp_path):
    d = pasta(tmp_path)
    bd.salvar_dia(d, date(2027, 3, 1), {m.ITEM_FATURAMENTO: (50000.0, "")})
    bd.salvar_dia(d, date(2027, 3, 1), {m.ITEM_FATURAMENTO: (82000.0, "")})
    por_mes = m.faturamento_por_mes(bd.carregar_registros(d))
    assert por_mes[3] == 82000 and sum(por_mes.values()) == 82000


def test_apagar_lancamento_confere_a_linha_antes(tmp_path):
    d = pasta(tmp_path)
    dia = date(2027, 2, 1)
    bd.lancar(d, dia, m.ITEM_ECONOMIA, 50, "a")
    bd.lancar(d, dia, m.ITEM_ECONOMIA, 30, "b")
    primeiro = bd.carregar_registros(d).iloc[0]
    try:
        bd.apagar_lancamento(d, int(primeiro.Linha), dia, m.ITEM_ECONOMIA, 999.0)
        assert False, "deveria recusar"
    except ValueError:
        pass
    bd.apagar_lancamento(d, int(primeiro.Linha), dia, m.ITEM_ECONOMIA, 50.0)
    assert m.total_lancado(bd.carregar_registros(d), m.ITEM_ECONOMIA) == 30


def test_ultimos_dias_distingue_nao_cumprido_de_sem_registro(tmp_path):
    d = pasta(tmp_path)
    bd.salvar_dia(d, date(2027, 1, 2), {"Treino": (1, "")})
    bd.salvar_dia(d, date(2027, 1, 3), {"Treino": (0, "")})
    situacoes = [s for _, s in m.ultimos_dias(bd.carregar_registros(d), "Treino", date(2027, 1, 4), 3)]
    assert situacoes == [True, False, None]


def test_horario_e_tipo_de_dia():
    assert bd._para_hora(0.25) == "06:00"
    assert bd._para_hora("6:30") == "06:30"
    assert padroes.tipo_do_dia(date(2027, 3, 15)) == "Segunda a sexta"
    assert padroes.tipo_do_dia(date(2027, 3, 20)) == "Sábado"
    assert padroes.tipo_do_dia(date(2027, 3, 21)) == "Domingo"


def _config_antiga(d, **valores):
    """Uma aba de metas como as criadas antes de 24/12/2026: sem versão e com os números antigos."""
    d.criar(bd.ABA_CONFIG, bd.CABECALHO_CONFIG)
    d.anexar(bd.ABA_CONFIG, [[chave, valor, ""] for chave, valor in valores.items()])


def test_metas_trocadas_chegam_a_planilha_que_ja_existia(tmp_path):
    d = pasta(tmp_path)
    _config_antiga(d, meta_treino=250, peso_meta=95, meta_livros=12)
    config = bd.carregar_config(d)
    assert (config["meta_treino"], config["peso_meta"], config["meta_livros"]) == (220, 100, 12)
    gravado = {linha[0]: linha[1] for linha in d.ler(bd.ABA_CONFIG)[1:]}
    assert (gravado["meta_treino"], gravado["peso_meta"], gravado["versao_config"]) == ("220", "100", "2")


def test_troca_de_meta_nao_sobrescreve_numero_ajustado_a_mao(tmp_path):
    d = pasta(tmp_path)
    _config_antiga(d, meta_treino=200, peso_meta=95)
    assert bd.carregar_config(d)["meta_treino"] == 200

    # Depois da troca aplicada, voltar a 250 na planilha é uma escolha da pessoa e fica valendo.
    linhas = d.ler(bd.ABA_CONFIG)
    numero = next(n for n, l in enumerate(linhas, start=1) if l[0] == "meta_treino")
    d.atualizar(bd.ABA_CONFIG, {numero: ["meta_treino", "250", ""]})
    assert bd.carregar_config(d)["meta_treino"] == 250


def test_acumulado_vai_de_janeiro_ate_o_dia_pedido(tmp_path):
    d = pasta(tmp_path)
    bd.salvar_dia(d, date(2026, 12, 30), {"Treino": (1, "")})
    bd.salvar_dia(d, date(2027, 1, 2), {"Treino": (1, "")})
    bd.salvar_dia(d, date(2027, 1, 3), {"Treino": (0, "")})
    bd.salvar_dia(d, date(2027, 1, 4), {"Treino": (1, "")})
    treinos = m.soma_por_dia(m.do_ano(bd.carregar_registros(d)), ["Treino"])
    assert m.acumulado(treinos, date(2026, 12, 31)) == []
    serie = m.acumulado(treinos, date(2027, 1, 5))
    assert [total for _, total in serie] == [0, 1, 1, 2, 2]
    assert len(m.acumulado(treinos, date(2028, 3, 1))) == 365


def test_resumo_do_mes_conta_so_o_mes_pedido(tmp_path):
    d = pasta(tmp_path)
    config = bd.carregar_config(d)
    bd.salvar_dia(d, date(2027, 2, 1), {"Treino": (1, ""), "Sem iFood": (1, ""), m.item_estudo("Inglês"): (1.5, "")})
    bd.salvar_dia(d, date(2027, 2, 2), {"Treino": (0, ""), m.item_terapia("TCC"): (1, "")})
    bd.salvar_dia(d, date(2027, 3, 1), {"Treino": (1, "")})
    bd.lancar(d, date(2027, 2, 2), m.ITEM_ECONOMIA, 40, "")
    bd.lancar(d, date(2027, 2, 3), m.GASTOS["Farmácia"], 90, "")
    resumo = m.resumo_do_mes(bd.carregar_registros(d), config, None, 2027, 2, date(2027, 2, 10))
    assert (resumo["dias"], resumo["passados"]) == (28, 10)
    assert resumo["habitos"]["Treino"] == 1 and resumo["habitos"]["Sem iFood"] == 1
    assert (resumo["estudo"], resumo["terapia"]) == (1.5, 1)
    assert resumo["economia"] == config["economia_ifood_dia"] + 40
    assert resumo["gastos"] == {"Compras": 0, "Farmácia": 90}
    assert m.resumo_do_mes(bd.carregar_registros(d), config, None, 2027, 2, date(2027, 1, 15))["passados"] == 0
    assert m.cumpridos_por_mes(bd.carregar_registros(d), "Treino")[3] == 1
