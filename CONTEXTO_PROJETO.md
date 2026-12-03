# CONTEXTO DO PROJETO — SISTEMA DE GESTÃO DE ACERVOS PNLD

## 1. Objetivo do projeto

Desenvolver um Sistema de Gestão de Livros e Empréstimos Pessoais para administrar o acervo literário de uma professora.

O sistema deve permitir o cadastro de livros, gerenciamento de exemplares físicos, identificação por QR Code, cadastro de alunos, solicitações de empréstimos e devoluções, além de painéis específicos para professor e estudantes.

## 2. Tecnologias utilizadas

- Python 3.12.10
- Django 6.1
- SQLite 3.49.1
- HTML
- CSS
- JavaScript
- Visual Studio Code

O banco de dados já está configurado no Django, utilizando `db.sqlite3`.

Não instalar outro banco de dados ou alterar essa configuração sem necessidade.

## 3. Estrutura atual

A estrutura existente do projeto é:

```text
PNLD/
├── .vscode/
├── acervos/
├── setup/
├── static/
├── templates/
├── usuarios/
├── venv/
├── .env
├── .gitignore
├── db.sqlite3
├── manage.py
├── README.md
└── requirements.txt
```

As aplicações `acervos` e `usuarios` já estão criadas e registradas em `INSTALLED_APPS`.

O projeto já possui:
- Configuração do Django.
- Banco SQLite configurado.
- Ambiente virtual.
- Migrações iniciais executadas.
- Tela de login parcialmente implementada.
- Estrutura inicial de dashboard.
- Diretórios centralizados de templates e arquivos estáticos.

## 4. Arquitetura desejada

O projeto deve utilizar aplicações Django organizadas por áreas de responsabilidade, evitando criar um app para cada funcionalidade individual.

A proposta é trabalhar com quatro aplicações:

### usuarios

Responsável pela autenticação e pelo acesso ao sistema.

Funcionalidades:
- Login.
- Logout.
- Autenticação.
- Cadastro de contas de alunos.
- Identificação do tipo de usuário.
- Controle de acesso.
- Recuperação de senha, futuramente.

Utilizar o sistema de autenticação nativo do Django sempre que possível.

### alunos

Responsável pelo cadastro e gerenciamento dos estudantes.

Funcionalidades:
- Cadastro de alunos.
- Edição de dados.
- Consulta de alunos.
- Pesquisa por nome e matrícula.
- Consulta de informações individuais.
- Histórico de empréstimos do aluno.

Cada aluno deverá possuir uma conta de acesso relacionada ao seu cadastro.

Dados previstos:
- Nome.
- Matrícula única.
- E-mail institucional.

### acervos

Responsável pelo catálogo de livros e seus exemplares físicos.

Funcionalidades:
- Cadastrar livros.
- Editar informações.
- Consultar e pesquisar livros.
- Gerenciar exemplares.
- Gerar QR Codes individuais.
- Consultar disponibilidade.

Cada livro poderá possuir vários exemplares físicos.

Exemplo: ao cadastrar um título com quantidade 10, o sistema deverá criar automaticamente 10 registros de exemplares, cada um com seu próprio identificador e QR Code.

### emprestimos

Responsável pelas movimentações dos exemplares.

Funcionalidades:
- Solicitação de empréstimo pelo aluno.
- Aprovação ou recusa pelo professor.
- Registro de empréstimos.
- Definição de datas de retirada e devolução.
- Consulta de empréstimos ativos.
- Identificação de atrasos.
- Solicitação de devolução pelo aluno.
- Confirmação física da devolução pelo professor.
- Histórico de movimentações.

## 5. Tipos de usuários

O sistema terá dois tipos de acesso:

### Professor

Terá acesso administrativo completo.

Poderá:
- Cadastrar e editar livros.
- Gerenciar exemplares.
- Cadastrar e consultar alunos.
- Autorizar ou recusar empréstimos.
- Confirmar devoluções.
- Consultar todos os empréstimos.
- Acessar o dashboard administrativo.

Inicialmente haverá apenas uma professora responsável pelo sistema.

