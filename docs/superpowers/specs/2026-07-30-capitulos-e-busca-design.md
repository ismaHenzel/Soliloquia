# Capítulos e busca: alcançar uma página distante

## Objetivo

Três mudanças que só fazem sentido juntas:

- **Capítulos.** Selecionar um trecho e chamá-lo de capítulo. O trecho vira o
  título — maior e com uma régua sépia embaixo — e o texto que vem depois dele
  passa a pertencer àquele capítulo.
- **Um painel de busca.** `Ctrl+P` faz um pergaminho sair da lateral esquerda da
  tela, com três vistas: um calendário, uma busca por palavra e a lista de
  capítulos. Escolher qualquer coisa nele salta para a página.
- **Páginas passadas voltam a ser escrevíveis.** Um capítulo começado ontem
  ainda pode receber texto hoje, na página de ontem.

A navegação hoje é `←` `→` de uma página em uma. Depois de um ano de escrita,
alcançar março são trezentos cliques: é o único problema do app que piora com o
uso. O `docs/roadmap.md` (item 2) já registrava isso; este spec o resolve e
consome aquele item.

## Modelo

### O que é um capítulo

Um capítulo é **um título mais o texto que vem depois dele, dentro da mesma
página**. O título não é um campo separado: é um trecho do próprio texto,
marcado por offsets — como os destaques do `Ctrl+M` já são.

```python
class Chapter(TypedDict):
    start: int          # início do título
    end: int            # fim do título (exclusivo)
    close: int | None   # onde o capítulo termina; None = ainda aberto

class Page(TypedDict):
    date: str
    text: str
    highlights: list[list[int]]
    chapters: list[Chapter]     # ordenados por start, títulos sem sobreposição
```

**O nome do capítulo é `text[start:end]`, e não é guardado em lugar nenhum.**
Corrigir uma letra no título o renomeia na página, no painel e na busca ao mesmo
tempo, sem nenhum estado duplicado para manter em sincronia. Apagar o título
inteiro apaga o capítulo: sem nome, não há capítulo.

**Onde um capítulo termina é calculado, não guardado:**

```python
def chapter_extent(page, i) -> tuple[int, int]:
    """O intervalo [início do título, fim do capítulo) do i-ésimo capítulo."""
    limite = chapters[i + 1]["start"] if i + 1 < len(chapters) else len(text)
    close = chapters[i]["close"]
    return chapters[i]["start"], limite if close is None else min(close, limite)
```

Disso caem de graça as três regras:

- **outro capítulo começou = o anterior fechou.** Não é uma ação, é o `limite`.
  `createChapter` não toca no capítulo anterior.
- **um capítulo nunca atravessa duas páginas.** Os offsets são relativos ao
  texto de *uma* página, e o limite do último capítulo é `len(text)`.
- **uma página pode ter vários capítulos.** São só entradas na lista.

`close` é escrito por uma única coisa: "Finalizar Capítulo". O texto depois dali
não pertence a capítulo nenhum, e a busca o rotula pela data.

### Compatibilidade

`load_pages()` ganha um `page.setdefault("chapters", [])` ao lado do que já faz
para `highlights`. Diários gravados antes desta versão abrem sem migração.

Nada muda na criptografia, no formato do arquivo (`{"pages": [...]}`) nem no
`.bak`.

## Arquitetura

O `diary_store.py` tem 430 linhas e ganharia oito entradas novas. Em vez de
engordá-lo, o núcleo puro que já está lá sai para módulos próprios e o novo
nasce ao lado dele. Nenhum destes quatro toca em Qt, senha ou disco: recebem
`list[Page]` ou `str` e devolvem dados.

| módulo | conteúdo |
|---|---|
| `page.py` *(movido)* | `Page`, `Chapter`, `blank_page`, `load_pages`, `format_date_pt`, `toggle_range` |
| `chapters.py` *(novo)* | `open_chapter`, `close_chapter`, `chapter_extent`, `chapter_at`, `title_of`, `chapters_of` |
| `search.py` *(novo)* | `find_occurrences`, `filter_chapters`, `written_dates`, `snippet_around` |
| `edits.py` *(novo)* | `edit_span`, `shift_range`, `shift_ranges`, `shift_chapters` |
| `chapter_format.py` *(novo)* | `block_spans` (puro) e o `ChapterFormatter` (Qt) |
| `diary_store.py` | só a borda Qt: senha, estado, arquivo, sinais, autosave |

