# O catálogo, regra a regra

> ## O que a branch `refatoracao-clean-code` fechou
>
> | regra | onde | commit |
> |---|---|---|
> | **T1** | as duas guardas cegas: `STORE_KEYS` e `test_smoke` | `94354da`, `0b2697f` |
> | **T2 / T8** | `pytest-cov` instalado, sem limiar que reprove build | `4a6f710` |
> | **F1** | quatro das seis; as outras duas ficam de propósito | `2c3097b` |
> | **G11** | o contrato de cópia de `chapters.py` | `077ed45` |
> | **G21** | `fold()`, 20× mais barato | `1fc5802`, `5d49abc` |
> | **G13** | `preferences.py` não alcança mais o `diary_store` | `a52c9ed` |
> | **G9 / G12** | a camada de recuo inalcançável de `language_by_id` | `1d60f35` |
>
> Continuam abertos, e de propósito: **P2** (nenhum `Enum`, por causa da
> fronteira QML/JSON), **G22/G31** (a dependência temporal do `main.py`), **G30**
> (a extração da persistência do `diary_store`, que pede plano próprio) e o resto
> dos isolados. O placar de 39/66 é o de antes da branch.

Varredura do Diário Antigo contra o catálogo completo da skill `python-clean-code`
(Capítulo 17 do Robert C. Martin, adaptado): C1–C5, E1–E2, F1–F4, G1–G36, P1–P3,
N1–N7, T1–T9. **66 regras.**

Este arquivo é a visão **por regra**. As outras duas são a visão **por pasta**, e
trazem o raciocínio longo dos itens grandes:

- [`src/revisao.md`](src/revisao.md)
- [`tests/revisao.md`](tests/revisao.md)

O que estiver marcado *(verificado)* foi conferido por script, não por leitura.

**Placar: 39 das 66 inteiramente limpas.** Das 27 restantes, **quatro são
sistemáticas** e o resto é ocorrência isolada — a distinção importa mais que o
número, e está feita no fim.

---

## Comentários — C1 a C5 · 5 de 5 ✓

| | | |
|---|---|---|
| C1 | Sem metadados no comentário | ✓ zero `TODO`, `FIXME`, `XXX`, `HACK`, `@author`, `Copyright` *(verificado)* |
| C2 | Apagar comentário obsoleto na hora | ✓ |
| C3 | Sem comentário redundante | ✓ |
| C4 | Se for comentar, comente bem | ✓ o ponto mais forte do repositório |
| C5 | Não commitar código comentado | ✓ zero *(verificado)* |

**Única tensão.** Vários comentários narram a implementação anterior — *"`Theme.qml`
used to be fifteen hand-written constants"*, *"takes the place of the
near-identical `#241a10` that used to sit here"*. O C1 diria que histórico mora no
Git. Eu os defendo: dizem *não volte para lá*, que é o que o `git blame` não diz.
Fica registrado como escolha, não como pendência.

---

## Ambiente — E1 a E2 · 2 de 2 ✓

| | | |
|---|---|---|
| E1 | Um comando para construir | ✓ `uv sync` |
| E2 | Um comando para testar | ✓ `uv run pytest -q` |

---

## Funções — F1 a F4 · 3 de 4

| | | |
|---|---|---|
| F1 | Máximo 3 argumentos | ✗ **seis funções com quatro** |
| F2 | Sem argumento de saída | ✓ |
| F3 | Sem argumento-bandeira | ✓ zero parâmetros booleanos em `src/` *(verificado)* |
| F4 | Apagar funções mortas | ✓ zero *(verificado)* |

### F1 — as seis, e a causa única

> **Quatro das seis fechadas em `2c3097b`.** As de `edits.py` recebem um
> `Edit(NamedTuple)` e têm dois argumentos. As duas restantes ficam de
> propósito: em `snippet_around` e `_shift` os quatro argumentos não formam
> conceito nenhum, e inventar um tipo para caber em três esconderia o que a
> chamada mostra. Está registrado no `CLAUDE.md`.

```
src/diario/core/edits.py:39   shift_offset(offset, at, removed, inserted)
src/diario/core/edits.py:53   shift_range(r, at, removed, inserted)
src/diario/core/edits.py:64   shift_ranges(ranges, at, removed, inserted)
src/diario/core/edits.py:74   shift_chapters(chapters, at, removed, inserted)
src/diario/core/search.py:60  snippet_around(text, start, end, margin)
src/diario/core/theme.py:63   _shift(rgb, value, hue, sat)
```

