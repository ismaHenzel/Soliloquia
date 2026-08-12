# Refatoração Clean Code Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fechar os itens de alta prioridade da revisão de código limpo sem
mudar nada do que o diário faz na tela — devolvendo primeiro as duas guardas de
teste que cegaram, porque são elas que tornam o resto seguro.

**Architecture:** Oito tasks em quatro fases. A fase 0 não toca em `src/`: ela
conserta as duas guardas que hoje deixariam alguém apagar comportamento com a
suíte verde, e instala a ferramenta de cobertura que hoje não existe. A fase 1
mexe só no núcleo puro (`core/`), onde não há Qt e os testes rodam em
milissegundos. A fase 2 remove o único acoplamento entre dois tipos de fronteira.
A fase 3 são duas simplificações de leitura. Nenhuma task muda comportamento
observável; todas terminam com a suíte verde e um commit.

**Tech Stack:** Python 3.12+, PySide6 (Qt 6), pytest, ruff, uv.

Revisão de origem: [`docs/code_review/`](../../code_review/) —
[`catalogo.md`](../../code_review/catalogo.md) (por regra),
[`src/revisao.md`](../../code_review/src/revisao.md) e
[`tests/revisao.md`](../../code_review/tests/revisao.md) (por pasta).

## Global Constraints

- **Skills de Python, invocadas antes da primeira linha, não depois como
  conferência.** Cada task nomeia as suas em dois pontos: a de **escrita**, antes
  de editar, e a de **revisão**, antes do commit. O mapa é o do `CLAUDE.md`:

  | momento | skill |
  |---|---|
  | dar forma a código novo | `writing-python` |
  | editar código que já existe | `boy-scout` |
  | revisar antes de commitar | `python-clean-code` |
  | assinatura, número de argumentos | `clean-functions` |
  | nome de variável, função ou módulo | `clean-names` |
  | comentário ou docstring | `clean-comments` |
  | duplicação, número mágico, intenção obscura | `clean-general` |
  | qualquer coisa em `tests/` | `clean-tests` |

- **`boy-scout` limita a melhoria oportunista:** ela tem que caber no arquivo que
  a task já ia abrir. Encontrou coisa em outro arquivo? Anota, não conserta aqui.
- **Nenhuma task muda comportamento visível.** Se uma mudança faria a tela agir
  diferente, ela não é desta refatoração — pare e pergunte.
- **Código, nomes, comentários e docstrings em inglês.** Mensagem de commit em
  português, imperativa, como as que já estão no histórico.
- **Baseline: 523 passando e 2 falhando** (`uv run pytest -q`). As duas são
  pré-existentes e nada aqui as alcança — geometria em
  `tests/qml/test_diary_page.py`, `test_the_pointer_reads_a_panel_as_paper_and_not_as_text`
  e `test_the_tools_stay_off_the_sheet_at_the_narrowest_window`, reproduzidas
  mais de vinte commits atrás. **Este plano dizia "525 passando" e estava
  errado**; os números de cada task abaixo já contam a partir de 523. Uma
  terceira falha, ou uma diferente, é da task que está rodando. O número sobe
  quando a task acrescenta teste, e nunca desce.
- **Imports internos absolutos** (`from diario.core.page import Page`).
- **`uv run ruff format . && uv run ruff check .` limpo** ao fim de cada task.
- **O passo de falsificação não é opcional.** Toda task tem um passo que quebra
  de propósito o que ela acabou de fazer e confirma que o teste fica vermelho.
  Um teste que nunca foi visto falhar não é teste, é linha verde.
- **Um commit por task.**

## Escopo

**Está neste plano:** os itens 1, 2 e 3 da revisão de `src/` (Alta), o item 8
(Média), o G13 do catálogo, e os itens 1 e 2 da revisão de `tests/` mais o T2.

**Não está, de propósito:**

- **A extração da persistência de `diary_store.py`** (item 4 da revisão de `src/`,
  660 linhas, `ThreadPoolExecutor` + `QTimer` de autosave). É outro subsistema e
  a única mudança da revisão que pode quebrar gravação de verdade. Merece plano
  próprio, escrito **depois** que este terminar — com as guardas devolvidas e a
  cobertura instalada, que é justamente o que ela precisa para ser segura.
- **G22/G31, a dependência temporal do `main.py`** (`provide(Preferences)` antes
  de `Strings.create()`). O conserto certo é o padrão que `_acquire_lock()` já
  usa, mas mexe na inicialização do app — que é a área que a suíte cobre pior, e
  pede um humano abrindo `uv run diario` para olhar.
- **A deduplicação de `tests/qml/`** (localizadores repetidos, 35 esperas de
  duração fixa). Mexe em quatro arquivos de teste ao mesmo tempo, e não bloqueia
  nada deste plano.

## File Structure

| arquivo | o que muda | task |
|---|---|---|
| `tests/core/test_strings.py` | `STORE_KEYS` passa a nomear as sete chaves | 1 |
| `tests/contracts/test_smoke.py` | varre `bridge/` em vez de listar três módulos | 2 |
| `pyproject.toml` | ganha `pytest-cov` e a configuração de cobertura | 3 |
| `README.md` | ganha o comando de cobertura | 3 |
| `src/diario/core/edits.py` | ganha `Edit`; as quatro `shift_*` passam a recebê-lo | 4 |
| `tests/core/test_edits.py` | chamadas passam a construir `Edit(...)` | 4 |
| `src/diario/bridge/diary_store.py` | o único ponto de chamada de `edit_span` | 4 |
| `src/diario/core/chapters.py` | `open_chapter` e `remove_chapter` devolvem cópias | 5 |
| `tests/core/test_chapters.py` | dois testes novos que hoje falham | 5 |
| `src/diario/core/search.py` | `fold` vira tabela de tradução com cache | 6 |
| `tests/core/test_search.py` | dois testes novos: equivalência por caractere e deslocamento | 6 |
| `src/diario/paths.py` | **criado** — onde os dois arquivos do app moram | 7 |
| `src/diario/bridge/preferences.py` | deixa de importar de `diary_store` | 7 |
| `tests/contracts/test_pure_core.py` | ganha a guarda do desacoplamento | 7 |
| `docs/mapa.html` | ganha a linha de `paths.py` | 7 |
| `src/diario/core/strings.py` | `language_by_id` vira busca em dicionário | 8 |
| `src/diario/core/theme.py` | `hand_by_id` idem | 8 |

---

# Fase 0 — devolver a rede

Nenhuma linha de `src/` muda nesta fase. Ela existe porque as duas guardas
abaixo estão cegas hoje: alguém pode apagar comportamento e a suíte fica verde.
Enquanto for assim, as fases seguintes são reescrita na fé, não refatoração.

---

### Task 1: `STORE_KEYS` conhece as sete chaves, não cinco

`tests/core/test_strings.py` guarda uma verdade importante: toda chave que o
`DiaryStore` emite existe nas três tabelas de texto. Para a extração por regex
não parar de achar nada em silêncio, o arquivo fixa o conjunto mínimo que ela
tem que ver — `STORE_KEYS`. O store hoje emite **sete** chaves; a lista nomeia
**cinco**. Faltam `destroyFailed` e `oldCopyNotRemoved`, as duas mais novas.

