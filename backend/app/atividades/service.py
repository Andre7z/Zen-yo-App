"""As regras das atividades, e mais nada.

Este arquivo decide. Ele nao levanta erro de protocolo, nao monta consulta
e nao abre conexao: quem fala HTTP e o controller, quem fala SQL e o
repository.

O `db` atravessa este arquivo sem ser aberto: o Service so o repassa para
o repository, que e quem sabe o que fazer com ele.

Cada usuario enxerga e altera somente as suas proprias atividades.
"""

import unicodedata
from types import SimpleNamespace

from . import controle_campeonato, controle_faixas, controle_frequencia, controle_kimonos, repository
from ..tamanhos import service as tamanhos_service
from ..faixas import service as faixas_service
from .erros import AtividadeNaoEncontrada, ErroAtividade, TipoDeAtividadeDesconhecido
from .politicas import PlanilhaFactory
from ._estilo_xlsx import nomear_planilha


_VALORES_NAO_DEFINIDOS = {
    "",
    "nao definido",
    "nao definida",
    "nao informado",
    "nao informada",
    "sem turma",
}


def _texto_preenchido(valor):
    if not isinstance(valor, str):
        return False
    normalizado = unicodedata.normalize("NFKD", valor.strip().casefold())
    normalizado = "".join(caractere for caractere in normalizado if not unicodedata.combining(caractere))
    return normalizado not in _VALORES_NAO_DEFINIDOS


def _alunos_visiveis(atividade):
    return [aluno for aluno in atividade.alunos if not getattr(aluno, "excluido", False)]


def _validar_dados_relatorio(atividade, alunos):
    if not alunos:
        raise ErroAtividade("Adicione ao menos um aluno à atividade antes de gerar o relatório.")

    campos_ausentes = []
    for aluno in alunos:
        ausentes = []
        if not _texto_preenchido(aluno.nome):
            ausentes.append("nome")

        if atividade.tipo == "troca_de_faixa":
            faixa_destino = aluno.proxima_faixa or atividade.nova_faixa
            if not _texto_preenchido(faixa_destino):
                ausentes.append("próxima faixa")
            if not _texto_preenchido(aluno.tamanho_faixa):
                ausentes.append("tamanho da faixa")
        elif atividade.tipo == "entrega_de_kimono":
            turmas = [turma.nome for turma in getattr(aluno, "turmas", [])]
            if not any(_texto_preenchido(nome) for nome in turmas):
                ausentes.append("turma")
            if not _texto_preenchido(aluno.tamanho_kimono):
                ausentes.append("tamanho do judogi")
        elif atividade.tipo == "campeonato":
            if not getattr(aluno, "data_nascimento", None):
                ausentes.append("data de nascimento")
            if not _texto_preenchido(aluno.genero):
                ausentes.append("gênero")
            if aluno.peso is None or aluno.peso <= 0:
                ausentes.append("peso")
            if not _texto_preenchido(aluno.codigo_zempo):
                ausentes.append("código Zempo")
        elif atividade.tipo == "frequencia" and not atividade.data:
            ausentes.append("data da atividade")

        if ausentes:
            campos_ausentes.append(f"{aluno.nome or 'Aluno sem nome'}: {', '.join(ausentes)}")

    if campos_ausentes:
        raise ErroAtividade(
            "Preencha os dados necessários antes de gerar o relatório. "
            + "; ".join(campos_ausentes)
        )


def listar(db, usuario, tipo=None, nome=None):
    return repository.listar(
        db,
        usuario.id,
        tipo,
        nome,
    )


def buscar(db, usuario, atividade_id):
    atividade = repository.buscar(db, atividade_id)

    # Cada usuario pode acessar somente as suas atividades.
    if atividade is None or atividade.dono_id != usuario.id:
        raise AtividadeNaoEncontrada(
            f"Atividade {atividade_id} nao esta cadastrada"
        )

    return atividade


def criar(db, usuario, dados):
    return repository.criar(
        db,
        {
            **dados,
            "dono_id": usuario.id
        }
    )
    
def atualizar(db, usuario, atividade_id, mudancas):
    atividade = buscar(
        db,
        usuario,
        atividade_id
    )

    return repository.atualizar(
        db,
        atividade,
        mudancas
    )


def apagar(db, usuario, atividade_id):
    atividade = buscar(
        db,
        usuario,
        atividade_id
    )

    repository.apagar(
        db,
        atividade
    )


def gerar_planilha(db, usuario, atividade_id):
    atividade = buscar(
        db,
        usuario,
        atividade_id
    )
    alunos = _alunos_visiveis(atividade)
    _validar_dados_relatorio(atividade, alunos)

    estrategia = PlanilhaFactory.criar(atividade.tipo)

    dados = SimpleNamespace(
        tipo=atividade.tipo,
        nova_faixa=atividade.nova_faixa,
        data=atividade.data,
        aluno_ids_confirmados=atividade.aluno_ids_confirmados,
        alunos=alunos,
    )
    return estrategia.gerar(dados)