Quatro das seis carregam o **mesmo trio** `(at, removed, inserted)`. Um
`class Edit(NamedTuple)` resolve as quatro de uma vez e ainda dá nome ao retorno
de `edit_span`, hoje `tuple[int, int, int]`. As outras duas são de outra natureza
e podem ficar: `snippet_around` tem um parâmetro com padrão que quase ninguém
passa, e `_shift` é privado e só tem chamadas por palavra-chave.

---

## Geral — G1 a G36 · 18 de 36

### Limpas

| | | |
|---|---|---|
| G1 | Uma linguagem por arquivo | ✓ ressalva: `test_parchment.py` embute QML num literal Python |
| G2 | Implementar o comportamento esperado | ✓ |
| G3 | Tratar condições de contorno | ✓ **exemplar** |
| G6 | Níveis de abstração coerentes | ✓ |
| G7 | Classe base não conhece as filhas | ✓ não há hierarquia própria |
| G10 | Variável perto do uso | ✓ |
| G14 | Sem inveja de funcionalidade | ✓ ressalva abaixo |
| G15 | Sem argumento-seletor | ✓ *(verificado)* |
| G21 | Entender o algoritmo | ✓ ressalva: o custo de `fold()` |
| G23 | Polimorfismo em vez de if/else | ✓ |
| G24 | Seguir convenções (PEP 8) | ✓ `ruff` limpo |
| G27 | Estrutura acima de convenção | ✓ os testes de contrato são exatamente isto |
| G28 | Encapsular condicionais | ✓ `_can_save()` é o exemplo de manual |
| G29 | Evitar condicional negativa | ✓ |
| G32 | Não ser arbitrário | ✓ |
| G33 | Encapsular condições de contorno | ✓ **exemplar** |
| G35 | Configuração no nível alto | ✓ |
| G36 | Lei de Deméter | ✓ as cadeias Qt estão quebradas em locais |

**G3 e G33, por que exemplares.** `edit_span` limita o sufixo por `limit - at` para
que um caractere repetido não seja contado duas vezes; `_clamped_size` captura
`OverflowError` porque `1e400` é JSON legítimo que o Python lê como `inf`;
`_covers` trata o cursor parado depois do último caractere; `_validate_header`
confere o comprimento antes de desempacotar. Isso é raro e é a espinha do
arquivo `page.py`/`edits.py`.

**G14, a ressalva.** `Preferences` interroga o tempo todo as estruturas dos
outros: `theme.hand_by_id(x)["family"]`, `["scale"]`, `strings.language_by_id(x)["locale"]`.
São `TypedDict`, então é acesso a dado e não inveja de comportamento — mas um
`theme.family_of(hand_id)` deixaria `Preferences` sem precisar saber o formato.

### Com falha

| | | onde |
|---|---|---|
| G4 | Não desligar as travas | `preferences.py:70` — o **único** `# type: ignore` do repositório *(verificado)* |
| G5 | DRY | ver abaixo |
| G8 | Interface pública mínima | `pen_width_for` é público e não tem cliente nenhum fora do módulo *(verificado)* |
| G9 | Apagar código morto | `strings.language_by_id` — a terceira camada de recuo é inalcançável |
| G11 | Ser consistente | ver abaixo — **a mais violada** |
| G12 | Remover entulho | `assert all((...))` que não pode falhar; import repetido em `test_strings.py:192`; `getattr` com padrão que nunca exerce o padrão |
| G13 | Sem acoplamento artificial | ver abaixo |
| G16 | Sem intenção obscurecida | `stalled` como bandeira booleana em `quit_probe.py`; a compreensão tripla de `underline_segments` |
| G17 | Código onde se espera | `_layout_signals` abaixo da classe que o usa; `_grab` no meio de `test_diary_page.py` |
| G18 | Preferir método de instância | `Preferences._stored_language` e `_stored_pair` são `@staticmethod` |
| G19 | Usar variáveis explicativas | `theme.palette` — `_to_hex(_shift(sheet, sat=…, value=_mix(…)))`, três chamadas numa expressão, duas vezes |
| G20 | Nome de função diz o que ela faz | `test_ctrl_p_opens_and_closes_the_panel` não abre pelo atalho nem fecha |
| G22 | Tornar dependências físicas | ver abaixo |
| G25 | Constantes com nome | `0.88` literal em `_danger` e em `palette`; `blue > red + 40` três vezes em `test_parchment.py` |
| G26 | Ser preciso | `_stored() -> dict` e `_stored_pair(stored: dict)` pelados; constantes de `crypto.py` sem `Final` |
| G30 | Função faz uma coisa | `DiaryStore` — 660 linhas, ~40 membros, seis assuntos |
| G31 | Acoplamento temporal explícito | ver abaixo |
| G34 | Um nível de abstração por função | `theme.palette` mistura a aritmética de cor com a montagem do dicionário de saída |

