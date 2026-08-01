# Menu de aparência — plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Um segundo pergaminho, na borda direita, onde se escolhe a luz (claro
ou noturno), a mão, o tamanho da letra, a cor da caneta e a cor do papel.

**Architecture:** A paleta inteira passa a ser derivada de duas cores escolhidas
— o papel e a caneta — por um módulo Python puro (`theme.py`), guardada pelo
`Preferences` no `preferences.json` que já existe, e servida ao QML por um
`Theme.qml` que deixa de ter constantes e vira vocabulário. O shader do
pergaminho ganha dois uniforms para receber a cor do papel.

**Tech Stack:** Python 3.14, PySide6 (Qt 6), QML/Qt Quick, pytest, `colorsys`
(biblioteca padrão), `pyside6-qsb` para compilar o shader.

**Spec:** `docs/superpowers/specs/2026-08-01-menu-de-aparencia-design.md`

## Global Constraints

- **Comentários e docstrings em inglês; texto de interface em português.** É o
  que o repositório inteiro já faz.
- **Nada de diálogo de erro por preferência corrompida.** Um
  `preferences.json` ilegível cai no padrão em silêncio: o arquivo vale muito
  menos que o diário ao lado dele.
- **Nenhuma tela ganha botão de OK.** Toda escolha aplica ao vivo.
- **O `preferences.json` continua em texto puro**, fora do `diary.enc`: não
  guarda nada do que se escreveu.
- **`ruff check` e `ruff format --check` limpos** antes de cada commit
  (`uv run ruff check src tests`).
- **A suíte inteira passa** ao fim de cada tarefa: `uv run pytest -q`.
- **Nomes exatos que atravessam tarefas:** modos são `"light"` e `"night"`;
  as mãos são `"tangerine"`, `"fell"`, `"garamond"`, `"caveat"`; as chaves de
  cor no JSON são `"paper"` e `"pen"`.
- **Toda cor é string hexadecimal** `#rrggbb` ou `#aarrggbb` — nunca `QColor`,
  nunca tupla, em nenhuma fronteira entre módulos.

---

### Task 1: `theme.py` — a paleta derivada

O coração de tudo: as quinze constantes do `Theme.qml` viram função de três
argumentos. As fórmulas já estão calibradas contra as constantes atuais e erram
no máximo 2 pontos de RGB, então o teste-âncora vale com tolerância 3.

**Files:**
- Create: `src/diario/theme.py`
- Create: `tests/test_theme.py`

**Interfaces:**
- Consumes: nada. É o módulo mais de baixo do projeto.
- Produces:
  - `LIGHT: str = "light"`, `NIGHT: str = "night"`, `MODES: tuple[str, str]`
  - `palette(mode: str, paper: str, pen: str) -> dict[str, str]` — as chaves
    são exatamente os nomes que o `Theme.qml` já usa: `paper`, `ink`,
    `inkMuted`, `inkFaint`, `rollLine`, `roll`, `gold`, `selection`,
    `handwriting`, `desk`, `deskTint`, `fieldFill`, `castShadow`, `scrim`,
    `danger`.

- [ ] **Step 1: Write the failing test**

Create `tests/test_theme.py`:

```python
"""The palette derivation, checked against the constants it replaces."""

import pytest

from diario.theme import LIGHT, NIGHT, palette

# Theme.qml as it stood before this feature. The derivation has to reproduce
# it: this is what stops a new theme from quietly changing the diary people
# already have.
TODAY = {
    "paper": "#d8c192",
    "ink": "#3a2418",
    "inkMuted": "#5e4726",
    "inkFaint": "#803a2418",
    "rollLine": "#663a2418",
    "roll": "#c2a163",
    "gold": "#c9a96b",
    "selection": "#805e4726",
    "handwriting": "#000000",
    "desk": "#241a10",
    "scrim": "#000000",
    "danger": "#7a1f1f",
    "fieldFill": "#30ffffff",
    "castShadow": "#33000000",
}

TOLERANCE = 3  # RGB points; the worst formula (roll) is off by 2


def channels(color):
    digits = color.lstrip("#")
    if len(digits) == 8:
        digits = digits[2:]
    return [int(digits[i : i + 2], 16) for i in (0, 2, 4)]


def gap(first, second):
    return max(abs(a - b) for a, b in zip(channels(first), channels(second)))


@pytest.mark.parametrize("key,expected", sorted(TODAY.items()))
def test_the_default_light_palette_reproduces_todays_theme(key, expected):
    got = palette(LIGHT, "#d8c192", "#000000")[key]
    assert gap(got, expected) <= TOLERANCE, f"{key}: {got} vs {expected}"


def test_alpha_is_kept_on_the_colours_that_carry_it():
    light = palette(LIGHT, "#d8c192", "#000000")
    assert light["inkFaint"].startswith("#80")
    assert light["rollLine"].startswith("#66")
    assert light["selection"].startswith("#80")


def test_night_turns_the_furniture_light_against_a_dark_sheet():
    night = palette(NIGHT, "#141414", "#f0e6d2")
    assert channels(night["ink"])[0] > channels(night["paper"])[0] + 100


def test_the_pen_is_never_derived():
    """The letter is a choice, not a consequence of the paper."""
    for pen in ("#000000", "#1f2a44", "#f0e6d2"):
        assert palette(LIGHT, "#d8c192", pen)["handwriting"] == pen


def test_a_reddish_paper_does_not_wrap_the_hue_into_green():
    """The furniture is the paper shifted -19 degrees; near 0 that crosses zero."""
    ink = palette(LIGHT, "#e8c9c4", "#000000")["ink"]
    red, green, blue = channels(ink)
    assert red >= green and blue >= green
```

- [ ] **Step 2: Run it and watch it fail**

Run: `uv run pytest tests/test_theme.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'diario.theme'`

- [ ] **Step 3: Write `src/diario/theme.py`**

```python
"""The scroll's palette, derived from the two colours a person chooses.

`Theme.qml` used to be fifteen hand-written constants, and they were never
independent: the printed furniture -- rules, rods, the gold on the borders --
is the paper seen through varying amounts of ink. Deriving them is what makes
"black paper" a choice instead of a second palette to keep in sync, and it is
why night mode needs no colours of its own.

Two things are chosen, not one. `ink` and `handwriting` were always different
colours: the letter is pure black (the parchment shader warms it), while the
scroll's printed furniture is sepia. So the pen is chosen and the furniture is
derived from the paper -- dark on a light sheet, light on a dark one.

Nothing here imports Qt: the arithmetic is testable without a QApplication.
"""

from __future__ import annotations

import colorsys
from typing import Final

LIGHT: Final = "light"
NIGHT: Final = "night"
MODES: Final = (LIGHT, NIGHT)

Rgb = tuple[float, float, float]

# Not derived from anything, and deliberately: the desk is furniture of the
# room rather than of the scroll, and danger and absence do not follow taste.
DESK: Final = {LIGHT: "#241a10", NIGHT: "#0a0705"}

# The veil over the wave, with its opacity baked into the alpha channel so
# that `palette()` returns colours and nothing else.
DESK_TINT: Final = {LIGHT: "#591a1206", NIGHT: "#bf0a0a0a"}


def _to_rgb(color: str) -> Rgb:
    """The rgb of `#rrggbb` or `#aarrggbb`, each channel in 0..1."""

    digits = color.lstrip("#")
    if len(digits) == 8:
        digits = digits[2:]

    red, green, blue = (int(digits[i : i + 2], 16) / 255 for i in (0, 2, 4))

    return red, green, blue


def _to_hex(rgb: Rgb, alpha: str = "") -> str:
    body = "".join(f"{round(min(1.0, max(0.0, c)) * 255):02x}" for c in rgb)

    return f"#{alpha}{body}"


def _shift(rgb: Rgb, *, value: float, hue: float = 0.0, sat: float = 1.0) -> Rgb:
    """`rgb` turned `hue` degrees, rescaled in saturation, set to `value`.

    In HSV because that is what makes "darker, same colour" one multiplication
    instead of three that drift apart.
    """

    old_hue, old_sat, _ = colorsys.rgb_to_hsv(*rgb)

    return colorsys.hsv_to_rgb(
        (old_hue + hue / 360) % 1.0, min(1.0, old_sat * sat), value
    )


def _mix(start: float, end: float, amount: float) -> float:
    return start + (end - start) * amount