O efeito: apague hoje o `errorOccurred.emit("destroyFailed", ...)` e a suíte não
reclama.

**Files:**
- Modify: `tests/core/test_strings.py:24-28`

**Interfaces:**
- Consumes: nada.
- Produces: nada que outra task use.

- [ ] **Step 1: Invocar a skill de escrita**

Invoque `clean-tests`. É teste, e a regra em jogo é a T1 dela.

- [ ] **Step 2: Confirmar o baseline**

Run: `uv run pytest -q`
Expected: `523 passed, 2 failed`

- [ ] **Step 3: Provar que a guarda está cega**

**Apague** a linha 402 de `src/diario/bridge/diary_store.py` — a que emite
`destroyFailed`. Apagar, não comentar: a guarda extrai as chaves com uma regex
sobre o texto do arquivo, e a regex casa dentro de comentário também, então uma
linha comentada continua contando como emitida.

Run: `uv run pytest tests/core/test_strings.py -q`
Expected: **PASS** — e é esse o defeito. Uma chave de erro sumiu do store e
nada ficou vermelho.

**Desfaça a linha antes de seguir** (`git checkout src/diario/bridge/diary_store.py`).

- [ ] **Step 4: Acrescentar as duas chaves**

Em `tests/core/test_strings.py`, substitua:

```python
# What `DiaryStore` reports through `errorOccurred` and `saveFailed`. Named
# here so the extraction below cannot quietly stop finding anything.
STORE_KEYS = frozenset(
    {"wrongPassword", "emptyPassword", "corrupted", "readFailed", "saveFailed"}
)
```

por:

```python
# What `DiaryStore` reports through `errorOccurred` and `saveFailed`. Named
# here so the extraction below cannot quietly stop finding anything -- and so
# that a report which stops being made is a failure rather than a silence.
STORE_KEYS = frozenset(
    {
        "wrongPassword",
        "emptyPassword",
        "corrupted",
        "readFailed",
        "saveFailed",
        "destroyFailed",
        "oldCopyNotRemoved",
    }
)
```

- [ ] **Step 5: Falsificar — a guarda tem que morder agora**

Apague de novo a linha 402 de `src/diario/bridge/diary_store.py`.

Run: `uv run pytest tests/core/test_strings.py::test_every_key_the_store_reports_exists -q`
Expected: **FAIL** com `the store no longer reports ['destroyFailed']`

Repita com a linha 351 (`oldCopyNotRemoved`).
Expected: **FAIL** com `the store no longer reports ['oldCopyNotRemoved']`

**Desfaça:** `git checkout src/diario/bridge/diary_store.py`

- [ ] **Step 6: Suíte verde e lint**

Run: `uv run pytest -q`
Expected: `523 passed, 2 failed`

Run: `uv run ruff format . && uv run ruff check .`
Expected: sem alterações e sem achados.

- [ ] **Step 7: Revisar**

Invoque `clean-tests` e releia o diff contra a T1 dela: o teste agora exige ver
tudo que pode quebrar?

- [ ] **Step 8: Commit**

```bash
git add tests/core/test_strings.py
git commit -m "test: exija ver as sete chaves que o store reporta, não cinco"
```

---

### Task 2: `test_smoke` varre `bridge/` em vez de listar três módulos à mão

`test_the_module_identity_is_declared_in_one_place` confere que os módulos de
`bridge/` reexportam a mesma identidade de módulo QML. Ele nomeia três:
`diary_store`, `highlight_marker`, `preferences`. A pasta tem **cinco** —
`strings.py` e `chapter_formatter.py` também reexportam, e nenhum dos dois é
conferido.