### G13 — o acoplamento que o próprio projeto já nomeou

`src/diario/bridge/preferences.py:15`:

```python
from diario.bridge.diary_store import default_data_file
```

`Preferences` depende do módulo do `DiaryStore` **só para achar uma pasta**. A
docstring de `tests/contracts/test_pure_core.py` cita esse acoplamento como o
pecado que motivou a separação — *"before this split, `preferences.py` imported
`diary_store.py` purely to find a file path"* — e ele continua ali. O que a
separação resolveu foi `core/` × `bridge/`; como os dois arquivos moram em
`bridge/`, o teste que virou guarda não alcança este caso.

Conserto: `default_data_file` num `paths.py`, ou em `core/`.

### G22 e G31 — a dependência que só uma docstring segura

`Strings.create()` só devolve a coisa certa se alguém chamou
`provide(Preferences, ...)` antes. O que garante isso é um parágrafo de dez
linhas que descreve o modo de falha em detalhe: *"the picker would write to one
and these words would be read off the other, and nothing on screen would ever
retranslate."*

Uma dependência que precisa de dez linhas de aviso é o G22 exato: ela é lógica e
não física. O mesmo vale para a ordem dentro de `lock()` (salvar antes de mudar
o estado), de `destroy()` (cinco passos, documentados como cinco passos) e de
`changePassword()` (drenar o worker antes de re-selar) — todos G31, todos
documentados, nenhum estruturalmente impossível de inverter.

Contraexemplo bom, no mesmo repositório: `_acquire_lock()` devolve o objeto que
precisa continuar vivo, com o comentário `# stays bound`. Devolver o que a etapa
seguinte precisa é o jeito de tornar a ordem física — é o que falta em `provide`.

### G11 — a mais violada, e nenhuma dói sozinha

- `crypto.py` é o único módulo de `core/` sem `Final` nas constantes e sem
  docstring nas funções públicas.
- `chapters.py` devolve ora os mesmos dicionários da página (`open_chapter`,
  `remove_chapter`), ora cópias (`close_chapter`) — dois contratos numa API só.
- `strings.TEXTS` tem 7 comentários de seção no `pt`, 2 no `en`, 0 no `es`.
- `ChapterFormatter.__init__(parent=None)` sem anotação; o irmão
  `HighlightMarker.__init__` com.
- Dois estilos de import nos testes (`as _find` × nome direto).
- `qmlmodule` lê com `getattr(cls, "_qml_instance", None)` e escreve com
  `cls._qml_instance = …`.

### G5 — onde está a duplicação

- `goPrevious` / `goNext` / `goToDate` repetem o mesmo bloco de três emissões;
  `_announce_reload` já é essa ideia um nível acima.
- `changePassword` e `destroy` repetem a mesma dança de quatro passos.
- Quatro dos cinco slots de marcação repetem prólogo e epílogo.
- Nos testes: quatro localizadores da árvore QML escritos três vezes,
  `_refuse_to_unlink` escrito duas, `blue > red + 40` escrito três.

---

## Python — P1 a P3 · 1 de 3

| | | |
|---|---|---|
| P1 | Sem `import *` | ✓ zero *(verificado)* |
| P2 | Enums, não constantes mágicas | ✗ **sistemático** |
| P3 | Type hints na interface pública | ~ seguido, com lacunas |

### P2 — não há um único `Enum` no projeto

Estado (`"first_run"` / `"locked"` / `"unlocked"`), modo (`"light"` / `"night"`),
mão, idioma e o `threshold` da janela: tudo string.

A defesa é real e eu a aceito. Todos esses valores atravessam para o QML, que não
tem `Enum` de Python, e três deles vão para o JSON em disco. E o autor
evidentemente sabia — `StateName = Literal["first_run", "locked", "unlocked"]`
com três `Final` ao lado é a coisa mais forte que Python oferece numa fronteira
dessas, e dá verificação estática que uma string solta não daria.

Fica registrado como **violação com motivo**, não como descuido. Se um dia um
desses valores parar de cruzar a fronteira, ele vira `Enum` no mesmo dia.

### P3 — as lacunas

`Preferences._stored() -> dict` e `_stored_pair(stored: dict, …)` (o que se quer
dizer é `dict[str, object]`); `ChapterFormatter.__init__(parent=None)`;
`highlight_marker._layout_signals` sem tipo de retorno;
`gen_qmltypes._is_qml_element(cls: dict)`.

