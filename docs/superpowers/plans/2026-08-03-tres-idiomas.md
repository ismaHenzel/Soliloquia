# Três idiomas — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** O diário inteiro — rótulos, erros, acessibilidade, calendário e a data escrita na folha — passa a falar português, inglês ou espanhol, escolhido na tela da senha e no painel de aparência.

**Architecture:** Um módulo puro `strings.py` (tabelas + funções, sem Qt) no molde de `theme.py`; `Preferences.language` guarda e persiste a escolha; um singleton `Strings` é uma vista sobre ela e é quem transforma chave e data ISO em frase. `DiaryStore` e `search.py` deixam de produzir texto humano — devolvem chaves de erro e datas ISO.

**Tech Stack:** Python 3.14, PySide6 (Qt 6), QML, pytest, ruff, uv.

Spec: [`docs/superpowers/specs/2026-08-03-tres-idiomas-design.md`](../specs/2026-08-03-tres-idiomas-design.md)

## Global Constraints

- **Nada em `strings.py` importa Qt.** Como `theme.py`: a aritmética e as tabelas têm de rodar no pytest sem `QApplication`.
- **Imports absolutos sempre** (`from diario.x import y`). `pyside6-metaobjectdump`, que `tools/gen_qmltypes.py` roda, não segue `from . import x`.
- **Todo módulo com `@QmlElement` re-exporta** `QML_IMPORT_NAME` e `QML_IMPORT_MAJOR_VERSION` de `diario.qmlmodule` com `# noqa: F401`.
- **Nomes próprios não se traduzem:** "Diário Antigo" (o app), "Tangerine", "IM Fell English", "EB Garamond", "Caveat" (as mãos), "Português", "English", "Español" (os idiomas, cada um sempre na própria língua).
- **`preferences.json` é defensivo** (valor podre → padrão próprio, sem derrubar o resto); **as tabelas de `strings.py` não são** — chave faltando é bug de código, sem fallback silencioso.
- **Padrão de primeira abertura:** idioma do sistema, **fallback inglês** (não português).
- **Depois de mexer em `Property`/`Signal`/`Slot` exposta ao QML**, rodar `uv run python tools/gen_qmltypes.py` e o `pyside6-qmllint` do venv (nunca o `/usr/bin/qmllint`, que pode ser do Qt 5).
- **Comentários e docstrings em inglês**, prosa de usuário em português — é o padrão de todo o repositório.
- Verificação padrão ao fim de cada tarefa: `uv run pytest`, `uv run ruff format .`, `uv run ruff check .`.

---

## File Structure

| Arquivo | Responsabilidade |
|---|---|
| **Criar** `src/diario/strings.py` | Tabelas dos três idiomas, meses, formato de data, `language_by_id`, `language_for_locale`, `format_date`, `text_for`. Sem Qt. |
| **Criar** `src/diario/strings_qml.py` | O singleton `Strings`: vista sobre `Preferences.language`, expõe `text` e `dateOf`. |
| **Criar** `src/diario/qml/Pick.qml` | O `Pick` de hoje, tirado de dentro do `SettingsScroll.qml` para as duas telas alcançarem. |
| **Criar** `src/diario/qml/LanguagePicker.qml` | A fileira dos três idiomas, ligada a `Preferences.language`. |
| **Criar** `tests/test_strings.py` | Paridade de chaves, uso no QML, `language_for_locale`, datas. |
| **Modificar** `src/diario/preferences.py` | `language`, `languages`, `locale` + persistência. |
| **Modificar** `src/diario/diary_store.py` | `errorOccurred(key, detail)`; `currentDate` devolve ISO; `listChapters` sem `dateLabel`. |
| **Modificar** `src/diario/search.py` | `Occurrence.label` → `Occurrence.title: str \| None`. |
| **Modificar** `src/diario/page.py` | `format_date_pt` e `_MONTHS_PT` saem (vão para `strings.py`). |
| **Modificar** `src/diario/main.py`, `tests/conftest.py` | Registrar o singleton `Strings`; traduzir `ALREADY_OPEN_MESSAGE`. |
| **Modificar** `SettingsScroll.qml` | Sétima linha; `GridLayout` no lugar da coluna de 96px. |
| **Modificar** `PasswordScroll.qml`, `DiaryPage.qml`, `SearchPane.qml`, `ChapterPane.qml`, `CalendarPane.qml`, `ResultList.qml`, `FilterScroll.qml`, `SelectionActions.qml`, `SizeStepper.qml`, `SwatchRow.qml` | Literais → `Strings.text.*`. |

---

### Task 1: `strings.py` — as tabelas e as funções puras

**Files:**
- Create: `src/diario/strings.py`
- Create: `tests/test_strings.py`
- Modify: `src/diario/page.py:14-27` (remove `_MONTHS_PT`), `src/diario/page.py:70-75` (remove `format_date_pt`)
- Modify: `tests/test_page.py:8` e `:82-83` (o teste da data muda de arquivo)

**Interfaces:**
- Produces:
  - `LANGUAGES: Final[tuple[Language, ...]]` — `Language = TypedDict("id", "name", "locale")`
  - `DEFAULT_LANGUAGE: Final = "en"`
  - `language_by_id(language_id: str) -> Language`
  - `language_for_locale(locale_name: str) -> str`
  - `format_date(iso_date: str, language: str) -> str`
  - `text_for(language: str) -> dict[str, str]`
  - `TEXTS: Final[dict[str, dict[str, str]]]`

- [ ] **Step 1: Write the failing tests**

Criar `tests/test_strings.py`:

```python
import re
from pathlib import Path

import pytest

from diario.strings import (
    DEFAULT_LANGUAGE,
    LANGUAGES,
    TEXTS,
    format_date,
    language_by_id,
    language_for_locale,
    text_for,
)

QML_DIR = Path(__file__).resolve().parents[1] / "src" / "diario" / "qml"


def test_the_three_languages_are_offered():
    assert [language["id"] for language in LANGUAGES] == ["pt", "en", "es"]


def test_every_language_names_itself_in_its_own_tongue():
    """A person who opened the app in Spanish by mistake has to recognise
    "Português" to find the way back."""
    assert [language["name"] for language in LANGUAGES] == [
        "Português",
        "English",
        "Español",
    ]


def test_the_tables_hold_exactly_the_same_keys():
    """What `lupdate` would have warned about, as a build failure instead."""
    expected = set(TEXTS[DEFAULT_LANGUAGE])
    for language, table in TEXTS.items():
        assert set(table) == expected, f"{language} does not match {DEFAULT_LANGUAGE}"


def test_no_phrase_is_left_empty():
    for language, table in TEXTS.items():
        for key, phrase in table.items():
            assert phrase.strip(), f"{language}.{key} is empty"


@pytest.mark.parametrize(
    "locale_name,expected",
    [
        ("pt_BR", "pt"),
        ("pt_PT", "pt"),
        ("en_US", "en"),
        ("en_GB", "en"),
        ("es_AR", "es"),
        ("es_ES", "es"),
        ("de_DE", "en"),
        ("ja_JP", "en"),
        ("", "en"),
        ("nonsense", "en"),
    ],
)
def test_the_system_locale_picks_a_language(locale_name, expected):
    """Anything the diary does not speak falls back to English, not Portuguese."""
    assert language_for_locale(locale_name) == expected


@pytest.mark.parametrize(
    "language,expected",
    [
        ("pt", "20 de julho de 2026"),
        ("es", "20 de julio de 2026"),
        ("en", "20 July 2026"),
    ],
)
def test_the_date_is_written_out_in_each_language(language, expected):
    assert format_date("2026-07-20", language) == expected


def test_a_hand_that_left_the_project_falls_back():
    assert language_by_id("klingon")["id"] == DEFAULT_LANGUAGE
    assert language_by_id("")["id"] == DEFAULT_LANGUAGE


def test_every_key_the_qml_reaches_for_exists():
    """A typo in `Strings.text.x` renders empty and says nothing; this speaks."""
    used = set()
    for qml_file in QML_DIR.glob("*.qml"):
        source = qml_file.read_text(encoding="utf-8")
        used |= set(re.findall(r"Strings\.text\.(\w+)", source))

    missing = used - set(TEXTS[DEFAULT_LANGUAGE])

    assert not missing, f"the QML asks for keys no table holds: {sorted(missing)}"


def test_text_for_an_unknown_language_falls_back():
    assert text_for("klingon") == TEXTS[DEFAULT_LANGUAGE]
```