### Aluno

Terá uma área própria e simplificada.

Poderá:
- Criar sua conta.
- Consultar o catálogo.
- Solicitar empréstimos.
- Acompanhar solicitações.
- Consultar seus empréstimos ativos.
- Visualizar datas de devolução.
- Solicitar devoluções.
- Consultar seu histórico.
- Visualizar informações e indicadores pessoais.

O aluno não poderá aprovar empréstimos nem confirmar devoluções físicas.

## 6. Regras de negócio

1. Cada exemplar físico possui um QR Code exclusivo.
2. Um exemplar não pode estar emprestado a dois alunos simultaneamente.
3. A matrícula do aluno deve ser única.
4. Toda solicitação de empréstimo precisa ser autorizada pelo professor.
5. A solicitação de empréstimo não representa, por si só, um empréstimo efetivado.
6. O empréstimo somente será registrado após a autorização e a retirada do exemplar.
7. O aluno poderá solicitar a devolução pelo sistema.
8. A devolução somente será concluída quando o professor receber fisicamente o livro e confirmar no sistema.
9. Os alunos somente poderão visualizar seus próprios dados e movimentações.
10. O professor poderá consultar todas as movimentações.

Não implementar multas, cobranças ou sistemas financeiros. O projeto é voltado ao gerenciamento de um acervo pessoal.

## 7. Organização dos arquivos

Manter a organização centralizada de templates e arquivos estáticos.

Estrutura desejada:

```text
PNLD/
├── setup/
├── usuarios/
│   ├── migrations/
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   └── services.py
├── alunos/
│   ├── migrations/
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   └── services.py
├── acervos/
│   ├── migrations/
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   └── services.py
├── emprestimos/
│   ├── migrations/
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   └── services.py
├── templates/
│   ├── base.html
│   ├── usuarios/
│   ├── alunos/
│   ├── acervos/
│   └── emprestimos/
├── static/
│   ├── css/
│   ├── js/
│   └── img/
├── db.sqlite3
└── manage.py
```

## 8. Padrão de desenvolvimento

Utilizar uma separação de responsabilidades:

- `models.py`: modelos, campos e relacionamentos do banco.
- `views.py`: recebimento das requisições e respostas.
- `urls.py`: rotas da aplicação.
- `services.py`: regras de negócio e operações mais complexas.
- `templates/`: interfaces HTML.
- `static/`: CSS, JavaScript e imagens.

Não colocar toda a lógica de negócio diretamente nas views.

## 9. Estado atual do desenvolvimento

Os arquivos `usuarios/models.py` e `acervos/models.py` ainda não possuem modelos de negócio implementados.

Já existem algumas views provisórias, como `listar_tarefas`, `criar_tarefa` e `dasshboard`. Elas foram utilizadas para compreender a integração entre Django e HTML e não representam necessariamente funcionalidades definitivas do sistema.

O login já possui uma implementação inicial utilizando `authenticate`, `login` e o modelo `User` do Django.

Não apagar ou substituir as implementações existentes sem antes analisá-las.

## 10. Instruções importantes para o Codex

Antes de realizar qualquer alteração:

1. Analise toda a estrutura existente do projeto.
2. Leia os arquivos de configuração, URLs, models, views e templates.
3. Identifique o que já está implementado e o que ainda está provisório.
4. Verifique se há funcionalidades que podem ser reaproveitadas.
5. Apresente um diagnóstico da arquitetura atual.
6. Compare a arquitetura atual com a arquitetura desejada descrita neste documento.
7. Sugira um plano de implementação dividido em etapas.

**IMPORTANTE: nesta primeira análise, não modifique nenhum arquivo, não crie migrations, não exclua arquivos e não altere o banco de dados.**

Quero primeiro revisar o diagnóstico e aprovar o planejamento.

Depois, o desenvolvimento deverá acontecer gradualmente, preservando as telas e configurações existentes sempre que possível.

Explique as alterações propostas e apresente os códigos de maneira didática, pois o objetivo também é compreender a arquitetura e o funcionamento do Django.