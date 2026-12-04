# Sistema de Gestão de Acervos PNLD

Aplicação web em Django para administrar livros, exemplares identificados por QR Code, estudantes, solicitações e empréstimos do acervo PNLD.

Este guia prepara uma instalação local nova em Windows, macOS ou Linux. O projeto usa SQLite em desenvolvimento e não exige servidor de banco de dados separado.

## Requisitos

- Python **3.13.x**. A versão usada para validar este projeto foi Python 3.13.16.
- Git, caso vá clonar o repositório.
- Acesso à internet durante a instalação das dependências.

O Django e as bibliotecas do projeto estão listados em `requirements.txt`. O pacote `qrcode[pil]` fornece geração de QR Codes e suporte de imagem.

## Obter o projeto

```bash
git clone https://github.com/JacksonDev-BR/Projeto-AcervosLiterarios.git
cd Projeto-AcervosLiterarios
```

Se o projeto já estiver na máquina, abra o terminal na pasta que contém `manage.py` e siga a partir da criação do ambiente virtual.

## Criar o ambiente virtual e instalar dependências

Use um ambiente virtual separado para cada cópia do projeto.

### Windows PowerShell

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Se o comando `py -3.13` não estiver disponível, instale Python 3.13 e crie o ambiente com o caminho completo do interpretador:

```powershell
& "C:\caminho\para\Python313\python.exe" -m venv .venv
```

A ativação é opcional. Se preferir ativar o ambiente no PowerShell, execute `.\.venv\Scripts\Activate.ps1`. Sem ativá-lo, use `.\.venv\Scripts\python.exe` no início de cada comando Windows.

### macOS ou Linux

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Para confirmar o interpretador e o Django:

```bash
python --version
python -m django --version
```

No PowerShell, se não ativar o ambiente, execute os próximos comandos com `.\.venv\Scripts\python.exe` em vez de `python`.

## Configurar o arquivo `.env`

O arquivo `.env` fica na raiz, ao lado de `manage.py`. Ele contém configurações locais e não deve ser enviado ao Git.

Se já houver um `.env` nessa máquina, preserve-o e confira as variáveis necessárias em vez de substituí-lo pelo exemplo.

### Windows PowerShell

```powershell
Copy-Item .env.example .env
```

### macOS ou Linux

```bash
cp .env.example .env
```

Gere uma chave exclusiva para esta instalação.

Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

macOS ou Linux, com o ambiente ativado:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Copie o resultado para `SECRET_KEY` no `.env`, substituindo o texto de exemplo. Não compartilhe essa chave nem reutilize a chave de outra instalação.

O `.env.example` contém os valores para desenvolvimento local. As variáveis disponíveis são:

| Variável | Uso |
| --- | --- |
| `SECRET_KEY` | Chave privada obrigatória do Django; gere uma diferente por ambiente. |
| `DEBUG` | `True` para desenvolvimento local; use `False` em produção. |
| `ALLOWED_HOSTS` | Hosts aceitos, separados por vírgula. Localmente use `localhost,127.0.0.1,[::1]`. |
| `EMAIL_BACKEND` | Backend de e-mail. Se omitido com `DEBUG=True`, usa o console do Django. |
| `EMAIL_HOST`, `EMAIL_PORT` | Servidor e porta SMTP. |
| `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | Credenciais SMTP. Use senha de aplicativo quando o provedor exigir. |
| `EMAIL_USE_TLS`, `EMAIL_USE_SSL` | Segurança da conexão SMTP. Em geral, TLS na porta 587 ou SSL na 465. Não habilite ambos. |
| `DEFAULT_FROM_EMAIL` | Endereço remetente usado nas mensagens. |

Sem SMTP configurado, o sistema **não envia e-mails pela internet**: em desenvolvimento, mensagens de recuperação aparecem no terminal do servidor. Para habilitar envio real, configure as variáveis SMTP no `.env` e defina `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`.

Não coloque senhas SMTP no código, no README ou no `.env.example`.

## Criar as tabelas e iniciar o projeto

Com o `.env` configurado, aplique as migrations:

### Windows PowerShell

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py runserver
```

### macOS ou Linux, com o ambiente virtual ativado

```bash
python manage.py migrate
python manage.py check
python manage.py runserver
```

Abra **http://127.0.0.1:8000/** no navegador. Para parar o servidor, pressione `Ctrl+C` no terminal.

O SQLite é criado como `db.sqlite3` na raiz. Esse arquivo é local, ignorado pelo Git e não deve ser copiado por cima do banco de outra instalação. Cada máquina terá seus próprios usuários e registros, a menos que o banco seja migrado ou restaurado separadamente.

## Primeiro acesso e perfis

### Professor ou administrador

Crie uma conta administrativa no terminal:

Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

macOS ou Linux, com o ambiente virtual ativado:

```bash
python manage.py createsuperuser
```

Responda às perguntas do Django e use a aba **Professor** no login. Contas sem `is_staff=True` não entram nas áreas administrativas. Não existe cadastro público de professores.

### Aluno

Use **Cadastre-se como aluno** na tela de login ou acesse `/cadastro/aluno/`. O cadastro exige matrícula ainda não utilizada, nome, e-mail institucional, turma, turno e senha. A matrícula é armazenada como texto, preservando zeros à esquerda.

O login do aluno aceita matrícula ou e-mail institucional. Após entrar, o estudante é encaminhado para `/alunos/area/`.

Uma migration histórica cria um usuário de teste chamado `1234`, sem perfil `Aluno`. Esse registro não é um acesso de aluno válido e não deve ser usado em produção. Não o remova de bancos existentes sem avaliar os dados locais.

## Endereços principais

| Página | URL |
| --- | --- |
| Login | `/` |
| Cadastro de aluno | `/cadastro/aluno/` |
| Recuperação de senha | `/recuperar-senha/` |
| Área do aluno | `/alunos/area/` |
| Dashboard administrativo | `/acervos/dashboard/` |
| Biblioteca / Acervo | `/acervos/biblioteca/` |
| Gerenciamento de alunos | `/alunos/` |
| Empréstimos | `/emprestimos/` |
| Relatórios | `/emprestimos/relatorios/` |
| Administração Django | `/admin/` |

As páginas administrativas exigem uma sessão autenticada com `is_staff=True`. A área estudantil exige um perfil `Aluno` vinculado à conta Django.

## Testes e verificações

```bash
python manage.py check
python manage.py test usuarios alunos acervos emprestimos
```

No PowerShell, use `.\.venv\Scripts\python.exe` antes de cada comando.

Os testes usam um banco temporário. Para conferir se as migrations estão aplicadas:

```bash
python manage.py showmigrations
```

Ao alterar models durante o desenvolvimento, gere e revise migrations antes de aplicá-las:

```bash
python manage.py makemigrations
python manage.py migrate
```

## Observações sobre produção

`runserver` é destinado somente a desenvolvimento local. Para publicar o sistema, configure `DEBUG=False`, uma `SECRET_KEY` privada, `ALLOWED_HOSTS` com o domínio real, SMTP válido, HTTPS e um servidor WSGI/ASGI apropriado. Não publique `.env` ou `db.sqlite3`; planeje também backups e armazenamento persistente do banco.