Mover o teste da data para cá significa apagar de `tests/test_page.py` o import `format_date_pt` (linha 8) e o teste `test_format_date_pt_writes_the_month_out` (linhas 82-83).

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_strings.py -v`
Expected: FAIL com `ModuleNotFoundError: No module named 'diario.strings'`

- [ ] **Step 3: Write `src/diario/strings.py`**

```python
"""What the diary says, in each of the three languages it speaks.

Nothing here imports Qt: the tables and the date arithmetic are testable
without a QApplication, the same way `theme.py` is.

There is no silent fallback for a missing key. A `preferences.json` can be
corrupt -- it comes off a disk -- and `preferences.py` guards every value it
reads from one. These tables come out of the repository, so a key that is
missing is a bug in the source, and falling back to English underneath would
hide exactly what has to be seen. `tests/test_strings.py` makes it a build
failure instead.
"""

from __future__ import annotations

import datetime
from typing import Final, TypedDict


class Language(TypedDict):
    id: str
    name: str
    locale: str


# Each language names itself in its own tongue, always -- a selector that
# translates along with the interface is a trap for whoever picked the wrong
# one. Same rule the hands follow for being proper nouns.
#
# The locale is what `CalendarPane.qml` hands to `Qt.locale()` for the month
# names and the weekday row.
LANGUAGES: Final[tuple[Language, ...]] = (
    {"id": "pt", "name": "Português", "locale": "pt_BR"},
    {"id": "en", "name": "English", "locale": "en_US"},
    {"id": "es", "name": "Español", "locale": "es_ES"},
)

# English, not Portuguese: a system in German or Japanese is likelier to be
# read in English than in the language this diary happened to be written in.
DEFAULT_LANGUAGE: Final = "en"

MONTHS: Final[dict[str, tuple[str, ...]]] = {
    "pt": (
        "janeiro",
        "fevereiro",
        "março",
        "abril",
        "maio",
        "junho",
        "julho",
        "agosto",
        "setembro",
        "outubro",
        "novembro",
        "dezembro",
    ),
    "en": (
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ),
    "es": (
        "enero",
        "febrero",
        "marzo",
        "abril",
        "mayo",
        "junio",
        "julio",
        "agosto",
        "septiembre",
        "octubre",
        "noviembre",
        "diciembre",
    ),
}

# "20 July 2026" rather than "July 20, 2026": it keeps the same shape as the
# other two -- day, month, year -- and suits the diary's classical register.
DATE_FORMATS: Final[dict[str, str]] = {
    "pt": "{day} de {month} de {year}",
    "en": "{day} {month} {year}",
    "es": "{day} de {month} de {year}",
}

TEXTS: Final[dict[str, dict[str, str]]] = {
    "pt": {
        # the password scroll
        "createPassword": "Crie a senha do seu diário",
        "enterPassword": "Informe a senha",
        "confirmPassword": "confirme a senha",
        "noRecovery": (
            "Não há recuperação. Se esquecer a senha, "
            "o diário estará perdido para sempre."
        ),
        "passwordsDoNotMatch": "As senhas não coincidem",
        "closeAndQuit": "Fechar o diário e sair",
        # what the store reports
        "wrongPassword": "Senha incorreta",
        "emptyPassword": "A senha não pode ser vazia",
        "corrupted": (
            "O arquivo do diário está corrompido e não será sobrescrito. "
            "Restaure a cópia diary.enc.bak (na mesma pasta) e abra novamente."
        ),
        "readFailed": "Não foi possível ler o diário",
        "saveFailed": "Falha ao salvar o diário",
        "alreadyOpen": "O Diário Antigo já está aberto em outra janela.",
        # the diary page
        "closeAndLock": "Fechar e trancar o diário",
        "previousPage": "Página anterior",
        "nextPage": "Próxima página",
        "openSearch": "Abrir a busca",
        "openAppearance": "Abrir a aparência",
        # the selection bar
        "mark": "Marcar",
        "markDescription": "Marcar o trecho selecionado",
        "createChapter": "Criar Capítulo",
        "unmarkChapter": "Desmarcar Capítulo",
        "endChapter": "Finalizar Capítulo",
        # the search scroll
        "viewDates": "Data",
        "viewWords": "Palavras",
        "viewChapters": "Capítulos",
        "searchWord": "buscar palavra",
        "searchChapter": "buscar capítulo",
        "foundIn": "Encontrado em:",
        "nothingFound": "Nada encontrado",
        "previousMonth": "Mês anterior",
        "nextMonth": "Próximo mês",
        "goToThisPage": "ir para esta página",
        # the appearance scroll
        "light": "Luz",
        "lightMode": "Claro",
        "nightMode": "Noturno",
        "hand": "Mão",
        "size": "Tamanho",
        "ink": "Tinta",
        "parchment": "Pergaminho",
        "edges": "Bordas",
        "tornEdges": "Recortadas",
        "straightEdges": "Retas",
        "language": "Idioma",
        "smaller": "Diminuir a letra",
        "larger": "Aumentar a letra",
        "colorNamed": "Cor",
        "exactColor": "Cor exata, em hexadecimal",
    },
    "en": {
        "createPassword": "Create your diary's password",
        "enterPassword": "Enter the password",
        "confirmPassword": "confirm the password",
        "noRecovery": (
            "There is no recovery. If you forget the password, "
            "the diary is lost forever."
        ),
        "passwordsDoNotMatch": "The passwords do not match",
        "closeAndQuit": "Close the diary and quit",
        "wrongPassword": "Wrong password",
        "emptyPassword": "The password cannot be empty",
        "corrupted": (
            "The diary file is corrupted and will not be overwritten. "
            "Restore the diary.enc.bak copy (in the same folder) and open it again."
        ),
        "readFailed": "Could not read the diary",
        "saveFailed": "Could not save the diary",
        "alreadyOpen": "O Diário Antigo is already open in another window.",
        "closeAndLock": "Close and lock the diary",
        "previousPage": "Previous page",
        "nextPage": "Next page",
        "openSearch": "Open the search",
        "openAppearance": "Open the appearance",
        "mark": "Mark",
        "markDescription": "Mark the selected passage",
        "createChapter": "Create Chapter",
        "unmarkChapter": "Unmark Chapter",
        "endChapter": "End Chapter",
        "viewDates": "Dates",
        "viewWords": "Words",
        "viewChapters": "Chapters",
        "searchWord": "search word",
        "searchChapter": "search chapter",
        "foundIn": "Found in:",
        "nothingFound": "Nothing found",
        "previousMonth": "Previous month",
        "nextMonth": "Next month",
        "goToThisPage": "go to this page",
        "light": "Light",
        # "Day", not "Light": the row is already called Light, and
        # "Light: Light / Night" reads as a mistake.
        "lightMode": "Day",
        "nightMode": "Night",
        "hand": "Hand",
        "size": "Size",
        "ink": "Ink",
        "parchment": "Parchment",
        "edges": "Edges",
        "tornEdges": "Torn",
        "straightEdges": "Straight",
        "language": "Language",
        "smaller": "Make the letter smaller",
        "larger": "Make the letter larger",
        "colorNamed": "Colour",
        "exactColor": "Exact colour, in hexadecimal",
    },
    "es": {
        "createPassword": "Cree la contraseña de su diario",
        "enterPassword": "Escriba la contraseña",
        "confirmPassword": "confirme la contraseña",
        "noRecovery": (
            "No hay recuperación. Si olvida la contraseña, "
            "el diario estará perdido para siempre."
        ),
        "passwordsDoNotMatch": "Las contraseñas no coinciden",
        "closeAndQuit": "Cerrar el diario y salir",
        "wrongPassword": "Contraseña incorrecta",
        "emptyPassword": "La contraseña no puede estar vacía",
        "corrupted": (
            "El archivo del diario está dañado y no será sobrescrito. "
            "Restaure la copia diary.enc.bak (en la misma carpeta) y ábralo de nuevo."
        ),
        "readFailed": "No se pudo leer el diario",
        "saveFailed": "No se pudo guardar el diario",
        "alreadyOpen": "O Diário Antigo ya está abierto en otra ventana.",
        "closeAndLock": "Cerrar y trancar el diario",
        "previousPage": "Página anterior",
        "nextPage": "Página siguiente",
        "openSearch": "Abrir la búsqueda",
        "openAppearance": "Abrir la apariencia",
        "mark": "Marcar",
        "markDescription": "Marcar el fragmento seleccionado",
        "createChapter": "Crear Capítulo",
        "unmarkChapter": "Desmarcar Capítulo",
        "endChapter": "Finalizar Capítulo",
        "viewDates": "Fecha",
        "viewWords": "Palabras",
        "viewChapters": "Capítulos",
        "searchWord": "buscar palabra",
        "searchChapter": "buscar capítulo",
        "foundIn": "Encontrado en:",
        "nothingFound": "Nada encontrado",
        "previousMonth": "Mes anterior",
        "nextMonth": "Mes siguiente",
        "goToThisPage": "ir a esta página",
        "light": "Luz",
        "lightMode": "Claro",
        "nightMode": "Nocturno",
        "hand": "Mano",
        "size": "Tamaño",
        "ink": "Tinta",
        "parchment": "Pergamino",
        "edges": "Bordes",
        "tornEdges": "Recortados",
        "straightEdges": "Rectos",
        "language": "Idioma",
        "smaller": "Reducir la letra",
        "larger": "Agrandar la letra",
        "colorNamed": "Color",
        "exactColor": "Color exacto, en hexadecimal",
    },
}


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


