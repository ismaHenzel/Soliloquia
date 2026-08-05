# Estrutura de pastas Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Segmentar `src/` — o QML em páginas por contenção, o Python em camadas
`bridge/` e `core/` — sem mudar uma linha de comportamento.

**Architecture:** O QML deixa de se resolver por diretório e passa a ser um
módulo identificado (`module Diario`), carregado por `loadFromModule`. Isso
desacopla o nome do tipo da pasta onde ele mora, e é o que torna as subpastas
possíveis. O Python separa a fronteira que o QML enxerga (`bridge/`, cinco
arquivos, um por tipo) do que é função pura (`core/`, sem PySide6).

**Tech Stack:** PySide6 (Qt 6), Python 3.12+, pytest, ruff, uv, PyInstaller.

## Global Constraints

- **Zero mudança de comportamento.** Cada arquivo é movido, não reescrito.
- **`git mv` para todo movimento**, para `git log --follow` sobreviver.
- **Nenhuma asserção de teste editada** nas tasks 1–6. Se uma precisar mudar,
  pare: deixou de ser mudança estrutural. As tasks 5 e 7 editam *imports* e
  *caminhos* nos testes, o que não é asserção.
- **Baseline da suíte: 420 testes passando em ~60s** (`uv run pytest -q`).
  Esse número tem que valer ao fim de cada task, exceto na task 7, que
  acrescenta testes.
- **Imports internos sempre absolutos** (`from diario.core.page import Page`).
  O `pyside6-metaobjectdump` não segue import relativo nu, e `main.py` roda como
  script de topo sob o PyInstaller. Restrição documentada em `qmlmodule.py`.
- **O módulo QML chama-se `Diario`**, versão major `1`, definido em
  `src/diario/qmlmodule.py`. O diretório do módulo precisa ter esse mesmo nome.
- **`assets/` não se move**, permanece em `src/diario/assets/`.

## Nota sobre TDD neste plano

As tasks 1–6 são movimentação: não há comportamento novo para um teste
falhar antes. A testemunha delas é a suíte que já existe — 420 testes,
incluindo checagens de pixel. Cada task roda a suíte antes (verde) e depois
(verde, mesmo número). A task 7 acrescenta comportamento verificável de
verdade e segue TDD normal.

---

### Task 1: O módulo QML, com os arquivos ainda planos

Troca o mecanismo de resolução sem mexer em organização. Isolar isso é o que
torna a task 2 um `git mv` sem risco.

**Files:**
- Create: `src/diario/qml/Diario/` (diretório)
- Modify: `src/diario/qml/qmldir` → `src/diario/qml/Diario/qmldir`
- Modify: `src/diario/main.py:8`, `:28`, `:99-100`
- Modify: `tests/conftest.py:66-67`
- Modify: `tests/quit_probe.py:22`, `:74`
- Modify: `tests/test_parchment_qml.py:17-19`, `:23-24`, `:40`, `:45-47`
- Modify: `tests/test_strings.py:107`
- Modify: `tools/gen_qmltypes.py:42`, `:142-149`, `:165`
- Delete: `tools/qmltypes/`

**Interfaces:**
- Consumes: nada.
- Produces: `QML_DIR` em `diario.main` passa a ser o **caminho de import**
  (`src/diario/qml`), não mais o diretório dos arquivos. Quem carrega o QML usa
  `engine.addImportPath(str(QML_DIR))` + `engine.loadFromModule("Diario", "Main")`.
  O arquivo gerado passa a ser `src/diario/qml/Diario/diario.qmltypes`.

- [ ] **Step 1: Confirmar o baseline**

Run: `uv run pytest -q`
Expected: `420 passed`

- [ ] **Step 2: Descer os arquivos QML um nível, ainda planos**

```bash
mkdir -p src/diario/qml/Diario
git mv $(ls src/diario/qml/*.qml) src/diario/qml/Diario/
git mv src/diario/qml/parchment.frag.qsb src/diario/qml/Diario/
git mv src/diario/qml/qmldir src/diario/qml/Diario/qmldir
git mv tools/qmltypes/Diario/diario.qmltypes src/diario/qml/Diario/diario.qmltypes
git rm -r --quiet tools/qmltypes
```

- [ ] **Step 3: Reescrever o `qmldir` como módulo identificado**

O arquivo passa a declarar o módulo, apontar o `typeinfo` e — isto é novo —
declarar o próprio `Main`, que antes era alcançado por caminho de arquivo.

Escreva `src/diario/qml/Diario/qmldir` com exatamente isto:

```
module Diario
typeinfo diario.qmltypes
depends QtQuick

Main 1.0 Main.qml
singleton Theme 1.0 Theme.qml
Parchment 1.0 Parchment.qml
Roller 1.0 Roller.qml
RollerGrip 1.0 RollerGrip.qml
InkField 1.0 InkField.qml
EdgeZone 1.0 EdgeZone.qml
SelectionActions 1.0 SelectionActions.qml
ResultList 1.0 ResultList.qml
FilterScroll 1.0 FilterScroll.qml
CalendarPane 1.0 CalendarPane.qml
SearchPane 1.0 SearchPane.qml
ChapterPane 1.0 ChapterPane.qml
DiaryPage 1.0 DiaryPage.qml
PasswordScroll 1.0 PasswordScroll.qml
SizeStepper 1.0 SizeStepper.qml
SwatchRow 1.0 SwatchRow.qml
HandList 1.0 HandList.qml
SettingsScroll 1.0 SettingsScroll.qml
DeskTool 1.0 DeskTool.qml
Pick 1.0 Pick.qml
LanguagePicker 1.0 LanguagePicker.qml
```