---

## Nomes — N1 a N7 · 5 de 7

| | | |
|---|---|---|
| N1 | Nomes descritivos | ✓ **exemplar** |
| N2 | Nível de abstração certo | ✓ |
| N3 | Nomenclatura padrão | ✓ |
| N4 | Nomes sem ambiguidade | ✗ dois `opened()` diferentes; `space` reusado em `snippet_around` |
| N5 | Tamanho do nome ≈ tamanho do escopo | ~ `s`, `v1` atravessando dez linhas em `test_diary_store.py`, onde outros testes escrevem `store` |
| N6 | Sem codificações | ✗ `from helpers.qmltree import click as _click` × 16 |
| N7 | Nome descreve o efeito colateral | ✓ ressalva: `provided()` também constrói e muda a posse do objeto |

**N6, por que conta.** O sublinhado ali codifica "isto veio de import" dentro do
nome. Não torna nada privado e não esconde nada — é exatamente a codificação que
a regra proíbe, e são 16 linhas em dois arquivos.

---

## Testes — T1 a T9 · 5 de 9

| | | |
|---|---|---|
| T1 | Testar tudo que pode quebrar | ✗ duas guardas cegaram |
| T2 | Usar ferramenta de cobertura | ✗ **não existe nenhuma** *(verificado)* |
| T3 | Não pular o teste trivial | ✓ exemplar |
| T4 | Teste ignorado = pergunta em aberto | ✓ zero `skip` / `xfail` *(verificado)* |
| T5 | Testar condições de contorno | ✓ exemplar |
| T6 | Testar exaustivamente perto dos bugs | ✓ **o traço mais forte do repositório** |
| T7 | Procurar padrão nas falhas | ✓ |
| T8 | Conferir cobertura ao depurar | ✗ decorre do T2 |
| T9 | Testes rápidos (<100 ms cada) | ✗ média de 236 ms; os de QML em segundos |

### T2 — a lacuna real

`pyproject.toml`: `dev = ["pytest>=8", "pyinstaller>=6", "ruff>=0.6"]`. Sem
`pytest-cov`, sem nada.

Com 525 testes e regras de contrato tão deliberadas, ninguém sabe hoje o que
*não* está coberto. As duas guardas que cegaram são justamente o que um relatório
de cobertura **não** pegaria — as linhas são executadas, só não são exigidas —
mas é o instrumento que faz a pergunta, e ele não existe.

### T1 — as duas guardas

- `STORE_KEYS` em `test_strings.py` nomeia 5 das 7 chaves que o `DiaryStore`
  emite. Faltam `destroyFailed` e `oldCopyNotRemoved`.
- `test_smoke.py` confere 3 dos 5 módulos de `bridge/`. Faltam `strings.py` e
  `chapter_formatter.py`.

Nos dois casos a lista foi escrita à mão onde o resto do projeto varre a pasta —
e `tools/gen_qmltypes.py` já explica por que isso não sobrevive.

### T9 — violação sem conserto barato

`tests/core/` e `tests/bridge/` são rápidos. Quem estoura é `tests/qml/`, que
dirige a árvore QML de verdade — é o preço de testarem o que testam. O que dá
para recuperar são as 35 esperas de duração fixa (`_spin(600)`) onde `until(...)`
serviria, contra as 65 que já usam `until`.

---

## O que é sistemático e o que é ocorrência isolada

**Sistemático — quatro:**

1. **P2** — nenhum `Enum`, em cinco domínios de valor. Com motivo (fronteira QML).
2. **G11** — consistência, espalhada por seis lugares diferentes.
3. **F1 / o par e o trio sem nome** — `[start, end]` e `(at, removed, inserted)`
   soltos por quatro módulos. Uma causa, muitos sintomas.
4. **T2 / T8** — nenhum instrumento de cobertura.

**Isolado — o resto.** G4 é um `type: ignore`. G8 é uma função. G9 é uma linha.
G13 é um import. G20 é um teste. Cada um se resolve numa sentada.

## O que morde de verdade, independente de idioma

Boa parte das faltas acima são regras que o idioma Python já superou: o F1 perde
força com argumentos nomeados, o G18 contradiz o módulo-de-funções que `core/`
usa e usa bem, o P2 esbarra numa fronteira Qt real.

As três que mordem em qualquer linguagem:

1. **G13** — o acoplamento que o próprio projeto já nomeou e não removeu.
2. **G22 / G31** — a dependência temporal que só uma docstring segura.
3. **T2** — sem cobertura, ninguém sabe o que não está coberto.