É o mesmo corte que `load_pages()` e `toggle_range()` já provaram no projeto, e
é o que torna a busca testável sem abrir um diário.

`page.py` existe para quebrar o ciclo: `chapters.py` e `search.py` precisam do
tipo `Page`, e `diary_store.py` precisa dos três.

### `edits.py` — as marcações acompanham a edição

Enquanto só a página de hoje era escrevível, o texto crescia pelo fim e os
offsets nunca escorregavam. Liberando a edição do passado, inserir uma frase no
meio empurra tudo que vem depois — e títulos e sublinhados iriam parar na
palavra errada. Duas funções puras resolvem:

```python
def edit_span(old: str, new: str) -> tuple[int, int, int]:
    """(at, removed, inserted): prefixo comum, sufixo comum, o resto."""

def shift_range(r, at, removed, inserted) -> list[int] | None:
    """`r` deslocado; None se a edição o consumiu inteiro."""
```

A regra de `shift_range`, por offset `o`:

| onde | resultado |
|---|---|
| `o <= at` | intacto |
| `o >= at + removed` | `o + inserted - removed` |
| dentro do trecho apagado | `at` |

Um intervalo cujas duas pontas caem dentro do apagado colapsa em `[at, at]` e é
descartado. Para um destaque isso é o certo: o texto sublinhado deixou de
existir. Para um capítulo é o certo pelo mesmo motivo: o título era o nome.

Um capítulo cujo título sobrevive mas cujo `close` é consumido volta a ficar
aberto (`close = None`).

### `search.py` — o que a busca devolve

```python
class Occurrence(NamedTuple):
    date: str      # ISO, para o salto
    label: str     # o título do capítulo, ou a data por extenso
    snippet: str   # "…naquela manhã de março, quando…"
    start: int     # a ocorrência em si, para selecioná-la ao chegar
    end: int
```

**A busca ignora caixa e acento.** `NFKD` dos dois lados, diacríticos
descartados: procurar `marco` acha `março`, `VIAGEM` acha `viagem`. Três linhas
puras que evitam a frustração de não achar o que se sabe que está lá.

**O rótulo** vem de `chapter_at(page, start)`: havendo capítulo, o título dele;
não havendo, `format_date_pt(page["date"])`, que já existe e é como o cabeçalho
da página escreve a data.

**O trecho** é a ocorrência com ~30 caracteres de cada lado, cortado em espaço
quando dá, com `…` nas pontas. É a primeira vez que o app mostra texto de uma
página fora dela — vale ser conservador.

**Uma ocorrência é um resultado.** Duas aparições no mesmo capítulo são duas
linhas, porque cada uma leva a um lugar diferente.

**O corte** é em 200. Para que a lista possa dizer honestamente que há mais,
`find_occurrences(pages, query, limit)` devolve até `limit + 1` ocorrências: a
vista mostra as `limit` primeiras e acrescenta a linha "há mais ocorrências"
exatamente quando recebeu `limit + 1`. Contar tudo para depois descartar seria
varrer o diário inteiro só para escrever uma frase.

**A ordem** é cronológica — pelas páginas, e dentro de cada uma pelo offset. O
mesmo vale para `chapters_of`, que devolve os capítulos na ordem em que foram
escritos.

**Consulta vazia:** `find_occurrences` devolve lista vazia (buscar nada não é
buscar tudo); `filter_chapters` devolve todos os capítulos, que é o estado
inicial da vista de capítulos.

Destaques e capítulos são independentes: um trecho pode ser título e estar
sublinhado ao mesmo tempo, e criar um não mexe no outro.

Buscar é varrer `list[Page]`: destrancado, todo o texto claro já está em
memória. Não há I/O, não há decriptação por página, não há índice para manter.
Nenhum índice será construído; se um dia doer, aí sim.

## A borda Qt

O `DiaryStore` ganha só entradas finas que delegam para os módulos puros.

**Propriedades**

| | |
|---|---|
| `currentChapterTitles` | `[[start, end], …]` — alimenta o formatter e a régua |
| `writtenDates` | `["2026-03-03", …]` — os dias que o calendário acende |

**Slots**

