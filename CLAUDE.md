# Soliloquia

Diário pessoal criptografado, com visual de pergaminho. PySide6 (Qt 6), Python
3.12+, pytest, ruff, uv, PyInstaller.

## Três arquivos que se atualizam junto com o código

Não são extras nem documentação "para depois". **Uma mudança que os deixa
desatualizados não está pronta**, e os três falham em silêncio: nenhum deles
reclama sozinho quando fica errado.

### 1. `docs/mapa.html` — o mapa da tela

Responde "quebrou isto na tela, qual arquivo desenha?". Atualize no **mesmo
commit** quando houver:

- um arquivo QML novo, movido ou renomeado;
- um módulo novo em `bridge/` ou `core/`;
- um pedaço da tela que passou a ser desenhado por outro arquivo;
- uma forma nova de abrir, fechar ou operar qualquer painel;
- qualquer coisa que torne falsa uma frase já escrita lá.

`tests/contracts/test_map.py` cobre **metade**: falha se um `.qml` ou módulo em
disco não estiver nomeado no mapa, e falha se um caminho nomeado no mapa não
estiver em disco. **A outra metade nenhum teste alcança:** se os óculos passarem
a abrir a aparência, o mapa vai seguir dizendo que abrem a busca e a suíte fica
verde. Essa parte é sua.

O mapa é um arquivo único e autocontido — sem CDN, sem fonte remota, sem
`fetch`. Mantenha assim.

### 2. `README.md`

Atualize quando mudar **como alguém roda, verifica, empacota ou desenvolve** o
projeto:

- um comando novo, mudado ou que deixou de valer;
- um passo de verificação (qmllint, gerador de tipos, shader) com caminho ou
  invocação diferente;
- uma dependência ou ferramenta nova;
- mudança no empacotamento (`soliloquia.spec`, PyInstaller);
- um arquivo citado no texto que mudou de lugar ou de nome.

Nenhum teste lê o README. Um comando errado ali custa a tarde de quem confiar
nele.

### 3. `src/core/strings.py` — os três idiomas

**Todo texto que aparece na tela passa por aqui, sempre, nos três idiomas.**
Não existe "depois eu traduzo": o app fala português, inglês e espanhol, e uma
frase que só existe em um deles é uma tela quebrada para dois terços de quem
abre.

Ao acrescentar qualquer texto visível:

1. Some a chave em `TEXTS` para **`pt`, `en` e `es`** — as três, no mesmo
   commit.
2. No QML, leia por `Strings.text.<chave>`. **Nunca escreva a frase no `.qml`.**
3. Datas passam por `Strings.dateOf(iso, Preferences.language)`, nunca
   formatadas à mão.
4. Erro que vem do Python: o store reporta a **chave**, não a frase.
5. Idioma novo pede também `MONTHS`, `DATE_FORMATS` e uma entrada em
   `LANGUAGES` — cada idioma se nomeia na própria língua.

Não há fallback silencioso, e isso é de propósito: uma chave faltando é bug de
código-fonte, e cair para o inglês por baixo esconderia exatamente o que
precisa ser visto.

`tests/core/test_strings.py` pega: chave que falta em um dos idiomas, frase
vazia, chave que o QML pede e não existe, chave que o store reporta e não
existe. **Não pega — e é o jeito mais fácil de errar — texto cru escrito direto
no `.qml`.** Ele nunca chega a pedir chave nenhuma, então nada o vê. Hoje os
únicos literais na árvore são `"Soliloquia"` no título de `Main.qml` e no
pergaminho de `PasswordScroll.qml` — o nome do app, que é nome próprio e não se
traduz.

## Funcionalidade nova vem com teste

**No mesmo commit, sempre.** Não existe "depois eu cubro": a próxima pessoa a
mexer nisso não vai saber que o comportamento era intencional, e nada vai
avisá-la quando ela o desfizer.

A ordem importa:

1. **Escreva o teste antes** e rode. **Ele tem que falhar** — e falhar pelo
   motivo certo, não por `ImportError` ou por nome errado.
2. Implemente.
3. Rode de novo: passa.
4. **Falsifique.** Quebre de propósito o que você acabou de fazer e confirme
   que o teste fica vermelho. Depois desfaça.

O passo 4 não é cerimônia — é o único que prova que o teste testa alguma coisa.
Um teste que nunca foi visto falhar não é um teste, é uma linha verde. Os planos
em `docs/superpowers/plans/` fazem esse passo explícito; siga o mesmo hábito.

**Passar por acaso é o modo de falha mais comum aqui**, e já aconteceu mais de
uma vez neste projeto:

- um `glob` que passou a achar zero arquivos ficou verde checando nada;
- um teste de clique que mirava um único ponto no centro do painel passou
  porque aquele ponto calhou de cair num controle que segurava o evento — todo
  o resto do painel estava quebrado.