- [ ] **Step 4: `main.py` carrega por módulo**

Em `src/diario/main.py`, a linha 8 perde o `QUrl` (que deixa de ser usado):

```python
from PySide6.QtCore import QLockFile, QStandardPaths
```

A linha 28 ganha um comentário, porque o valor não muda mas o significado sim:

```python
# O caminho de import, não o diretório dos arquivos: o módulo `Diario` mora
# na pasta de mesmo nome logo abaixo.
QML_DIR = Path(__file__).parent / "qml"
```

E as linhas 99-100 viram:

```python
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(QML_DIR))
    engine.loadFromModule("Diario", "Main")
```

- [ ] **Step 5: `conftest.py` carrega por módulo**

Em `tests/conftest.py`, substitua as linhas 66-67:

```python
        engine = QQmlApplicationEngine()
        engine.addImportPath(str(QML_DIR))
        engine.loadFromModule("Diario", "Main")
```

E remova `QUrl` do import da linha 14, que fica:

```python
from PySide6.QtCore import QCoreApplication, QEvent
```

- [ ] **Step 6: `quit_probe.py` carrega por módulo**

Em `tests/quit_probe.py`, a linha 22 perde o `QUrl`:

```python
from PySide6.QtCore import QMetaObject, QTimer  # noqa: E402
```

E a linha 74 vira:

```python
    engine.addImportPath(str(QML_DIR))
    engine.loadFromModule("Diario", "Main")
```

- [ ] **Step 7: O gerador para de escrever o `qmldir`**

O `qmldir` agora é escrito à mão (lista 22 tipos), então a função que o gerava
é apagada. Em `tools/gen_qmltypes.py`:

Troque a linha 42:

```python
OUT_DIR = ROOT / "src" / "diario" / "qml" / QML_IMPORT_NAME
```

Apague a função `write_qmldir()` inteira (linhas 142-149) e a sua chamada na
linha 165. O bloco `try` em `main()` fica:

```python
    try:
        dump = as_objects(dump_metaobjects())
        classes = exposed_classes(dump)

        # metaobjectdump chokes on bare relative imports (`from . import x`),
        # so a silent empty dump means a source file needs an absolute import.
        if not classes:
            raise GenerationError("no QML-exposed classes found -- nothing to write\n")

        write_qmltypes(dump)
```

O `OUT_DIR.mkdir(parents=True, exist_ok=True)` na linha 153 permanece.

- [ ] **Step 8: Tirar o probe do parchment de dentro do `src/`**

`tests/test_parchment_qml.py` escreve um `ProbeSheet.qml` em `QML_DIR` e conta
com a resolução por diretório — que esta task acabou de encerrar. Ele **vai
falhar** com "the probe sheet did not load" se você pular este passo.

Substitua o comentário das linhas 17-19 por:

```python
# A sheet on its own, with no diary around it. It is written to a scratch
# directory and reaches `Parchment` and `Theme` through `import Diario`, the
# same way every other file does.
```

Acrescente o import na segunda linha do `SHEET`:

```python
SHEET = """
import QtQuick
import Diario

Window {{
```

Na fixture `sheets`, troque a linha 40 e as duas primeiras linhas de `load`:

```python
    scratch = Path(tempfile.mkdtemp())
    path = scratch / "ProbeSheet.qml"
```

```python
    def load(torn=True):
        path.write_text(SHEET.format(torn="true" if torn else "false"), "utf-8")
        engine = QQmlApplicationEngine()
        engine.addImportPath(str(QML_DIR))
        engine.load(QUrl.fromLocalFile(str(path)))
```

O `path.unlink(missing_ok=True)` do teardown pode ficar: o diretório é
temporário de qualquer forma.

- [ ] **Step 9: Fazer o `test_strings` voltar a enxergar o QML**

Os `.qml` desceram um nível, então `QML_DIR.glob("*.qml")` passa a achar
**zero** arquivos — e o teste que prova que toda chave pedida pelo QML existe
passa a valer vacuamente, verde e inútil. É exatamente a falha silenciosa
contra a qual ele foi escrito.

Em `tests/test_strings.py`, linha 107:

```python
    for qml_file in QML_DIR.rglob("*.qml"):
```

- [ ] **Step 10: Provar que o conserto do step 9 vale**

```bash
uv run python - <<'EOF'
from pathlib import Path
p = Path("src/diario/qml/Diario/SwatchRow.qml")
p.write_text(p.read_text() + '\n// Strings.text.chaveQueNaoExiste\n')
EOF
uv run pytest tests/test_strings.py -q
```

Expected: FALHA apontando `chaveQueNaoExiste`. Se passar, o `rglob` não está
descendo. Desfaça:

```bash
git checkout src/diario/qml/Diario/SwatchRow.qml
```

- [ ] **Step 11: Rodar a suíte**