| | |
|---|---|
| `setCurrentText(str)` | era `setTodayText`; escreve em `_pages[_index]`, sem exigir que seja hoje |
| `createChapter(start, end)` | |
| `finishChapter(at)` | grava `close` no capítulo que contém `at` |
| `canFinishChapter(at) → bool` | habilita ou não o item do menu de contexto |
| `goToDate(date) → bool` | o salto que hoje não existe (só há `goPrevious`/`goNext`) |
| `findText(query) → list` | `{date, label, snippet, start, end}` |
| `listChapters(query) → list` | `{date, dateLabel, title, start}` |
| `reveal(date, start, end)` | salta para a data **e** pede o destaque do trecho |

**Sinais novos:** `chaptersChanged` e `revealRequested(start, end)`.

`setCurrentText` passa a fazer o deslocamento antes de gravar:

```python
at, removed, inserted = edit_span(page["text"], text)
page["highlights"] = shift_ranges(page["highlights"], at, removed, inserted)
page["chapters"] = shift_chapters(page["chapters"], at, removed, inserted)
page["text"] = text
```

**A ordem em `reveal()` importa.** Ele emite `currentPageChanged` — que dispara
o `turnAnim`, cujos primeiros 100 ms são o fade do texto *antigo* — e só então
`revealRequested`. Se a `DiaryPage` rolasse na hora, rolaria o texto que ainda
está na tela. Ela guarda o pedido numa `property var pendingReveal` e o aplica
dentro do `ScriptAction` que já existe no meio da animação, logo depois do
`showStoreText()`. O trecho aparece selecionado quando o papel clareia.

## Interface

### O título maior

Duas peças, e nenhuma inventa desenho novo.

**`ChapterFormatter`** (`chapter_format.py`) é um `QSyntaxHighlighter` exposto ao
QML com a mesma API do `HighlightMarker` — que já é o padrão do projeto para
marcações que vivem fora do documento:

```qml
ChapterFormatter {
    document: editor.textDocument
    ranges: DiaryStore.currentChapterTitles
    baseSize: root.fontSize
}
```

`highlightBlock` recebe um bloco por vez, então a única lógica real é traduzir
offsets absolutos em offsets do bloco: `block_spans(ranges, block_start,
block_length)`, pura e testável sem Qt. Sobre o que cair dentro, um
`QTextCharFormat` com `QFont` em `round(baseSize * 1.35)`. Mudar `ranges` ou
`baseSize` chama `rehighlight()`.

O `QSyntaxHighlighter` é o que mantém o arquivo em texto puro. As duas
alternativas foram rejeitadas: `TextArea` em rich text mudaria o formato do
arquivo e faria todos os offsets de destaque apontarem para dentro de tags;
`QTextCursor.mergeCharFormat` tornaria a formatação parte do documento, e aí
digitar logo depois de um título herdaria o corpo maior e toda reatribuição de
`editor.text` a perderia.

**A régua sépia** é um segundo `HighlightMarker`, com
`ranges: DiaryStore.currentChapterTitles`. Zero linha de pintura nova. E como a
espessura da pena já é proporcional à altura da linha (`PEN_WIDTH_RATIO`), a
régua do título sai naturalmente mais encorpada que um destaque comum.

A escrita do diário já é Tangerine **Bold** em toda parte
(`Theme.handwritingFont`), então "negrito" não distinguiria nada: o corpo maior
e a régua são os dois sinais.

### O painel

Cinco arquivos novos: `FilterScroll.qml`, `CalendarPane.qml`, `SearchPane.qml`,
`ChapterPane.qml`, `ResultList.qml`. Vive dentro da `DiaryPage.qml`, acima do
pergaminho na ordem de empilhamento.

**O pergaminho** é o `Parchment` que já existe, em `horizontal: true` (madeiras
à esquerda e à direita), ancorado na borda esquerda, com
`height: parent.height * 0.8` e `width: Math.min(parent.width * 0.44, 480)`. O
`x` anima entre `-width` (fora) e `-rollerSize / 2` (aberto): a madeira esquerda
fica meio para fora da tela, e é isso que faz o painel *sair da lateral* em vez
de flutuar perto dela.

`closable: false` — as madeiras aqui são inertes. Na página do diário elas são o
gesto de fechar-e-trancar, e o mesmo objeto não deve significar duas coisas. O
painel abre e fecha só no teclado.