def language_for_locale(locale_name: str) -> str:
    """The language a system locale asks for, or English.

    Takes the name rather than reading `QLocale` itself, so this file keeps
    importing no Qt and the fallback is testable without a system to fake.
    """

    spoken = locale_name.split("_")[0].lower()
    for language in LANGUAGES:
        if language["id"] == spoken:
            return language["id"]

    return DEFAULT_LANGUAGE


def text_for(language: str) -> dict[str, str]:
    """Every phrase in this language."""

    return TEXTS.get(language, TEXTS[DEFAULT_LANGUAGE])


def format_date(iso_date: str, language: str) -> str:
    """An ISO date written out: "20 de julho de 2026", "20 July 2026"."""

    date = datetime.date.fromisoformat(iso_date)
    chosen = language if language in MONTHS else DEFAULT_LANGUAGE

    return DATE_FORMATS[chosen].format(
        day=date.day, month=MONTHS[chosen][date.month - 1], year=date.year
    )
```

- [ ] **Step 4: Remove the Portuguese date from `page.py`**

Apagar de `src/diario/page.py` as linhas 14-27 (`_MONTHS_PT`) e 70-75 (`format_date_pt`), e o `import datetime` **fica** (é usado por `today_iso`).

Apagar de `tests/test_page.py` o `format_date_pt` da lista de imports (linha 8) e o teste das linhas 82-83.

`diary_store.py` e `search.py` ainda importam `format_date_pt` — eles serão consertados nas tarefas 7 a 9. Para manter a suíte verde neste commit, troque nesses dois arquivos, **por ora**, o import por `from diario.strings import format_date` e cada chamada `format_date_pt(x)` por `format_date(x, "pt")`. As tarefas seguintes removem essas chamadas de vez.

Ocorrências a trocar: `src/diario/diary_store.py:35` (import), `:174`, `:408`; `src/diario/search.py:15` (import), `:109`.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/test_strings.py tests/test_page.py -v`
Expected: PASS

Run: `uv run pytest`
Expected: PASS (a suíte inteira; `test_diary_store.py` continua verde porque o português segue sendo o que aquelas chamadas produzem)

- [ ] **Step 6: Format, lint and commit**

```bash
uv run ruff format . && uv run ruff check .
git add src/diario/strings.py src/diario/page.py src/diario/diary_store.py src/diario/search.py tests/test_strings.py tests/test_page.py
git commit -m "feat: teach the diary three languages' worth of words"
```

---

### Task 2: `Preferences.language`

**Files:**
- Modify: `src/diario/preferences.py`
- Modify: `tests/test_preferences.py:182` (o conjunto de chaves permitidas)

**Interfaces:**
- Consumes: `strings.LANGUAGES`, `strings.language_by_id`, `strings.language_for_locale`, `strings.DEFAULT_LANGUAGE` (Task 1)
- Produces:
  - `Preferences.language: str` (leitura e escrita, notify `languageChanged`)
  - `Preferences.languages: list[dict[str, str]]` (constant) — `[{"id", "name"}, ...]`
  - `Preferences.locale: str` (notify `languageChanged`) — `"pt_BR"` etc.
  - `Preferences.languageChanged` — sinal
  - chave `"language"` em `preferences.json`

- [ ] **Step 1: Write the failing tests**

Acrescentar ao fim de `tests/test_preferences.py`:

```python
def test_the_language_follows_the_system_when_the_file_is_new(
    prefs_file, qapp, monkeypatch
):
    monkeypatch.setattr(
        "diario.preferences.system_locale_name", lambda: "es_AR"
    )

    assert Preferences(path=prefs_file).language == "es"


def test_an_unspoken_system_language_opens_in_english(prefs_file, qapp, monkeypatch):
    monkeypatch.setattr(
        "diario.preferences.system_locale_name", lambda: "de_DE"
    )

    assert Preferences(path=prefs_file).language == "en"


def test_the_language_survives_a_restart(prefs_file, qapp):
    first = Preferences(path=prefs_file)
    first.language = "es"

    assert Preferences(path=prefs_file).language == "es"


def test_a_stored_language_beats_the_system_one(prefs_file, qapp, monkeypatch):
    Preferences(path=prefs_file).language = "pt"
    monkeypatch.setattr(
        "diario.preferences.system_locale_name", lambda: "en_US"
    )

    assert Preferences(path=prefs_file).language == "pt"


def test_a_language_nobody_offers_falls_back(prefs_file, qapp, monkeypatch):
    monkeypatch.setattr(
        "diario.preferences.system_locale_name", lambda: "en_US"
    )
    prefs_file.write_text('{"language": "klingon"}', encoding="utf-8")

    assert Preferences(path=prefs_file).language == "en"


def test_setting_the_language_emits_the_change(prefs_file, qapp):
    prefs = Preferences(path=prefs_file)
    prefs.language = "pt"
    seen = []
    prefs.languageChanged.connect(lambda: seen.append(prefs.language))
    prefs.language = "es"
    prefs.language = "es"  # unchanged: no second notification

    assert seen == ["es"]


def test_the_locale_follows_the_language(prefs_file, qapp):
    prefs = Preferences(path=prefs_file)
    prefs.language = "es"

    assert prefs.locale == "es_ES"


def test_every_language_is_offered_by_its_own_name(prefs_file, qapp):
    offered = Preferences(path=prefs_file).languages

    assert [entry["name"] for entry in offered] == [
        "Português",
        "English",
        "Español",
    ]
```

E editar o teste existente do conjunto de chaves (`tests/test_preferences.py:182`), acrescentando `prefs.language = "es"` junto das outras escritas e `"language"` ao conjunto esperado:

```python
    assert set(written) == {
        "fontSize",
        "mode",
        "hand",
        "tornEdges",
        "language",
        LIGHT,
        NIGHT,
    }
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_preferences.py -v -k language`
Expected: FAIL com `AttributeError: 'Preferences' object has no attribute 'language'`

- [ ] **Step 3: Implement in `src/diario/preferences.py`**

No topo, junto dos outros imports:

```python
from PySide6.QtCore import QLocale
```

e:

```python
from diario import strings
```

Uma função no nível do módulo, logo abaixo de `default_preferences_file`, para o monkeypatch dos testes ter onde pegar:

```python
def system_locale_name() -> str:
    """The locale the system was started in, as `pt_BR`.

    A function of its own so the tests can answer for a machine they are not
    running on -- and so `strings.py` keeps importing no Qt.
    """

    return QLocale.system().name()
```

Em `Preferences`, o sinal junto dos outros (linha ~81):

```python
    languageChanged = Signal()
```

No `__init__`, depois de `self._torn_edges`:

```python
        self._language = self._stored_language(stored)
```

E o método que decide, junto dos outros helpers estáticos:

```python
    @staticmethod
    def _stored_language(stored: dict) -> str:
        """The language chosen before, or the one the system asks for.

        Only a language nobody offers falls through to the system: a person
        who chose Portuguese on an English machine chose it on purpose.
        """

        saved = _as_text(stored.get("language"))
        if any(language["id"] == saved for language in strings.LANGUAGES):
            return saved

        return strings.language_for_locale(system_locale_name())
```

As propriedades, numa seção própria depois das bordas:

```python
    # --------------------------------------------------------- the language
    @Property(str, notify=languageChanged)
    def language(self) -> str:
        return self._language

    @language.setter
    def language(self, value: str) -> None:
        chosen = strings.language_by_id(_as_text(value))["id"]
        if chosen == self._language:
            return

        self._language = chosen
        self.languageChanged.emit()
        self._save()

    @Property(str, notify=languageChanged)
    def locale(self) -> str:
        """What `Qt.locale()` is given for the calendar's months and weekdays."""
        return strings.language_by_id(self._language)["locale"]

    @Property(list, constant=True)
    def languages(self) -> list[dict[str, str]]:
        return [
            {"id": language["id"], "name": language["name"]}
            for language in strings.LANGUAGES
        ]
```

E em `_save`, dentro do dicionário, ao lado de `"tornEdges"`:

```python
                        "language": self._language,
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_preferences.py -v`
Expected: PASS

- [ ] **Step 5: Regenerate the QML type description**

Run: `uv run python tools/gen_qmltypes.py`
Expected: `tools/qmltypes/Diario/` reescrito, agora com `language`, `locale` e `languages`

- [ ] **Step 6: Format, lint and commit**

```bash
uv run pytest && uv run ruff format . && uv run ruff check .
git add src/diario/preferences.py tests/test_preferences.py tools/qmltypes
git commit -m "feat: remember which of the three languages was chosen"
```

---

### Task 3: O singleton `Strings`

**Files:**
- Create: `src/diario/strings_qml.py`
- Modify: `src/diario/main.py:17-22` (import), `:77-84` (registro)
- Modify: `tests/conftest.py:17-25` (import), `:55-63` (registro), `:100-104` (limpeza)
- Create test: acrescentar a `tests/test_strings.py`

**Interfaces:**
- Consumes: `Preferences.language`, `Preferences.languageChanged` (Task 2); `strings.text_for`, `strings.format_date` (Task 1)
- Produces:
  - `Strings(preferences: Preferences)` — o QObject
  - `Strings.text: dict[str, str]` (`QVariantMap`, notify `textChanged`) — QML: `Strings.text.wrongPassword`
  - `Strings.dateOf(iso_date: str, language: str) -> str` — `Slot`; QML: `Strings.dateOf(DiaryStore.currentDate, Preferences.language)`

- [ ] **Step 1: Write the failing test**

Acrescentar a `tests/test_strings.py`:

```python
from diario.preferences import Preferences
from diario.strings_qml import Strings


def test_the_phrases_follow_the_chosen_language(tmp_path, qapp):
    prefs = Preferences(path=tmp_path / "preferences.json")
    prefs.language = "pt"
    words = Strings(prefs)

    assert words.text["wrongPassword"] == "Senha incorreta"

    prefs.language = "en"

    assert words.text["wrongPassword"] == "Wrong password"


def test_changing_the_language_tells_the_bindings(tmp_path, qapp):
    """Without this the panel would keep its old words until something else
    happened to redraw it."""
    prefs = Preferences(path=tmp_path / "preferences.json")
    prefs.language = "pt"
    words = Strings(prefs)
    seen = []
    words.textChanged.connect(lambda: seen.append(words.text["light"]))

    prefs.language = "es"

    assert seen == ["Luz"]


def test_the_date_is_asked_for_in_a_named_language(tmp_path, qapp):
    """The language is an argument so a QML binding depends on it: a Slot
    call registers no dependency, and the date would not retranslate."""
    prefs = Preferences(path=tmp_path / "preferences.json")
    words = Strings(prefs)

    assert words.dateOf("2026-07-20", "pt") == "20 de julho de 2026"
    assert words.dateOf("2026-07-20", "en") == "20 July 2026"


def test_a_date_that_is_not_one_comes_back_empty(tmp_path, qapp):
    """`currentDate` is "" before the diary is unlocked, and the page binds
    to it: a traceback out of a binding would take the screen with it."""
    words = Strings(Preferences(path=tmp_path / "preferences.json"))

    assert words.dateOf("", "pt") == ""
    assert words.dateOf("not-a-date", "pt") == ""
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest tests/test_strings.py -v -k "phrases or bindings or date_is_asked"`
Expected: FAIL com `ModuleNotFoundError: No module named 'diario.strings_qml'`

- [ ] **Step 3: Write `src/diario/strings_qml.py`**

```python
"""What the diary says, handed to QML in the language that was chosen.

A view and nothing else: `Preferences` owns the choice and writes it to disk,
this turns that choice into words. Keeping the ~45 phrases out of
`preferences.py` is what keeps that file about one subject.
"""

from __future__ import annotations

from PySide6.QtCore import Property, QObject, Signal, Slot
from PySide6.QtQml import QmlElement, QmlSingleton

from diario import strings
from diario.preferences import Preferences
from diario.qmlmodule import (
    QML_IMPORT_MAJOR_VERSION,  # noqa: F401  re-exported for qmltyperegistrar
    QML_IMPORT_NAME,  # noqa: F401  re-exported for qmltyperegistrar
    provided,
)


@QmlElement
@QmlSingleton
class Strings(QObject):
    """Every phrase in the language in force, and the dates to match."""

    _qml_instance: Strings | None = None

    textChanged = Signal()

    def __init__(
        self, preferences: Preferences, *, parent: QObject | None = None
    ) -> None:
        super().__init__(parent)
        self._preferences = preferences
        self._preferences.languageChanged.connect(self.textChanged)

    @staticmethod
    def create(_engine) -> Strings:
        """Hands QML the words `main()` or a test configured."""
        return provided(Strings, provided(Preferences))

    @Property("QVariantMap", notify=textChanged)
    def text(self) -> dict[str, str]:
        return strings.text_for(self._preferences.language)

    @Slot(str, str, result=str)
    def dateOf(self, iso_date: str, language: str) -> str:
        """An ISO date written out in `language`.

        The language is a parameter, not read off `Preferences` here, and
        that is the point: a Slot called inside a QML binding registers no
        dependency, so `Strings.dateOf(x, Preferences.language)` is what makes
        the binding re-run when someone changes languages.
        """

        try:
            return strings.format_date(iso_date, language)
        except ValueError:
            return ""
```

- [ ] **Step 4: Register it in `main.py`**

Em `src/diario/main.py`, junto dos outros imports do pacote:

```python
from diario.strings_qml import Strings
```

E em `main()`, trocando o bloco das linhas 77-84 por:

```python
    store = DiaryStore()
    app.aboutToQuit.connect(store.finalize)

    preferences = Preferences()

    # QML reaches these as the `Diario` module's singletons. Handing the
    # instances over before the engine loads lets it adopt these rather than
    # default-constructing its own.
    provide(DiaryStore, store)
    provide(Preferences, preferences)
    provide(Strings, Strings(preferences))
```

- [ ] **Step 5: Register it in `tests/conftest.py`**

Import junto dos outros:

```python
from diario.strings_qml import Strings
```

Em `_Ui.load`, trocando o bloco `provide(...)`:

```python
        provide(DiaryStore, store)
        preferences = prefs or Preferences(
            path=Path(tempfile.mkdtemp()) / "preferences.json"
        )
        provide(Preferences, preferences)
        provide(Strings, Strings(preferences))
```

E na limpeza do fixture `ui`:

```python
    provide(DiaryStore, None)
    provide(Preferences, None)
    provide(Strings, None)
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest tests/test_strings.py -v`
Expected: PASS

Run: `uv run pytest`
Expected: PASS

- [ ] **Step 7: Regenerate types, lint the QML and commit**

```bash
uv run python tools/gen_qmltypes.py
uv run pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml
uv run ruff format . && uv run ruff check .
git add src/diario/strings_qml.py src/diario/main.py tests/conftest.py tests/test_strings.py tools/qmltypes
git commit -m "feat: hand QML the words in the language that was chosen"
```

---

### Task 4: `Pick.qml` e `LanguagePicker.qml`

**Files:**
- Create: `src/diario/qml/Pick.qml`
- Create: `src/diario/qml/LanguagePicker.qml`
- Modify: `src/diario/qml/SettingsScroll.qml:226-260` (remover o `Pick` inline)
- Modify: `src/diario/qml/qmldir` se ele listar os componentes um a um

**Interfaces:**
- Consumes: `Preferences.language`, `Preferences.languages` (Task 2)
- Produces:
  - `Pick.qml` — `label: string`, `chosen: bool`, sinal `chose()`
  - `LanguagePicker.qml` — sem API própria; escreve em `Preferences.language`

- [ ] **Step 1: Check whether `qmldir` names components**