Run: `uv run pytest -q`
Expected: `420 passed`

- [ ] **Step 12: Regerar os tipos e conferir o lint**

```bash
uv run python tools/gen_qmltypes.py
uv run pyside6-qmllint -I src/diario/qml src/diario/qml/Diario/*.qml
```

Expected: o gerador imprime `wrote src/diario/qml/Diario/diario.qmltypes (...)`
com os cinco nomes; o qmllint não reporta `Unqualified access` para
`DiaryStore`, `Preferences`, `Strings`, `HighlightMarker` nem
`ChapterFormatter`.

- [ ] **Step 13: Abrir o app uma vez**

Run: `uv run diario`
Expected: a tela da senha abre pintada e com texto. Feche.

- [ ] **Step 14: Commit**

```bash
git add -A
git commit -m "refactor: dê ao QML um módulo com nome, em vez de uma pasta

O qmldir passa a declarar `module Diario` e o engine carrega por
loadFromModule. Os arquivos continuam planos: só o mecanismo mudou."
```

---

### Task 2: Distribuir o QML em páginas e compartilhados

Agora que o nome do tipo não depende da pasta, mover é `git mv` mais uma linha
de `qmldir` por arquivo.

**Files:**
- Modify: `src/diario/qml/Diario/qmldir`
- Move: os 21 `.qml` (exceto `Main.qml`) e o `parchment.frag.qsb`

**Interfaces:**
- Consumes: o módulo `Diario` da task 1.
- Produces: os caminhos definitivos. `shared/Theme.qml` é onde a task 3 escreve
  a propriedade `assets`.

- [ ] **Step 1: Criar as pastas e mover**

```bash
cd src/diario/qml/Diario
mkdir -p shared pages/diary/components/search pages/diary/components/settings pages/password

git mv Theme.qml Parchment.qml Roller.qml RollerGrip.qml InkField.qml \
       Pick.qml LanguagePicker.qml parchment.frag.qsb shared/

git mv DiaryPage.qml pages/diary/
git mv EdgeZone.qml DeskTool.qml SelectionActions.qml pages/diary/components/

git mv FilterScroll.qml CalendarPane.qml SearchPane.qml ChapterPane.qml \
       ResultList.qml pages/diary/components/search/

git mv SettingsScroll.qml SizeStepper.qml SwatchRow.qml HandList.qml \
       pages/diary/components/settings/

git mv PasswordScroll.qml pages/password/
cd -
```

O `parchment.frag.qsb` viaja com o `Parchment.qml` de propósito: a linha
`fragmentShader: "parchment.frag.qsb"` é relativa ao componente e continua
valendo sem edição.

- [ ] **Step 2: Reescrever o `qmldir` com os novos caminhos**

Escreva `src/diario/qml/Diario/qmldir` com exatamente isto:

```
module Diario
typeinfo diario.qmltypes
depends QtQuick

Main 1.0 Main.qml

singleton Theme 1.0 shared/Theme.qml
Parchment 1.0 shared/Parchment.qml
Roller 1.0 shared/Roller.qml
RollerGrip 1.0 shared/RollerGrip.qml
InkField 1.0 shared/InkField.qml
Pick 1.0 shared/Pick.qml
LanguagePicker 1.0 shared/LanguagePicker.qml

DiaryPage 1.0 pages/diary/DiaryPage.qml
EdgeZone 1.0 pages/diary/components/EdgeZone.qml
DeskTool 1.0 pages/diary/components/DeskTool.qml
SelectionActions 1.0 pages/diary/components/SelectionActions.qml

FilterScroll 1.0 pages/diary/components/search/FilterScroll.qml
CalendarPane 1.0 pages/diary/components/search/CalendarPane.qml
SearchPane 1.0 pages/diary/components/search/SearchPane.qml
ChapterPane 1.0 pages/diary/components/search/ChapterPane.qml
ResultList 1.0 pages/diary/components/search/ResultList.qml

SettingsScroll 1.0 pages/diary/components/settings/SettingsScroll.qml
SizeStepper 1.0 pages/diary/components/settings/SizeStepper.qml
SwatchRow 1.0 pages/diary/components/settings/SwatchRow.qml
HandList 1.0 pages/diary/components/settings/HandList.qml

PasswordScroll 1.0 pages/password/PasswordScroll.qml
```

- [ ] **Step 3: Corrigir os cinco caminhos de assets, provisoriamente**

Os arquivos desceram de nível e os caminhos crus quebraram. A task 3 elimina
esses caminhos; aqui só se ajusta a profundidade para a suíte poder rodar.

Em `src/diario/qml/Diario/pages/diary/DiaryPage.qml`, três ocorrências:
`"../assets/` vira `"../../../../assets/` (linhas 56, 426, 437).

Em `src/diario/qml/Diario/pages/password/PasswordScroll.qml`, duas
ocorrências nas linhas 33-34: `"../assets/` vira `"../../../assets/`.

- [ ] **Step 4: Rodar a suíte**

Run: `uv run pytest -q`
Expected: `420 passed`

O `rglob` da task 1 já acompanha esta árvore mais funda, então
`test_every_key_the_qml_reaches_for_exists` continua checando os 22 arquivos.
Se ele ficar verde tendo achado zero, o step 6 da task 5 pega isso — mas não
deve acontecer aqui.