**O cabeçalho** é `Data · Palavras · Capítulos` em Tangerine, com a ativa
sublinhada pela mesma régua sépia dos destaques. As três vistas ficam num
`StackLayout`, então trocar de aba não apaga o que já foi digitado na outra.

**Calendário** — `‹ Julho 2026 ›` para andar pelos meses, `DayOfWeekRow` com as
iniciais em português e `MonthGrid` com delegate próprio. Ambos vêm no
`QtQuick.Controls.Basic`, que a `DiaryPage.qml` já importa, e ambos aceitam
delegate completamente próprio — nenhuma lógica de datas nossa.

| dia | aparência | clique |
|---|---|---|
| com página | `Theme.ink`, hover | `goToDate` e fecha o painel |
| sem página | `Theme.inkFaint` | inerte, sem `MouseArea` |
| hoje | anel discreto em `Theme.gold` | conforme tenha ou não página |

Dias sem página não são clicáveis: não existem como página, e um calendário que
convida a clicar num dia vazio prometeria algo que o modelo não entrega.

**Palavras e Capítulos** — um `InkField` (o mesmo da tela de senha) filtrando
conforme se digita, com 150 ms de espera antes de buscar, e um `ResultList`
embaixo. O `ResultList` é um `ListView` compartilhado: rótulo em Tangerine,
régua sépia sob ele, e uma segunda linha em corpo pequeno e `Theme.inkMuted`
quando houver. Rolagem por arrasto e roda, sem barra visível.

| vista | rótulo | segunda linha | clique |
|---|---|---|---|
| Palavras | capítulo, ou data por extenso | o trecho em volta | `reveal(date, start, end)` da ocorrência |
| Capítulos | o título | a data por extenso | `reveal(date, start, end)` do título |

Clicar em qualquer resultado fecha o painel.

A "paginação" do pedido original é a lista rolando mais o corte em 200
ocorrências — não há páginas numeradas de resultados.

### A barra de seleção

`SelectionActions.qml` aparece quando `selectionStart < selectionEnd`,
posicionada por `editor.positionToRectangle(...)` logo abaixo do fim da seleção
e presa dentro da área visível do `Flickable`. Duas palavras em Tangerine sobre
um retângulo em `Theme.paper` com fio `Theme.inkFaint`: **Marcar** e **Criar
Capítulo**.

Flutua sob a seleção em vez de morar no rodapé porque a base do pergaminho é
onde estão as madeiras, que agora são o gesto de trancar o diário.

**Marcar** é o mesmo `toggleHighlight` do `Ctrl+M`, com o mesmo comportamento de
alternância: sobre um trecho já sublinhado, ele limpa. O `Ctrl+M` continua
existindo como o caminho de teclado para a mesma ação.

### O menu de contexto

Botão direito na página abre um único item: **Finalizar Capítulo**, habilitado
só quando `canFinishChapter(editor.cursorPosition)` — ou seja, quando o cursor
está dentro de um capítulo ainda aberto.

### Escrever em páginas passadas

A trava é uma linha de cada lado:

- `editor.readOnly: !DiaryStore.currentIsToday` some; o editor é sempre
  escrevível.
- `setTodayText` grava em `_pages[-1]` com uma guarda de `currentIsToday`;
  `setCurrentText` grava em `_pages[_index]`, sem guarda.

O `syncedText` fica exatamente como está. Ele é o que impede o eco de
`onTextChanged` numa virada de página sobrescrever a página de destino, e essa
proteção fica *mais* necessária agora que todas as páginas aceitam escrita.

`currentIsToday` sobrevive, agora só para o anel de "hoje" no calendário.

### Atalhos e os conflitos que eles criam

| tecla | painel fechado | painel aberto |
|---|---|---|
| `Ctrl+P` | abre o painel | fecha o painel |
| `Esc` | solta o cursor do texto | fecha o painel |
| `←` `→` | vira a página | troca de vista |
| `Ctrl+M` | marca a seleção | desligado |
| `Ctrl+±` | corpo da escrita | segue funcionando |

As duas `EdgeZone` ficam desligadas com o painel aberto — a da esquerda estaria
literalmente debaixo dele.

A seta `←`/`→` hoje exige `editor.readOnly || !editor.activeFocus`. Sem
`readOnly`, sobra `!editor.activeFocus`. Como o editor só ganha foco quando se
clica dentro dele, folhear com as setas continua funcionando ao chegar numa
página; só depois de clicar no texto é que o `Esc` passa a ser necessário — a
regra de hoje, valendo agora para todas as páginas.