Run: `cat src/diario/qml/qmldir`
Se ele listar componentes um a um (`Parchment 1.0 Parchment.qml`), acrescente linhas para `Pick` e `LanguagePicker` no mesmo formato. Se for só `module Diario` ou um `prefer`, não há nada a fazer.

- [ ] **Step 2: Create `src/diario/qml/Pick.qml`**

Recortar o componente `Pick` de `SettingsScroll.qml` (linhas 219-260, com o comentário que o precede) para o arquivo novo, sem mudar o comportamento:

```qml
pragma ComponentBehavior: Bound

import QtQuick

// One of a set of named choices, underlined while it is the one in force.
// A choice, not a view: it looks like the search panel's tabs and
// deliberately is not one -- Accessible.RadioButton against PageTab.
//
// What it stands for is the caller's business, which is what lets the light,
// the edges and the language -- a string, a flag and a string again -- be
// offered by the same control instead of by three that drift apart.
//
// Its own file rather than the appearance panel's inner component, because
// the password scroll offers the language too and a control declared inside
// one screen cannot be reached from the other.
Column {
    id: pick

    required property string label
    required property bool chosen

    signal chose()

    spacing: 3

    Accessible.role: Accessible.RadioButton
    Accessible.name: pick.label
    Accessible.checked: pick.chosen
    Accessible.onPressAction: pick.chose()

    Text {
        text: pick.label
        textFormat: Text.PlainText
        font: Theme.subtitleFont
        color: Theme.ink
        opacity: pick.chosen ? 1 : (pickHover.hovered ? 0.8 : 0.5)

        Behavior on opacity { NumberAnimation { duration: 120 } }
    }

    Rectangle {
        width: parent.width
        height: 1
        color: Theme.ink
        opacity: pick.chosen ? 0.8 : 0
    }

    HoverHandler { id: pickHover; cursorShape: Qt.PointingHandCursor }
    TapHandler { onTapped: pick.chose() }
}
```

Em `SettingsScroll.qml`, apagar as linhas 219-260 (o comentário e o `component Pick: Column { ... }`). Os quatro usos de `Pick` no arquivo continuam válidos: agora resolvem para o arquivo do mesmo diretório.

- [ ] **Step 3: Create `src/diario/qml/LanguagePicker.qml`**

```qml
pragma ComponentBehavior: Bound

import QtQuick
import Diario

// The three languages, each named in its own tongue. Both the password scroll
// and the appearance panel show this one component: a language offered in two
// places by two controls is two controls that will disagree one day.
Row {
    id: root

    spacing: 14

    Repeater {
        model: Preferences.languages

        Pick {
            required property var modelData

            label: modelData.name
            chosen: Preferences.language === modelData.id

            onChose: Preferences.language = modelData.id
        }
    }
}
```

- [ ] **Step 4: Run the QML tests to verify nothing broke**

Run: `uv run pytest tests/test_settings_qml.py -v`
Expected: PASS (o painel continua idêntico; só mudou de onde o `Pick` vem)

- [ ] **Step 5: Lint the QML and commit**

```bash
uv run pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml
git add src/diario/qml/Pick.qml src/diario/qml/LanguagePicker.qml src/diario/qml/SettingsScroll.qml src/diario/qml/qmldir
git commit -m "feat: lift the pick out so both screens can offer a language"
```

---

### Task 5: O seletor na tela da senha

**Files:**
- Modify: `src/diario/qml/PasswordScroll.qml:62-133` (a `Column`)
- Create test: `tests/test_password_qml.py`

**Interfaces:**
- Consumes: `LanguagePicker.qml` (Task 4), `Strings.text` (Task 3)

- [ ] **Step 1: Write the failing test**

Criar `tests/test_password_qml.py`:

```python
"""The password scroll: the only screen reachable while the diary is locked."""

from qmltree import find, has_property, spin, until

from diario.diary_store import DiaryStore
from diario.preferences import Preferences


def find_picker(root):
    return find(root, has_property("languagesShown"))


def opened(tmp_path, ui, prefs=None):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store, prefs or Preferences(path=tmp_path / "preferences.json"))
    spin()

    return root, store


def test_the_language_is_offered_at_first_run(tmp_path, ui):
    root, _ = opened(tmp_path, ui)

    assert find_picker(root) is not None, "no language picker on the password scroll"


def test_the_language_is_offered_when_unlocking_too(tmp_path, ui):
    """It is the only screen reachable with the diary shut: someone who picked
    the wrong language must not have to unlock to fix the screen asking for
    the password."""
    prefs = Preferences(path=tmp_path / "preferences.json")
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    store.createPassword("segredo")
    store.lock()
    root = ui.load(store, prefs)
    spin()

    assert find_picker(root) is not None, "no language picker when unlocking"


def test_choosing_a_language_retranslates_the_scroll(tmp_path, ui):
    prefs = Preferences(path=tmp_path / "preferences.json")
    prefs.language = "pt"
    root, _ = opened(tmp_path, ui, prefs)
    subtitle = find(root, has_property("subtitleShown"))

    assert subtitle is not None, "the password scroll has no subtitle to read"
    assert subtitle.property("text") == "Crie a senha do seu diário"

    prefs.language = "en"

    assert until(lambda: subtitle.property("text") == "Create your diary's password")
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest tests/test_password_qml.py -v`
Expected: FAIL com "no language picker on the password scroll"

- [ ] **Step 3: Edit `src/diario/qml/PasswordScroll.qml`**

Trocar os textos por chaves e acrescentar o seletor no pé da `Column`. O título "Diário Antigo" **fica literal** — é o nome do app.

O subtítulo ganha uma propriedade marcadora para o teste alcançá-lo, do mesmo jeito que `swatchesShown` marca o painel de aparência:

```qml
            Text {
                readonly property bool subtitleShown: true

                anchors.horizontalCenter: parent.horizontalCenter
                text: root.registering ? Strings.text.createPassword
                                       : Strings.text.enterPassword
                textFormat: Text.PlainText
                font: Theme.subtitleFont
                color: Theme.ink
            }
```

As outras trocas no arquivo:

| Linha | De | Para |
|---|---|---|
| 44 | `closeDescription: "Fechar o diário e sair"` | `closeDescription: Strings.text.closeAndQuit` |
| 102 | `placeholderText: "confirme a senha"` | `placeholderText: Strings.text.confirmPassword` |
| 114-115 | `text: "Não há recuperação. Se esquecer a senha, " + "o diário estará perdido para sempre."` | `text: Strings.text.noRecovery` |
| 192 | `root.errorText = "As senhas não coincidem"` | `root.errorText = Strings.text.passwordsDoNotMatch` |

E, como último filho da `Column` (depois do `Text` do erro):

```qml
            LanguagePicker {
                readonly property bool languagesShown: true

                anchors.horizontalCenter: parent.horizontalCenter
            }
```

A altura do pergaminho já é `Math.max(root.registering ? 400 : 280, form.implicitHeight + 120)`, então a linha nova cabe sem tocar em mais nada.

- [ ] **Step 4: Run the test to verify it passes**

Run: `uv run pytest tests/test_password_qml.py -v`
Expected: PASS

- [ ] **Step 5: Lint and commit**

```bash
uv run pytest && uv run pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml
git add src/diario/qml/PasswordScroll.qml tests/test_password_qml.py
git commit -m "feat: offer the language on the scroll that asks for the password"
```

---

### Task 6: A sétima linha do painel, e a coluna que para de ser 96

**Files:**
- Modify: `src/diario/qml/SettingsScroll.qml:84-217`
- Modify: `tests/test_settings_qml.py`

**Interfaces:**
- Consumes: `LanguagePicker.qml` (Task 4), `Strings.text` (Task 3)

**Por que o `GridLayout`:** hoje as linhas são um `ColumnLayout` de `RowLayout`s, e os controles só se alinham porque cada rótulo tem `Layout.preferredWidth: 96` — um número **medido** ("Pergaminho" dá 94.2 em Tangerine bold 28). Em inglês o rótulo mais largo vira "Handwriting", que estoura os 96 e pinta por cima do controle ao lado. A intenção (todos os controles começando na mesma coluna) continua certa; o número escrito à mão é que não sobrevive a três idiomas. Um `GridLayout` de duas colunas alinha colunas nativamente, em qualquer idioma — e de quebra apaga o componente `SettingRow` inteiro, com o `holder` e o encaminhamento de `implicitWidth` que só existiam porque um `RowLayout` precisava deles.