O projeto já resolveu esse problema duas vezes do jeito certo:
`tools/gen_qmltypes.py` varre a pasta e explica por quê ("uma lista escrita à
mão derivaria da pasta no dia em que um tipo novo fosse acrescentado"), e
`tests/contracts/test_map.py` faz o mesmo com `glob`. Este teste escreveu a
lista à mão, e ela derivou exatamente como previsto.

De quebra, no mesmo arquivo: `assert all((DiaryStore, HighlightMarker, Preferences))`
não pode falhar — classe é sempre verdadeira.

**Files:**
- Modify: `tests/contracts/test_smoke.py` (arquivo inteiro, 28 linhas)

**Interfaces:**
- Consumes: nada.
- Produces: nada que outra task use.

- [ ] **Step 1: Invocar as skills de escrita**

Invoque `clean-tests` (T1) e `clean-general` (G5 — a mesma varredura escrita
três vezes no projeto).

- [ ] **Step 2: Provar que a guarda está cega**

Em `src/diario/bridge/strings.py`, apague `QML_IMPORT_NAME` da lista importada
de `diario.qmlmodule` (linhas 15-19) e acrescente logo abaixo:

```python
QML_IMPORT_NAME = "Errado"
```

Run: `uv run pytest tests/contracts/test_smoke.py -q`
Expected: **PASS** — e é esse o defeito.

**Desfaça:** `git checkout src/diario/bridge/strings.py`

- [ ] **Step 3: Reescrever o arquivo**

Substitua todo o conteúdo de `tests/contracts/test_smoke.py` por:

```python
"""The package imports at all.

Worth its own test because the @QmlElement decorators run at import time: a
broken import here means the `Diario` QML module comes up empty and every
screen fails to load, which is exactly the failure PyInstaller builds hit.
"""

import importlib
from pathlib import Path


def _bridge_module_names() -> list[str]:
    """Every module in `bridge/`, read off the folder rather than listed here.

    A hand-written list drifts from the folder the day a type is added, which
    is what happened to this file: it named three of five. `gen_qmltypes.py`
    scans for the same reason.
    """

    from diario import bridge

    folder = Path(bridge.__file__).parent

    return sorted(path.stem for path in folder.glob("*.py") if path.stem != "__init__")


def test_the_qml_facing_types_import(qapp):
    from PySide6.QtCore import QObject

    from diario.bridge.diary_store import DiaryStore
    from diario.bridge.highlight_marker import HighlightMarker
    from diario.bridge.preferences import Preferences

    types = (DiaryStore, HighlightMarker, Preferences)

    assert all(issubclass(qml_type, QObject) for qml_type in types)


def test_every_bridge_module_declares_the_same_module_identity():
    """One wrong `QML_IMPORT_NAME` and that type lands in a module nothing
    imports: no error, no warning, just a screen that comes up without it."""

    from diario import qmlmodule

    names = _bridge_module_names()

    assert len(names) >= 5, "the scan found no bridge modules to check"

    for name in names:
        module = importlib.import_module(f"diario.bridge.{name}")

        assert module.QML_IMPORT_NAME == qmlmodule.QML_IMPORT_NAME, name
        assert (
            module.QML_IMPORT_MAJOR_VERSION == qmlmodule.QML_IMPORT_MAJOR_VERSION
        ), name
```

- [ ] **Step 4: Rodar — verde**

Run: `uv run pytest tests/contracts/test_smoke.py -q`
Expected: `2 passed`

- [ ] **Step 5: Falsificar — três vezes**

1. Refaça a quebra do Step 2 em `src/diario/bridge/strings.py`.
   Expected: **FAIL** em `test_every_bridge_module_declares_the_same_module_identity`,
   com `assert 'Errado' == 'Diario'` e `strings` na mensagem.
   Desfaça.

2. Faça o mesmo em `src/diario/bridge/chapter_formatter.py` — o outro módulo
   que a lista antiga não via.
   Expected: **FAIL**, com `chapter_formatter` na mensagem.
   Desfaça.

3. Troque `if path.stem != "__init__"` por `if path.stem == "nada"` para simular
   uma varredura que não acha nada.
   Expected: **FAIL** com `the scan found no bridge modules to check`.
   Desfaça.

- [ ] **Step 6: Suíte verde e lint**

Run: `uv run pytest -q`
Expected: `523 passed, 2 failed`

Run: `uv run ruff format . && uv run ruff check .`
Expected: sem alterações e sem achados.

- [ ] **Step 7: Revisar**

Invoque `python-clean-code` e passe o diff pela T1 e pela G5.

- [ ] **Step 8: Commit**

```bash
git add tests/contracts/test_smoke.py
git commit -m "test: confira a identidade do módulo em todo bridge/, não em três"
```

---

### Task 3: instalar a cobertura que não existe

`pyproject.toml` traz `dev = ["pytest>=8", "pyinstaller>=6", "ruff>=0.6"]`. Não
há `pytest-cov` nem nada equivalente. Com 525 testes e regras de contrato tão
deliberadas, ninguém sabe hoje o que **não** está coberto — e as fases 1 e 2
vão mexer em `core/`, onde essa pergunta se faz o tempo todo.

Cobertura aqui é instrumento, não meta: nenhum número entra como limite de
build. As duas guardas das tasks 1 e 2 são a prova de que o número não bastaria
— aquelas linhas *eram* executadas, só não eram exigidas.

**Files:**
- Modify: `pyproject.toml:15` e bloco `[tool.pytest.ini_options]`
- Modify: `README.md:83-90` (bloco de Desenvolvimento)

**Interfaces:**
- Consumes: nada.
- Produces: o comando `uv run pytest --cov`, usado nos passos de verificação das
  tasks 4 a 8.

- [ ] **Step 1: Invocar a skill**

Invoque `clean-tests`. A regra é a T2 dela, e a leitura sobre "ferramenta, não
meta" vem de lá.

- [ ] **Step 2: Acrescentar a dependência**

Em `pyproject.toml`, troque a linha 15:

```toml
dev = ["pytest>=8", "pyinstaller>=6", "ruff>=0.6"]
```

por:

```toml
dev = ["pytest>=8", "pytest-cov>=5", "pyinstaller>=6", "ruff>=0.6"]
```

- [ ] **Step 3: Configurar o alvo da medição**

Ainda em `pyproject.toml`, acrescente ao final do arquivo:

```toml
# Coverage is an instrument, not a target: no threshold fails the build. The
# two guards that had gone blind were executed lines that nothing demanded,
# which is exactly what a percentage cannot see.
[tool.coverage.run]
source = ["src/diario"]

[tool.coverage.report]
exclude_also = ["if TYPE_CHECKING:"]
```

- [ ] **Step 4: Instalar e medir**

Run: `uv sync --all-groups`
Expected: instala `pytest-cov`.

Run: `uv run pytest --cov -q`
Expected: `523 passed, 2 failed` e uma tabela de cobertura ao final, com `src/diario/...`
nas linhas.

- [ ] **Step 5: Falsificar — a medição tem que estar olhando para o lugar certo**

Acrescente ao final de `src/diario/core/search.py`:

```python
def _never_called_by_anything() -> str:
    return "this line is not covered"
```

Run: `uv run pytest --cov -q`
Expected: a linha de `core/search.py` na tabela cai de 100% e passa a listar a
linha nova como não coberta.

**Desfaça:** `git checkout src/diario/core/search.py`

- [ ] **Step 6: Registrar o comando no README**

Em `README.md`, no bloco de Desenvolvimento, troque:

```bash
uv run pytest          # roda os testes
```

por:

```bash
uv run pytest          # roda os testes
uv run pytest --cov    # roda os testes e mede a cobertura
```

E acrescente logo abaixo do bloco:

```markdown
A cobertura é instrumento, não meta: nenhum percentual reprova o build. Ela
serve para a pergunta "o que eu vou mexer tem teste?", que se faz antes de
mexer. Ela também não vê a falha mais comum aqui — uma linha executada por um
teste que não exige nada dela conta como coberta.
```

- [ ] **Step 7: Suíte verde e lint**

Run: `uv run pytest -q`
Expected: `523 passed, 2 failed`

Run: `uv run ruff format . && uv run ruff check .`
Expected: sem alterações e sem achados.

- [ ] **Step 8: Revisar**

Invoque `python-clean-code` e confira E1/E2: o projeto continua com um comando
para instalar e um para testar?

- [ ] **Step 9: Commit**

```bash
git add pyproject.toml uv.lock README.md
git commit -m "chore: meça a cobertura, sem transformá-la em meta"
```

---

# Fase 1 — o núcleo puro

`core/` não importa Qt, os testes rodam em milissegundos e o ciclo é curto. É
onde a refatoração se aprende barato.

---

### Task 4: `Edit`, o trio que queria ser um tipo

`(at, removed, inserted)` viaja como três inteiros soltos por quatro funções de
`edits.py`. Duas dessas assinaturas têm quatro parâmetros — F1 pára em três — e
`edit_span` devolve `tuple[int, int, int]`, que não diz nada a quem lê.

Uma causa, muitos sintomas: um `Edit(NamedTuple)` fecha as quatro violações de
F1 de uma vez e faz o retorno de `edit_span` se explicar sozinho.

`NamedTuple` continua sendo tupla: `edit_span("ab", "axb") == (1, 0, 1)` segue
verdadeiro, então os sete testes de `edit_span` não mudam uma linha.

**Files:**
- Modify: `src/diario/core/edits.py:16-99`
- Modify: `tests/core/test_edits.py` (15 chamadas)
- Modify: `src/diario/bridge/diary_store.py:431-433`

**Interfaces:**
- Consumes: nada.
- Produces: `diario.core.edits.Edit`, um `NamedTuple` de três campos `int`
  (`at`, `removed`, `inserted`). Assinaturas novas:
  `edit_span(old: str, new: str) -> Edit`,
  `shift_offset(offset: int, edit: Edit) -> int`,
  `shift_range(r: Sequence[int], edit: Edit) -> list[int] | None`,
  `shift_ranges(ranges: Sequence[Sequence[int]], edit: Edit) -> list[list[int]]`,
  `shift_chapters(chapters: Sequence[Chapter], edit: Edit) -> list[Chapter]`.

- [ ] **Step 1: Invocar as skills de escrita**

Invoque `writing-python` (a forma) e `clean-functions` (F1 é a regra em jogo).

- [ ] **Step 2: Escrever o teste que falha**

Acrescente em `tests/core/test_edits.py`, logo depois de
`test_edit_span_of_a_repeated_character`:

```python
def test_edit_span_names_its_three_numbers():
    """The three travelled loose through four functions, and unpacking them in
    the wrong order was a wrong answer nothing would have caught. Still a tuple
    on purpose: the seven tests above compare against `(1, 0, 1)` and the
    comparison has to keep working."""
    edit = edit_span("ab", "axb")

    assert (edit.at, edit.removed, edit.inserted) == (1, 0, 1)
    assert edit == (1, 0, 1)
```

- [ ] **Step 3: Rodar — tem que falhar pelo motivo certo**

Run: `uv run pytest tests/core/test_edits.py::test_edit_span_names_its_three_numbers -q`
Expected: **FAIL** com `AttributeError: 'tuple' object has no attribute 'at'`

Se falhar com `ImportError` ou `NameError`, o teste está errado, não o código.

- [ ] **Step 4: Criar o tipo e mudar as assinaturas**

Em `src/diario/core/edits.py`, troque a linha de import:

```python
from collections.abc import Sequence
```

por:

```python
from collections.abc import Sequence
from typing import NamedTuple
```

Acrescente, logo depois do import de `Chapter`:

```python
class Edit(NamedTuple):
    """One change to a page's text, as the marks lying over it have to see it.

    A tuple on purpose: this crosses no boundary that would need it to be
    anything else, and the offsets it carries are compared against plain
    tuples throughout the tests.
    """

    at: int
    removed: int
    inserted: int
```

Troque o `return` de `edit_span` e a sua anotação:

```python
def edit_span(old: str, new: str) -> Edit:
```

```python
    return Edit(at, len(old) - at - tail, len(new) - at - tail)
```

Troque as quatro funções seguintes por:

```python
def shift_offset(offset: int, edit: Edit) -> int:
    """Where `offset` ends up after `edit`."""

    if offset <= edit.at:
        return offset

    if offset >= edit.at + edit.removed:
        return offset + edit.inserted - edit.removed

    # Inside the text that was taken out: there is no "where it ended up", so
    # it collapses onto the edit point and the caller decides what that means.
    return edit.at


def shift_range(r: Sequence[int], edit: Edit) -> list[int] | None:
    """`r` carried across the edit, or None if the edit consumed it whole."""

    start = shift_offset(r[0], edit)
    end = shift_offset(r[1], edit)

    return None if start >= end else [start, end]


def shift_ranges(ranges: Sequence[Sequence[int]], edit: Edit) -> list[list[int]]:
    """Every range carried across the edit; the ones erased outright are gone."""

    moved = (shift_range(r, edit) for r in ranges)

    return [r for r in moved if r is not None]


def shift_chapters(chapters: Sequence[Chapter], edit: Edit) -> list[Chapter]:
    """Every chapter carried across the edit.

    A chapter whose title was erased is dropped: the title is the name, so
    what is left would be a section nothing can refer to. A chapter whose
    `close` was swallowed reopens instead of ending on its own title.
    """

    kept: list[Chapter] = []

    for chapter in chapters:
        title = shift_range([chapter["start"], chapter["end"]], edit)
        if title is None:
            continue

        close = chapter["close"]
        if close is not None:
            close = shift_offset(close, edit)
            if close <= title[1]:
                close = None

        kept.append({"start": title[0], "end": title[1], "close": close})

    return kept
```

- [ ] **Step 5: Atualizar as 15 chamadas dos testes**

As quinze têm a mesma forma — `at=N, removed=N, inserted=N` fechando a chamada.
Uma substituição resolve as quinze:

```bash
sed -i -E 's/(at=[0-9]+, removed=[0-9]+, inserted=[0-9]+)/Edit(\1)/' tests/core/test_edits.py
```

E troque a primeira linha do arquivo:

```python
from diario.core.edits import edit_span, shift_chapters, shift_offset, shift_ranges
```

por:

```python
from diario.core.edits import (
    Edit,
    edit_span,
    shift_chapters,
    shift_offset,
    shift_ranges,
)
```

Confira o resultado antes de rodar:

```bash
grep -n "Edit(" tests/core/test_edits.py
```

Expected: 15 linhas, cada uma na forma `shift_offset(3, Edit(at=5, removed=0, inserted=7))`.

- [ ] **Step 6: Atualizar o único ponto de chamada em produção**

Em `src/diario/bridge/diary_store.py`, troque as linhas 431-433:

```python
        at, removed, inserted = edit_span(page["text"], text)
        page["highlights"] = shift_ranges(page["highlights"], at, removed, inserted)
        page["chapters"] = shift_chapters(page["chapters"], at, removed, inserted)
```

por:

```python
        edit = edit_span(page["text"], text)
        page["highlights"] = shift_ranges(page["highlights"], edit)
        page["chapters"] = shift_chapters(page["chapters"], edit)
```

- [ ] **Step 7: Rodar — tudo verde**

Run: `uv run pytest -q`
Expected: `526 passed`

- [ ] **Step 8: Falsificar**

Em `src/diario/core/edits.py`, troque a ordem dos campos de `Edit`:

```python
class Edit(NamedTuple):
    at: int
    inserted: int
    removed: int
```

Run: `uv run pytest tests/core -q`
Expected: **FAIL** em vários testes de `test_edits.py`, e o novo entre eles.

**Desfaça** e confirme verde de novo.

- [ ] **Step 9: Lint e regeneração de tipos**

Run: `uv run ruff format . && uv run ruff check .`
Expected: sem achados.

`Edit` não é `Property`, `Signal` nem `Slot` exposta, então `gen_qmltypes.py`
não precisa rodar. Confirme mesmo assim que a fronteira não mudou:

Run: `uv run pytest tests/contracts -q`
Expected: `66 passed`

- [ ] **Step 10: Revisar**

Invoque `python-clean-code`. Confira F1 (as quatro assinaturas agora têm dois
argumentos), P3 (`edit_span` diz o que devolve) e N1 (`edit` diz mais que
`at, removed, inserted`).

- [ ] **Step 11: Commit**

```bash
git add src/diario/core/edits.py tests/core/test_edits.py src/diario/bridge/diary_store.py
git commit -m "refactor: dê nome ao trio que descreve uma edição"
```

---

### Task 5: `chapters.py` devolve capítulos que a página não compartilha

Três das quatro funções que devolvem uma lista de capítulos devolvem coisas
diferentes:

| função | o que devolve |
|---|---|
| `open_chapter` | lista nova, **com os mesmos dicionários** da página |
| `remove_chapter` | lista nova, **com os mesmos dicionários** da página |
| `close_chapter` | lista nova, com **cópias** (`dict(chapter)`) |
| `edits.shift_chapters` | lista nova, com dicionários novos |

Hoje ninguém escreve no retorno, então nada quebra. O defeito é o contrato, que
promete duas coisas diferentes conforme a função que se chamou — e os testes
`test_opening_does_not_mutate_the_page` e `test_removing_does_not_mutate_the_page`,
que parecem guardá-lo e não guardam: eles olham a *lista*, e os dicionários
dentro dela nunca são conferidos.

**Files:**
- Modify: `src/diario/core/chapters.py:1-7` (docstring do módulo), `:100-107`, `:129-141`
- Modify: `tests/core/test_chapters.py` (dois testes novos)

**Interfaces:**
- Consumes: nada.
- Produces: contrato — toda função de `chapters.py` que devolve
  `list[Chapter]` devolve dicionários que a página não compartilha. Nenhuma
  assinatura muda.

- [ ] **Step 1: Invocar as skills de escrita**

Invoque `writing-python` e `clean-general` (G11, consistência: o mesmo módulo
prometendo duas coisas).

- [ ] **Step 2: Escrever os dois testes que falham**

Em `tests/core/test_chapters.py`, logo depois de
`test_opening_does_not_mutate_the_page`:

```python
def test_opening_hands_back_chapters_the_page_does_not_share():
    """The list was new but the dicts in it were the page's own, so writing a
    `close` into the result wrote it into the page. The assertion above never
    saw it: it compares the list, never the dicts inside."""
    page = _page(chapters=[_chapter(5, 13)])

    handed = open_chapter(page, 29, 43)
    handed[0]["close"] = 999

    assert page["chapters"] == [_chapter(5, 13)]
```

E logo depois de `test_removing_does_not_mutate_the_page`:

```python
def test_removing_hands_back_chapters_the_page_does_not_share():
    """Same hole as the one `open_chapter` had, and for the same reason: the
    chapters that survive the removal were handed back by reference."""
    page = _page(chapters=[_chapter(5, 13), _chapter(29, 43)])

    handed = remove_chapter(page, 29, 43)
    handed[0]["close"] = 999

    assert page["chapters"] == [_chapter(5, 13), _chapter(29, 43)]
```

- [ ] **Step 3: Rodar — os dois têm que falhar**

Run: `uv run pytest tests/core/test_chapters.py -q -k "hands_back"`
Expected: **2 failed**, os dois com `assert ... == ...` mostrando `'close': 999`
no dicionário da página.

Se algum passar, o teste não está exercendo o compartilhamento — confira que
está escrevendo em `handed[0]` e não numa cópia.

- [ ] **Step 4: Copiar nas duas funções**

Em `src/diario/core/chapters.py`, em `open_chapter`, troque:

```python
    kept = [
        chapter
        for chapter in page["chapters"]
        if chapter["end"] <= start or chapter["start"] >= end
    ]
```

por:

```python
    kept: list[Chapter] = [
        dict(chapter)
        for chapter in page["chapters"]
        if chapter["end"] <= start or chapter["start"] >= end
    ]
```

Em `remove_chapter`, troque:

```python
    index = titled_at(page, start, end)
    if index is None:
        return list(page["chapters"])

    return [chapter for i, chapter in enumerate(page["chapters"]) if i != index]
```

por:

```python
    index = titled_at(page, start, end)

    return [
        dict(chapter)
        for i, chapter in enumerate(page["chapters"])
        if index is None or i != index
    ]
```

- [ ] **Step 5: Escrever o contrato onde ele se lê**

Na docstring do módulo (`src/diario/core/chapters.py`, linhas 1-7), acrescente
um parágrafo ao final, antes das aspas de fechamento:

```
Every function here that returns chapters returns copies: the list is new and
so are the dicts in it. Three of the four used to hand back the page's own
dicts, and a caller that wrote a `close` into the result wrote it into the
page. Nothing did -- which is why nothing caught it.
```

- [ ] **Step 6: Rodar — verde**

Run: `uv run pytest tests/core/test_chapters.py -q`
Expected: todos passam, incluindo os dois novos.

Run: `uv run pytest -q`
Expected: `528 passed, 2 failed`

- [ ] **Step 7: Falsificar**

Troque `dict(chapter)` de volta por `chapter` em `open_chapter`.

Run: `uv run pytest tests/core/test_chapters.py -q -k "hands_back"`
Expected: **1 failed** (o de `open_chapter`).

Repita em `remove_chapter`. **Desfaça as duas.**

- [ ] **Step 8: Conferir a cobertura do que mudou**

Run: `uv run pytest tests/core/test_chapters.py --cov=src/diario/core/chapters -q`
Expected: `core/chapters.py` em 100%.

- [ ] **Step 9: Lint**

Run: `uv run ruff format . && uv run ruff check .`
Expected: sem achados.

- [ ] **Step 10: Revisar**

Invoque `clean-general` e passe o diff pela G11: as quatro funções que devolvem
capítulos agora prometem a mesma coisa?

- [ ] **Step 11: Commit**

```bash
git add src/diario/core/chapters.py tests/core/test_chapters.py
git commit -m "fix: não devolva capítulos que a página ainda compartilha"
```

---

### Task 6: `fold()` paga uma chamada, não vinte mil

`fold` chama `_fold_char` por caractere, e `_fold_char` chama
`unicodedata.normalize` uma vez por caractere. Medido sobre 21.200 caracteres
de texto acentuado:

| caminho | tempo |
|---|---|
| caractere a caractere | **15,13 ms** |
| `normalize` na string inteira, uma vez | **2,25 ms** |

Por que importa: `SearchPane.qml` chama `DiaryStore.findText` atrás de um
`Timer` de 150 ms, e `find_occurrences` dobra o texto de **todas** as páginas a
cada disparo, na thread principal. Um diário de ~200 mil caracteres gasta perto
de 140 ms desse orçamento de 150 ms só dobrando texto.

A razão de o caminho por caractere existir é boa e está na docstring: alguns
caracteres (ß, ligaduras) dobram para mais de um, e um fold que mudasse o
comprimento faria todo deslocamento apontar para o lugar errado. Mas isso se
decide pelo comprimento: dobre a string inteira, compare o comprimento, e só
caia no caminho por caractere quando não bater.

**Files:**
- Modify: `src/diario/core/search.py:36-57`
- Modify: `tests/core/test_search.py` (um teste novo)

**Interfaces:**
- Consumes: nada.
- Produces: nada. `fold(text: str) -> str` não muda de assinatura nem de
  garantia.

- [ ] **Step 1: Invocar as skills de escrita**

Invoque `writing-python` e `clean-comments` — a docstring de `fold` descreve o
algoritmo que está sendo trocado, e uma docstring que sobrevive à mudança que
ela descreve é exatamente a C2.

- [ ] **Step 2: Medir o antes**

Crie o arquivo de medição no scratchpad:

```bash
cat > "$SCRATCH/fold_bench.py" <<'PY'
import timeit

from diario.core.search import fold

text = "coração à luz do março, ação e paixão. " * 530

print(f"{len(text)} chars")
print(f"fold: {timeit.timeit(lambda: fold(text), number=10) / 10 * 1000:.2f} ms")
PY
uv run python "$SCRATCH/fold_bench.py"
```

Expected: algo próximo de `15 ms`. Anote o número.

- [ ] **Step 3: Escrever os dois testes que falham**

Em `tests/core/test_search.py`, logo depois de
`test_fold_keeps_one_character_per_character`, o que fixa a garantia forte —
**cada** caractere, não o total:

```python
def test_fold_decides_every_character_on_its_own():
    """Offsets index the original text, so what matters is not that the whole
    string keeps its length but that every character does. A fold that expanded
    a ligature and contracted an accent in the same string kept the total and
    still shifted every offset between the two."""
    for text in ("ß", "ﬁ", "straße", "eﬁciente", "é", "ﬁé", "março", ""):
        assert fold(text) == "".join(_fold_char(char) for char in text), repr(text)
```

E, junto dos testes de `find_occurrences`, o que fixa o defeito em termos de
comportamento:

```python
def test_a_word_is_found_at_the_offset_it_really_starts_at():
    """A ligature expands and a split-off accent contracts; folding the page as
    one string kept the total length and moved the match one character right,
    which is the span the screen then scrolled to and highlighted."""
    pages = [_page("ﬁcha do café")]
    found = find_occurrences(pages, "cha")

    assert len(found) == 1
    assert pages[0]["text"][found[0].start : found[0].end] == "cha"
```

Importe `_fold_char` ao lado de `fold`.

**Os literais carregam Unicode decomposto** — um `e` seguido de acento
combinante separado, e uma ligadura seguida do mesmo par. Copie byte a byte; um
editor que normalize aquilo faz o teste parar de cobrir o único caso que
discrimina, sem avisar. Confira depois de escrever, e de novo depois do
`ruff format`, com `ast`:

```bash
uv run python -c "import ast; t=ast.parse(open('tests/core/test_search.py',encoding='utf-8').read()); print([[hex(ord(c)) for c in e.value] for n in ast.walk(t) if isinstance(n,ast.Tuple) for e in n.elts if isinstance(e,ast.Constant) and isinstance(e.value,str)][:8])"
```

Expected: a lista dos oito com `['0x65', '0x301']` e `['0xfb01', '0x65', '0x301']`
entre eles.

> **Esta task foi escrita errada, implementada, e corrigida em revisão.** O que
> segue é o que ficou de pé. A versão original mandava dobrar a string inteira e
> aceitar o resultado quando `len(dobrada) == len(original)`, argumentando que o
> comprimento é a garantia de que os deslocamentos apontam certo. **A premissa é
> falsa:** deslocamento depende de *cada prefixo* manter o comprimento, e o total
> não implica isso — uma expansão antes e uma contração depois se cancelam no
> total e deslocam tudo que está entre as duas. Buscar "cha" em `"ﬁcha do café"`
> devolvia `start=2` para um casamento que começa em 1, e esse número chega ao
> `DiaryStore.reveal`: a tela rolava e destacava o trecho errado. Fica escrito
> porque o erro é fácil de repetir — a checagem de comprimento *parece* bastar.

**O que resolve, e por que é melhor que os dois:** uma tabela de tradução com
cache. `str.translate` decide caractere a caractere, então deslocamento não tem
como derivar — a garantia vem da forma, não de uma condição a conferir. E ela é
mais rápida que o caminho rápido defeituoso, porque paga um `normalize` por
**codepoint distinto que o diário já viu**, não um por caractere lido.

| caminho | 20.670 caracteres | divergências vs. por caractere, em 60 mil strings |
|---|---|---|
| por caractere, o original | 11,52 ms | — |
| string inteira com checagem de comprimento | 1,51 ms | **1.603** |
| tabela de tradução | **0,50 ms** | **0** |

- [ ] **Step 4: Rodar — os dois têm que falhar**

Run: `uv run pytest tests/core/test_search.py -q -k "decides_every_character or offset_it_really_starts"`
Expected: **2 failed**. O de equivalência falha no elemento `"ﬁé"`; o de
deslocamento falha mostrando `'ha '` onde devia estar `'cha'`.

Se algum passar, os literais foram normalizados na hora de escrever. Confira com
`ast`, nunca digitando os caracteres num comando de shell.

- [ ] **Step 5: Trocar o algoritmo**

Em `src/diario/core/search.py`, troque `fold` inteira e acrescente a tabela
acima dela:

```python
class _FoldTable(dict):
    """Codepoint to folded character, filled in as characters turn up."""

    def __missing__(self, codepoint: int) -> str:
        folded = self[codepoint] = _fold_char(chr(codepoint))
        return folded


_FOLDED: Final = _FoldTable()


def fold(text: str) -> str:
    """`text` lowercased and unaccented, one character in for one character out.

    Searching for "marco" should find "março" -- but the offsets a match
    produces index the *original* text, so a fold that changed the length would
    make every result point at the wrong place. Characters that do not fold to
    exactly one character (ß, ligatures) are therefore left alone.

    `str.translate` decides each character on its own, which is what keeps that
    promise, and the table remembers what it worked out -- so the cost is one
    `unicodedata.normalize` per *distinct codepoint the diary has ever held*,
    not one per character read.
    """

    return text.translate(_FOLDED)
```

`Final` já está importado. `_fold_char` fica exatamente como está: ele passa a
ser quem preenche a tabela, e a cláusula "if that stays one character" do
docstring dele é justamente o que faz o `str.translate` preservar posição.

- [ ] **Step 6: Rodar — verde**

Run: `uv run pytest tests/core/test_search.py tests/bridge -q`
Expected: todos passam.

Run: `uv run pytest -q`
Expected: `528 passed, 2 failed`

- [ ] **Step 7: Falsificar**

Ponha de volta a versão com checagem de comprimento:

```python
    whole = "".join(
        part
        for part in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(part)
    ).casefold()

    if len(whole) == len(text):
        return whole

    return "".join(_fold_char(char) for char in text)
```

Run: `uv run pytest tests/core/test_search.py -q`
Expected: **FAIL** nos dois testes novos.

**Desfaça.**

- [ ] **Step 8: Medir o depois**

Run: `uv run python "$SCRATCH/fold_bench.py"`
Expected: perto de `0,5 ms`, contra os ~11,5 ms do Step 2 — algo em torno de
20×. Se ficou em ~1,5 ms, você deixou o caminho da string inteira no lugar.

- [ ] **Step 9: Lint**

Run: `uv run ruff format . && uv run ruff check .`
Expected: sem achados.

- [ ] **Step 10: Revisar**

Leia `~/.claude/skills/python/python-clean-code/SKILL.md`. Confira a C2 (a
docstring descreve o algoritmo que está lá agora, e não sobrou nenhuma frase
sobre "dois caminhos") e a G21.

- [ ] **Step 11: Commit**

```bash
git add src/diario/core/search.py tests/core/test_search.py
git commit -m "perf: lembre o que cada caractere vira, em vez de recalcular"
```
```

---

# Fase 2 — o acoplamento que o projeto já tinha nomeado

---

### Task 7: `paths.py`, para `Preferences` não precisar do `DiaryStore`

`src/diario/bridge/preferences.py:15` faz:

```python
from diario.bridge.diary_store import default_data_file
```

Um tipo de fronteira importando outro só para descobrir uma pasta. O que torna
isso citável é que a docstring de `tests/contracts/test_pure_core.py` nomeia
**este acoplamento** como o pecado que motivou a separação `core/`×`bridge/` —
e ele continua ali, porque os dois arquivos moram em `bridge/` e o teste não
alcança o caso.

Os dois precisam da mesma resposta, não um do outro. A resposta vira um módulo
de nível superior, ao lado de `qmlmodule.py`: não pode ir para `core/`, que não
importa PySide6, e não deve ir para `bridge/`, que é um arquivo por tipo visível
ao QML — o que a task 2 acabou de transformar em guarda.

`bridge/strings.py` importar `bridge/preferences.py` continua certo e não é
alvo: `Strings` **é construído a partir de** um `Preferences`, então ele consome
o tipo. O que se proíbe é alcançar o vizinho para pegar um caminho.

**Files:**
- Create: `src/diario/paths.py`
- Modify: `src/diario/bridge/diary_store.py:69-75` e a lista de imports
- Modify: `src/diario/bridge/preferences.py:15` e `:29-30`
- Modify: `tests/contracts/test_pure_core.py` (uma guarda nova)
- Modify: `docs/mapa.html` (a linha de `paths.py`)

**Interfaces:**
- Consumes: a guarda de `bridge/` da task 2 (é o motivo de `paths.py` não morar
  lá).
- Produces: `diario.paths.default_data_file() -> Path` e
  `diario.paths.default_preferences_file() -> Path`.

- [ ] **Step 1: Invocar as skills de escrita**

Invoque `writing-python` e `clean-general` (G13: um módulo que sabe demais sobre
outro).

- [ ] **Step 2: Escrever a guarda que falha**

Acrescente ao final de `tests/contracts/test_pure_core.py`:

```python
def test_preferences_does_not_reach_into_the_store():
    """The docstring at the top of this file names this exact import as the sin
    that motivated splitting `core/` from `bridge/` -- and it survived the
    split, because both files live in `bridge/` and nothing here looked.

    `bridge/strings.py` importing `bridge/preferences.py` is a different thing
    and stays allowed: `Strings` is built from a `Preferences`, so it consumes
    the type. What is banned is reaching sideways for a path.
    """

    source = (CORE.parent / "bridge" / "preferences.py").read_text(encoding="utf-8")
    imported = {
        node.module
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.ImportFrom) and node.module
    } | {
        alias.name
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Import)
        for alias in node.names
    }

    assert "diario.bridge.diary_store" not in imported
