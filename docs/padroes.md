PADRÕES E CONCEITOS UTILIZADOS NO ZEN'YO APP

1. INJEÇÃO DE DEPENDÊNCIA 
Que problema resolve?
	Permite que o FastAPI forneça a sessão do banco para a rota, sem que ela precise criar e fechar sua própria sessão.
Sem ela:
	O código de criação e fechamento das sessões ficaria repetido nas rotas.
Quando vale a pena?
	Vale a pena porque várias rotas precisam acessar o banco. Centraliza o gerenciamento das sessões.
No controller:
	@router.post("/", response_model=AlunoPublico, status_code=201)
	def criar(dados: AlunoCriar, db: Session = Depends(get_db)):
	    return service.criar(db, dados.model_dump())
No database:
	def get_db():
	    db = SessionLocal()
	    try:
	        yield db
	    finally:
	        db.close()
	O Depends(get_db) solicita a sessão ao FastAPI. O get_db() cria a sessão e garante que ela seja fechada no final.

2. FACADE 
Que problema resolve?
	Oferece uma chamada para uma operação que precisa envolver mais de um módulo. Na criação de atividades, a Facade busca os alunos e depois chama o service de atividades.
Sem ela:
	O service de atividades também precisaria conhecer o módulo de alunos, aumentando o acoplamento.
Quando vale a pena?
	Vale a pena na criação e edição de atividades com alunos associados. Listagem, busca e exclusão continuam diretamente no service, pois não precisam dessa coordenação.
Em atividades/facade:
	class AtividadeFacade:
	    def __init__(self, atividades_service, alunos_service):
	        self.atividades_service = atividades_service
	        self.alunos_service = alunos_service
	    def criar(self, db, usuario, dados):
	        dados_atividade = dict(dados)
	        aluno_ids = dados_atividade.pop("aluno_ids", [])
	        dados_atividade["alunos"] = self.alunos_service.buscar_por_ids(db, aluno_ids)
	        return self.atividades_service.criar(db, usuario, dados_atividade)
Em atividades/dependencias:
	def obter_facade():
	    return AtividadeFacade(atividades_service, alunos_service)
No controller:
	facade: AtividadeFacade = Depends(obter_facade)
	return facade.criar(db, usuario, dados.model_dump())
	A Facade coordena as chamadas, enquanto cada service continua responsável pelas próprias regras de negócio.
Facade de turmas:
	Na criação e edição de turmas, a Facade busca o professor pelo módulo de usuários e encaminha os dados ao service de turmas, que verifica se ele pertence ao mesmo dojo.
Em turmas/facade:
	class TurmaFacade:
	    def __init__(self, turmas_service, usuarios_service):
	        self.turmas_service = turmas_service
	        self.usuarios_service = usuarios_service
	    def criar(self, db, dados):
	        professor = self.usuarios_service.buscar(db, dados.get("professor_id"))
	        return self.turmas_service.criar(db, dados, professor)
Em turmas/dependencias:
	def obter_facade():
	    return TurmaFacade(turmas_service, usuarios_service)
No controller:
	facade: TurmaFacade = Depends(obter_facade)
	return facade.criar(db, dados.model_dump())
	O principal ganho foi reduzir o acoplamento entre os módulos, não diminuir a quantidade de chamadas na rota.

3. UNIT OF WORK 
Que problema resolve?
	Permite agrupar alterações feitas na sessão do banco e confirmar todas juntas com commit().
Sem ele:
	Se cada alteração fosse confirmada separadamente, uma parte da operação poderia ser salva antes de outra falhar.
Quando vale a pena?
	Vale a pena em operações com várias alterações no banco, como a graduação de vários alunos. Se alguma etapa falhar antes da confirmação, rollback() pode desfazer as alterações pendentes.
No database:
	SessionLocal = sessionmaker(bind=engine)
	Essa configuração permite criar sessões do SQLAlchemy.
No repository:
	def criar(db: Session, dados: dict):
	    aluno = Aluno(**dados)
	    db.add(aluno)
	    db.commit()
	    db.refresh(aluno)
	    return aluno
	add() adiciona o aluno à sessão, commit() confirma a alteração e refresh() atualiza o objeto com os dados do banco. rollback() desfaz as alterações ainda não confirmadas. A sessão do SQLAlchemy gerencia as operações e transações, aproximando-se do conceito de Unit of Work.

4. STRATEGY 
Que problema resolve?
	Permite ter diferentes formas de executar uma operação sem concentrar todas as regras em uma única função.
Sem ele:
	Poderíamos ter vários if e elif dentro de uma função para gerar cada tipo de planilha.
Quando vale a pena?
	Vale a pena porque o sistema gera planilhas diferentes conforme o tipo de atividade. Cada estratégia tem sua própria implementação.
Em atividades/politicas.py:
	class EstrategiaPlanilha:
	    def gerar(self, atividade):
	        raise NotImplementedError

	class PlanilhaTrocaDeFaixa(EstrategiaPlanilha):
	    def gerar(self, atividade):
	        return [...]

	class PlanilhaFrequencia(EstrategiaPlanilha):
	    def gerar(self, atividade):
	        return [...]
	A PlanilhaFactory seleciona a estratégia correspondente ao tipo da atividade. Depois, o service chama estrategia.gerar(atividade).
Vantagem:
	Facilita adicionar novos tipos de planilha sem precisar alterar uma função central cheia de condicionais.

5. TRATAMENTO CENTRALIZADO DE EXCEÇÕES
Que problema resolve?
	Centraliza o tratamento dos erros da aplicação, evitando que cada rota precise repetir vários blocos try/except.
Sem ele:
	Cada rota teria que tratar os erros por conta própria, repetindo código.
Quando vale a pena?
	Vale a pena porque vários módulos podem gerar erros que precisam ser transformados em respostas HTTP.
No erros:
	class ErroAluno(Exception):
	    pass
	class AlunoNaoEncontrado(ErroAluno):
	    pass
	class CampoNaoEditavel(ErroAluno):
	    pass
No main:
	@app.exception_handler(ErroAluno)
	def traduzir_recusa(request: Request, erro: ErroAluno):
	    codigo = 404 if isinstance(erro, AlunoNaoEncontrado) else 409
	    return JSONResponse(status_code=codigo, content={"detail": str(erro)})
	Quando uma exceção acontece, o FastAPI encaminha o erro para o handler, que transforma a exceção em uma resposta HTTP.
	Observação: não é uma implementação completa do padrão Chain of Responsibility.

6. ORGANIZAÇÃO DE ROTAS COM APIRouter
Que problema resolve?
	Permite agrupar rotas relacionadas em um router e adicionar esse grupo à aplicação usando include_router().
Sem ele:
	Todas as rotas poderiam ficar concentradas no main.py, deixando o arquivo muito grande.
Quando vale a pena?
	Vale a pena porque o sistema possui vários módulos, como alunos, atividades, turmas e anexos.
No controller:
	router = APIRouter(prefix="/aluno", tags=["Aluno"])
	@router.get("/")
	def listar():
	    ...
	@router.post("/")
	def criar():
	    ...
No main:
	app.include_router(alunos_controller.router)
	O controller agrupa as rotas dos alunos e o main.py adiciona esse grupo à aplicação.
	Observação: é uma forma de composição e organização, mas não uma implementação completa do padrão Composite (GoF).