- [ ] **Step 1: Write the failing tests**

Acrescentar a `tests/test_settings_qml.py`:

```python
def test_the_language_row_is_offered(tmp_path, ui):
    root, _ = opened(tmp_path, ui)
    settings = find_settings(root)

    assert find(settings, has_property("panelLanguagesShown")) is not None, (
        "the appearance panel offers no language"
    )


def test_the_panel_retranslates_when_the_language_changes(tmp_path, ui):
    root, prefs = opened(tmp_path, ui)
    prefs.language = "pt"
    settings = find_settings(root)

    assert until(lambda: settings.property("labelsShown")[0] == "Luz")

    prefs.language = "en"

    assert until(lambda: settings.property("labelsShown")[0] == "Light")


def test_the_label_column_widens_for_a_longer_language(tmp_path, ui):
    """It was a measured 96 for "Pergaminho"; "Handwriting" overruns it, and a
    label wider than its column paints across the control beside it."""
    root, prefs = opened(tmp_path, ui)
    prefs.language = "pt"
    settings = find_settings(root)
    spin()
    narrow = settings.property("minimumWidth")

    prefs.language = "en"
    spin()

    assert until(lambda: settings.property("minimumWidth") != narrow)
```

E acrescentar `spin` ao import de `qmltree` no topo do arquivo, se ainda não estiver lá.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_settings_qml.py -v -k "language or label_column"`
Expected: FAIL com "the appearance panel offers no language"

- [ ] **Step 3: Rewrite the rows in `src/diario/qml/SettingsScroll.qml`**

Acrescentar `import Diario` se não estiver lá (está, na linha 5). Substituir o `ColumnLayout` das linhas 84-178 e apagar o `component SettingRow` das linhas 181-217:

```qml
        // Two columns, so the controls of every row start on the same line
        // without anybody writing down how wide the labels are. It used to be
        // a measured constant -- 96, for "Pergaminho" in Tangerine bold 28 --
        // which held exactly as long as the diary spoke one language: in
        // English the widest label is "Handwriting", and a label wider than
        // its column is painted straight across the control beside it.
        GridLayout {
            id: rows

            width: sheet.width
            height: rows.implicitHeight
            columns: 2
            columnSpacing: 12
            rowSpacing: 16

            RowLabel { text: Strings.text.light }

            Row {
                spacing: 14

                Pick {
                    label: Strings.text.lightMode
                    chosen: Preferences.mode === "light"

                    onChose: root.chooseMode("light")
                }

                Pick {
                    label: Strings.text.nightMode
                    chosen: Preferences.mode === "night"

                    onChose: root.chooseMode("night")
                }
            }

            RowLabel { text: Strings.text.hand }

            HandList {
                current: Preferences.hand

                onPicked: (handId) => Preferences.hand = handId
            }

            RowLabel { text: Strings.text.size }

            SizeStepper {
                value: Preferences.apparentFontSize
                minimum: Preferences.minApparentSize
                maximum: Preferences.maxApparentSize

                onPicked: (size) => Preferences.apparentFontSize = size
            }

            RowLabel { text: Strings.text.ink }

            SwatchRow {
                colors: Preferences.swatches.pen
                current: Preferences.penColor

                onPicked: (color) => Preferences.penColor = color
            }

            RowLabel { text: Strings.text.parchment }

            SwatchRow {
                colors: Preferences.swatches.paper
                current: Preferences.paperColor

                onPicked: (color) => Preferences.paperColor = color
            }

            RowLabel { text: Strings.text.edges }

            Row {
                spacing: 14

                Pick {
                    label: Strings.text.tornEdges
                    chosen: Preferences.tornEdges

                    onChose: root.chooseEdges(true)
                }

                Pick {
                    label: Strings.text.straightEdges
                    chosen: !Preferences.tornEdges

                    onChose: root.chooseEdges(false)
                }
            }

            RowLabel { text: Strings.text.language }

            LanguagePicker {
                // A marker of its own, not the password scroll's
                // `languagesShown`: two screens tagged the same way is a test
                // that passes by finding the wrong one.
                readonly property bool panelLanguagesShown: true
            }
        }
```

E, no lugar do `component SettingRow` apagado:

```qml
    // A row's name, in the left-hand column.
    component RowLabel: Text {
        Layout.alignment: Qt.AlignTop
        textFormat: Text.PlainText
        font: Theme.subtitleFont
        color: Theme.ink
    }
```

Acrescentar, junto das outras propriedades declaradas no topo do arquivo (perto de `swatchesShown`, linha 15), o que o teste lê:

```qml
    // What the tests reach for: the seven names down the left-hand column.
    readonly property var labelsShown: [
        Strings.text.light, Strings.text.hand, Strings.text.size,
        Strings.text.ink, Strings.text.parchment, Strings.text.edges,
        Strings.text.language
    ]
```

`minimumWidth` e `minimumHeight` (linhas 23 e 33) continuam como estão: eles já pedem `rows.implicitWidth`/`implicitHeight`, e um `GridLayout` responde os dois. Atualizar o comentário da linha 18-22, que fala em "seis linhas", para sete.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_settings_qml.py -v`
Expected: PASS

- [ ] **Step 5: Lint and commit**

```bash
uv run pytest && uv run pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml
git add src/diario/qml/SettingsScroll.qml tests/test_settings_qml.py
git commit -m "feat: put the language in the panel, on a column that measures itself"
```

---

### Task 7: `errorOccurred` passa a mandar chave, não frase

**Files:**
- Modify: `src/diario/diary_store.py:60-63` (`CORRUPTED_MESSAGE`), `:121` (o sinal), `:209`, `:232`, `:235`, `:238`, `:481`, `:487`
- Modify: `src/diario/qml/PasswordScroll.qml:176-186` (o `Connections`)
- Modify: `tests/test_diary_store.py:59` e os outros pontos que leem `errors`

**Interfaces:**
- Consumes: `Strings.text` (Task 3)
- Produces: `DiaryStore.errorOccurred = Signal(str, str)` — `(key, detail)`; chaves `"wrongPassword"`, `"emptyPassword"`, `"corrupted"`, `"readFailed"`, `"saveFailed"`. `saveFailed = Signal(str, str)` idem.

- [ ] **Step 1: Write the failing test**

Editar `tests/test_diary_store.py`. A linha 59 vira:

```python
    assert errors == [("wrongPassword", "")]
```

E os `connect` que acumulam erros (linhas 34, 57, 130, 291) passam a receber dois argumentos:

```python
    store.errorOccurred.connect(lambda key, detail: errors.append((key, detail)))
```

Acrescentar um teste novo ao fim do arquivo:

```python
def test_the_store_reports_a_key_and_not_a_sentence(tmp_path, qapp):
    """The store knows no language: what it reports is what went wrong, and
    turning that into a sentence is the screen's business."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    errors = []
    store.errorOccurred.connect(lambda key, detail: errors.append((key, detail)))

    store.createPassword("")

    assert errors == [("emptyPassword", "")]
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest tests/test_diary_store.py -v -k "key_and_not"`
Expected: FAIL — o sinal ainda leva um argumento só

- [ ] **Step 3: Change the signal in `src/diario/diary_store.py`**

A linha 121:

```python
    errorOccurred = Signal(str, str)
```

O mesmo para `saveFailed` (procure a declaração dela junto das outras).

Apagar `CORRUPTED_MESSAGE` (linhas 60-63) — o texto vive agora em `strings.py` sob a chave `"corrupted"`.

As emissões:

| Linha | De | Para |
|---|---|---|
| 209 | `self.errorOccurred.emit("A senha não pode ser vazia")` | `self.errorOccurred.emit("emptyPassword", "")` |
| 232 | `self.errorOccurred.emit(CORRUPTED_MESSAGE)` | `self.errorOccurred.emit("corrupted", "")` |
| 235 | `self.errorOccurred.emit("Senha incorreta")` | `self.errorOccurred.emit("wrongPassword", "")` |
| 238 | `self.errorOccurred.emit(f"Não foi possível ler o diário: {exc}")` | `self.errorOccurred.emit("readFailed", str(exc))` |
| 481, 487 | `self.saveFailed.emit(f"Falha ao salvar o diário: {exc}")` | `self.saveFailed.emit("saveFailed", str(exc))` |

Se algum outro módulo importar `CORRUPTED_MESSAGE`, ajuste-o: `grep -rn CORRUPTED_MESSAGE src tests`.