- [ ] **Step 5: Conferir o lint sobre a árvore nova**

```bash
uv run pyside6-qmllint -I src/diario/qml $(find src/diario/qml/Diario -name '*.qml')
```

Expected: nenhum erro de tipo não resolvido.

- [ ] **Step 6: Abrir o app uma vez**

Run: `uv run diario`
Expected: destranca, a página abre com fundo, óculos e pena; `Ctrl+P` e
`Ctrl+,` abrem os dois pergaminhos.

- [ ] **Step 7: Commit**

```bash
git add -A
git commit -m "refactor: agrupe o QML por página, e o resto em shared

Um pedaço tem um dono: search e settings ficam dentro da página do
diário, que é onde eles deslizam. shared/ guarda o que duas páginas usam."
```

---

### Task 3: `Theme.assets`, uma resolução num arquivo só

Tira a profundidade de dentro dos cinco arquivos que usam imagens.

**Files:**
- Modify: `src/diario/qml/Diario/shared/Theme.qml`
- Modify: `src/diario/qml/Diario/pages/diary/DiaryPage.qml:56`, `:426`, `:437`
- Modify: `src/diario/qml/Diario/pages/password/PasswordScroll.qml:33-34`

**Interfaces:**
- Consumes: a árvore da task 2.
- Produces: `Theme.assets` — uma `url` terminada em barra, apontando para
  `src/diario/assets/`. Uso: `Theme.assets + "diary_bg.jpg"`.

- [ ] **Step 1: Dar ao `Theme` a base dos assets**

Em `src/diario/qml/Diario/shared/Theme.qml`, logo depois de `id: root`:

```qml
    // Onde estão as imagens. Resolvido aqui, uma vez: assets/ pertence ao
    // pacote (o Python carrega as fontes de lá), não ao módulo QML, e sem
    // isto cada arquivo carregaria a sua própria contagem de "..".
    readonly property url assets: Qt.resolvedUrl("../../../assets/")
```

`Qt.resolvedUrl` resolve contra o diretório do próprio `Theme.qml`
(`.../qml/Diario/shared/`): três níveis acima é `src/diario/`.

- [ ] **Step 2: Usar a base no `DiaryPage`**

Em `src/diario/qml/Diario/pages/diary/DiaryPage.qml`:

- linha 56: `source: "../../../../assets/diary_bg.jpg"` vira
  `source: Theme.assets + "diary_bg.jpg"`
- linha 426: `source: "../../../../assets/glasses.png"` vira
  `source: Theme.assets + "glasses.png"`
- linha 437: `source: "../../../../assets/quill.png"` vira
  `source: Theme.assets + "quill.png"`

- [ ] **Step 3: Usar a base no `PasswordScroll`**

Em `src/diario/qml/Diario/pages/password/PasswordScroll.qml`, linhas 33-34:

```qml
        source: root.registering ? Theme.assets + "register_bg.jpg"
                                 : Theme.assets + "unlock_bg.jpg"
```

- [ ] **Step 4: Confirmar que nenhum caminho cru sobrou**

Run: `grep -rn '\.\./.*assets' src/diario/qml/`
Expected: uma única linha, a do `Theme.qml`.

- [ ] **Step 5: Rodar a suíte**

Run: `uv run pytest -q`
Expected: `420 passed`

- [ ] **Step 6: Abrir o app e olhar as imagens**

Run: `uv run diario`
Expected: o fundo do pergaminho da senha aparece; depois de destrancar, o fundo
da página, o óculos no canto inferior esquerdo e a pena no direito. Uma imagem
faltando aparece como área vazia, não como erro — **olhe, não confie no log.**

- [ ] **Step 7: Commit**

```bash
git add -A
git commit -m "refactor: deixe o Theme dizer onde ficam as imagens

Cinco caminhos relativos crus viravam cinco contagens de ".." diferentes,
cada uma quebrando de novo a cada arquivo movido. Agora é uma."
```

---

### Task 4: `bridge/` e `core/` no Python

**Files:**
- Create: `src/diario/bridge/__init__.py`, `src/diario/core/__init__.py`
- Move: 5 módulos para `bridge/`, 7 para `core/`
- Modify: `src/diario/main.py:13`, `:19-25`

**Interfaces:**
- Consumes: nada das tasks anteriores.
- Produces: os caminhos de import definitivos. `diario.bridge.strings` expõe a
  classe `Strings`; `diario.core.strings` expõe `text_for`, `format_date`,
  `language_by_id`, `language_for_locale`, `DEFAULT_LANGUAGE`, `LANGUAGES`.
  A task 5 reescreve os imports dos testes para estes caminhos, e a task 6 faz
  o `gen_qmltypes.py` ler `src/diario/bridge/`.

- [ ] **Step 1: Criar as pastas e mover**

```bash
cd src/diario
mkdir -p bridge core

git mv diary_store.py preferences.py highlight_marker.py chapter_format.py bridge/
git mv strings_qml.py bridge/strings.py

git mv crypto.py page.py chapters.py edits.py search.py strings.py theme.py core/
cd -
```

- [ ] **Step 2: Escrever os dois `__init__.py`**

