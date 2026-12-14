## Requisitos funcionais
Identificação	Descrição do RF	RNF
RF.001	O sistema deve permitir o gerenciamento (cadastro, alteração, consulta e exclusão) dos alunos, incluindo os dados do responsável.	RNF.004, RNF.005
RF.002	O sistema deve permitir o gerenciamento (cadastro e alteração) dos dados do usuário.	RNF.004, RNF.005
RF.003	O sistema deve permitir o gerenciamento (cadastro, alteração, consulta e exclusão) das atividades.	RNF.004, RNF.005
RF.004	O sistema deve permitir o gerenciamento (cadastro, alteração, consulta e exclusão) das turmas.	RNF.004, RNF.005
RF.005	O sistema deve permitir adicionar e remover alunos das turmas.	RNF.004, RNF.005
RF.006	O sistema deve permitir o gerenciamento (cadastro, alteração, consulta e exclusão) das faixas.	RNF.004, RNF.005
RF.007	O sistema deve permitir o gerenciamento (cadastro, alteração, consulta e exclusão) dos anexos, por meio de arquivos ou links externos.	RNF.004, RNF.005, RNF.006
RF.008	O sistema deve permitir registrar, editar e consultar a frequência dos alunos nas turmas.	RNF.004, RNF.005
RF.009	O sistema deve permitir realizar a graduação dos alunos em atividades de troca de faixa.	RNF.001, RNF.004, RNF.005
RF.010	O sistema deve permitir gerar planilhas de controle de frequência, campeonatos, entrega de judogi e graduação.	RNF.004
RF.011	O sistema deve permitir o gerenciamento (cadastro, alteração, consulta e exclusão) dos tamanhos de judogi e faixa.	RNF.004, RNF.005

RF.012	O sistema deve possuir um sistema de autenticação de usuários.	RNF.002, RNF.003
RF.013	O sistema deve permitir filtrar as informações de atividades, alunos, turmas e anexos.	RNF.004
RF.014	O sistema deve permitir adicionar e remover alunos das atividades, além de editar dados importantes de acordo com o tipo da atividade.	RNF.004, RNF.005
RF.015	O sistema deve apresentar mensagens informando o sucesso ou a ocorrência de erros durante a realização das operações.	RNF.005



## Requisitos não funcionais
Identificação	Descrição do RNF	RF
RNF.001	O sistema deve garantir que o processo de graduação dos alunos seja realizado integralmente, evitando registros incompletos em caso de falha.	RF.009
RNF.002	O sistema deve armazenar as senhas dos usuários de forma criptografada, garantindo a proteção dessas informações.	RF.012
RNF.003	O sistema deve utilizar autenticação por meio de tokens JWT para controlar o acesso às funcionalidades restritas.	RF.012
RNF.004	O sistema deve garantir que cada professor tenha acesso somente aos seus próprios dados.	RF.001 a RF.014
RNF.005	O sistema deve validar os dados informados durante os cadastros e alterações, verificando informações como CPF, nome, entre outros.	RF.001 a RF,09, RF.011, RF.014, RF.015

RNF.006	O sistema deve permitir o envio de arquivos com tamanho máximo de 25 MB.	RF.007