- [ ] **Step 4: Consume it in `PasswordScroll.qml`**

Trocar o `Connections` das linhas 176-186:

```qml
    Connections {
        target: DiaryStore

        // The store reports what went wrong, not how to say it: the detail is
        // the operating system's own message inside the exception, which no
        // table of ours could translate anyway.
        function onErrorOccurred(key, detail) {
            root.errorText = detail === ""
                             ? Strings.text[key]
                             : Strings.text[key] + ": " + detail
            password.text = ""
            confirmation.text = ""
            password.forceActiveFocus()
            shake.restart()
        }
    }
```

Procure quem escuta `saveFailed` (`grep -rn saveFailed src/diario/qml`) e dê o mesmo tratamento.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/test_diary_store.py tests/test_password_qml.py -v`
Expected: PASS

Run: `uv run pytest`
Expected: PASS

- [ ] **Step 6: Regenerate types, lint and commit**

```bash
uv run python tools/gen_qmltypes.py
uv run pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml
uv run ruff format . && uv run ruff check .
git add src/diario/diary_store.py src/diario/qml/PasswordScroll.qml tests/test_diary_store.py tools/qmltypes
git commit -m "fix: let the store report what went wrong, not how to say it"
```

---

### Task 8: `currentDate` devolve ISO

**Files:**
- Modify: `src/diario/diary_store.py:170-175`
- Modify: `src/diario/qml/DiaryPage.qml:89`
- Modify: `tests/test_diary_store.py:151`, `:435`, `:442`

**Interfaces:**
- Consumes: `Strings.dateOf` (Task 3)
- Produces: `DiaryStore.currentDate` passa a devolver `"2026-07-20"` (ou `""` sem páginas)

- [ ] **Step 1: Write the failing test**

Editar `tests/test_diary_store.py`:

- linha 151: `assert s.currentDate == "2026-07-20"`
- linha 435: `assert store.currentDate == "2026-07-18"`
- linha 442: `assert store.currentDate == "2026-07-20"`

E acrescentar:

```python
def test_the_store_hands_over_an_iso_date(tmp_path, qapp):
    """Writing it out is the screen's business: the store knows no language."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    store.createPassword("segredo")

    assert store.currentDate == today_iso()
```

com `from diario.page import today_iso` no topo, se ainda não estiver importado.

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest tests/test_diary_store.py -v -k "iso_date"`
Expected: FAIL — vem `"20 de julho de 2026"`

- [ ] **Step 3: Change `src/diario/diary_store.py`**

```python
    @Property(str, notify=currentPageChanged)
    def currentDate(self) -> str:
        """The page's date as it is stored, in ISO.

        Written out by `Strings.dateOf`, not here: a store that formatted
        dates would need to be told the language, and then a test of "a wrong
        password is refused" would need one too.
        """
        if not self._pages:
            return ""
        return self._pages[self._index]["date"]
```

Se o import de `format_date` em `diary_store.py` ficar sem uso depois da Task 9, o ruff aponta; deixe-o por ora se `listChapters` ainda usa.

- [ ] **Step 4: Change `src/diario/qml/DiaryPage.qml:89`**

```qml
                text: Strings.dateOf(DiaryStore.currentDate, Preferences.language)
```

`Preferences.language` como argumento é o que faz o binding depender do idioma: um `Slot` chamado dentro de um binding não registra dependência sozinho.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest`
Expected: PASS

- [ ] **Step 6: Lint and commit**

```bash
uv run pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml
uv run ruff format . && uv run ruff check .
git add src/diario/diary_store.py src/diario/qml/DiaryPage.qml tests/test_diary_store.py
git commit -m "fix: let the page write the date out, in the language on show"
```

---

### Task 9: A busca e os capítulos devolvem título, não rótulo pronto

**Files:**
- Modify: `src/diario/search.py:15` (import), `:95-118` (`Occurrence`), e a definição do `NamedTuple`
- Modify: `src/diario/diary_store.py:400-414` (`listChapters`)
- Modify: `src/diario/qml/ResultList.qml:23-35`, `:65-70`
- Modify: `tests/test_search.py`, `tests/test_diary_store.py:471`

**Interfaces:**
- Consumes: `Strings.dateOf` (Task 3)
- Produces:
  - `Occurrence.title: str | None` no lugar de `Occurrence.label: str`
  - `listChapters` devolve `{"date", "title", "start", "end"}` — sem `dateLabel`
  - Ambas as listas passam a ter a mesma forma no QML: sempre `date`, `title` opcional

- [ ] **Step 1: Write the failing test**

Em `tests/test_search.py`, trocar as asserções que leem `.label`. Uma ocorrência dentro de um capítulo traz o título; fora de um capítulo, `title` é `None`:

```python
def test_a_hit_outside_a_chapter_carries_no_title(...):
    """The date is the label there, and writing it out needs a language --
    which is the screen's, not this module's."""
    found = search(pages, "palavra")

    assert found[0].title is None
    assert found[0].date == "2026-07-20"
```

Ajuste os testes existentes que afirmam `label == "20 de julho de 2026"` para `title is None` mais `date == "2026-07-20"`, e os que afirmam `label == "<título>"` para `title == "<título>"`.

Em `tests/test_diary_store.py:471`, trocar:

```python
    assert listed[0]["date"] == store.writtenDates[0]
    assert "dateLabel" not in listed[0]
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_search.py tests/test_diary_store.py -v`
Expected: FAIL com `AttributeError: 'Occurrence' object has no attribute 'title'`

- [ ] **Step 3: Change `src/diario/search.py`**

No `NamedTuple` `Occurrence`, trocar o campo `label: str` por:

```python
    # The chapter this fell inside, or None -- in which case the screen shows
    # the date, written out in whatever language is on. Formatting it here
    # would make this module, which is pure and takes no Qt, need a language.
    title: str | None
```

E a construção (linhas 101-113):

```python
            found.append(
                Occurrence(
                    date=page["date"],
                    title=title_of(page, chapter) if chapter is not None else None,
                    snippet=snippet_around(page["text"], at, end),
                    start=at,
                    end=end,
                )
            )
```

Apagar `format_date` (ou `format_date_pt`) do import da linha 15 — este módulo deixa de conhecer idioma.

- [ ] **Step 4: Change `listChapters` in `src/diario/diary_store.py`**

```python
        return [
            {
                "date": ref.date,
                "title": ref.title,
                "start": ref.start,
                "end": ref.end,
            }
            for ref in matched
        ]
```

Procure quem monta o dicionário das ocorrências da busca (`grep -n "snippet" src/diario/diary_store.py`) e troque `"label"` por `"title"` ali também.

Apagar agora o import de `format_date` em `diary_store.py`, que ficou sem uso.

- [ ] **Step 5: Change `src/diario/qml/ResultList.qml`**

As duas listas passam a ter a mesma forma — sempre um `date`, um `title` que pode faltar:

```qml
        readonly property string primary: row.modelData.title
                                          ? row.modelData.title
                                          : Strings.dateOf(row.modelData.date,
                                                           Preferences.language)

        readonly property string secondary: row.modelData.snippet !== undefined
                                            ? row.modelData.snippet
                                            : Strings.dateOf(row.modelData.date,
                                                             Preferences.language)
```

e o `Text` da linha 65-70 passa a usar `row.primary`. Acrescentar `import Diario` ao topo se não estiver lá.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest`
Expected: PASS

- [ ] **Step 7: Lint and commit**

```bash
uv run pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml
uv run ruff format . && uv run ruff check .
git add src/diario/search.py src/diario/diary_store.py src/diario/qml/ResultList.qml tests/test_search.py tests/test_diary_store.py
git commit -m "fix: let the search hand over a title and a date, not a finished label"
```

---

### Task 10: O resto do QML, e o calendário

**Files:**
- Modify: `src/diario/qml/CalendarPane.qml:51`, `:59`, `:68`, `:76`, `:103`, `:171`
- Modify: `src/diario/qml/DiaryPage.qml:74`, `:195`, `:388`, `:398`, `:411`, `:422`
- Modify: `src/diario/qml/SearchPane.qml:26`, `:38`, `:49`
- Modify: `src/diario/qml/ChapterPane.qml:31`
- Modify: `src/diario/qml/FilterScroll.qml:16`
- Modify: `src/diario/qml/SelectionActions.qml:46`, `:47`, `:60`
- Modify: `src/diario/qml/SizeStepper.qml:32`, `:73`
- Modify: `src/diario/qml/SwatchRow.qml:36`, `:79`

**Interfaces:**
- Consumes: `Strings.text` (Task 3), `Preferences.locale` (Task 2)

Cada arquivo tocado precisa de `import Diario` no topo — a maioria já tem; confira.

- [ ] **Step 1: Do the swap, file by file**

`CalendarPane.qml` — os três `Qt.locale("pt_BR")` fixos passam a seguir a escolha:

| Linha | De | Para |
|---|---|---|
| 51 | `description: "Mês anterior"` | `description: Strings.text.previousMonth` |
| 59 | `Qt.locale("pt_BR").standaloneMonthName(root.shownMonth)` | `Qt.locale(Preferences.locale).standaloneMonthName(root.shownMonth)` |
| 68 | `description: "Próximo mês"` | `description: Strings.text.nextMonth` |
| 76 | `locale: Qt.locale("pt_BR")` | `locale: Qt.locale(Preferences.locale)` |
| 103 | `locale: Qt.locale("pt_BR")` | `locale: Qt.locale(Preferences.locale)` |
| 171 | `cell.model.day + " — ir para esta página"` | `cell.model.day + " — " + Strings.text.goToThisPage` |

`DiaryPage.qml`:

| Linha | Para |
|---|---|
| 74 | `closeDescription: Strings.text.closeAndLock` |
| 195 | `text: Strings.text.endChapter` |
| 388 | `description: Strings.text.previousPage` |
| 398 | `description: Strings.text.nextPage` |
| 411 | `description: Strings.text.openSearch` |
| 422 | `description: Strings.text.openAppearance` |

`SearchPane.qml`: linha 26 → `Strings.text.searchWord`; 38 → `Strings.text.foundIn`; 49 → `Strings.text.nothingFound`.

`ChapterPane.qml`: linha 31 → `Strings.text.searchChapter`.

`FilterScroll.qml` linha 16:

```qml
    readonly property var viewNames: [Strings.text.viewDates,
                                      Strings.text.viewWords,
                                      Strings.text.viewChapters]
```

`SelectionActions.qml`: linha 46 → `Strings.text.mark`; 47 → `Strings.text.markDescription`; 60 → `root.chaptered ? Strings.text.unmarkChapter : Strings.text.createChapter`.

`SizeStepper.qml`: linha 32 → `Strings.text.smaller`; 73 → `Strings.text.larger`.

`SwatchRow.qml`: linha 36 → `Strings.text.colorNamed + " " + well.modelData`; 79 → `Strings.text.exactColor`.

- [ ] **Step 2: Run the key-usage test**

Run: `uv run pytest tests/test_strings.py::test_every_key_the_qml_reaches_for_exists -v`
Expected: PASS — se falhar, ela nomeia exatamente a chave que o QML pede e a tabela não tem

- [ ] **Step 3: Check that no Portuguese literal is left behind**

Run:

```bash
grep -nE '(text|label|placeholderText|description|closeDescription|Accessible\.name):[[:space:]]*"' src/diario/qml/*.qml
```

Expected: só sobram `"#rrggbb"` (`SwatchRow.qml:64`, um exemplo de formato, não prosa), `"Diário Antigo"` (`PasswordScroll.qml:73`, o nome do app) e `closeDescription: ""` (`Parchment.qml:30`, o valor inicial da propriedade).

- [ ] **Step 4: Run the whole suite**

Run: `uv run pytest`
Expected: PASS

- [ ] **Step 5: Lint and commit**

```bash
uv run pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml
git add src/diario/qml
git commit -m "feat: let every screen speak the language that was chosen"
```

---

### Task 11: A mensagem antes do app subir, e a documentação

**Files:**
- Modify: `src/diario/main.py:27`, `:59-63`, `:66-84`
- Modify: `README.md:33-56`
- Create test: acrescentar a `tests/test_strings.py`

**Interfaces:**
- Consumes: `strings.text_for`, `Preferences.language` (Tasks 1-2)

**Por quê:** `ALREADY_OPEN_MESSAGE` aparece antes de o engine subir e é a última string em português fixa no código. O `Preferences` já sabe o idioma e é barato de construir (lê um JSON pequeno), então basta construí-lo antes do teste do lock em vez de depois.

- [ ] **Step 1: Write the failing test**

Acrescentar a `tests/test_strings.py`:

```python
def test_the_already_open_warning_is_translated(tmp_path, qapp, monkeypatch):
    """It is shown before the engine is up, and was the last Portuguese
    sentence left hard-coded."""
    from diario.main import already_open_message
    from diario.preferences import Preferences

    prefs = Preferences(path=tmp_path / "preferences.json")
    prefs.language = "es"

    assert already_open_message(prefs) == (
        "O Diário Antigo ya está abierto en otra ventana."
    )
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest tests/test_strings.py -v -k already_open`
Expected: FAIL com `ImportError: cannot import name 'already_open_message'`

- [ ] **Step 3: Change `src/diario/main.py`**

Apagar a constante `ALREADY_OPEN_MESSAGE` (linha 27) e trocar `_report_already_open` por:

```python
def already_open_message(preferences: Preferences) -> str:
    """What a second copy is told, in the language of the first one's owner."""

    return strings.text_for(preferences.language)["alreadyOpen"]