## Testes

Quatro arquivos novos, todos puros: sem senha, sem arquivo, sem Qt.

`tests/test_chapters.py`

- `chapter_extent` termina no próximo capítulo, e o último em `len(text)`;
- vários capítulos numa página, em ordem;
- `close` posterior ao próximo título é limitado por ele;
- criar um capítulo sobre um título existente substitui o antigo;
- `chapter_at` devolve `None` depois de um `close`.

`tests/test_search.py`

- rótulo vem do capítulo quando há um, da data quando não há;
- `marco` acha `março`; `VIAGEM` acha `viagem`;
- duas ocorrências no mesmo capítulo viram dois resultados;
- o trecho corta em espaço e põe `…` só onde houve corte;
- o corte em 200 ocorrências;
- `filter_chapters` filtra por parte do nome, sem acento e sem caixa;
- `written_dates` lista só os dias com página.

`tests/test_edits.py`

- inserir antes, dentro e depois de uma marcação;
- apagar antes, dentro e depois;
- substituir;
- marcação consumida inteira é descartada;
- título apagado remove o capítulo;
- `close` consumido reabre o capítulo.

`tests/test_page.py` recebe os testes de `load_pages`, `blank_page`,
`format_date_pt` e `toggle_range` que saem do `test_diary_store.py` junto com as
funções — mais um caso novo: `load_pages` põe `chapters: []` numa página que não
tem a chave.

O `tests/test_diary_store.py` ganha: escrever numa página passada chega ao
arquivo; capítulos sobrevivem a gravar-e-reabrir; `goToDate` para uma data que
existe e para uma que não existe; um diário gravado sem a chave `chapters` abre
normalmente; `reveal` emite `currentPageChanged` antes de `revealRequested`.

No QML (`tests/test_diary_page_qml.py`), **dois testes e só dois**: `Ctrl+P`
abre o painel, e o título de capítulo renderiza mais alto que o corpo (um teste
de pixel, no espírito dos que já existem — toda essa formatação pode passar em
teste de propriedade e continuar invisível na tela, que foi o que aconteceu com
o marca-texto).

### A suíte: risco medido e descartado

O `docs/roadmap.md` registra que `uv run pytest` não terminou em 600 s e foi
morto (exit 143). **Isso não se reproduz.** Medido em 2026-07-30, antes de
escrever o plano:

| | |
|---|---|
| suíte completa | **104 testes em 17,2 s** |
| tudo menos o QML | 79 testes em 0,52 s |
| `test_diary_page_qml.py` sozinho | 25 testes em 17,2 s |
| teste mais lento | 2,79 s (`test_closing_the_password_scroll_quits_the_application`) |

Todo o custo está no arquivo QML, e ele é aceitável: são animações reais
esperando terminar, e o `_until` já para assim que a condição se cumpre em vez
de dormir um tempo fixo.

A anotação do roadmap fica obsoleta e não deve orientar o plano. Nenhum trabalho
de performance de teste é necessário antes desta feature.

## Convenções seguidas

Strings de interface literais em português: o projeto não usa `qsTr()` em
nenhum arquivo. `NumberAnimation` para as animações, como o resto do projeto
(`turnAnim`, `toast`, `shake`, `unroll`), não os `Animator` de thread de render.
Funções puras no nível do módulo e o objeto Qt na borda, com `Property`,
`Signal` e `Slot` fazendo só a ligação.

`ChapterFormatter` é um `QmlElement` novo, então
`uv run python tools/gen_qmltypes.py` precisa rodar antes do
`pyside6-qmllint`, como o README manda.

O README perde a frase "o app sempre abre na página de hoje — a única editável"
e ganha o `Ctrl+P`, os capítulos e a edição de páginas passadas.

## Fora de escopo

- **Índice de busca.** Varrer a memória basta; construir índice antes de doer é
  trabalho contra um problema que talvez nunca exista.
- **Buscar só dentro dos destaques.** O roadmap levanta a ideia e ela é boa, mas
  é uma feature diferente.
- **Um botão para abrir o painel.** `Ctrl+P` num primeiro momento, por decisão
  explícita.
- **Criar páginas de dias passados vazios.** Dias sem escrita não são clicáveis
  no calendário.
- **Exportação.** Continua fora, como no spec de 2026-07-19.