def palette(mode: str, paper: str, pen: str) -> dict[str, str]:
    """Every colour the scroll is drawn in, from the paper, the pen and the mode.

    The constants below were calibrated against the Theme.qml this replaces:
    at the light defaults they reproduce it within 2 RGB points.
    """

    sheet = _to_rgb(paper)
    _, _, value = colorsys.rgb_to_hsv(*sheet)

    if mode == NIGHT:
        # Away from the paper, towards white: on a dark sheet the printed
        # furniture has to be the light thing. Saturation is damped so that a
        # warm dark paper does not come back as a shouting orange.
        ink = _shift(sheet, sat=0.55, value=_mix(value, 1.0, 0.88))
    else:
        ink = _shift(sheet, hue=-19, sat=1.81, value=value * 0.268)

    _, _, ink_value = colorsys.rgb_to_hsv(*ink)

    # Turned back towards the paper's hue rather than mixed with it: mixing two
    # hues takes the long way round the wheel whenever one of them crosses zero.
    muted = _shift(
        ink,
        hue=14.25 if mode == LIGHT else 0.0,
        value=_mix(ink_value, value, 0.229),
    )

    return {
        "paper": _to_hex(sheet),
        "handwriting": _to_hex(_to_rgb(pen)),
        "ink": _to_hex(ink),
        "inkMuted": _to_hex(muted),
        "inkFaint": _to_hex(ink, alpha="80"),
        "rollLine": _to_hex(ink, alpha="66"),
        # The rods are the same sheet, wound: the paper carried a seventh of
        # the way towards the ink, and a little more saturated for the coil.
        "roll": _to_hex(_shift(sheet, sat=1.51, value=_mix(value, ink_value, 0.139))),
        "gold": _to_hex(_shift(sheet, sat=1.44, value=_mix(value, ink_value, 0.095))),
        "selection": _to_hex(muted, alpha="80"),
        "desk": DESK[mode],
        "deskTint": DESK_TINT[mode],
        "fieldFill": "#30ffffff",
        "castShadow": "#33000000",
        "scrim": "#000000",
        "danger": "#7a1f1f",
    }
```

- [ ] **Step 4: Run the tests and watch them pass**

Run: `uv run pytest tests/test_theme.py -q`
Expected: PASS (18 tests — 14 do `parametrize` mais 4)

- [ ] **Step 5: Lint and commit**

```bash
uv run ruff check src/diario/theme.py tests/test_theme.py
uv run ruff format src/diario/theme.py tests/test_theme.py
git add src/diario/theme.py tests/test_theme.py
git commit -m "feat: derive the whole palette from the paper and the pen"
```

---

### Task 2: `theme.py` — os tamanhos, as mãos e os poços de cor

O resto do módulo puro: a conversão entre o número do menu e o número do disco,
a tabela das mãos com as escalas já medidas, os poços de cor e o parser de
hexadecimal. As constantes de tamanho **mudam de casa**: saem do
`preferences.py` e passam a morar aqui, porque a conversão precisa delas e
`preferences` vai importar `theme` (nunca o contrário).

**Files:**
- Modify: `src/diario/theme.py`
- Modify: `tests/test_theme.py`
- Modify: `src/diario/preferences.py:23-36` (as constantes saem; o módulo passa a
  reexportá-las para não quebrar quem as importa de lá)

**Interfaces:**
- Consumes: `LIGHT`, `NIGHT` da Task 1.
- Produces:
  - `DEFAULT_FONT_SIZE = 38`, `MIN_FONT_SIZE = 16`, `MAX_FONT_SIZE = 72`,
    `FONT_SIZE_STEP = 2`, `clamp_font_size(size: int) -> int`
  - `MIN_APPARENT_SIZE = 6`, `MAX_APPARENT_SIZE = 27`
  - `stored_to_apparent(size: int) -> int`, `apparent_to_stored(size: int) -> int`
  - `HANDS: tuple[Hand, ...]` com `Hand` = `TypedDict{id, name, family, file, scale}`
  - `DEFAULT_HAND = "tangerine"`, `hand_by_id(hand_id: str) -> Hand`
  - `SWATCHES: dict[str, dict[str, tuple[str, ...]]]` — `SWATCHES[mode]["pen"|"paper"]`
  - `defaults_for(mode: str) -> dict[str, str]` — `{"paper": ..., "pen": ...}`
  - `parse_color(text: str) -> str | None`

- [ ] **Step 1: Write the failing tests**

**Atenção ao lint:** `ruff` roda com `I` (isort) e `E402` ligados, então os nomes
novos entram **no import que já existe no topo** de `tests/test_theme.py` — um
segundo bloco de import no meio do arquivo reprova. O import passa a ser:

```python
from diario.theme import (
    DEFAULT_HAND,
    HANDS,
    LIGHT,
    MAX_APPARENT_SIZE,
    MAX_FONT_SIZE,
    MIN_APPARENT_SIZE,
    MIN_FONT_SIZE,
    NIGHT,
    SWATCHES,
    apparent_to_stored,
    defaults_for,
    hand_by_id,
    palette,
    parse_color,
    stored_to_apparent,
)
```

E os testes abaixo vão para o fim do arquivo:

```python
def test_todays_default_size_is_exact_in_both_directions():
    """38 stored is 14 in the menu, and 14 typed is 38 again."""
    assert stored_to_apparent(38) == 14
    assert apparent_to_stored(14) == 38


@pytest.mark.parametrize("apparent", range(MIN_APPARENT_SIZE, MAX_APPARENT_SIZE + 1))
def test_the_menu_scale_round_trips(apparent):
    assert stored_to_apparent(apparent_to_stored(apparent)) == apparent


def test_the_menu_scale_is_monotonic():
    sizes = [stored_to_apparent(s) for s in range(MIN_FONT_SIZE, MAX_FONT_SIZE + 1)]
    assert sizes == sorted(sizes)
    assert sizes[0] == MIN_APPARENT_SIZE
    assert sizes[-1] == MAX_APPARENT_SIZE


@pytest.mark.parametrize("apparent,expected", [(0, MIN_FONT_SIZE), (999, MAX_FONT_SIZE)])
def test_a_size_out_of_range_is_clamped(apparent, expected):
    assert apparent_to_stored(apparent) == expected


def test_tangerine_is_the_ruler_the_other_hands_are_measured_against():
    assert hand_by_id(DEFAULT_HAND)["scale"] == 1.0
    assert all(0.4 <= hand["scale"] <= 1.0 for hand in HANDS)


def test_an_unknown_hand_falls_back_to_the_default():
    assert hand_by_id("no-such-hand")["id"] == DEFAULT_HAND


@pytest.mark.parametrize(
    "text,expected",
    [
        ("#d8c192", "#d8c192"),
        ("#D8C192", "#d8c192"),
        ("d8c192", "#d8c192"),
        ("  #d8c192  ", "#d8c192"),
        ("#d8c19", None),
        ("#d8c1922", None),
        ("#gggggg", None),
        ("", None),
        ("azul", None),
    ],
)
def test_parse_color(text, expected):
    assert parse_color(text) == expected


def test_every_mode_offers_its_defaults_as_the_first_swatch():
    for mode, wells in SWATCHES.items():
        defaults = defaults_for(mode)
        assert wells["pen"][0] == defaults["pen"]
        assert wells["paper"][0] == defaults["paper"]


def test_the_light_defaults_are_todays_diary():
    assert defaults_for(LIGHT) == {"paper": "#d8c192", "pen": "#000000"}
```

- [ ] **Step 2: Run them and watch them fail**

Run: `uv run pytest tests/test_theme.py -q`
Expected: FAIL — `ImportError: cannot import name 'DEFAULT_HAND' from 'diario.theme'`

- [ ] **Step 3: Append to `src/diario/theme.py`**

```python
DEFAULT_FONT_SIZE: Final = 38
MIN_FONT_SIZE: Final = 16
MAX_FONT_SIZE: Final = 72
FONT_SIZE_STEP: Final = 2

# What the menu shows over what the disk keeps. Calibrated by measurement:
# Tangerine bold has an x-height of 0.2559 of its pixel size, the interface
# font 0.5359, and a point is 4/3 of a pixel at 96 DPI -- which puts the ratio
# at 0.358. 14/38 sits within 3% of that *and* makes today's default exact in
# both directions, which no round decimal does.
APPARENT_PER_STORED: Final = 14 / 38

MIN_APPARENT_SIZE: Final = round(MIN_FONT_SIZE * APPARENT_PER_STORED)  # 6
MAX_APPARENT_SIZE: Final = round(MAX_FONT_SIZE * APPARENT_PER_STORED)  # 27


def clamp_font_size(size: int) -> int:
    """Return `size` pulled back inside the range the UI offers."""

    return max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, size))


def stored_to_apparent(size: int) -> int:
    """The number the menu shows for a size the disk keeps."""

    return round(clamp_font_size(size) * APPARENT_PER_STORED)


def apparent_to_stored(size: int) -> int:
    """The size to keep for a number someone typed in the menu."""

    return clamp_font_size(round(size / APPARENT_PER_STORED))


class Hand(TypedDict):
    id: str
    name: str
    family: str
    file: str
    scale: float


# The scales are measured, not guessed: each is the ratio between Tangerine's
# x-height and the hand's own, in bold at the same pixel size. It is what makes
# the four render at the same apparent size, so changing hands does not make
# the page jump. Note the family Qt reports for IM Fell: FELL in capitals.
HANDS: Final[tuple[Hand, ...]] = (
    {
        "id": "tangerine",
        "name": "Tangerine",
        "family": "Tangerine",
        "file": "Tangerine-Bold.ttf",
        "scale": 1.0,
    },
    {
        "id": "fell",
        "name": "IM Fell English",
        "family": "IM FELL English",
        "file": "IMFeENrm28P.ttf",
        "scale": 0.546,
    },
    {
        "id": "garamond",
        "name": "EB Garamond",
        "family": "EB Garamond",
        "file": "EBGaramond[wght].ttf",
        "scale": 0.640,
    },
    {
        "id": "caveat",
        "name": "Caveat",
        "family": "Caveat",
        "file": "Caveat[wght].ttf",
        "scale": 0.640,
    },
)

DEFAULT_HAND: Final = "tangerine"