```

`ast`, `Path` e `CORE` já estão no topo do arquivo — não acrescente import
nenhum. Ler a árvore em vez do texto é o que o resto deste arquivo já faz, e é
o que impede um `# from diario.bridge.diary_store import ...` comentado de
reprovar o build.

- [ ] **Step 3: Rodar — tem que falhar**

Run: `uv run pytest tests/contracts/test_pure_core.py::test_preferences_does_not_reach_into_the_store -q`
Expected: **FAIL** no primeiro `assert`.

- [ ] **Step 4: Criar o módulo**

Create `src/diario/paths.py`:

```python
"""Where the two files the app writes live on this machine.

The diary and the preferences sit in the same folder, and they used to learn
that folder from each other: `preferences.py` imported `default_data_file`
from `diary_store.py`, one QML-facing type reaching into another for a path.
They need the same answer, not each other.

This is not `core/`, which takes no Qt, and not `bridge/`, which is one file
per type the QML can see -- so it sits here, next to the module identity.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QStandardPaths


def default_data_file() -> Path:
    """The encrypted diary, in whatever the platform calls its app data folder."""

    base = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppDataLocation
    )

    return Path(base) / "diary.enc"


def default_preferences_file() -> Path:
    """The preferences, in the clear, beside the diary."""

    return default_data_file().parent / "preferences.json"
```

