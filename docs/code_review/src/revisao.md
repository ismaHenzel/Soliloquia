# Revisão de `src/` — o que pode ficar melhor ou mais simples

Leitura completa dos 14 arquivos `.py` de `src/diario/` e de `tools/gen_qmltypes.py`,
contra o catálogo Clean Code (`python-clean-code`) e as regras de forma de
`writing-python`.

**Ponto de partida, para não se perder de vista:** `uv run ruff check .` passa
limpo, `uv run pytest -q` dá 525 verdes em 124s, e as regras que o projeto *não*
liga — `C901`, `PLR0911/0912/0913/0915` — não acusam nada. Não há código morto
(varredura de toda definição contra a árvore inteira), nem `except` nu, nem
`import *`, nem argumento-bandeira, nem cadeia de pontos. Os comentários quase
todos dizem *por que*, não *o que*. O que segue são refinamentos, não consertos.

Cada item traz a regra entre parênteses. A ordem dentro de cada bloco é a ordem
em que eu mexeria.

---

## Alta — vale mexer

### 1. `edits.py`: o trio que quer ser um tipo (F1, G16, P3)

> **Fechado em `2c3097b`.** As quatro passaram a receber um `Edit(NamedTuple)` e
> caíram para dois argumentos. `Edit` continua sendo tupla, então os sete testes
> de `edit_span` que comparam contra `(1, 0, 1)` não mudaram uma linha.

`(at, removed, inserted)` viajava como três inteiros soltos por quatro funções:

```python
def shift_offset(offset: int, at: int, removed: int, inserted: int) -> int
def shift_range(r: Sequence[int], at: int, removed: int, inserted: int) -> list[int] | None
def shift_ranges(ranges: ..., at: int, removed: int, inserted: int) -> ...
def shift_chapters(chapters: ..., at: int, removed: int, inserted: int) -> ...
```

Duas dessas assinaturas têm quatro parâmetros — F1 pára em três — e
`edit_span` devolve `tuple[int, int, int]`, que não diz nada a quem lê.

Um `class Edit(NamedTuple): at; removed; inserted` reduz as quatro assinaturas a
dois argumentos e faz o retorno de `edit_span` se explicar sozinho. Os testes já
chamam essas funções por palavra-chave (`at=`, `removed=`, `inserted=`), então a
mudança é pequena e o diff dos testes é mecânico.

### 2. `search.fold()` é 7× mais caro do que precisa (G21)

> **Fechado em `1fc5802` + `5d49abc`, e não como está escrito abaixo.** A
> primeira tentativa dobrou a string inteira aceitando o resultado quando o
> comprimento batia — e **isso estava errado**: deslocamento depende de *cada
> prefixo* manter o comprimento, não do total. Buscar "cha" em `"ﬁcha do café"`
> passou a devolver `start=2` para um casamento que começa em 1, e esse número
> chega ao `DiaryStore.reveal`. O que ficou de pé foi uma tabela de tradução com
> cache (`str.translate`), que decide caractere a caractere por construção:
> **11,4 ms → 0,57 ms**, 20×, sem trade-off nenhum.

`fold` chama `_fold_char` por caractere, e `_fold_char` chama
`unicodedata.normalize` uma vez por caractere. Medido nesta máquina, sobre 21.200
caracteres de texto acentuado:

| caminho | tempo |
|---|---|
| `fold()` como está, caractere a caractere | **15,13 ms** |
| `normalize` na string inteira, uma vez | **2,25 ms** |

Mesmo resultado, mesmo comprimento, nos dois casos.

Por que isso importa: `SearchPane.qml` chama `DiaryStore.findText` atrás de um
`Timer` de 150 ms, e `find_occurrences` dobra o texto de **todas** as páginas a
cada disparo, na thread principal. Um diário de ~200 mil caracteres — cem
páginas de duas mil — gasta perto de 140 ms desse orçamento de 150 ms só
dobrando texto, e é a thread que desenha.

A razão de o caminho por caractere existir está na docstring e é boa: alguns
caracteres (ß, ligaduras) dobram para mais de um caractere, e um `fold` que
mudasse o comprimento faria todo deslocamento apontar para o lugar errado. Mas
isso se resolve pelo comprimento: normalize a string inteira, compare
`len(dobrada) == len(original)`, e só caia no caminho por caractere quando não
bater. O caso comum — que é todo texto em português, inglês e espanhol — passa
a pagar uma chamada em vez de vinte mil.

Isto não contradiz o "nada aqui constrói um índice" do cabeçalho do módulo:
continua sem índice, só sem o custo por caractere.

### 3. `chapters.py`: o contrato de imutabilidade é inconsistente (G11)

> **Fechado em `077ed45`.** As quatro devolvem cópias, e o docstring do módulo
> passou a dizer isso. Os dois testes novos escrevem no retorno e conferem a
> página — que é o que os dois antigos pareciam fazer e não faziam.

Três das quatro funções que devolvem uma lista de capítulos devolvem coisas
diferentes:

| função | o que devolve |
|---|---|
| `open_chapter` | lista nova, **com os mesmos dicionários** da página |
| `remove_chapter` | lista nova, **com os mesmos dicionários** da página |
| `close_chapter` | lista nova, com **cópias** (`dict(chapter)`) |
| `edits.shift_chapters` | lista nova, com dicionários novos |

Verificado na prática: mutar o resultado de `open_chapter` escreve na página.

```
open_chapter compartilha os dicts : True
página depois de mexer no retorno : {'start': 5, 'end': 13, 'close': 999}
close_chapter compartilha         : False
```

Os testes `test_opening_does_not_mutate_the_page` e
`test_removing_does_not_mutate_the_page` passam mesmo assim, porque só olham a
*lista* — os dicionários dentro dela nunca são conferidos. Hoje ninguém escreve
no retorno, então nada quebra; o defeito é o contrato, que promete duas coisas
diferentes conforme a função que se chamou, e o teste que parece guardá-lo e não
guarda.

Duas saídas honestas: copiar nas quatro (`dict(chapter)` em `open_chapter` e
`remove_chapter`, como `close_chapter` já faz), ou dizer na docstring do módulo
que as listas são novas e os capítulos são os mesmos. A primeira é mais barata
de lembrar.

### 4. `diary_store.py`: 660 linhas, ~40 membros, seis assuntos (G30, G8)

As tarjas de seção — `# ---- password lifecycle`, `# ---- navigation`,
`# ---- persistence` — são exatamente o antipadrão da função longa com
comentários marcando trechos, só que em escala de classe. O núcleo puro já saiu
daqui; o que ainda dá para tirar é a **metade da persistência**: `_can_save`,
`_payload`, `_save_sync`, `_write_encrypted`, `_restart_worker`,
`_report_unexpected_failure`, mais o `ThreadPoolExecutor` e o `QTimer` do
autosave. Isso é um colaborador que o store possui, não mais um assunto que ele
é.

Ressalva que eu respeitaria: `bridge/` é um arquivo por tipo visível ao QML, e o
`qmldir`/`gen_qmltypes.py` dependem disso. A fachada tem que continuar sendo uma
classe só; quem muda de lugar é o miolo.

---

## Média

### 5. `diary_store.py`: o mesmo conserto aplicado uma vez, não duas (G5)

`goPrevious`, `goNext` e `goToDate` repetem, cada um, o mesmo bloco de três
emissões (`currentPageChanged`, `highlightsChanged`, `chaptersChanged`).
`_announce_reload` já é essa ideia um nível acima — falta o irmão dele,
`_announce_page_turn()`.

Na mesma linha, e menos urgente: `changePassword` e `destroy` repetem a mesma
dança de quatro passos (parar o autosave → trocar o worker → mudar → desfazer no
`OSError`), e quatro dos cinco slots de marcação compartilham prólogo e epílogo
idênticos.

### 6. `highlight_marker.underline_segments`: a expressão mais densa de `src/` (G16)

```python
return [
    segment
    for start, end in ranges
    if start < end
    for block in _blocks_in(document, start, end)
    for segment in _segments_in_block(block, start, end)
]
```

Três `for` e um `if`. É o caso que `writing-python` nomeia: compreensão com dois
ou mais `for` aninhados e um filtro volta a ser laço, ou vira dois passos. Aqui
dois passos caem bem — os pares válidos primeiro, os segmentos depois.

### 7. `theme.py`: a constante que só o comentário liga (G25)

`0.88` aparece duas vezes: no ramo noturno de `palette` e dentro de `_danger` —
e a docstring de `_danger` diz, com todas as letras, "0.88 do caminho, a mesma
distância que a tinta percorre". Ou seja: é uma constante compartilhada,
documentada como compartilhada, escrita como literal nos dois lugares. Um
`INK_LIFT: Final = 0.88` faz o comentário parar de ser o único vínculo.

Os outros números (−19, 1.81, 0.268, 14.25, ...) são medições contra o
`Theme.qml` que este arquivo substituiu, e a docstring diz isso — esses podem
ficar.

Ainda em `palette`, duas linhas do dicionário têm três chamadas de profundidade
numa expressão só:

```python
"roll": _to_hex(_shift(sheet, sat=1.51, value=_mix(value, ink_value, 0.139))),
```

O limite de `writing-python` é duas; um nome intermediário resolve as duas
linhas.

### 8. `strings.language_by_id`: três camadas de recuo, duas inalcançáveis (G9, G12)

> **Fechado em `1d60f35`**, junto com `theme.hand_by_id`.

Varre `LANGUAGES` procurando o id; não achando, varre de novo procurando
`DEFAULT_LANGUAGE`; não achando, devolve `LANGUAGES[0]`. A segunda varredura só
falha se `"en"` sumir da tabela, e `test_the_three_languages_are_offered` já
transforma isso em build vermelho — a terceira linha é defesa contra algo que
não pode acontecer. Um dicionário por id, montado uma vez, resolve em uma linha
e ainda tira a varredura linear de dentro de `Preferences.locale`, que é uma
`Property` que o QML lê por binding. `theme.hand_by_id` tem a mesma forma, com
uma camada a menos.

