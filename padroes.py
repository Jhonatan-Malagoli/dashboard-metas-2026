"""Conteúdo inicial das tabelas de 2027. Depois de criadas, valem as da planilha."""

import dados as bd

DIAS_DA_SEMANA = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
REFEICOES = ["Café da manhã", "Almoço", "Lanche da tarde", "Jantar"]
TIPOS_DE_DIA = ["Segunda a sexta", "Sábado", "Domingo"]

GRUPO_FACULDADE = "Faculdade"
GRUPO_VEICULO = "Veículo"
GRUPO_TIME = "Time"
TAMANHO_DO_TIME = 4


def tipo_do_dia(dia):
    """Qual rotina do cronograma vale para a data."""
    return TIPOS_DE_DIA[max(dia.weekday() - 4, 0)]


CRONOGRAMA = [
    ("Segunda a sexta", "06:00", "06:30", "Acordar e café da manhã"),
    ("Segunda a sexta", "06:30", "07:30", "Treino"),
    ("Segunda a sexta", "08:00", "12:00", "Trabalho na empresa"),
    ("Segunda a sexta", "12:00", "13:00", "Almoço e 20 minutos de inglês ou audiobook"),
    ("Segunda a sexta", "13:00", "18:00", "Trabalho na empresa"),
    ("Segunda a sexta", "18:00", "18:45", "Jantar"),
    ("Segunda a sexta", "19:00", "22:15", "Faculdade"),
    ("Segunda a sexta", "22:30", "23:00", "Marcar o dia no site e desligar as telas"),
    ("Segunda a sexta", "23:00", "06:00", "Dormir"),
    ("Sábado", "06:00", "07:00", "Acordar, café da manhã e leitura"),
    ("Sábado", "07:00", "08:00", "Treino extra ou caminhada"),
    ("Sábado", "08:30", "11:30", "Estudo da faculdade"),
    ("Sábado", "11:30", "12:30", "Inglês"),
    ("Sábado", "12:30", "14:00", "Almoço"),
    ("Sábado", "14:00", "16:00", "Planejar a semana da empresa e revisar as finanças"),
    ("Sábado", "16:00", "22:30", "Tempo livre"),
    ("Sábado", "23:00", "06:00", "Dormir"),
    ("Domingo", "06:00", "07:00", "Acordar e café da manhã"),
    ("Domingo", "07:00", "09:00", "Leitura ou curso"),
    ("Domingo", "09:00", "12:00", "Tempo livre"),
    ("Domingo", "12:00", "14:00", "Almoço"),
    ("Domingo", "16:00", "17:30", "Preparar as refeições da semana"),
    ("Domingo", "17:30", "18:30", "Revisar a semana no site e planejar a próxima"),
    ("Domingo", "18:30", "22:30", "Descanso"),
    ("Domingo", "23:00", "06:00", "Dormir"),
]

DIETA = [(dia, refeicao, "") for dia in DIAS_DA_SEMANA for refeicao in REFEICOES]

MARCOS = (
    [
        (GRUPO_FACULDADE, marco, 0, "", "")
        for marco in (
            "Escolher a forma de ingresso (ENEM, vestibular ou nota anterior)",
            "Escolher a faculdade",
            "Fazer a inscrição",
            "Fazer a prova ou enviar a nota",
            "Fazer a matrícula",
            "Começar as aulas",
        )
    ]
    + [
        (GRUPO_VEICULO, marco, 0, "", "")
        for marco in (
            "Definir o modelo e o orçamento",
            "Pesquisar preços e condições",
            "Reservar o dinheiro ou aprovar o financiamento",
            "Comprar o veículo",
        )
    ]
    + [
        (GRUPO_TIME, f"Profissional {numero}: {etapa}", 0, "", "")
        for numero in range(1, TAMANHO_DO_TIME + 1)
        for etapa in ("contratado", "treinado")
    ]
)

TABELAS = {bd.ABA_CRONOGRAMA: CRONOGRAMA, bd.ABA_DIETA: DIETA, bd.ABA_MARCOS: MARCOS}