- [ ] **Step 5: Tirar a definição de `diary_store.py`**

Em `src/diario/bridge/diary_store.py`, apague as linhas 71-75:

```python
def default_data_file() -> Path:
    base = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppDataLocation
    )
    return Path(base) / "diary.enc"
```

E acrescente à lista de imports internos, na ordem alfabética que o `ruff`
espera (depois de `from diario.core.search import ...`, antes de
`from diario.qmlmodule import ...`):

```python
from diario.paths import default_data_file
```

Se `QStandardPaths` não for mais usado no arquivo, o `ruff` vai acusar `F401`.
Confira:

```bash
grep -n "QStandardPaths" src/diario/bridge/diary_store.py
```

Se sobrar só a linha do import, remova-a.

- [ ] **Step 6: Desacoplar `preferences.py`**

Em `src/diario/bridge/preferences.py`, troque a linha 15:

```python
from diario.bridge.diary_store import default_data_file
```

por:

```python
from diario.paths import default_preferences_file
```

O `ruff` vai reordenar: `diario.paths` vem depois de `diario.core`. Deixe o
`ruff format` fazer isso.

E apague as linhas 29-30:

```python
def default_preferences_file() -> Path:
    return default_data_file().parent / "preferences.json"
```

Confira se `Path` continua em uso no arquivo (a linha 98 usa):