# Tangerine ships a regular face too; it is loaded but never named, because
# `Theme.handwritingFont` asks for bold.
EXTRA_FONT_FILES: Final = ("Tangerine-Regular.ttf",)


def hand_by_id(hand_id: str) -> Hand:
    """The hand with this id, or the default -- a hand that left the project
    must not take the diary's lettering down with it."""

    for hand in HANDS:
        if hand["id"] == hand_id:
            return hand

    return HANDS[0]


# Five wells each. The first of every row is that mode's default, which is what
# makes a swatch the way back from any colour someone regrets.
SWATCHES: Final = {
    LIGHT: {
        "pen": ("#000000", "#3a2418", "#1f2a44", "#6b2a1f", "#2f3d22"),
        "paper": ("#d8c192", "#e8ddc4", "#cbb488", "#dcc3b0", "#c8cbb0"),
    },
    NIGHT: {
        "pen": ("#f0e6d2", "#ffffff", "#e8c07a", "#cfe0f0", "#c9c9c9"),
        "paper": ("#141414", "#101823", "#1e1e1e", "#241a10", "#0a0a0a"),
    },
}


def defaults_for(mode: str) -> dict[str, str]:
    """The paper and pen a mode starts from."""

    wells = SWATCHES.get(mode, SWATCHES[LIGHT])

    return {"paper": wells["paper"][0], "pen": wells["pen"][0]}


def parse_color(text: str) -> str | None:
    """`#rrggbb` from what someone typed, or None if it is not one yet.

    Deliberately strict about length: half a colour is what a field looks like
    mid-keystroke, and repainting the page on every letter would make the diary
    flicker while someone types.
    """

    digits = text.strip().lstrip("#").lower()
    if len(digits) != 6 or any(c not in "0123456789abcdef" for c in digits):
        return None

    return f"#{digits}"
```

E acrescente `TypedDict` ao import do topo do arquivo:

```python
from typing import Final, TypedDict
```

- [ ] **Step 4: Point `preferences.py` at the new home**

Em `src/diario/preferences.py`, apague as constantes e `clamp_font_size`
(linhas 23–36) e importe-as:

```python
from diario.theme import (
    DEFAULT_FONT_SIZE,
    FONT_SIZE_STEP,
    MAX_FONT_SIZE,
    MIN_FONT_SIZE,
    clamp_font_size,
)
```

Os nomes continuam importáveis de `diario.preferences`, que é de onde
`tests/test_preferences.py` já os pega — nenhum teste existente muda.

- [ ] **Step 5: Run the whole suite**

Run: `uv run pytest -q`
Expected: PASS, e os testes de `test_preferences.py` continuam passando sem ter
sido tocados.

- [ ] **Step 6: Lint and commit**

```bash
uv run ruff check src tests && uv run ruff format src tests
git add src/diario/theme.py src/diario/preferences.py tests/test_theme.py
git commit -m "feat: add the hands, the size scale and the colour wells"
```

---

### Task 3: as três mãos novas

Baixar as fontes, registrar a procedência como o projeto já faz com as imagens,
e fazer o `main.py` carregar a lista do `theme.py` em vez de uma cópia sua.

**Files:**
- Create: `src/diario/assets/IMFeENrm28P.ttf`
- Create: `src/diario/assets/EBGaramond[wght].ttf`
- Create: `src/diario/assets/Caveat[wght].ttf`
- Modify: `src/diario/assets/ART_SOURCES.md`
- Modify: `src/diario/main.py:26` (`FONT_FILES`) e `main.py:46-51` (`_load_fonts`)
- Create: `tests/test_hands.py`

**Interfaces:**
- Consumes: `HANDS`, `EXTRA_FONT_FILES` da Task 2.
- Produces: `diario.main._load_fonts()` passa a registrar todas as mãos.

- [ ] **Step 1: Baixar as três fontes**

```bash
cd src/diario/assets
curl -sSL -o "IMFeENrm28P.ttf" \
  "https://raw.githubusercontent.com/google/fonts/main/ofl/imfellenglish/IMFeENrm28P.ttf"
curl -sSL -o "EBGaramond[wght].ttf" \
  "https://raw.githubusercontent.com/google/fonts/main/ofl/ebgaramond/EBGaramond%5Bwght%5D.ttf"
curl -sSL -o "Caveat[wght].ttf" \
  "https://raw.githubusercontent.com/google/fonts/main/ofl/caveat/Caveat%5Bwght%5D.ttf"
ls -la
```

Expected: 195 KB, 851 KB e 404 KB. Os nomes com colchetes são os do upstream
(fontes variáveis) e têm que ser preservados — `theme.HANDS` os cita
literalmente.

- [ ] **Step 2: Write the failing test**

Create `tests/test_hands.py`:

```python
"""The bundled hands: they have to load, and to look the same size."""

import pytest
from PySide6.QtGui import QFont, QFontDatabase, QFontMetricsF

from diario.main import _load_fonts
from diario.theme import DEFAULT_HAND, HANDS, hand_by_id

REFERENCE_SIZE = 38  # the stored default


@pytest.fixture(scope="module", autouse=True)
def fonts(qapp):
    _load_fonts()


@pytest.mark.parametrize("hand", HANDS, ids=lambda hand: hand["id"])
def test_every_hand_actually_loads(hand):
    assert hand["family"] in QFontDatabase.families(), (
        f"{hand['file']} did not register as {hand['family']!r}"
    )


def x_height(hand):
    font = QFont(hand["family"])
    font.setBold(True)
    font.setPixelSize(round(REFERENCE_SIZE * hand["scale"]))

    return QFontMetricsF(font).xHeight()


@pytest.mark.parametrize("hand", HANDS, ids=lambda hand: hand["id"])
def test_the_hands_render_at_the_same_apparent_size(hand):
    """The scale is what stops the page from jumping when the hand changes."""
    ruler = x_height(hand_by_id(DEFAULT_HAND))
    assert abs(x_height(hand) - ruler) <= 0.6
```

- [ ] **Step 3: Run it and watch it fail**

Run: `uv run pytest tests/test_hands.py -q`
Expected: FAIL — as três famílias novas não estão em `QFontDatabase.families()`,
porque `_load_fonts` ainda carrega só a Tangerine.

- [ ] **Step 4: Fazer o `main.py` carregar as mãos**

Em `src/diario/main.py`, apague `FONT_FILES` e troque `_load_fonts`:

```python
from diario.theme import EXTRA_FONT_FILES, HANDS


def _load_fonts() -> None:
    """Register every hand the diary can be written in.

    The list lives in `theme.py`, next to the scale each hand is measured at:
    a font file named in two places is a font file that will disagree with
    itself one day.
    """

    files = [hand["file"] for hand in HANDS] + list(EXTRA_FONT_FILES)
    for font_file in files:
        if QFontDatabase.addApplicationFont(str(ASSETS_DIR / font_file)) == -1:
            print(f"could not load the font {font_file}", file=sys.stderr)
```

- [ ] **Step 5: Run the test and watch it pass**

Run: `uv run pytest tests/test_hands.py -q`
Expected: PASS (8 testes)

- [ ] **Step 6: Registrar a procedência**

Acrescente ao fim de `src/diario/assets/ART_SOURCES.md`:

```markdown
## Fontes

| Arquivo | Família | Origem | Licença |
|---|---|---|---|
| `Tangerine-Regular.ttf`, `Tangerine-Bold.ttf` | Tangerine | Google Fonts (`ofl/tangerine`) | SIL OFL 1.1 |
| `IMFeENrm28P.ttf` | IM FELL English | Google Fonts (`ofl/imfellenglish`) | SIL OFL 1.1 |
| `EBGaramond[wght].ttf` | EB Garamond | Google Fonts (`ofl/ebgaramond`) | SIL OFL 1.1 |
| `Caveat[wght].ttf` | Caveat | Google Fonts (`ofl/caveat`) | SIL OFL 1.1 |

As três últimas foram baixadas de `raw.githubusercontent.com/google/fonts/main`.
Os arquivos com colchetes no nome são fontes variáveis, e o nome é o do upstream.
O texto da licença está em `OFL.txt`, e vale para todas.
```

- [ ] **Step 7: Run everything, lint and commit**

```bash
uv run pytest -q
uv run ruff check src tests && uv run ruff format src tests
git add src/diario/assets src/diario/main.py tests/test_hands.py
git commit -m "feat: bundle the three hands the diary can also be written in"
```

---

### Task 4: `Preferences` guarda a aparência

O `preferences.json` ganha chaves e a leitura passa a ser por chave. É a única
tarefa que toca no arquivo em disco, e a que decide o que o QML enxerga.

**Files:**
- Modify: `src/diario/preferences.py` (o corpo inteiro da classe)
- Modify: `tests/test_preferences.py` (um teste existente muda, ver Step 1)

**Interfaces:**
- Consumes: tudo o que as Tasks 1 e 2 produzem.
- Produces, em `Preferences` (todas com o `Signal` de mesmo nome + `Changed`):
  - `mode: str`, `hand: str`, `paperColor: str`, `penColor: str` — leitura e escrita
  - `fontSize: int` — como hoje
  - `apparentFontSize: int` — leitura e escrita, convertendo
  - `palette: dict` (`paletteChanged`), `swatches: dict`, `handFamily: str`,
    `handPixelSize: int`
  - `hands: list` (constante) — `[{"id", "name", "family"}, ...]`
  - `minApparentSize: int`, `maxApparentSize: int` (constantes)

- [ ] **Step 1: Adaptar o teste que congelava o formato do arquivo**

`tests/test_preferences.py:29` afirma que o arquivo é *exatamente*
`{"fontSize": 44}`. Agora ele guarda mais coisas. Troque o teste por:

```python
def test_font_size_is_written_in_the_clear(prefs_file, qapp):
    Preferences(path=prefs_file).fontSize = 44
    assert json.loads(prefs_file.read_text(encoding="utf-8"))["fontSize"] == 44
