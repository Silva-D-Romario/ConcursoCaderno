# ConcursoCaderno

Caderno web pessoal para concursos, com Django, SQLite e conteúdo Markdown. Complementa o [MyStudies](https://github.com/Silva-D-Romario/MyStudies): o MyStudies organiza o ciclo; este projeto organiza o conhecimento.

## Executar
Python 3.12 ou 3.13:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8001
```
Abra http://127.0.0.1:8001 e clique em **Criar minha conta**. Cada conta começa vazia. O botão **Adicionar estrutura** carrega opcionalmente o trecho do edital BB 2022/001 — Agente de Tecnologia.

## Uso
1. Crie um concurso e suas disciplinas.
2. Dentro de cada disciplina, crie pastas e subpastas.
3. Crie um resumo ou importe um arquivo UTF-8 `.md`.
4. Edite o Markdown, salve e visualize a versão renderizada.
5. Marque os resumos revisados e busque por título ou texto.
6. Exporte um resumo em `.md` ou uma árvore inteira em ZIP.

No menu, **Minha biblioteca** abre a lista dos seus concursos e a opção **+ Novo concurso**. A tela **Perfil** reúne os dados da conta e a troca de senha, que exige a senha atual e mantém sua sessão conectada. **Sair** encerra a sessão.

O conteúdo Markdown é guardado como texto no SQLite: o arquivo .md é produzido ao exportar. Pastas são registros hierárquicos no banco. Exportar não altera o original.

## Privacidade e dados
Cada consulta exige login e verifica o proprietário. Dados, credenciais e resumos pessoais em `data/` e `private/` não entram no Git. Quem clonar terá sua própria base. O servidor padrão atende somente este computador. Hospedagem pública requer configuração de produção (HTTPS, secrets, DEBUG=0, hosts, limites de login e backups).

Banco: `data/caderno.sqlite3`. Para backup completo, pare o servidor e copie a pasta `data/` para local seguro. ZIP é uma exportação de conteúdo, não um backup de contas.

## Edital e conteúdo
O modelo reproduz o **trecho fornecido pelo usuário**, não o edital integral: 7 disciplinas e 76 assuntos. BD e Desenvolvimento pertencem a TI. O material é referência histórica de 2022, não anúncio de concurso atual. Erros de OCR do texto original permanecem identificáveis na fonte em `notebooks/data/bb2022.txt`.

Resumos pessoais são importados separadamente:
```bash
python manage.py import_notes --username SEU_USUARIO --file private/resumos.json
```
Formato: lista JSON com `subject` (título da disciplina), `topic` (número com dois dígitos), `title` e `body` (Markdown). A importação é transacional e não sobrescreve notas existentes.

## Qualidade
```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```
Testes cobrem isolamento (inclusive no menu), CRUD, CSRF, troca de senha e preservação da sessão, sanitização de HTML, importação/exportação e estrutura do edital.

## Etapas
1. **Entregue:** autenticação, biblioteca hierárquica, editor/leitor Markdown, pesquisa, revisão, importação/exportação, SQLite, testes e CI.
2. **Conteúdo em andamento:** resumos autorais por assunto, exemplos resolvidos, fontes e perguntas de revisão. A estrutura do programa não significa cobertura completa.
3. **Planejada:** revisões espaçadas, flashcards e questões com histórico.
4. **Planejada:** integração de sessões com MyStudies, indicadores de cobertura e backup/restauração guiados.

## Organização
- `config/`: configuração e rotas.
- `notebooks/`: domínio, formulários, views, testes, migrations e carga opcional.
- `templates/`, `static/`: interface servida pelo Django, sem build Node.
- `data/`, `private/`: dados exclusivos da instalação, ignorados pelo Git.

Branches: `main` estável e protegida; `develop` para desenvolvimento. Commits por responsabilidade, PR e check obrigatório antes do merge.

Desenvolvido por Romário Silva.