```bash
grep -n "Path" src/diario/bridge/preferences.py
```

- [ ] **Step 7: Rodar — verde**

Run: `uv run pytest tests/contracts/test_pure_core.py -q`
Expected: todos passam, incluindo o novo.

Run: `uv run pytest -q`
Expected: `529 passed, 2 failed`

- [ ] **Step 8: Falsificar**

Reponha o import antigo em `preferences.py` (deixando o novo também, para o
arquivo continuar rodando):

```python
from diario.bridge.diary_store import default_data_file  # noqa: F401
```

Run: `uv run pytest tests/contracts/test_pure_core.py -q`
Expected: **FAIL** em `test_preferences_does_not_reach_into_the_store`.

**Desfaça.**

- [ ] **Step 9: Atualizar o mapa**

Em `docs/mapa.html`, na lista de arquivos, logo depois da linha de
`qmlmodule.py`:

```javascript
    ["qmlmodule.py", P, "A identidade do módulo Diario e o provide/provided.", [], "diary", "d-bg"],
```

acrescente:

```javascript
    ["paths.py", P, "Onde o diary.enc e o preferences.json moram nesta máquina.", [], "diary", "d-bg"],
```

Run: `uv run pytest tests/contracts/test_map.py -q`
Expected: todos passam. (`test_map.py` só exige `bridge/` e `core/` no mapa, então
esta linha é zelo, não obrigação — mas o mapa já nomeia `main.py` e
`qmlmodule.py`, e um módulo de nível superior que ele não nomeia torna falsa uma
frase que já está escrita lá.)