def _report_already_open(preferences: Preferences) -> None:
    """Say so on both channels: the terminal and, for a double-click, a dialog."""

    message = already_open_message(preferences)
    sys.stderr.write(message + "\n")
    QMessageBox.warning(None, "Diário Antigo", message)
```

com `from diario import strings` no topo.

Em `main()`, o `Preferences` sobe antes do teste do lock:

```python
def main() -> int:
    QApplication.setApplicationName("DiarioAntigo")
    app = QApplication(sys.argv)

    # Before the lock, because the warning a second copy gets has to be in the
    # language the first one's owner chose. Reading a small JSON costs nothing.
    preferences = Preferences()

    lock = _acquire_lock()  # stays bound: releasing it would let a second copy in
    if lock is None:
        _report_already_open(preferences)
        return 1

    _load_fonts()

    store = DiaryStore()
    app.aboutToQuit.connect(store.finalize)

    provide(DiaryStore, store)
    provide(Preferences, preferences)
    provide(Strings, Strings(preferences))
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `uv run pytest tests/test_strings.py -v -k already_open`
Expected: PASS

- [ ] **Step 5: Update the README**

Em `README.md`, na lista de "Uso", acrescentar um item depois do da Aparência (linha ~44):

```markdown
- **Idioma:** o diário fala português, inglês ou espanhol, e a escolha vale
  para tudo — os painéis, os avisos e a data escrita no alto da folha. O
  seletor fica no pé do pergaminho que pede a senha e na última linha do
  pergaminho de aparência. Na primeira abertura o idioma é o do sistema; um
  sistema que fale outra língua abre em inglês.
```

E na linha 54-56, que lista o que `preferences.json` guarda, acrescentar o idioma:

```markdown
- Na mesma pasta fica `preferences.json`, com o tamanho da letra, a luz, a mão,
  o idioma, as bordas e o par de cores de cada modo. É o único arquivo em texto
  puro: não guarda nada do que você escreve.
```

Na linha 33-44 (a descrição do painel de aparência), trocar "com seis ajustes" por "com sete ajustes" e acrescentar o idioma à enumeração.

- [ ] **Step 6: Full verification**

```bash
uv run python tools/gen_qmltypes.py
uv run pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml
uv run ruff format . && uv run ruff check .
uv run pytest
```
Expected: tudo verde, qmllint sem avisos

- [ ] **Step 7: Commit**

```bash
git add src/diario/main.py README.md tests/test_strings.py tools/qmltypes
git commit -m "feat: greet a second copy in the language the first one chose"
```

---

## Verificação final

Depois da Task 11, com o app rodando de verdade:

- [ ] `uv run diario` com `preferences.json` apagado e `LANG=de_DE` — abre em inglês.
- [ ] Trocar de idioma no painel de aparência com a página do diário aberta — a data no alto da folha muda **na hora**, sem reabrir.
- [ ] Trocar para inglês e conferir que a coluna de rótulos do painel acomoda "Handwriting" sem pintar por cima do controle.
- [ ] Fechar e reabrir — o idioma escolhido volta, e a tela da senha já está nele.
- [ ] Abrir a busca em espanhol — calendário com meses e dias da semana em espanhol, datas dos resultados em espanhol.
- [ ] Errar a senha em cada idioma — a mensagem sai traduzida.