`src/diario/bridge/__init__.py`:

```python
"""O que o QML enxerga: um arquivo por tipo registrado no módulo `Diario`.

O nome que aparece num `.qml` é o nome do arquivo aqui. `tools/gen_qmltypes.py`
lê esta pasta inteira, então um tipo novo só precisa de um arquivo novo.
"""
```

`src/diario/core/__init__.py`:

```python
"""O diário sem Qt: tabelas, contas e regras, testáveis sem event loop.

Nada aqui importa PySide6, e `tests/contracts/test_pure_core.py` faz disso
uma falha de build em vez de um combinado.
"""
```

- [ ] **Step 3: Reescrever os imports internos**

Em `src/diario/core/chapters.py:14`:
```python
from diario.core.page import Chapter, Page
```

Em `src/diario/core/edits.py:13`:
```python
from diario.core.page import Chapter
```

Em `src/diario/core/search.py:14-15`:
```python
from diario.core.chapters import ChapterRef, chapter_at, title_of
from diario.core.page import Page
```

Em `src/diario/bridge/diary_store.py`, linhas 22, 23, 30, 31, 44 — só o prefixo
muda, as listas de nomes importados ficam iguais:
```python
from diario.core import crypto
from diario.core.chapters import (
from diario.core.edits import edit_span, shift_chapters, shift_ranges
from diario.core.page import (
from diario.core.search import (
```
A linha 39 (`from diario.qmlmodule import (`) **não muda**.

Em `src/diario/bridge/preferences.py`, linhas 15, 16, 22:
```python
from diario.core import strings, theme
from diario.bridge.diary_store import default_data_file
from diario.core.theme import (
```
A linha 17 (`from diario.qmlmodule import (`) **não muda**.

Em `src/diario/bridge/strings.py`, linhas 13-14. O import das tabelas ganha um
apelido: um módulo chamado `strings` importando um módulo chamado `strings`
seria ilegível.
```python
from diario.core import strings as tables
from diario.bridge.preferences import Preferences
```

E as duas chamadas dentro da classe passam a usar o apelido — linha 54:
```python
        return tables.text_for(self._preferences.language)
```
e linha 67:
```python
            return tables.format_date(iso_date, language)
```

`src/diario/bridge/chapter_format.py` e
`src/diario/bridge/highlight_marker.py` importam apenas de
`diario.qmlmodule`: **nenhuma mudança**.

- [ ] **Step 4: Reescrever os imports de `main.py`**

Em `src/diario/main.py`, a linha 13 e o bloco 19-25:

```python
from diario.core import strings
```

```python
from diario.bridge.chapter_format import ChapterFormatter  # noqa: F401
from diario.bridge.diary_store import DiaryStore
from diario.bridge.highlight_marker import HighlightMarker  # noqa: F401
from diario.bridge.preferences import Preferences
from diario.bridge.strings import Strings
from diario.core.theme import EXTRA_FONT_FILES, HANDS
from diario.qmlmodule import provide
```

Mantenha o comentário das linhas 15-18 que explica por que os dois `# noqa`
existem.

- [ ] **Step 5: Consertar os imports dos testes, mecanicamente**

A task 5 reorganiza a pasta `tests/`; aqui só se corrigem os caminhos, para a
suíte voltar a rodar e provar que a task 4 não quebrou nada.

```bash
cd tests
sed -i \
  -e 's/^from diario import crypto/from diario.core import crypto/' \
  -e 's/^from diario\.chapter_format import/from diario.bridge.chapter_format import/' \
  -e 's/^from diario\.diary_store import/from diario.bridge.diary_store import/' \
  -e 's/^from diario\.highlight_marker import/from diario.bridge.highlight_marker import/' \
  -e 's/^from diario\.preferences import/from diario.bridge.preferences import/' \
  -e 's/^from diario\.strings_qml import/from diario.bridge.strings import/' \
  -e 's/^from diario\.chapters import/from diario.core.chapters import/' \
  -e 's/^from diario\.edits import/from diario.core.edits import/' \
  -e 's/^from diario\.page import/from diario.core.page import/' \
  -e 's/^from diario\.search import/from diario.core.search import/' \
  -e 's/^from diario\.strings import/from diario.core.strings import/' \
  -e 's/^from diario\.theme import/from diario.core.theme import/' \
  *.py
cd -
```

Três lugares o `sed` não pega, por estarem indentados dentro de funções ou por
serem caminhos de arquivo:

- `tests/test_smoke.py:10-12` — imports indentados dentro do teste. Passam a
  `from diario.bridge.diary_store import DiaryStore`,
  `from diario.bridge.highlight_marker import HighlightMarker`,
  `from diario.bridge.preferences import Preferences`.
- `tests/test_strings.py:192-193` — imports indentados. O de `diario.main` fica
  como está; o outro vira `from diario.bridge.preferences import Preferences`.
- `tests/test_strings.py:22` — **não é import, é caminho de arquivo.** Este
  teste lê o código-fonte do store para extrair as mensagens de erro:
  ```python
  STORE_FILE = SOURCE_DIR / "bridge" / "diary_store.py"
  ```
  Sem isso o teste não acha o arquivo e a extração para de encontrar qualquer
  coisa.