- [ ] **Step 10: Lint**

Run: `uv run ruff format . && uv run ruff check .`
Expected: sem achados. Em particular, nenhum `F401` sobrando em
`diary_store.py` nem em `preferences.py`.

- [ ] **Step 11: Confirmar que o app ainda acha os arquivos**

Este é o passo que a suíte não alcança sozinha: `QStandardPaths` devolve caminho
de verdade, e um erro aqui só aparece na hora de gravar.

```bash
uv run python -c "from diario.paths import default_data_file, default_preferences_file; print(default_data_file()); print(default_preferences_file())"
```

Expected: dois caminhos na mesma pasta, terminando em `diary.enc` e
`preferences.json`. Compare com o que já existe em disco — os arquivos do seu
diário atual têm que estar exatamente ali.

- [ ] **Step 12: Revisar**

Invoque `python-clean-code`. Confira G13 (nenhum módulo sabe demais sobre outro)
e G6 (o código está no nível de abstração certo — caminho de arquivo não é
assunto de um tipo de fronteira).

- [ ] **Step 13: Commit**

```bash
git add src/diario/paths.py src/diario/bridge/diary_store.py src/diario/bridge/preferences.py tests/contracts/test_pure_core.py docs/mapa.html
git commit -m "refactor: dê aos dois arquivos do app um lugar que não seja o store"
```

---

# Fase 3 — leitura

---

### Task 8: buscar por id em vez de varrer duas vezes

`strings.language_by_id` varre `LANGUAGES` procurando o id; não achando, varre
de novo procurando `DEFAULT_LANGUAGE`; não achando, devolve `LANGUAGES[0]`. A
segunda varredura só falha se `"en"` sumir da tabela, e
`test_the_three_languages_are_offered` já transforma isso em build vermelho — a
terceira linha é defesa contra o que não pode acontecer.

`Preferences.locale` é uma `Property` que o QML lê por binding e que chama isto,
então a varredura linear também está no caminho de leitura da tela.

