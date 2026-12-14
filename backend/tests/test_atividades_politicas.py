from datetime import date
from types import SimpleNamespace

import pytest

from app.alunos.models import Aluno
from app.alunos.erros import AlunoNaoEncontrado
from app.alunos import service as alunos_service
from app.atividades.facade import AtividadeFacade
from app.atividades.erros import ErroAtividade, TipoDeAtividadeDesconhecido
from app.atividades import service as atividades_service
from app.atividades.politicas import (
    PlanilhaEntregaKimono,
    PlanilhaFactory,
    PlanilhaFrequencia,
    PlanilhaTrocaDeFaixa,
)


def test_factory_cria_estrategia_correta():
    assert isinstance(PlanilhaFactory.criar("troca_de_faixa"), PlanilhaTrocaDeFaixa)
    assert isinstance(PlanilhaFactory.criar("entrega_de_kimono"), PlanilhaEntregaKimono)
    assert isinstance(PlanilhaFactory.criar("frequencia"), PlanilhaFrequencia)


def test_factory_lanca_erro_para_tipo_desconhecido():
    with pytest.raises(TipoDeAtividadeDesconhecido):
        PlanilhaFactory.criar("tipo_inexistente")


def test_aluno_calcula_idade_corretamente():
    hoje = date.today()
    aluno = Aluno(
        nome="Ana",
        cpf="12345678901",
        data_nascimento=hoje.replace(year=hoje.year - 10),
        faixa_id=1,
        tamanho_kimono="M",
        tamanho_faixa="M",
        codigo_zempo="ABC123",
    )

    assert aluno.idade == 10


def test_factory_gera_planilha_para_varios_alunos():
    atividade = SimpleNamespace(
        tipo="troca_de_faixa",
        nova_faixa="azul",
        alunos=[
            SimpleNamespace(
                nome="Ana",
                faixa_obj=SimpleNamespace(nome="branca"),
                tamanho_faixa="M",
            ),
            SimpleNamespace(
                nome="Beto",
                faixa_obj=SimpleNamespace(nome="preta"),
                tamanho_faixa="L",
            ),
        ],
    )

    planilha = PlanilhaFactory.criar("troca_de_faixa").gerar(atividade)

    assert planilha[0]["aluno"] == "Ana"
    assert planilha[1]["nova_faixa"] == "azul"


def test_planilha_de_frequencia_retorna_presenca_individual():
    atividade = SimpleNamespace(
        data=date(2026, 10, 19),
        aluno_ids_confirmados=[7],
        alunos=[
            SimpleNamespace(id=7, nome="Ana"),
            SimpleNamespace(id=8, nome="Beto"),
        ],
    )

    planilha = PlanilhaFactory.criar("frequencia").gerar(atividade)

    assert planilha == [
        {"aluno": "Ana", "presenca": True, "data": date(2026, 10, 19)},
        {"aluno": "Beto", "presenca": False, "data": date(2026, 10, 19)},
    ]


@pytest.mark.parametrize(
    ("atividade", "aluno", "campos"),
    [
        (
            SimpleNamespace(tipo="troca_de_faixa", nova_faixa=None, data=date(2026, 12, 1)),
            SimpleNamespace(nome="Ana", proxima_faixa="Não definida", tamanho_faixa=" "),
            ("próxima faixa", "tamanho da faixa"),
        ),
        (
            SimpleNamespace(tipo="entrega_de_kimono", data=date(2026, 12, 1)),
            SimpleNamespace(nome="Beto", turmas=[], tamanho_kimono="Não definido"),
            ("turma", "tamanho do judogi"),
        ),
        (
            SimpleNamespace(tipo="campeonato", data=date(2026, 12, 1)),
            SimpleNamespace(
                nome="Caio",
                data_nascimento=None,
                genero="Não informado",
                peso=None,
                codigo_zempo="",
            ),
            ("data de nascimento", "gênero", "peso", "código Zempo"),
        ),
        (
            SimpleNamespace(tipo="frequencia", data=None),
            SimpleNamespace(nome="Duda"),
            ("data da atividade",),
        ),
    ],
)
def test_relatorio_recusa_dados_ausentes_ou_nao_definidos(atividade, aluno, campos):
    with pytest.raises(ErroAtividade) as erro:
        atividades_service._validar_dados_relatorio(atividade, [aluno])

    mensagem = str(erro.value)
    for campo in campos:
        assert campo in mensagem


def test_buscar_alunos_por_ids_recusa_ids_inexistentes(monkeypatch):
    monkeypatch.setattr(
        alunos_service.repository,
        "buscar_por_ids",
        lambda db, dono_id, aluno_ids: [SimpleNamespace(id=aluno_ids[0])],
    )

    with pytest.raises(AlunoNaoEncontrado):
        alunos_service.buscar_por_ids(object(), SimpleNamespace(id=1), [1, 2])


def test_facade_cria_atividade_com_alunos_resolvidos():
    aluno = SimpleNamespace(id=7)
    chamada_alunos = {}
    chamada_atividade = {}

    def buscar_por_ids(db, usuario, aluno_ids):
        chamada_alunos["ids"] = aluno_ids
        return [aluno]

    def criar(db, usuario, dados):
        chamada_atividade["dados"] = dados
        return "atividade criada"

    facade = AtividadeFacade(
        atividades_service=SimpleNamespace(criar=criar),
        alunos_service=SimpleNamespace(buscar_por_ids=buscar_por_ids),
    )

    resultado = facade.criar(
        object(),
        object(),
        {"nome": "Treino", "aluno_ids": [7]},
    )

    assert resultado == "atividade criada"
    assert chamada_alunos["ids"] == [7]
    assert chamada_atividade["dados"] == {"nome": "Treino", "alunos": [aluno]}


def test_facade_atualiza_atividade_sem_consultar_alunos():
    chamada = {}

    def atualizar(db, usuario, atividade_id, mudancas):
        chamada["mudancas"] = mudancas
        return "atividade atualizada"

    def buscar_por_ids(db, usuario, aluno_ids):
        raise AssertionError("Nao deve consultar alunos sem aluno_ids")

    facade = AtividadeFacade(
        atividades_service=SimpleNamespace(atualizar=atualizar),
        alunos_service=SimpleNamespace(buscar_por_ids=buscar_por_ids),
    )

    resultado = facade.atualizar(
        object(),
        object(),
        3,
        {"nome": "Treino especial"},
    )

    assert resultado == "atividade atualizada"
    assert chamada["mudancas"] == {"nome": "Treino especial"}


def test_facade_atualiza_e_limpa_vinculos_quando_lista_vazia():
    chamada = {}

    def buscar_por_ids(db, usuario, aluno_ids):
        assert aluno_ids == []
        return []

    def atualizar(db, usuario, atividade_id, mudancas):
        chamada["mudancas"] = mudancas
        return "atividade atualizada"

    facade = AtividadeFacade(
        atividades_service=SimpleNamespace(atualizar=atualizar),
        alunos_service=SimpleNamespace(buscar_por_ids=buscar_por_ids),
    )

    facade.atualizar(
        object(),
        object(),
        3,
        {"aluno_ids": None},
    )

    assert chamada["mudancas"] == {"alunos": []}