Duas defesas contra isso: quando o teste varre alguma coisa, **afirme também
que a varredura achou algo** (veja `test_core_has_files_to_check`); e quando
testar uma área, **percorra a área**, não um ponto dela.

Onde escrever:

- `tests/core/` e `tests/bridge/` espelham as camadas de `src/`;
- `tests/qml/` para o que precisa da árvore QML de verdade;
- `tests/contracts/` para o que cruza as camadas ou guarda uma regra estrutural;
- `tests/helpers/` é ferramenta, não teste.

Nomeie o teste como uma frase que diz o que o app faz
(`test_unlocking_does_not_erase_todays_text`), e use a docstring para dizer
**por que o teste existe** — o que quebrou, ou quebraria, sem ele. Teste
comportamento observável, não detalhe de implementação.

## Qual skill manda em cada linguagem

Invoque **antes** de escrever a primeira linha, não depois como conferência.

| Quando | Skill |
|---|---|
| Escrever `.py` do zero — dar forma a função, módulo, pipeline | `writing-python` |
| Mexer em `.py` que já existe | `boy-scout` |
| Revisar `.py` antes de commitar | `python-clean-code` |
| Batizar ou rebatizar qualquer coisa | `clean-names` |
| Assinatura, número de argumentos, função que virou duas | `clean-functions` |
| Comentário ou docstring | `clean-comments` |
| Duplicação, número mágico, intenção obscura, `if/elif` longo | `clean-general` |
| Qualquer coisa em `tests/` | `clean-tests` |
| Escrever ou mexer em qualquer `.qml` | `qt-qml` |
| Antes de commitar mudança em `.qml` | `qt-qml-review` |

As duas de QML vêm do plugin `qt-development-skills` e respondem por nome.

**As oito de Python não respondem por nome** — `Skill(clean-tests)` devolve
`Unknown skill`. Elas moram um nível fundo demais para o registro:
`~/.claude/skills/python/<nome>/SKILL.md`, quando ele procura
`~/.claude/skills/<nome>/SKILL.md`. Até isso mudar, invoque-as **lendo o
arquivo**:

```
~/.claude/skills/python/writing-python/SKILL.md
~/.claude/skills/python/python-clean-code/SKILL.md
~/.claude/skills/python/boy-scout/SKILL.md
~/.claude/skills/python/clean-{comments,functions,general,names,tests}/SKILL.md
```

**Como elas se dividem, para não invocar as oito toda vez:**

- `writing-python` decide **a forma** — contrato de função (guardas → passos com
  nome → retorno), núcleo puro com E/S na borda, laço contra compreensão, dicas
  de tipo. É a que manda quando o código ainda não existe.
- `python-clean-code` é **o catálogo inteiro** de Martin (capítulo 17), as 66
  regras em uma página. É lista de conferência, não guia de escrita: serve para
  a revisão, quando a pergunta é "isto tem defeito?".
- As cinco `clean-*` são fatias desse catálogo, cada uma com exemplo e
  contraexemplo. Chame a fatia quando souber o assunto; chame o catálogo quando
  estiver varrendo.
- `boy-scout` é a que orquestra as outras ao editar código existente: deixar o
  módulo um pouco melhor do que estava. Ela **não autoriza refatoração paralela**
  — a melhoria tem que caber no arquivo que a tarefa já ia tocar.

**Quando duas discordam, a forma ganha da regra.** `writing-python` e o catálogo
colidem em pontos conhecidos, e este projeto já decidiu:

- **F1 (máximo 3 argumentos)** — as quatro de `edits.py` estouravam o limite
  carregando `(at, removed, inserted)` solto. **Não estouram mais:** o trio virou
  `Edit(NamedTuple)` e as quatro assinaturas caíram para dois argumentos. Não foi
  ceder ao número — foi que os três *eram* uma coisa só, e a assinatura não
  dizia. `Edit` continua sendo tupla, então nada mudou na fronteira com o JSON.
  Ficam de fora, e de propósito, `search.snippet_around(text, start, end, margin)`
  e `theme._shift(rgb, value, hue, sat)`: ali os quatro não formam um conceito, e
  inventar um tipo para caber em três esconderia o que a chamada mostra.
- **G18 (preferir método de instância a `@staticmethod`)** — `core/` é módulo de
  funções, e as classes que existem lá são forma de dado (`TypedDict`,
  `NamedTuple`, exceção), não hierarquia. Os `@staticmethod` de `Preferences`
  seguem esse desenho, não o contrariam.
- **P2 (`Enum`)** — não há `Enum` nenhum, porque esses valores atravessam para o
  QML e para o JSON em disco, onde chegam como string de qualquer jeito.

As três estão registradas com o motivo em
[`docs/code_review/catalogo.md`](docs/code_review/catalogo.md). Se você encontrar
uma quarta colisão, decida e **escreva a decisão lá** — senão a próxima revisão
vai reabrir a mesma discussão do zero.