`theme.hand_by_id` tem a mesma forma, com uma camada a menos.

**Files:**
- Modify: `src/diario/core/strings.py:361-373`
- Modify: `src/diario/core/theme.py:236-244`

**Interfaces:**
- Consumes: nada.
- Produces: nada. `language_by_id(language_id: str) -> Language` e
  `hand_by_id(hand_id: str) -> Hand` não mudam de assinatura nem de resposta.

- [ ] **Step 1: Invocar as skills de escrita**

Invoque `writing-python` e `clean-general` (G9, código morto; G12, código
inchado).

- [ ] **Step 2: Confirmar que já existe teste guardando a resposta**

Run: `uv run pytest -q tests/core/test_strings.py tests/core/test_theme.py -k "left_the_project or unknown_hand or tangerine"`
Expected: `3 passed` —
`test_a_language_that_left_the_project_falls_back` (`tests/core/test_strings.py:99`,
cobre o id desconhecido **e** a string vazia),
`test_tangerine_is_the_ruler_the_other_hands_are_measured_against`
(`tests/core/test_theme.py:158`) e
`test_an_unknown_hand_falls_back_to_the_default` (`:163`).

Estas três são a testemunha desta task: ela não muda comportamento, então não
acrescenta teste — o que ela precisa é que a testemunha já esteja lá, e está.

- [ ] **Step 3: Trocar `language_by_id`**

Em `src/diario/core/strings.py`, troque:

```python
def language_by_id(language_id: str) -> Language:
    """The language with this id, or the default -- an id nobody offers any
    more must not leave the diary with no words at all."""

    for language in LANGUAGES:
        if language["id"] == language_id:
            return language

    for language in LANGUAGES:
        if language["id"] == DEFAULT_LANGUAGE:
            return language

    return LANGUAGES[0]
```

por:

```python
# Built once: `Preferences.locale` is a Property the QML reads by binding, and
# it comes through here.
_LANGUAGES_BY_ID: Final = {language["id"]: language for language in LANGUAGES}


def language_by_id(language_id: str) -> Language:
    """The language with this id, or the default -- an id nobody offers any
    more must not leave the diary with no words at all.

    A missing default raises rather than falling back again:
    `test_the_three_languages_are_offered` already makes that a red build, and
    a third layer of defence would only hide it.
    """

    return _LANGUAGES_BY_ID.get(language_id, _LANGUAGES_BY_ID[DEFAULT_LANGUAGE])
```

Confira que `Final` já está importado no arquivo:

```bash
grep -n "from typing import" src/diario/core/strings.py
```

Se não estiver, acrescente-o.

- [ ] **Step 4: Trocar `hand_by_id`**

Em `src/diario/core/theme.py`, troque:

```python
def hand_by_id(hand_id: str) -> Hand:
    """The hand with this id, or the default -- a hand that left the project
    must not take the diary's lettering down with it."""

    for hand in HANDS:
        if hand["id"] == hand_id:
            return hand

    return HANDS[0]
```

por:

```python
_HANDS_BY_ID: Final = {hand["id"]: hand for hand in HANDS}


def hand_by_id(hand_id: str) -> Hand:
    """The hand with this id, or the default -- a hand that left the project
    must not take the diary's lettering down with it."""

    return _HANDS_BY_ID.get(hand_id, HANDS[0])
```

- [ ] **Step 5: Rodar — verde**

Run: `uv run pytest -q`
Expected: `529 passed, 2 failed`

- [ ] **Step 6: Falsificar**

Em `src/diario/core/strings.py`, troque o padrão do `get` por
`_LANGUAGES_BY_ID["pt"]`.

Run: `uv run pytest tests/core/test_strings.py -q`
Expected: **FAIL** em `test_a_language_that_left_the_project_falls_back`, com
`assert 'pt' == 'en'`.

**Desfaça.** Repita em `theme.py` trocando `HANDS[0]` por `HANDS[1]`.
Expected: **FAIL** em `test_an_unknown_hand_falls_back_to_the_default`.

**Desfaça.**

- [ ] **Step 7: Conferir a fronteira**

`language_by_id` é lida por `Preferences.locale`, que é `Property` exposta.
Nenhuma assinatura de `Property`, `Signal` ou `Slot` mudou, então
`gen_qmltypes.py` não precisa rodar — mas confirme:

Run: `uv run pytest tests/contracts -q`
Expected: `67 passed` (os 66 mais a guarda da task 7).

- [ ] **Step 8: Lint**

Run: `uv run ruff format . && uv run ruff check .`
Expected: sem achados.

- [ ] **Step 9: Revisar**

Invoque `python-clean-code`. Confira G9 (a linha inalcançável saiu) e C3 (o
comentário novo diz *por que* o dicionário é montado uma vez, não *o que* ele é).

- [ ] **Step 10: Commit**

```bash
git add src/diario/core/strings.py src/diario/core/theme.py
git commit -m "refactor: ache o idioma e a mão por id, sem varrer a tabela"
```

---

## Ao terminar as oito

- [ ] **Suíte inteira, do zero**

Run: `uv run pytest -q`
Expected: `529 passed, 2 failed`

- [ ] **Cobertura, para ver o que este plano deixou de fora**

Run: `uv run pytest --cov -q`

Olhe as linhas de `core/` — depois de três tasks nele, ele deve estar alto. As
lacunas que aparecerem em `bridge/diary_store.py` são a matéria do próximo
plano, o da extração da persistência.

- [ ] **Lint e tipos**

```bash
uv run ruff format . && uv run ruff check .
uv run pyside6-qmllint -I src/diario/qml $(find src/diario/qml -name '*.qml')
```

Expected: nenhum `Unqualified access` novo. O aviso
`ChapterFormatter is not resolved` é conhecido e pré-existente.

- [ ] **Um humano abre o app**

Nenhuma task deste plano mexe em `.qml`, em caminho de asset ou em posição de
arquivo QML — mas a task 7 mexe em onde o app procura os dois arquivos que
escreve, e isso a suíte não alcança.

Run: `uv run diario`

Confira: o diário destranca com a senha de sempre, o texto de hoje está lá, a
aparência escolhida continua aplicada (é o `preferences.json` sendo achado), a
busca acha uma palavra acentuada, e um capítulo abre e fecha.

- [ ] **Atualizar a revisão**

Os itens fechados continuam escritos em `docs/code_review/` como se fossem
verdade. Marque-os: itens 1, 2, 3 e 8 de `src/revisao.md`; itens 1 e 2 de
`tests/revisao.md`; G13, T1 e T2 do `catalogo.md`. Não apague o texto — a razão
pela qual cada um existia é o que impede que voltem.

**E o `CLAUDE.md`**, que este passo esquecia: a seção "Quando duas discordam"
nomeia as colisões já decididas, e a Task 4 muda uma delas. Uma decisão que o
código desfez e o `CLAUDE.md` mantém é um convite escrito para a próxima revisão
desfazer a task.

Confira também as assinaturas citadas em `src/revisao.md` (itens 1 e 15) e no
`catalogo.md` (a lista das seis que estouram o F1): quatro delas mudaram.

```bash
git add docs/code_review/ CLAUDE.md
git commit -m "docs: marque na revisão o que a refatoração fechou"
```