Nos arquivos com `# noqa: E402` (`tests/quit_probe.py:25-30`), preserve os
comentários ao trocar o prefixo.

- [ ] **Step 6: Rodar a suíte**

Run: `uv run pytest -q`
Expected: `420 passed`

- [ ] **Step 7: Lint e formatação**

```bash
uv run ruff format .
uv run ruff check .
```
Expected: sem erros. Se aparecer `N802`/`N815` em `src/diario/bridge/`, o
padrão do `per-file-ignores` deixou de casar — isso é consertado na task 5,
mas anote se acontecer aqui.

- [ ] **Step 8: Commit**

```bash
git add -A
git commit -m "refactor: separe a fronteira do QML do que é função pura

bridge/ tem um arquivo por tipo que o QML enxerga; core/ é o diário sem
Qt. O nome lido num .qml passa a ser o nome de um arquivo em bridge/."
```

---

### Task 5: A árvore de testes

**Files:**
- Create: `tests/helpers/`, `tests/core/`, `tests/bridge/`, `tests/qml/`,
  `tests/contracts/`
- Move: 20 arquivos de `tests/`
- Modify: `pyproject.toml:24-25`, `:37-41`
- Modify: `tests/test_diary_page_qml.py:461` (caminho do `quit_probe`)

**Interfaces:**
- Consumes: os caminhos `diario.bridge.*` / `diario.core.*` da task 4.
- Produces: `tests/helpers/` como pacote importável (`from helpers.pixels
  import ...`), habilitado por `pythonpath = ["tests"]` no `pyproject.toml`.
  A task 7 cria arquivos em `tests/contracts/`.

- [ ] **Step 1: Criar as pastas e mover**

```bash
cd tests
mkdir -p helpers core bridge qml contracts

git mv pixels.py qmltree.py quit_probe.py helpers/

git mv test_crypto.py test_page.py test_chapters.py test_edits.py \
       test_search.py test_theme.py test_strings.py core/

git mv test_diary_store.py test_preferences.py test_highlight_marker.py \
       test_chapter_format.py bridge/

git mv test_parchment_qml.py qml/test_parchment.py
git mv test_diary_page_qml.py qml/test_diary_page.py
git mv test_settings_qml.py qml/test_settings.py
git mv test_password_qml.py qml/test_password.py

git mv test_smoke.py test_hands.py contracts/
cd -
```

`conftest.py` fica na raiz de `tests/`: as fixtures valem para tudo abaixo.

- [ ] **Step 2: Pôr `tests/` no caminho de import**