def _atividade_de_troca(db, usuario, atividade_id):
    atividade = buscar(db, usuario, atividade_id)
    if atividade.tipo != "troca_de_faixa":
        raise TipoDeAtividadeDesconhecido(
            "O controle de faixas so existe para atividades de troca de faixa"
        )
    return atividade, _alunos_visiveis(atividade)


def graduar_em_lote(db, usuario, atividade_id, alunos):
    _, participantes = _atividade_de_troca(db, usuario, atividade_id)
    por_id = {aluno.id: aluno for aluno in participantes}
    if any(item.aluno_id not in por_id for item in alunos):
        raise ErroAtividade("Todos os alunos devem participar da atividade")
    atualizacoes = []
    for item in alunos:
        faixas_service.buscar(db, usuario, item.faixa_id)
        atualizacoes.append((por_id[item.aluno_id], {
            "faixa_id": item.faixa_id,
            "proxima_faixa": None,
            "tamanho_faixa": item.tamanho_faixa,
            "faixa_grossa": item.faixa_grossa,
        }))
    return repository.graduar_em_lote(db, atualizacoes)


def controle_de_faixas(db, usuario, atividade_id):
    atividade, alunos = _atividade_de_troca(db, usuario, atividade_id)
    _validar_dados_relatorio(atividade, alunos)
    return controle_faixas.gerar_planilha(atividade, alunos, tamanhos_service.nomes(db, usuario, "faixa"))


def controle_de_faixas_xlsx(db, usuario, atividade_id):
    atividade, alunos = _atividade_de_troca(db, usuario, atividade_id)
    _validar_dados_relatorio(atividade, alunos)
    return nomear_planilha(controle_faixas.gerar_xlsx(atividade, alunos, tamanhos_service.nomes(db, usuario, "faixa")), atividade.nome, usuario.nome)


def _atividade_de_entrega_kimono(db, usuario, atividade_id):
    atividade = buscar(db, usuario, atividade_id)
    if atividade.tipo != "entrega_de_kimono":
        raise TipoDeAtividadeDesconhecido(
            "O controle de judogis so existe para atividades de entrega de judogi"
        )
    alunos = _alunos_visiveis(atividade)
    _validar_dados_relatorio(atividade, alunos)
    return atividade, alunos


def _confirmados(atividade):
    return set(getattr(atividade, "aluno_ids_confirmados", []) or [])


def controle_de_kimonos(db, usuario, atividade_id):
    atividade, alunos = _atividade_de_entrega_kimono(db, usuario, atividade_id)
    return controle_kimonos.gerar_planilha(alunos, tamanhos_service.nomes(db, usuario, "kimono"), _confirmados(atividade))


def controle_de_kimonos_xlsx(db, usuario, atividade_id):
    atividade, alunos = _atividade_de_entrega_kimono(db, usuario, atividade_id)
    return nomear_planilha(controle_kimonos.gerar_xlsx(alunos, tamanhos_service.nomes(db, usuario, "kimono"), _confirmados(atividade)), atividade.nome, usuario.nome)


def _atividade_de_campeonato(db, usuario, atividade_id):
    atividade = buscar(db, usuario, atividade_id)
    if atividade.tipo != "campeonato":
        raise TipoDeAtividadeDesconhecido(
            "O controle de campeonato so existe para atividades de campeonato"
        )
    alunos = _alunos_visiveis(atividade)
    _validar_dados_relatorio(atividade, alunos)
    return atividade, alunos


def controle_de_campeonato(db, usuario, atividade_id):
    atividade, alunos = _atividade_de_campeonato(db, usuario, atividade_id)
    return controle_campeonato.gerar_planilha(alunos, _confirmados(atividade))


def controle_de_campeonato_xlsx(db, usuario, atividade_id):
    atividade, alunos = _atividade_de_campeonato(db, usuario, atividade_id)
    return nomear_planilha(controle_campeonato.gerar_xlsx(alunos, _confirmados(atividade)), atividade.nome, usuario.nome)


def _atividade_de_frequencia(db, usuario, atividade_id):
    atividade = buscar(db, usuario, atividade_id)
    if atividade.tipo != "frequencia":
        raise TipoDeAtividadeDesconhecido(
            "O controle de frequencia so existe para atividades de frequencia"
        )
    alunos = _alunos_visiveis(atividade)
    _validar_dados_relatorio(atividade, alunos)
    return atividade, alunos


def controle_de_frequencia(db, usuario, atividade_id):
    atividade, alunos = _atividade_de_frequencia(db, usuario, atividade_id)
    return controle_frequencia.gerar_planilha(atividade, alunos)


def controle_de_frequencia_xlsx(db, usuario, atividade_id):
    atividade, alunos = _atividade_de_frequencia(db, usuario, atividade_id)
    return nomear_planilha(controle_frequencia.gerar_xlsx(atividade, alunos), atividade.nome, usuario.nome)