```

- [ ] **Step 2: Write the failing tests**

Acrescente a `tests/test_preferences.py`:

```python
from diario.theme import LIGHT, NIGHT, defaults_for


def test_the_appearance_survives_a_restart(prefs_file, qapp):
    first = Preferences(path=prefs_file)
    first.mode = NIGHT
    first.hand = "garamond"
    first.paperColor = "#101823"

    again = Preferences(path=prefs_file)
    assert (again.mode, again.hand, again.paperColor) == (NIGHT, "garamond", "#101823")


def test_each_mode_keeps_its_own_pair(prefs_file, qapp):
    """Coming back to daylight gives back the paper left there."""
    prefs = Preferences(path=prefs_file)
    prefs.paperColor = "#c8cbb0"
    prefs.mode = NIGHT
    assert prefs.paperColor == defaults_for(NIGHT)["paper"]

    prefs.paperColor = "#101823"
    prefs.mode = LIGHT
    assert prefs.paperColor == "#c8cbb0"


def test_the_palette_follows_the_paper(prefs_file, qapp):
    prefs = Preferences(path=prefs_file)
    before = prefs.palette["roll"]
    prefs.paperColor = "#c8cbb0"
    assert prefs.palette["roll"] != before
    assert prefs.palette["paper"] == "#c8cbb0"


def test_an_old_file_with_only_a_font_size_still_loads(prefs_file, qapp):
    prefs_file.write_text('{"fontSize": 44}', encoding="utf-8")
    prefs = Preferences(path=prefs_file)
    assert prefs.fontSize == 44
    assert prefs.mode == LIGHT
    assert prefs.paperColor == defaults_for(LIGHT)["paper"]


def test_one_damaged_key_does_not_take_the_others_down(prefs_file, qapp):
    prefs_file.write_text(
        '{"fontSize": 44, "hand": 12, "mode": "roxo",'
        ' "light": {"paper": "azul", "pen": "#1f2a44"}}',
        encoding="utf-8",
    )
    prefs = Preferences(path=prefs_file)

    assert prefs.fontSize == 44                              # a boa sobrevive
    assert prefs.hand == "tangerine"                         # a ruim cai no padrão
    assert prefs.mode == LIGHT
    assert prefs.paperColor == defaults_for(LIGHT)["paper"]
    assert prefs.penColor == "#1f2a44"                       # e a boa ao lado dela


def test_half_a_colour_is_not_a_colour(prefs_file, qapp):
    """A field mid-keystroke must not repaint the page letter by letter."""
    prefs = Preferences(path=prefs_file)
    before = prefs.penColor
    prefs.penColor = "#2f3d2"
    assert prefs.penColor == before

    prefs.penColor = "#2f3d22"
    assert prefs.penColor == "#2f3d22"


def test_the_apparent_size_writes_through_to_the_stored_one(prefs_file, qapp):
    prefs = Preferences(path=prefs_file)
    prefs.apparentFontSize = 20
    assert prefs.apparentFontSize == 20
    assert prefs.fontSize == 54


def test_the_hand_scales_the_rendered_size(prefs_file, qapp):
    prefs = Preferences(path=prefs_file)
    prefs.fontSize = 38
    assert prefs.handPixelSize == 38     # tangerine is the ruler
    prefs.hand = "fell"
    assert prefs.handPixelSize == 21     # round(38 * 0.546)
    assert prefs.handFamily == "IM FELL English"
```

- [ ] **Step 3: Run them and watch them fail**

Run: `uv run pytest tests/test_preferences.py -q`
Expected: FAIL — `AttributeError: 'PySide6.QtCore.Property' object has no attribute` /
`Preferences` não tem `mode`.

- [ ] **Step 4: Reescrever `Preferences`**

Troque o corpo de `src/diario/preferences.py` a partir do `@QmlElement` por:

```python
@QmlElement
@QmlSingleton
class Preferences(QObject):
    """Interface preferences, read key by key.

    A damaged value falls back to its own default without taking the rest of
    the file with it: the diary is worth more than the file beside it, and a
    colour someone's disk corrupted must not cost them their font size.
    """

    _qml_instance: Preferences | None = None

    fontSizeChanged = Signal()
    modeChanged = Signal()
    handChanged = Signal()
    colorsChanged = Signal()

    def __init__(
        self, path: Path | None = None, *, parent: QObject | None = None
    ) -> None:
        super().__init__(parent)
        self._path = Path(path) if path is not None else default_preferences_file()

        stored = self._stored()
        self._font_size = _clamped_size(stored.get("fontSize"))
        self._mode = stored.get("mode") if stored.get("mode") in theme.MODES else theme.LIGHT
        self._hand = theme.hand_by_id(_as_text(stored.get("hand")))["id"]
        self._colors = {mode: self._stored_pair(stored, mode) for mode in theme.MODES}

    @staticmethod
    def create(_engine) -> Preferences:
        """Hands QML the preferences `main()` or a test configured."""
        return provided(Preferences)

    # ------------------------------------------------------------ the size
    @Property(int, notify=fontSizeChanged)
    def fontSize(self) -> int:
        return self._font_size

    @fontSize.setter
    def fontSize(self, value: int) -> None:
        value = theme.clamp_font_size(int(value))
        if value == self._font_size:
            return

        self._font_size = value
        self.fontSizeChanged.emit()
        self._save()

    @Property(int, notify=fontSizeChanged)
    def apparentFontSize(self) -> int:
        return theme.stored_to_apparent(self._font_size)

    @apparentFontSize.setter
    def apparentFontSize(self, value: int) -> None:
        self.fontSize = theme.apparent_to_stored(int(value))

    @Property(int, constant=True)
    def minApparentSize(self) -> int:
        return theme.MIN_APPARENT_SIZE

    @Property(int, constant=True)
    def maxApparentSize(self) -> int:
        return theme.MAX_APPARENT_SIZE

    @Property(int, constant=True)
    def fontSizeStep(self) -> int:
        return theme.FONT_SIZE_STEP

    @Property(int, constant=True)
    def minFontSize(self) -> int:
        return theme.MIN_FONT_SIZE

    @Property(int, constant=True)
    def maxFontSize(self) -> int:
        return theme.MAX_FONT_SIZE

    # ------------------------------------------------------------ the hand
    @Property(str, notify=handChanged)
    def hand(self) -> str:
        return self._hand

    @hand.setter
    def hand(self, value: str) -> None:
        chosen = theme.hand_by_id(_as_text(value))["id"]
        if chosen == self._hand:
            return

        self._hand = chosen
        self.handChanged.emit()
        self.fontSizeChanged.emit()  # handPixelSize moved with it
        self._save()

    @Property(str, notify=handChanged)
    def handFamily(self) -> str:
        return theme.hand_by_id(self._hand)["family"]

    @Property(int, notify=fontSizeChanged)
    def handPixelSize(self) -> int:
        """What the editor renders at: the stored size in this hand's units."""
        return round(self._font_size * theme.hand_by_id(self._hand)["scale"])

    @Property(list, constant=True)
    def hands(self) -> list[dict[str, str]]:
        return [
            {"id": hand["id"], "name": hand["name"], "family": hand["family"]}
            for hand in theme.HANDS
        ]

    # ---------------------------------------------------------- the colours
    @Property(str, notify=modeChanged)
    def mode(self) -> str:
        return self._mode

    @mode.setter
    def mode(self, value: str) -> None:
        if value not in theme.MODES or value == self._mode:
            return

        self._mode = value
        self.modeChanged.emit()
        self.colorsChanged.emit()
        self._save()

    @Property(str, notify=colorsChanged)
    def paperColor(self) -> str:
        return self._colors[self._mode]["paper"]

    @paperColor.setter
    def paperColor(self, value: str) -> None:
        self._set_color("paper", value)

    @Property(str, notify=colorsChanged)
    def penColor(self) -> str:
        return self._colors[self._mode]["pen"]

    @penColor.setter
    def penColor(self, value: str) -> None:
        self._set_color("pen", value)

    @Property("QVariantMap", notify=colorsChanged)
    def palette(self) -> dict[str, str]:
        pair = self._colors[self._mode]
        return theme.palette(self._mode, pair["paper"], pair["pen"])

    @Property("QVariantMap", notify=modeChanged)
    def swatches(self) -> dict[str, list[str]]:
        wells = theme.SWATCHES[self._mode]
        return {"pen": list(wells["pen"]), "paper": list(wells["paper"])}

    # ------------------------------------------------------------- internals
    def _set_color(self, slot: str, value: str) -> None:
        parsed = theme.parse_color(_as_text(value))
        if parsed is None or parsed == self._colors[self._mode][slot]:
            return

        self._colors[self._mode][slot] = parsed
        self.colorsChanged.emit()
        self._save()

    def _stored(self) -> dict:
        """Whatever the file holds, as a mapping -- empty if it holds nothing."""
        try:
            loaded = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

        return loaded if isinstance(loaded, dict) else {}

    @staticmethod
    def _stored_pair(stored: dict, mode: str) -> dict[str, str]:
        """This mode's paper and pen, each falling back on its own."""
        defaults = theme.defaults_for(mode)
        saved = stored.get(mode)
        if not isinstance(saved, dict):
            return defaults

        return {
            slot: theme.parse_color(_as_text(saved.get(slot))) or default
            for slot, default in defaults.items()
        }

    def _save(self) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(
                json.dumps(
                    {
                        "fontSize": self._font_size,
                        "mode": self._mode,
                        "hand": self._hand,
                        **self._colors,
                    }
                ),
                encoding="utf-8",
            )
        except OSError:
            pass  # an unwritable home must never block writing in the diary