### 9. Anotações que faltam onde o resto do arquivo é preciso (P3, G11)

- `Preferences._stored() -> dict` e `_stored_pair(stored: dict, ...)` — `dict`
  pelado num arquivo que é exato em todo o resto; o que se quer dizer é
  `dict[str, object]`.
- `ChapterFormatter.__init__(self, parent=None)` — sem anotação, enquanto o
  irmão `HighlightMarker.__init__(self, parent: QQuickPaintedItem | None = None)`
  tem.
- `highlight_marker._layout_signals(quick_doc)` — a única função do arquivo sem
  tipo de retorno, e a única definida *abaixo* da classe que a usa (G17: o
  código onde se espera encontrá-lo; as outras funções livres estão todas em
  cima).
- `tools/gen_qmltypes.py::_is_qml_element(cls: dict)` — mesmo `dict` pelado.

### 10. `crypto.py` destoa do resto de `core/` (G11)

É o único módulo cujas constantes não são `Final` e cujas funções públicas
(`generate_salt`, `derive_key`, `encrypt`, `extract_salt`, `decrypt`) não têm
docstring nenhuma. O layout do blob está documentado no cabeçalho, o que salva a
leitura — mas é o arquivo que deriva a chave, e é o que menos se explica.

Nota: `SCRYPT_N` é mutável de propósito (`conftest.py` e `quit_probe.py` baixam
o custo), então `Final` aqui é sinal de tipo, não trava.

---

## Baixa

### 11. `main._load_fonts` reporta pelo único canal que ninguém vê

```python
print(f"could not load the font {font_file}", file=sys.stderr)
```

O `CLAUDE.md` descreve exatamente esta classe de defeito como invisível
("imagem que não carrega aparece como área vazia, não como erro"), e uma fonte
que não registra é a mesma coisa: o diário abre lettered no substituto que o Qt
escolher. Num duplo-clique não há terminal para o `stderr` ir. `test_hands.py`
cobre as fontes que estão no repositório; o que não cobre é o build empacotado,
que é onde isso acontece.

### 12. `strings.TEXTS`: só o `pt` tem os marcos de seção (G11)

`pt` carrega 7 comentários de seção (`# the password scroll`,
`# what the store reports`, ...), `en` tem 2, `es` não tem nenhum. Como a regra
do projeto é acrescentar chave nos três idiomas no mesmo commit, quem edita `es`
está sempre contando linhas para achar o lugar.

### 13. `qmlmodule`: defensivo de um lado, direto do outro (G12)

`provided` lê com `getattr(cls, "_qml_instance", None)`; `provide` escreve com
`cls._qml_instance = instance`. Como as três classes singleton declaram
`_qml_instance: X | None = None` no corpo, o `getattr` com padrão nunca exerce o
padrão.

### 14. `tools/gen_qmltypes.py`: o mesmo JSON lido duas vezes (G16)

`as_objects(dump)` faz `json.loads`, muda e faz `json.dumps`; em seguida
`exposed_classes(dump)` faz `json.loads` do mesmo texto de novo. Se o dicionário
viajasse no lugar da string, some uma serialização e duas desserializações. É
também o único `TRY301` do repositório (`raise GenerationError` dentro do
próprio `try`), que fica mais claro movendo o `raise` para depois do bloco.

### 15. O par sem nome, em quatro módulos (G19)

> **Continua aberto.** O item 1 deu nome ao *trio*; o par `[start, end]` segue
> solto em `page.toggle_range`, `edits.shift_range`, `diary_store.currentHighlights`
> e `highlight_marker.ranges`.

`r[0]` e `r[1]` para "início e fim de uma marca" aparecem em `page.toggle_range`,
`edits.shift_range`, `diary_store.currentHighlights` e
`highlight_marker.ranges`. É a mesma raiz do item 1. Um `NamedTuple` continua
sendo uma tupla — serializa em JSON como lista e atravessa para o QML como
`QVariantList` sem mudar nada no arquivo salvo — então a conversão pode viver só
nas bordas (`load_pages` e o setter de `ranges`).

### 16. `search.snippet_around`: um nome para duas coisas (N4)

`space` é atribuído no bloco da esquerda e reatribuído no da direita, com
significados diferentes (o espaço *depois* do corte à esquerda, o espaço *antes*
do corte à direita). Dois nomes custam uma linha.

---

## O que eu deixaria como está

- `page.load_pages` valida menos que `preferences.py`, e está certo: o
  `preferences.json` é texto puro que qualquer coisa pode ter escrito, enquanto o
  `diary.enc` passou por AES-GCM — a etiqueta de autenticação já rejeitou tudo
  que não saiu daqui. A assimetria é deliberada e vale ficar escrita.
- Os números de `theme.palette`: são medições contra o `Theme.qml` anterior, e a
  docstring diz isso. Nomear onze deles não deixaria nada mais claro.
- O laço `while at != -1` de `find_occurrences`: acumula, tem saída antecipada e
  cruza estado — é o caso em que o laço ganha da compreensão.