`qt-qml-review` **não substitui** o `pyside6-qmllint` da seção abaixo. Ela
analisa QML puro — bindings, layout, loaders, delegates, estados, desempenho.
O qmllint resolve os tipos Python contra o `.qmltypes` gerado, e é o único que
pega um `DiaryStore.searchLimit` escrito errado. Os dois rodam; nenhum cobre o
outro.

**`qt-qml-test` não se usa aqui**, e não por descuido: ele gera Qt Quick Test
(`TestCase`, `SignalSpy`, `tryCompare`) em arquivos `.qml`, e esta suíte dirige
o QML a partir do pytest, com a árvore real e os helpers de `tests/helpers/`.
Um segundo estilo de teste rodado por um segundo mecanismo custaria mais do que
daria. Testes de QML seguem `tests/qml/` como está. Migrar isso seria decisão de
porte próprio, com spec própria.

## Idioma do projeto

- **Código, nomes e comentários: inglês.** Vale para `.py`, `.qml`, `qmldir` e
  docstrings de teste.
- **Documentação e mensagens de commit: português.** `docs/`, specs, planos e
  este arquivo.
- **O `README.md` é a exceção, e é inteiro em inglês.** Ele é a porta do
  repositório público: quem chega ao GitHub sem falar português não passa da
  primeira linha. Mantenha-o em inglês ao atualizá-lo — inclusive os
  comentários dentro dos blocos de comando — e cite os rótulos da tela pela
  frase em `en` de `core/strings.py`, não pela em `pt`.
- O português em `core/strings.py` e nos dados de teste (`"página do passado"`)
  é conteúdo, não descuido.

## Estrutura

- `src/bridge/` — a fronteira que o QML enxerga, **um arquivo por tipo**.
  O nome lido num `.qml` é o nome de um arquivo aqui.
  `tests/contracts/test_smoke.py` varre a pasta e cobra de **todo** módulo
  dela o mesmo `QML_IMPORT_NAME` e `QML_IMPORT_MAJOR_VERSION`: um ajudante
  comum largado ali não falha como "arquivo no lugar errado", falha como
  `AttributeError` num teste de contrato.
- `src/paths.py` — o lugar de um ajudante que precisa de Qt mas não é
  tipo de QML, como `default_data_file`. Foi daí que ele saiu: morava no
  `diary_store.py`, e a `Preferences` importava um tipo inteiro só para achar
  uma pasta.
- `src/core/` — o diário sem Qt. **Nada aqui importa PySide6**, e
  `tests/contracts/test_pure_core.py` faz disso uma falha de build.
- `src/qml/Diary/` — o módulo QML. Todo `.qml` precisa estar declarado
  no `qmldir`, senão ele não existe para `import Diary` — sem erro, sem aviso.
  `tests/contracts/test_qmldir.py` guarda isso.
- **Não há pacote acima de `src/`**, de propósito: `core`, `bridge`, `main`,
  `paths` e `qmlmodule` são nomes de topo. O preço é conhecido — são nomes
  disputados num site-packages compartilhado —, e é aceito porque este app só
  vive na própria venv e num bundle PyInstaller.
- Imports internos **sempre absolutos** (`from core.page import Page`).
  O `pyside6-metaobjectdump` não segue import relativo nu, e um dump vazio é
  silencioso.

## Antes de dar um commit por pronto

```bash
uv run pytest -q          # a suíte inteira, verde
uv run ruff format . && uv run ruff check .
uv run python tools/gen_qmltypes.py   # se mexeu em Property/Signal/Slot exposta
uv run pyside6-qmllint -I src/qml $(find src/qml -name '*.qml')
```

O `qmllint` tem um aviso conhecido e pré-existente
(`ChapterFormatter is not resolved`, metatypes que faltam no wheel do PySide6).
Qualquer `Unqualified access` é novo e é problema.

## O que a suíte não vê

Ela roda offscreen e é forte em store, geometria e até pixel — mas deixa passar
duas classes de defeito, e ambas já morderam:

- **Imagem que não carrega** aparece como área vazia, não como erro. Nenhum
  teste olha para uma imagem.
- **`ReferenceError` em QML** degrada para `undefined` em silêncio: um arquivo
  que perde o `import Diary` continua carregando, só que sem cor.

Mexeu em caminho de asset, posição de arquivo QML ou qualquer coisa visual? Peça
ao humano para abrir o app (`uv run soliloquia`) e olhar.

## Entrada de eventos no QML

Um toque chega a **todos** os handlers sob ele, não só ao de cima. Um
`TapHandler` numa camada de baixo dispara junto com o controle em que se
clicou, a menos que esse controle segure um grab exclusivo — o que espaçamento,
padding e margem não fazem. Se precisar de "clicar fora", decida por geometria
(`item.contains(item.mapFromItem(null, ponto))`), nunca por empilhamento. Veja
`onBareDesk` em `DiaryPage.qml`.

`mapFromScene` é só C++; do QML, a cena é o item `null`.