```

E, no topo do módulo, ao lado dos imports existentes:

```python
from diario import theme


def _as_text(value: object) -> str:
    """A string from whatever the file held there -- numbers and nulls included."""
    return value if isinstance(value, str) else ""


def _clamped_size(value: object) -> int:
    try:
        return theme.clamp_font_size(int(value))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return theme.DEFAULT_FONT_SIZE
```

`parse_font_size` deixa de existir: `_stored` mais `_clamped_size` fazem o mesmo
trabalho por chave. Apague-a e confira que ninguém mais a importa:

```bash
grep -rn "parse_font_size" src tests
```

- [ ] **Step 5: Run the tests and watch them pass**

Run: `uv run pytest tests/test_preferences.py -q`
Expected: PASS

- [ ] **Step 6: Run everything, lint and commit**

```bash
uv run pytest -q
uv run ruff check src tests && uv run ruff format src tests
git add src/diario/preferences.py tests/test_preferences.py
git commit -m "feat: keep the mode, the hand and each mode's colours"
```

---

### Task 5: o shader recebe a cor do papel

Dois uniforms, na única ordem que o `ShaderEffect` permite, e um teste de pixel
— porque um `.qsb` desatualizado não quebra nada: ele só continua pintando bege
para sempre.

**Files:**
- Modify: `src/diario/shaders/parchment.frag:44-59`
- Modify: `src/diario/qml/parchment.frag.qsb` (regerado)
- Modify: `src/diario/qml/Parchment.qml:76-87`
- Create: `tests/test_parchment_qml.py`

**Interfaces:**
- Consumes: nada de Python. É QML e GLSL.
- Produces: `Parchment` ganha `paperColor` e `edgeColor` (`color`, com padrão
  `Theme.paper` e `Theme.ink`), lidas pelo shader.

- [ ] **Step 1: Write the failing test**

Create `tests/test_parchment_qml.py`:

```python
"""The parchment takes its colour from a property, not from the shader source."""

import tempfile
from pathlib import Path

import pytest
from PySide6.QtCore import QUrl
from PySide6.QtQml import QQmlApplicationEngine

from diario.diary_store import DiaryStore
from diario.main import QML_DIR
from diario.preferences import Preferences
from diario.qmlmodule import provide

# A sheet on its own, with no diary around it. It lives in the qml directory
# while the test runs: that is how `Parchment` and `Theme` resolve at all --
# they are found by directory, not by import path.
SHEET = """
import QtQuick

Window {
    width: 400; height: 400; visible: true
    Parchment { anchors.fill: parent; paperColor: "#2040c0" }
}
"""


@pytest.fixture
def probe_sheet():
    sheet = QML_DIR / "ProbeSheet.qml"
    sheet.write_text(SHEET, encoding="utf-8")
    yield sheet
    sheet.unlink()