Sem isto nada roda. Hoje `from pixels import ...` funciona porque o pytest põe
`tests/` no `sys.path`; com os testes uma pasta abaixo ele passaria a pôr
`tests/core/`. Em `pyproject.toml`, a seção fica:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
# Sem isto, `from helpers.pixels import ...` não resolve: o pytest põe no path
# o diretório de cada arquivo de teste, não a raiz da suíte.
pythonpath = ["tests"]
```

- [ ] **Step 3: Corrigir o `per-file-ignores` do ruff**

`src/diario/*` deixa de casar com os arquivos dentro de `bridge/` e `core/`, e
sem o ignore o ruff passa a reclamar de cada slot em camelCase. Em
`pyproject.toml`:

```toml
[tool.ruff.lint.per-file-ignores]
# Qt names its overrides and properties in camelCase, and QML reads them by
# name; pytest fixtures take arguments they never mention.
"tests/**/*.py" = ["ARG", "N802"]
"src/diario/**/*.py" = ["N802", "N815"]
```

- [ ] **Step 4: Apontar os helpers pelo pacote**

```bash
cd tests
sed -i \
  -e 's/^from pixels import/from helpers.pixels import/' \
  -e 's/^from qmltree import/from helpers.qmltree import/' \
  */*.py
cd -
```

Isso cobre `qml/test_parchment.py:8`, `qml/test_password.py:3`,
`bridge/test_highlight_marker.py:1`, `qml/test_settings.py:7` e as oito linhas
`from qmltree import ... as _...` em `qml/test_diary_page.py:14-21`.

- [ ] **Step 5: Corrigir o caminho do `quit_probe`**

Em `tests/qml/test_diary_page.py`, a linha 461 desce um nível e muda de pasta:

```python
    probe = Path(__file__).parent.parent / "helpers" / "quit_probe.py"
```

- [ ] **Step 6: Reconferir a varredura do `test_strings`**

A task 1 já trocou `glob` por `rglob` neste arquivo, e ele agora vive em
`tests/core/test_strings.py`. Confirme que a varredura continua descendo pela
árvore nova, que ficou mais funda que na task 1:

```bash
uv run python - <<'EOF'
from pathlib import Path
p = Path("src/diario/qml/Diario/pages/diary/components/settings/SwatchRow.qml")
p.write_text(p.read_text() + '\n// Strings.text.chaveQueNaoExiste\n')
EOF
uv run pytest tests/core/test_strings.py -q
git checkout src/diario/qml/Diario/pages/diary/components/settings/SwatchRow.qml
```

Expected: FALHA apontando `chaveQueNaoExiste`, antes do `git checkout`.

- [ ] **Step 7: Rodar a suíte**

Run: `uv run pytest -q`
Expected: `420 passed`

- [ ] **Step 8: Confirmar que a coleta pega tudo**

Run: `uv run pytest --collect-only -q | tail -3`
Expected: `420 tests collected`. Um número menor significa que uma pasta não
está sendo coletada — provável colisão de nome de módulo ou `pythonpath`
ausente.

- [ ] **Step 9: Lint**

```bash
uv run ruff format .
uv run ruff check .
```
Expected: sem erros.

- [ ] **Step 10: Commit**

```bash
git add -A
git commit -m "test: espelhe no tests/ a árvore que o src ganhou

helpers/ deixa de se misturar com testes, core/ e bridge/ espelham as
camadas, e contracts/ recebe o que cruza as duas. O varredor de chaves
volta a enxergar os 22 arquivos QML, e não só o Main."
```

---

### Task 6: Ferramentas e documentação

**Files:**
- Modify: `tools/gen_qmltypes.py:33-43`
- Modify: `README.md:72-101`
- Verify: `diario.spec`

**Interfaces:**
- Consumes: `src/diario/bridge/` da task 4.
- Produces: `SOURCES` derivado da pasta, não escrito à mão.

- [ ] **Step 1: O gerador lê a pasta `bridge/`**

Em `tools/gen_qmltypes.py`, substitua as linhas 33-43:

```python
ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "src" / "diario"
# Toda a fronteira, e nada além dela: uma lista escrita à mão divergiria da
# pasta no dia em que um tipo novo fosse acrescentado.
SOURCES = sorted(p for p in (PACKAGE / "bridge").glob("*.py") if p.name != "__init__.py")
OUT_DIR = PACKAGE / "qml" / QML_IMPORT_NAME
QMLTYPES = OUT_DIR / "diario.qmltypes"
```

- [ ] **Step 2: Rodar o gerador e conferir que acha os cinco**

Run: `uv run python tools/gen_qmltypes.py`
Expected: `wrote src/diario/qml/Diario/diario.qmltypes (...)` listando
`ChapterFormatter`, `DiaryStore`, `HighlightMarker`, `Preferences`, `Strings`.
Se listar menos de cinco, um arquivo de `bridge/` tem import relativo nu.

- [ ] **Step 3: Conferir que o `qmldir` sobreviveu ao gerador**

Run: `git diff --stat src/diario/qml/Diario/qmldir`
Expected: **sem saída.** O gerador não pode mais tocar nesse arquivo; se ele
aparecer no diff, a `write_qmldir()` não foi apagada na task 1.

- [ ] **Step 4: Atualizar o README**

Na seção "Verificação do QML", o comando de lint passa a um `-I` só, e o texto
ganha a razão:

````markdown
```bash
uv run python tools/gen_qmltypes.py   # regenera src/diario/qml/Diario/
uv run pyside6-qmllint -I src/diario/qml $(find src/diario/qml -name '*.qml')
```

A descrição de tipos é gerada **dentro** do módulo, junto com o `qmldir` que
declara os arquivos QML. Dois módulos de mesmo nome em caminhos de import
diferentes não se fundem: separá-los faria o qmllint enxergar ou os tipos do
Python, ou os do QML, nunca os dois.
````

Na seção "O shader do pergaminho", o caminho de saída muda:

```bash
uv run pyside6-qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 \
  -o src/diario/qml/Diario/shared/parchment.frag.qsb \
  src/diario/shaders/parchment.frag
```

E o nome do teste citado ao fim dessa seção vira `tests/qml/test_parchment.py`.

- [ ] **Step 5: Conferir o empacotamento**

O `diario.spec` copia `src/diario/qml` inteiro e a subárvore vai junto, então
ele não muda. Confirme na prática:

```bash
uv run pyinstaller --noconfirm diario.spec 2>&1 | tail -3
ls dist/diario-antigo/_internal/qml/Diario/pages/diary/
```
Expected: o build termina sem erro e `DiaryPage.qml` e `components/` aparecem.

- [ ] **Step 6: Rodar o binário empacotado**

Run: `./dist/diario-antigo/diario-antigo`
Expected: a tela da senha abre pintada. É o único passo que prova que
`loadFromModule` e o `addImportPath` funcionam com os caminhos do bundle, que
não são os do repositório. Feche.

- [ ] **Step 7: Commit**

```bash
git add -A
git commit -m "chore: faça o gerador ler a pasta em vez de uma lista

SOURCES era cinco caminhos escritos à mão, livres para divergir da
realidade; agora é bridge/ inteira. O README acompanha o -I que sobrou."
```

---

### Task 7: Os dois testes que guardam a estrutura

Os únicos com comportamento novo, e portanto os únicos em TDD de verdade.
Ambos existem contra falha silenciosa: uma camada que se contamina e um arquivo
que fica invisível não produzem erro nenhum sozinhos.

**Files:**
- Create: `tests/contracts/test_pure_core.py`
- Create: `tests/contracts/test_qmldir.py`

**Interfaces:**
- Consumes: `src/diario/core/`, `src/diario/qml/Diario/qmldir`.
- Produces: nada que outra task use.

- [ ] **Step 1: Escrever o teste da pureza de `core/`**

Create `tests/contracts/test_pure_core.py`:

```python
"""`core/` é o diário sem Qt, e isso precisa ser verificável.

Sem este teste a camada é um combinado, e combinados escorregam: antes desta
separação, `preferences.py` importava `diary_store.py` apenas para achar um
caminho de arquivo. Um import de PySide6 em `core/` não quebra nada no dia em
que entra -- quebra meses depois, quando alguém tenta testar uma regra pura e
descobre que precisa de um event loop.
"""

import ast
from pathlib import Path

import pytest

CORE = Path(__file__).resolve().parents[2] / "src" / "diario" / "core"


def _imported_modules(source: str) -> set[str]:
    """Todo módulo de topo que o arquivo importa, por qualquer das duas formas."""

    names = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])

    return names


@pytest.mark.parametrize("path", sorted(CORE.glob("*.py")), ids=lambda p: p.name)
def test_core_imports_no_qt(path):
    assert "PySide6" not in _imported_modules(path.read_text(encoding="utf-8"))


def test_core_has_files_to_check():
    """Um glob que não acha nada passaria em silêncio, provando nada."""

    assert len(list(CORE.glob("*.py"))) >= 7
```

- [ ] **Step 2: Provar que o teste pega o que promete**

```bash
uv run pytest tests/contracts/test_pure_core.py -q
```
Expected: PASS, 9 testes — os oito arquivos de `core/` (os sete módulos mais o
`__init__.py`, que também não pode importar Qt) e o que confere que o glob achou
alguma coisa.

Agora contamine de propósito:

```bash
echo "from PySide6.QtCore import QObject" >> src/diario/core/page.py
uv run pytest tests/contracts/test_pure_core.py -q
```
Expected: FALHA em `test_core_imports_no_qt[page.py]`. Se passar, o teste não
serve para nada. Desfaça:

```bash
git checkout src/diario/core/page.py
```

- [ ] **Step 3: Escrever o teste do `qmldir`**

Create `tests/contracts/test_qmldir.py`:

```python
"""O qmldir é o índice do módulo, e um índice incompleto não reclama.

Um .qml que não está declarado ali simplesmente não existe para `import
Diario` -- sem aviso, sem erro de carga, até alguém usar o tipo. E um caminho
declarado que não existe em disco falha só quando aquela tela abre.
"""

from pathlib import Path

import pytest

MODULE = Path(__file__).resolve().parents[2] / "src" / "diario" / "qml" / "Diario"
QMLDIR = MODULE / "qmldir"


def _declared() -> dict[str, str]:
    """Nome do tipo -> caminho declarado, para cada linha de tipo do qmldir."""

    declarations = {}
    for raw in QMLDIR.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "module ", "typeinfo ", "depends ")):
            continue
        parts = line.removeprefix("singleton ").split()
        declarations[parts[0]] = parts[2]

    return declarations


def test_every_qml_file_is_declared():
    on_disk = {str(p.relative_to(MODULE)) for p in MODULE.rglob("*.qml")}

    assert on_disk - set(_declared().values()) == set()


def test_every_declaration_exists_on_disk():
    missing = {path for path in _declared().values() if not (MODULE / path).exists()}

    assert missing == set()


def test_the_type_name_matches_the_file_name():
    """`Parchment 1.0 shared/Roller.qml` carregaria o componente errado."""

    for name, path in _declared().items():
        assert Path(path).stem == name


@pytest.mark.parametrize("required", ["module Diario", "typeinfo", "depends QtQuick"])
def test_the_module_header_is_intact(required):
    assert required in QMLDIR.read_text(encoding="utf-8")
```

- [ ] **Step 4: Provar que o teste do `qmldir` pega o que promete**

```bash
uv run pytest tests/contracts/test_qmldir.py -q
```
Expected: PASS (6 testes).

Agora esconda um arquivo do índice:

```bash
touch src/diario/qml/Diario/shared/Orphan.qml
uv run pytest tests/contracts/test_qmldir.py -q
```
Expected: FALHA em `test_every_qml_file_is_declared`. Desfaça:

```bash
rm src/diario/qml/Diario/shared/Orphan.qml
```

- [ ] **Step 5: Rodar a suíte inteira**

Run: `uv run pytest -q`
Expected: `435 passed` (os 420 do baseline, mais 9 do `test_pure_core` e 6 do
`test_qmldir`). Este é o único ponto do plano em que o número sobe.

- [ ] **Step 6: Lint**

```bash
uv run ruff format .
uv run ruff check .
```
Expected: sem erros.

- [ ] **Step 7: Commit**

```bash
git add -A
git commit -m "test: guarde as duas fronteiras que ninguém vê quebrar

core/ importando Qt e um .qml fora do qmldir não produzem erro no dia em
que acontecem. Agora produzem."
```

---

## Encerramento

Depois da task 7, confirme o estado final:

```bash
uv run pytest -q                    # 435 passed
uv run ruff check .                 # sem erros
uv run python tools/gen_qmltypes.py # cinco classes
uv run pyside6-qmllint -I src/diario/qml $(find src/diario/qml -name '*.qml')
git log --oneline --follow src/diario/bridge/diary_store.py | tail -3
```

O último comando é a prova de que os `git mv` preservaram a história: ele tem
que mostrar commits anteriores a este plano.