def test_the_paper_is_painted_in_the_colour_it_is_given(probe_sheet, qapp):
    scratch = Path(tempfile.mkdtemp())
    provide(DiaryStore, DiaryStore(data_file=scratch / "diary.enc"))
    provide(Preferences, Preferences(path=scratch / "preferences.json"))

    engine = QQmlApplicationEngine()
    engine.load(QUrl.fromLocalFile(str(probe_sheet)))
    roots = engine.rootObjects()

    assert roots, "the probe sheet did not load -- does Parchment have paperColor?"

    grab = roots[0].grabWindow()
    middle = grab.pixelColor(grab.width() // 2, grab.height() // 2)

    assert middle.blue() > middle.red() + 40, (
        f"the sheet came out {middle.name()}: the shader is ignoring paperColor "
        f"-- is parchment.frag.qsb stale?"
    )
```

Este arranjo está verificado: antes da implementação o carregamento falha com
`Cannot assign to non-existent property "paperColor"`, que é exatamente a
mensagem que o primeiro `assert` reporta.

- [ ] **Step 2: Run it and watch it fail**

Run: `uv run pytest tests/test_parchment_qml.py -q`
Expected: FAIL — o pixel do meio sai bege (`#d8c192`), porque o shader ainda
tem a cor escrita dentro dele.

- [ ] **Step 3: Dar uniforms ao shader**

Em `src/diario/shaders/parchment.frag`, troque o bloco de uniforms e as duas
constantes:

```glsl
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    // Custom uniforms must follow qt_Matrix (offset 0) and qt_Opacity
    // (offset 64): the built-in vertex shader expects them exactly there.
    // Colours arrive premultiplied, which for opaque ones is the identity.
    vec4 paperColor;
    vec4 edgeColor;
};
```

e, dentro do `main()`, no lugar das duas linhas com os valores fixos:

```glsl
    vec3 paper = paperColor.rgb;
    vec3 ink = edgeColor.rgb;
```

- [ ] **Step 4: Recompilar o `.qsb`**

```bash
uv run pyside6-qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 \
    -o src/diario/qml/parchment.frag.qsb src/diario/shaders/parchment.frag
```

Expected: nenhuma saída (o `qsb` cala-se quando dá certo). Confira que o arquivo
mudou: `git status --short src/diario/qml/parchment.frag.qsb`

- [ ] **Step 5: Declarar as propriedades no `Parchment.qml`**

Duas vezes, e de propósito. **No `Item` raiz**, junto das outras propriedades
públicas (perto da linha 9), porque é o `Parchment` que quem usa enxerga:

```qml
    // The sheet's own colours. Public here rather than only on the shader
    // below: a caller tinting a scroll should not have to know there is one.
    property color paperColor: Theme.paper
    property color edgeColor: Theme.ink
```

E **dentro do `ShaderEffect`** (linha 76), onde os nomes têm que bater com os
membros do bloco de uniforms:

```qml
    ShaderEffect {
        id: paper

        // Named to match the uniform block members: that is how ShaderEffect
        // binds a QML property to a shader uniform.
        property color paperColor: root.paperColor
        property color edgeColor: root.edgeColor

        fragmentShader: "parchment.frag.qsb"
```

- [ ] **Step 6: Run the test and watch it pass**

Run: `uv run pytest tests/test_parchment_qml.py -q`
Expected: PASS

- [ ] **Step 7: Run everything and commit**

```bash
uv run pytest -q
git add src/diario/shaders src/diario/qml/parchment.frag.qsb \
        src/diario/qml/Parchment.qml tests/test_parchment_qml.py
git commit -m "feat: let the parchment take its colour from a property"
```

---

### Task 6: `Theme.qml` vira vocabulário

O arquivo deixa de ter constantes e passa a espelhar o `Preferences`. Nenhuma
tela precisa ser tocada — todas já leem `Theme` — exceto as duas linhas do
`DiaryPage` que consomem o tamanho e a do véu da mesa.

**Files:**
- Modify: `src/diario/qml/Theme.qml` (o arquivo inteiro)
- Modify: `src/diario/qml/DiaryPage.qml:16` e `:47-51`
- Modify: `tests/test_diary_page_qml.py` (um teste novo)

**Interfaces:**
- Consumes: `Preferences.palette`, `.handFamily`, `.handPixelSize` da Task 4.
- Produces: `Theme` com os mesmos nomes de sempre, agora vivos.

- [ ] **Step 1: Write the failing test**

Acrescente a `tests/test_diary_page_qml.py`:

```python
def test_the_page_follows_the_chosen_paper(tmp_path, ui):
    """Theme is a mirror of Preferences now, not a table of constants."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    prefs = Preferences(path=tmp_path / "preferences.json")
    root = ui.load(store, prefs)
    store.createPassword("segredo")
    _spin()

    parchment = _find(_find_page(root), _has_property("rollerSize"))
    before = parchment.property("paperColor")

    prefs.paperColor = "#c8cbb0"
    assert _until(lambda: parchment.property("paperColor") != before)
    assert parchment.property("paperColor").name() == "#c8cbb0"


def test_the_editor_renders_at_the_hands_own_size(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    prefs = Preferences(path=tmp_path / "preferences.json")
    root = ui.load(store, prefs)
    store.createPassword("segredo")
    _spin()

    editor = _find_editor(root)
    prefs.fontSize = 38
    prefs.hand = "fell"
    assert _until(lambda: editor.property("font").pixelSize() == 21)
    assert editor.property("font").family() == "IM FELL English"
```

- [ ] **Step 2: Run them and watch them fail**

Run: `uv run pytest tests/test_diary_page_qml.py -q -k "chosen_paper or hands_own"`
Expected: FAIL — a cor não muda e o `pixelSize` continua 38.

- [ ] **Step 3: Reescrever `Theme.qml`**

```qml
pragma Singleton

import QtQuick
import Diario

// The scroll's palette and lettering in one place. The colours are no longer
// written here: they are derived from the paper and the pen someone chose
// (see theme.py), and this file is the vocabulary the screens read them by.
QtObject {
    id: root

    readonly property string handFont: Preferences.handFamily

    readonly property color ink: Preferences.palette.ink
    readonly property color inkMuted: Preferences.palette.inkMuted
    readonly property color inkFaint: Preferences.palette.inkFaint
    readonly property color rollLine: Preferences.palette.rollLine
    readonly property color gold: Preferences.palette.gold
    readonly property color roll: Preferences.palette.roll
    readonly property color paper: Preferences.palette.paper
    readonly property color selection: Preferences.palette.selection
    readonly property color danger: Preferences.palette.danger
    readonly property color handwriting: Preferences.palette.handwriting

    readonly property color desk: Preferences.palette.desk
    readonly property color deskTint: Preferences.palette.deskTint
    readonly property color scrim: Preferences.palette.scrim
    readonly property color fieldFill: Preferences.palette.fieldFill
    readonly property color castShadow: Preferences.palette.castShadow

    // Interface lettering, in the system's font: not the diary's hand, and so
    // not scaled by it.
    readonly property int fieldSize: 18
    readonly property int toastSize: 14
    readonly property int noticeSize: 13
    readonly property int fineSize: 12

    // Written by hand, and therefore in the hand's own units. The numbers were
    // chosen for Tangerine; another hand at the same number would tower.
    readonly property real handScale: Preferences.handPixelSize
                                      / Math.max(1, Preferences.fontSize)
    readonly property int titleSize: Math.round(44 * root.handScale)
    readonly property int subtitleSize: Math.round(28 * root.handScale)
    readonly property int glyphSize: 42

    readonly property font titleFont: Qt.font({
        family: root.handFont, bold: true, pixelSize: root.titleSize
    })
    readonly property font subtitleFont: Qt.font({
        family: root.handFont, bold: true, pixelSize: root.subtitleSize
    })

    // The diary's own hand, at whatever size the reader has zoomed to.
    function handwritingFont(pixelSize: int): font {
        return Qt.font({
            family: root.handFont, bold: true, pixelSize: pixelSize
        })
    }
}
```

- [ ] **Step 4: Ajustar o `DiaryPage`**

Em `src/diario/qml/DiaryPage.qml`, linha 16:

```qml
    // Handwriting size: owned by Preferences so Ctrl+/Ctrl- outlives the
    // session. What arrives here is already in the chosen hand's units.
    readonly property int fontSize: Preferences.handPixelSize
```

E o véu da mesa (linhas 47-51) perde o número mágico, que agora vem no alfa:

```qml
    Rectangle {
        anchors.fill: parent
        color: Theme.deskTint
    }
```

- [ ] **Step 5: Run the tests and watch them pass**

Run: `uv run pytest tests/test_diary_page_qml.py -q`
Expected: PASS, inclusive os testes de zoom que já existiam — eles mexem em
`Preferences.fontSize` e leem `editor.font.pixelSize`, que continuam iguais
enquanto a mão for a Tangerine (escala 1.0).

- [ ] **Step 6: Ver com os próprios olhos**

```bash
uv run python -c "from diario.main import main; main()"
```

Expected: o diário abre exatamente como antes. Esta tarefa não deve mudar
**nada** na tela: é a mesma paleta, agora calculada.

- [ ] **Step 7: Run everything and commit**

```bash
uv run pytest -q
git add src/diario/qml/Theme.qml src/diario/qml/DiaryPage.qml tests/test_diary_page_qml.py
git commit -m "refactor: turn Theme into a mirror of the chosen palette"
```

---

### Task 7: `SizeStepper.qml`

O número na escala de quem lê, entre dois galões grandes o bastante para
acertar — a queixa que já tinha aparecido nas setas do calendário.

**Files:**
- Create: `src/diario/qml/SizeStepper.qml`

**Interfaces:**
- Consumes: `Theme`.
- Produces: `SizeStepper` com `value: int`, `minimum: int`, `maximum: int` e o
  sinal `picked(int size)`.

- [ ] **Step 1: Escrever o componente**

```qml
import QtQuick
import QtQuick.Controls.Basic

// A number with a hand's worth of target on either side. The number is the one
// people know from other programs; what the disk keeps is another (see
// theme.stored_to_apparent), and this component never learns the difference.
Item {
    id: root

    required property int value
    required property int minimum
    required property int maximum

    signal picked(int size)

    implicitWidth: row.implicitWidth
    implicitHeight: 40

    // Assigned rather than bound: typing in a TextField overwrites the binding
    // on `text`, and a broken binding is worse than an honest assignment.
    onValueChanged: field.text = root.value
    Component.onCompleted: field.text = root.value

    Row {
        id: row

        anchors.centerIn: parent
        spacing: 4

        Galley {
            glyph: "❮"
            description: "Diminuir a letra"
            enabled: root.value > root.minimum

            onActivated: root.picked(root.value - 1)
        }

        TextField {
            id: field

            anchors.verticalCenter: parent.verticalCenter
            width: 52
            horizontalAlignment: TextInput.AlignHCenter
            font.pixelSize: Theme.fieldSize
            color: Theme.ink
            inputMethodHints: Qt.ImhDigitsOnly
            validator: IntValidator { bottom: root.minimum; top: root.maximum }

            background: Rectangle {
                color: Theme.fieldFill
                border.color: Theme.inkFaint
                border.width: 1
                radius: 4
            }

            // `editingFinished` only fires on acceptable input, so a half-typed
            // number never reaches the page.
            onEditingFinished: root.picked(parseInt(field.text))

            // Whatever was left half-typed goes back to the truth on the way out.
            onActiveFocusChanged: if (!field.activeFocus) field.text = root.value
        }

        Galley {
            glyph: "❯"
            description: "Aumentar a letra"
            enabled: root.value < root.maximum

            onActivated: root.picked(root.value + 1)
        }
    }

    component Galley: Item {
        id: galley

        required property string glyph
        required property string description

        signal activated()

        implicitWidth: 36
        implicitHeight: 36

        Accessible.role: Accessible.Button
        Accessible.name: galley.description
        Accessible.onPressAction: if (galley.enabled) galley.activated()

        Text {
            anchors.centerIn: parent
            text: galley.glyph
            textFormat: Text.PlainText
            font.pixelSize: Theme.fieldSize
            color: Theme.ink
            opacity: !galley.enabled ? 0.25 : (hover.hovered ? 1 : 0.55)

            Accessible.ignored: true

            Behavior on opacity { NumberAnimation { duration: 120 } }
        }

        HoverHandler {
            id: hover

            enabled: galley.enabled
            cursorShape: Qt.PointingHandCursor
        }

        TapHandler {
            enabled: galley.enabled

            onTapped: galley.activated()
        }
    }
}
```

- [ ] **Step 2: Registrar no `qmldir`**

Confira como `src/diario/qml/qmldir` lista os componentes e acrescente
`SizeStepper` na mesma forma dos vizinhos:

```bash
cat src/diario/qml/qmldir
```

- [ ] **Step 3: Verificar que compila**

Run: `uv run pytest tests/test_diary_page_qml.py -q`
Expected: PASS — o componente ainda não é usado por ninguém, mas um erro de
sintaxe no diretório de QML aparece no carregamento.

- [ ] **Step 4: Commit**

```bash
git add src/diario/qml/SizeStepper.qml src/diario/qml/qmldir
git commit -m "feat: add the size stepper"
```

---

### Task 8: `SwatchRow.qml`

Os poços de cor e o campo hexadecimal. Usado duas vezes: a caneta e o papel.

**Files:**
- Create: `src/diario/qml/SwatchRow.qml`
- Modify: `src/diario/qml/qmldir`

**Interfaces:**
- Consumes: `Theme`.
- Produces: `SwatchRow` com `colors: var` (lista de strings), `current: string`
  e o sinal `picked(string color)`.

- [ ] **Step 1: Escrever o componente**

```qml
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic

// The wells, and a field for the person who wants an exact tone. The wells are
// discs rather than words on purpose: whatever someone does to the ink, they
// stay visible, and one of them is always the way back.
Column {
    id: root

    required property var colors
    required property string current

    signal picked(string color)

    spacing: 8

    Row {
        spacing: 10

        Repeater {
            model: root.colors

            Item {
                id: well

                required property string modelData

                readonly property bool chosen: well.modelData === root.current

                width: 26
                height: 26

                Accessible.role: Accessible.Button
                Accessible.name: "Cor " + well.modelData
                Accessible.onPressAction: root.picked(well.modelData)

                Rectangle {
                    anchors.fill: parent
                    radius: width / 2
                    color: well.modelData
                    border.color: Theme.ink
                    border.width: well.chosen ? 2 : 1
                    opacity: well.chosen || hover.hovered ? 1 : 0.75

                    Behavior on opacity { NumberAnimation { duration: 120 } }
                }

                HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
                TapHandler { onTapped: root.picked(well.modelData) }
            }
        }
    }

    TextField {
        id: field

        width: 110
        horizontalAlignment: TextInput.AlignHCenter
        font.pixelSize: Theme.noticeSize
        color: Theme.ink
        placeholderText: "#rrggbb"

        // Intermediate input is allowed while typing; `editingFinished` waits
        // for the whole colour, so the page does not flicker letter by letter.
        validator: RegularExpressionValidator {
            regularExpression: /#?[0-9A-Fa-f]{6}/
        }

        background: Rectangle {
            color: Theme.fieldFill
            border.color: Theme.inkFaint
            border.width: 1
            radius: 4
        }

        Accessible.name: "Cor exata, em hexadecimal"

        onEditingFinished: root.picked(
            field.text.startsWith("#") ? field.text.toLowerCase()
                                       : "#" + field.text.toLowerCase())
        onActiveFocusChanged: if (!field.activeFocus) field.text = root.current
    }

    onCurrentChanged: field.text = root.current
    Component.onCompleted: field.text = root.current
}
```

- [ ] **Step 2: Registrar no `qmldir` e verificar que compila**

Run: `uv run pytest tests/test_diary_page_qml.py -q`
Expected: PASS

- [ ] **Step 3: Commit**

```bash
git add src/diario/qml/SwatchRow.qml src/diario/qml/qmldir
git commit -m "feat: add the colour wells and the hex field"
```

---

### Task 9: `HandList.qml`

Cada mão escrita na própria mão: a amostra é o rótulo, e não há como escolher
errado sem ver.

**Files:**
- Create: `src/diario/qml/HandList.qml`
- Modify: `src/diario/qml/qmldir`

**Interfaces:**
- Consumes: `Preferences.hands` (Task 4), `Theme`.
- Produces: `HandList` com `current: string` (o id) e `picked(string handId)`.

- [ ] **Step 1: Escrever o componente**

```qml
pragma ComponentBehavior: Bound

import QtQuick
import Diario

// The hands, each name written in its own hand. Nobody should have to imagine
// what they are choosing.
Column {
    id: root

    required property string current

    signal picked(string handId)

    spacing: 4

    Repeater {
        model: Preferences.hands

        Text {
            id: sample

            required property var modelData

            readonly property bool chosen: sample.modelData.id === root.current

            text: sample.modelData.name
            textFormat: Text.PlainText
            font.family: sample.modelData.family
            font.bold: true
            font.pixelSize: Theme.fieldSize + 6
            color: Theme.ink
            opacity: sample.chosen ? 1 : (hover.hovered ? 0.8 : 0.5)

            Accessible.role: Accessible.RadioButton
            Accessible.name: sample.modelData.name
            Accessible.onPressAction: root.picked(sample.modelData.id)

            Behavior on opacity { NumberAnimation { duration: 120 } }

            HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
            TapHandler { onTapped: root.picked(sample.modelData.id) }

            Rectangle {
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.bottom
                height: 1
                color: Theme.ink
                opacity: sample.chosen ? 0.8 : 0
            }
        }
    }
}
```

- [ ] **Step 2: Registrar no `qmldir` e verificar que compila**

Run: `uv run pytest tests/test_diary_page_qml.py -q`
Expected: PASS

- [ ] **Step 3: Commit**

```bash
git add src/diario/qml/HandList.qml src/diario/qml/qmldir
git commit -m "feat: add the hand list, each name in its own hand"
```

---

### Task 10: `SettingsScroll.qml` e a fiação

O pergaminho da direita, as cinco linhas, o `Ctrl+Vírgula`, e a regra de que
abrir um painel fecha o outro. É a tarefa que junta tudo.

**Files:**
- Create: `tests/qmltree.py` (ajudantes movidos de `test_diary_page_qml.py`)
- Modify: `tests/conftest.py` (recebe a fixture `ui`)
- Modify: `tests/test_diary_page_qml.py` (passa a importar os ajudantes)
- Create: `src/diario/qml/SettingsScroll.qml`
- Modify: `src/diario/qml/qmldir`
- Modify: `src/diario/qml/DiaryPage.qml:229-243` e os `Shortcut` de `:298-356`
- Create: `tests/test_settings_qml.py`

**Interfaces:**
- Consumes: `SizeStepper`, `SwatchRow`, `HandList`, `Preferences`.
- Produces: `SettingsScroll` com `open: bool`, `toggle()`, `close()`.

- [ ] **Step 1: Mover os ajudantes de teste para onde dois arquivos os alcancem**

Duas mudanças mecânicas, e a segunda é obrigatória: a fixture `ui` mora hoje
**dentro** de `test_diary_page_qml.py`, e um arquivo de teste novo não enxerga
fixture de outro arquivo.

1. Recorte de `tests/test_diary_page_qml.py` as funções `_find`,
   `_has_property`, `_spin`, `_until` e `_click` para um `tests/qmltree.py`
   novo, com os mesmos corpos e sem o sublinhado inicial:

   ```python
   """Reaching into a live QML tree from Python, for the tests that need to."""
   ```

2. Mova a classe `_Ui` e a fixture `ui` de `test_diary_page_qml.py` para
   `tests/conftest.py`, sem mudar uma linha dos corpos. É a fixture que carrega
   `Main.qml` e descarta os engines; `tests/test_settings_qml.py` depende dela.

Em `test_diary_page_qml.py`, troque as definições recortadas por:

```python
from qmltree import click as _click
from qmltree import find as _find
from qmltree import has_property as _has_property
from qmltree import spin as _spin
from qmltree import until as _until
```

(Os apelidos mantêm o resto do arquivo intacto, e uma importação por linha é o
que o `ruff` com `I` formata.)

- [ ] **Step 2: Rodar a suíte inteira para provar que a mudança foi mecânica**

Run: `uv run pytest -q`
Expected: PASS, mesmo número de testes de antes.

- [ ] **Step 3: Commit da mudança mecânica, sozinha**

```bash
git add tests/qmltree.py tests/test_diary_page_qml.py
git commit -m "test: lift the QML tree helpers into their own module"
```

- [ ] **Step 4: Write the failing tests**

Create `tests/test_settings_qml.py`:

```python
"""The appearance panel: the scroll on the right-hand edge."""

from PySide6.QtCore import QMetaObject

from diario.diary_store import DiaryStore
from diario.preferences import Preferences
from diario.theme import LIGHT, NIGHT
from qmltree import find, has_property, spin, until


def find_settings(root):
    return find(root, has_property("swatchesShown"))


def find_filters(root):
    return find(root, has_property("viewNames"))


def opened(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    prefs = Preferences(path=tmp_path / "preferences.json")
    root = ui.load(store, prefs)
    store.createPassword("segredo")
    spin()

    return root, prefs


def test_the_panel_opens_and_closes(tmp_path, ui):
    root, _ = opened(tmp_path, ui)
    settings = find_settings(root)

    assert settings is not None, "the appearance panel was never created"
    assert settings.property("open") is False

    QMetaObject.invokeMethod(settings, "toggle")
    assert until(lambda: settings.property("open") is True)
    assert until(lambda: settings.property("x") < root.property("width"))

    QMetaObject.invokeMethod(settings, "toggle")
    assert until(lambda: settings.property("open") is False)


def test_opening_one_panel_closes_the_other(tmp_path, ui):
    """Both cover the page-turn zones; two at once is two ways to be lost."""
    root, _ = opened(tmp_path, ui)
    settings, filters = find_settings(root), find_filters(root)

    QMetaObject.invokeMethod(filters, "toggle")
    assert until(lambda: filters.property("open") is True)

    QMetaObject.invokeMethod(settings, "toggle")
    assert until(lambda: settings.property("open") is True)
    assert filters.property("open") is False


def test_choosing_night_reaches_the_preferences(tmp_path, ui):
    root, prefs = opened(tmp_path, ui)
    settings = find_settings(root)

    QMetaObject.invokeMethod(settings, "chooseMode", Q_ARG("QVariant", NIGHT))
    assert until(lambda: prefs.mode == NIGHT)
    assert prefs.palette["paper"] == "#141414"

    QMetaObject.invokeMethod(settings, "chooseMode", Q_ARG("QVariant", LIGHT))
    assert until(lambda: prefs.mode == LIGHT)


def test_the_size_stepper_shows_the_menu_scale(tmp_path, ui):
    """The panel speaks 14; the disk keeps 38."""
    root, prefs = opened(tmp_path, ui)
    stepper = find(root, lambda child: "SizeStepper" in child.metaObject().className())

    assert stepper is not None, "the size stepper was never created"
    assert stepper.property("value") == prefs.apparentFontSize

    prefs.apparentFontSize = 20
    assert until(lambda: stepper.property("value") == 20)
    assert prefs.fontSize == 54


def test_the_parchment_actually_goes_dark(tmp_path, ui):
    """The only test that catches a stale parchment.frag.qsb: ignored uniforms
    compile perfectly and go on painting beige."""
    root, prefs = opened(tmp_path, ui)
    root.setGeometry(0, 0, 1000, 700)
    spin()

    before = root.grabWindow().pixelColor(500, 350)
    prefs.mode = NIGHT
    spin()
    after = root.grabWindow().pixelColor(500, 350)

    assert before.lightness() - after.lightness() > 80, (
        f"the page went from {before.name()} to {after.name()}"
    )
```

Acrescente `Q_ARG` ao import de `PySide6.QtCore` no topo do arquivo.

- [ ] **Step 5: Run them and watch them fail**

Run: `uv run pytest tests/test_settings_qml.py -q`
Expected: FAIL — "the appearance panel was never created".

- [ ] **Step 6: Escrever `SettingsScroll.qml`**

```qml
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import Diario

// How the diary looks, on the parchment opposite the one that says where to
// find things. Two edges, two subjects.
Parchment {
    id: root

    property bool open: false

    // What the tests reach for, and what the panel is: the wells on show.
    readonly property var swatchesShown: Preferences.swatches

    horizontal: true

    // The rods here are inert, as on the search panel: on the diary page they
    // close and lock the diary, and one affordance must not mean two things.
    closable: false

    x: root.open ? root.parent.width - root.width : root.parent.width
    visible: root.x < root.parent.width

    Behavior on x {
        NumberAnimation { duration: 320; easing.type: Easing.OutQuad }
    }

    function toggle() {
        root.open = !root.open
    }

    function close() {
        root.open = false
    }

    function chooseMode(mode) {
        Preferences.mode = mode
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 16

        SettingRow {
            label: "Luz"

            Row {
                spacing: 14

                Mode { mode: "light"; label: "Claro" }
                Mode { mode: "night"; label: "Noturno" }
            }
        }

        SettingRow {
            label: "Mão"

            HandList {
                current: Preferences.hand

                onPicked: (handId) => Preferences.hand = handId
            }
        }

        SettingRow {
            label: "Tamanho"

            SizeStepper {
                value: Preferences.apparentFontSize
                minimum: Preferences.minApparentSize
                maximum: Preferences.maxApparentSize

                onPicked: (size) => Preferences.apparentFontSize = size
            }
        }

        SettingRow {
            label: "Tinta"

            SwatchRow {
                colors: Preferences.swatches.pen
                current: Preferences.penColor

                onPicked: (color) => Preferences.penColor = color
            }
        }

        SettingRow {
            label: "Pergaminho"

            SwatchRow {
                colors: Preferences.swatches.paper
                current: Preferences.paperColor

                onPicked: (color) => Preferences.paperColor = color
            }
        }

        Item { Layout.fillHeight: true }
    }

    // A label and whatever it names, side by side.
    component SettingRow: RowLayout {
        id: settingRow

        required property string label
        default property alias control: holder.data

        Layout.fillWidth: true
        spacing: 12

        Text {
            Layout.alignment: Qt.AlignTop
            Layout.preferredWidth: 96
            text: settingRow.label
            textFormat: Text.PlainText
            font: Theme.subtitleFont
            color: Theme.ink
        }

        Item {
            id: holder

            Layout.fillWidth: true
            implicitHeight: holder.children.length > 0
                            ? holder.children[0].implicitHeight : 0
        }
    }

    // A mode is a choice, not a view: it looks like the search panel's tabs and
    // deliberately is not one -- Accessible.RadioButton against PageTab.
    component Mode: Column {
        id: modeChoice

        required property string mode
        required property string label

        readonly property bool chosen: Preferences.mode === modeChoice.mode

        spacing: 3

        Accessible.role: Accessible.RadioButton
        Accessible.name: modeChoice.label
        Accessible.onPressAction: root.chooseMode(modeChoice.mode)

        Text {
            text: modeChoice.label
            textFormat: Text.PlainText
            font: Theme.subtitleFont
            color: Theme.ink
            opacity: modeChoice.chosen ? 1 : (modeHover.hovered ? 0.8 : 0.5)

            Behavior on opacity { NumberAnimation { duration: 120 } }
        }

        Rectangle {
            width: parent.width
            height: 1
            color: Theme.ink
            opacity: modeChoice.chosen ? 0.8 : 0
        }

        HoverHandler { id: modeHover; cursorShape: Qt.PointingHandCursor }
        TapHandler { onTapped: root.chooseMode(modeChoice.mode) }
    }
}
```

- [ ] **Step 7: Pendurar o painel no `DiaryPage`**

Em `src/diario/qml/DiaryPage.qml`, logo depois do `FilterScroll` (linha 229):

```qml
    SettingsScroll {
        id: settings

        anchors.verticalCenter: parent.verticalCenter
        height: parent.height * 0.8
        width: Math.min(parent.width * 0.44, 480)
    }

    Shortcut {
        sequences: ["Ctrl+,"]
        enabled: !root.closing
        onActivated: {
            filters.close()
            settings.toggle()
        }
    }
```

E o `Ctrl+P` que já existe passa a fechar o outro:

```qml
    Shortcut {
        sequences: ["Ctrl+P"]
        enabled: !root.closing
        onActivated: {
            settings.close()
            filters.toggle()
        }
    }
```

- [ ] **Step 8: Fazer os dois painéis calarem o resto da página**

Ainda no `DiaryPage.qml`, uma propriedade só, lida por todo mundo:

```qml
    // Either panel covers the page-turn zones; neither is a place to read.
    readonly property bool browsing: filters.open || settings.open
```

e troque as cinco condições que hoje falam de `filters.open`:

| Linha (antes) | Depois |
|---|---|
| `Ctrl+M`: `!root.closing && !filters.open` | `!root.closing && !root.browsing` |
| `EdgeZone` esquerda: `&& !filters.open &&` | `&& !root.browsing &&` |
| `EdgeZone` direita: `&& !filters.open` | `&& !root.browsing` |
| `Left`/`Right`: `!root.closing && !editor.activeFocus` | `... && !settings.open` |
| `Escape`: `filters.open \|\| editor.activeFocus` | `root.browsing \|\| editor.activeFocus` |

O corpo do `Escape` fecha o que estiver aberto:

```qml
        onActivated: {
            if (root.browsing) {
                filters.close()
                settings.close()
            } else {
                root.forceActiveFocus()
            }
        }
```

- [ ] **Step 9: Run the tests and watch them pass**

Run: `uv run pytest tests/test_settings_qml.py -q`
Expected: PASS (5 testes)

- [ ] **Step 10: Abrir e mexer de verdade**

```bash
uv run python -c "from diario.main import main; main()"
```

Confira, com os próprios olhos: `Ctrl+Vírgula` abre à direita; `Ctrl+P` abre à
esquerda e fecha a direita; escolher Noturno escurece o pergaminho, a mesa, os
rolos e a letra fica clara; trocar de mão não faz o texto saltar de tamanho;
digitar `#2f3d22` na tinta e sair do campo pinta a letra de verde-oliva; voltar
para Claro devolve o bege.

- [ ] **Step 11: Run everything, lint and commit**

```bash
uv run pytest -q
uv run ruff check src tests && uv run ruff format src tests
git add src/diario/qml tests/test_settings_qml.py
git commit -m "feat: add the appearance panel on the right-hand edge"
```

---

### Task 11: a documentação

O `README.md` documenta os atalhos e o `docs/roadmap.md` registra que o projeto
deixou de não ter tela de configuração.

**Files:**
- Modify: `README.md`
- Modify: `docs/roadmap.md:51-53`

- [ ] **Step 1: Ver o que o README já diz sobre atalhos**

```bash
grep -n "Ctrl" README.md
```

- [ ] **Step 2: Documentar o `Ctrl+Vírgula`**

Na mesma tabela ou lista em que o `Ctrl+P` já aparece, acrescente:

```markdown
| `Ctrl+,` | Abre o pergaminho da aparência: luz, mão, tamanho, tinta e papel |
```

E, junto da descrição do diário, um parágrafo:

```markdown
### Aparência

`Ctrl+,` faz sair da borda direita um pergaminho onde se escolhe a **luz**
(claro ou noturno), a **mão** entre quatro caligrafias embutidas, o **tamanho**
da letra, a **cor da caneta** e a **cor do papel**. Cada modo lembra o seu
próprio par de cores: um pergaminho verde de dia e negro de noite convivem, e
trocar de luz devolve o que ficou lá. As escolhas ficam no `preferences.json`,
em texto puro ao lado do diário — não são segredo, e não entram no arquivo
cifrado.
```

- [ ] **Step 3: Atualizar o roadmap**

Em `docs/roadmap.md`, no item do auto-trancar, a linha que dizia que o projeto
não tem onde ajustar nada deixou de valer:

```markdown
- **Quanto tempo**, e se isso é ajustável ou uma constante. Desde o menu de
  aparência (`Ctrl+,`) o projeto tem onde pôr um ajuste destes, e o
  `preferences.json` já guarda mais que o tamanho da letra — o que sobra é
  decidir se o tempo merece uma linha lá.
```

- [ ] **Step 4: Última corrida completa e commit**

```bash
uv run pytest -q
uv run ruff check src tests
git add README.md docs/roadmap.md
git commit -m "docs: document the appearance panel"
```

---

## Ordem e dependências

```
Task 1 (paleta) ─┬─> Task 2 (tamanhos/mãos) ─┬─> Task 3 (fontes)
                 │                            └─> Task 4 (Preferences) ─┬─> Task 6 (Theme.qml)
Task 5 (shader) ─────────────────────────────────────────────────────────┘        │
                                                                                  v
                                        Task 7, 8, 9 (componentes) ──> Task 10 (painel) ──> Task 11 (docs)
```

As Tasks 5, 7, 8 e 9 não dependem umas das outras e podem ser feitas em
qualquer ordem entre si. A Task 6 é a única que exige olhar a tela e **não** ver
diferença nenhuma.
