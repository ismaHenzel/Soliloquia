# Revisão de `tests/` — o que pode ficar melhor ou mais simples

Leitura completa dos 19 arquivos de `tests/` (5.100 linhas, 525 casos), contra o
catálogo Clean Code (`python-clean-code`) e as regras de forma de
`writing-python`.

A suíte é forte: 525 verdes em 124s, `ruff` limpo, e o hábito que o `CLAUDE.md`
pede — afirmar que a varredura achou alguma coisa, percorrer a área em vez de um
ponto dela — está de fato aplicado em `test_core_has_files_to_check`,
`test_the_map_has_something_to_check` e `test_nothing_inside_a_panel_closes_it`.
As docstrings dizem por que o teste existe, que é o mais difícil de manter.

Os itens abaixo são de três tipos, e vale separar: **guardas que cegaram**
(alguém deletaria o comportamento e a suíte ficaria verde), **duplicação** e
**inconsistência**. Os primeiros são os que valem tempo.

---

## Guardas que já não guardam

### 1. `test_strings.py`: `STORE_KEYS` conhece 5 das 7 chaves (T1)

> **Fechado em `94354da`.** Nota de quem consertou: o jeito de falsificar isto é
> **apagar** a linha do `emit`, não comentá-la — a extração é uma regex sobre o
> texto do arquivo, e ela casa dentro de comentário. Um `emit` comentado continua
> contando como emitido, o que é uma fraqueza da guarda que segue de pé.

```python
STORE_KEYS = frozenset(
    {"wrongPassword", "emptyPassword", "corrupted", "readFailed", "saveFailed"}
)
```

O `DiaryStore` hoje emite sete: as cinco acima mais **`destroyFailed`** e
**`oldCopyNotRemoved`**.

O conjunto existe, e a docstring diz isso, "para que a extração abaixo não pare
de achar nada em silêncio". A extração continua achando — `emitted` sai com as
sete e a asserção `missing` confere as sete contra as tabelas. O que cegou foi a
*outra* asserção, `emitted >= STORE_KEYS`: apague hoje o `errorOccurred.emit("destroyFailed", ...)`
de `destroy()` e nada aqui fica vermelho, porque `destroyFailed` não está na
lista que se exige ver.

Conserto: acrescentar as duas chaves ao `frozenset`. Duas strings.

### 2. `test_smoke.py`: a lista escrita à mão que já derivou (T1, G5)

> **Fechado em `0b2697f`**, junto com o `assert all((DiaryStore, ...))` que não
> podia falhar. A varredura afirma ter achado pelo menos cinco módulos, o que
> pega tanto a pasta vazia quanto a parcial.

`test_the_module_identity_is_declared_in_one_place` confere `diary_store`,
`highlight_marker` e `preferences`. Mas `bridge/` tem cinco módulos, e
`strings.py` e `chapter_formatter.py` também reexportam `QML_IMPORT_NAME` e
`QML_IMPORT_MAJOR_VERSION` — nenhum dos dois é conferido.

O que torna isso citável é que o próprio projeto já resolveu esse problema duas
vezes, do jeito certo: `tools/gen_qmltypes.py` varre a pasta e explica por quê
("uma lista escrita à mão derivaria da pasta no dia em que um tipo novo fosse
acrescentado"), e `test_map.py` faz o mesmo com `glob`. Este teste escreveu a
lista à mão, e ela derivou exatamente como previsto.

Conserto: iterar `bridge/*.py` como os outros dois fazem.

No mesmo arquivo, e mais leve (G12): `assert all((DiaryStore, HighlightMarker, Preferences))`
não pode falhar — classe é sempre verdadeira. Quem testa ali é o `import`; a
asserção só faz barulho.

### 3. `test_ctrl_p_opens_and_closes_the_panel` não faz nem uma coisa nem outra (N7, G20, T1)

```python
shortcut = _find_shortcut(root, "Ctrl+P")
assert shortcut is not None, "Ctrl+P is not bound"
QMetaObject.invokeMethod(filters, "toggle")
```

Acha o atalho, confirma que existe, e então chama `toggle` direto. O vínculo
entre a tecla e o painel nunca é exercido — um `Shortcut` que perdesse o
`sequence` continuaria... bem, aí o `assert` pega. Mas um `Shortcut` apontado
para a função errada passa. E o painel nunca é fechado, apesar do nome.

O projeto já tem a ferramenta e o argumento escritos: `qmltree.key_press` existe
com a docstring "chamar a função que um `Shortcut` por acaso invoca prova que a
função funciona, não que o `Shortcut` está ligado à tecla", e
`test_thresholds.py` a usa direito nos dois testes de Escape. Aqui ela não foi
usada.

---

## Duplicação

### 4. Os localizadores da árvore QML, escritos três e quatro vezes (G5, N4)

| o que se procura | onde está escrito |
|---|---|
| a página do diário | `_find_page` (test_diary_page), `_diary_page` (test_thresholds) |
| o painel de aparência | `find_settings` (test_settings), `_settings` (test_thresholds), e inline em test_diary_page, duas vezes |
| o painel de busca | `find_filters` (test_settings), `_find_filters` (test_diary_page), e inline em mais três lugares |
| o `Path.unlink` que recusa | `_refuse_to_unlink` em test_diary_store **e** em test_thresholds, com a docstring quase palavra por palavra |

E dois `opened(...)` diferentes, um em `test_password.py` e outro em
`test_settings.py`, com assinaturas diferentes e retornos diferentes — mesmo
nome, contrato diferente (N4).

`tests/helpers/` existe e é declarado como ferramenta, não teste. É onde isso
mora.

### 5. `test_parchment.py`: a regra "isto é papel" escrita três vezes (G5, G25)

`blue > red + 40` aparece em `_paper_pixels`, em `_is_paper`, e mais uma vez
inline dentro de `test_the_paper_is_painted_in_the_colour_it_is_given`. Um
`_is_paper` e um limiar com nome resolvem os três.

---

## Inconsistência

### 6. O estilo de import divide a suíte ao meio (G11, N6)

`test_diary_page.py` e `test_thresholds.py`:

```python
from helpers.qmltree import click as _click
from helpers.qmltree import find as _find
from helpers.qmltree import find_all as _find_all
...
```

Oito linhas em cada arquivo. `test_password.py` e `test_settings.py` importam
os mesmos nomes numa linha só, sem apelido. O sublinhado num nome importado não
significa nada em Python — não o torna privado, não o esconde de nada. São 16
linhas de ruído contra nenhuma regra.

### 7. Miudezas

- **`test_preferences.py:141`** — `# e a boa ao lado dela`, o único comentário em
  português na árvore de código, contra a regra do próprio `CLAUDE.md`
  ("código, nomes e comentários: inglês").
- **`test_strings.py:192`** — `from diario.bridge.preferences import Preferences`
  dentro da função, quando o mesmo import já está no topo do arquivo (G12).
- **`test_diary_page.py:592`** — `_grab(root)` é um invólucro de uma linha sobre
  `root.grabWindow()`, definido no meio do arquivo, abaixo de parte dos testes
  que o usam (G17). `test_settings.py` chama `grabWindow()` direto.
- **`tests/contracts/test_hands.py`** — `x_height` é auxiliar sem sublinhado num
  arquivo onde o resto da suíte prefixa auxiliares com `_`.

### 8. `quit_probe.py` contraria a regra que a própria suíte documenta (G5, G16)

Varre com `findChildren(object)` — a chamada contra a qual `helpers/qmltree.py`
gasta um parágrafo inteiro avisando (deixa invólucros mortos no mapa do
shiboken, e foi assim que um `rootObjects()[0]` voltou como `QMetaObject` uma
dúzia de testes depois). Aqui a consequência fica contida, porque é um
subprocesso que morre em seguida — mas é uma cópia à mão de `find`/`find_all`,
aparentemente porque o subprocesso é lançado sem `PYTHONPATH` e não enxerga
`helpers`. Passar o env no `subprocess.run` de
`test_closing_the_password_scroll_quits_the_application` deixaria reusar a
versão segura.

No mesmo arquivo, `stalled: list[str] = []` usado como bandeira booleana, escrita
por `lambda: (stalled.append("x"), app.quit())` — uma expressão-tupla avaliada
pelo efeito colateral. Um `def` com nome são três linhas e se lê.

---

## Forma e tempo

### 9. 35 esperas de duração fixa contra 65 `until(...)` (T9)

`_spin(400)`, `_spin(600)`, `_spin(200)` espalhados onde `until(...)` existe e é
a preferência que a própria suíte documenta ("esperar um trecho fixo passaria do
que a animação faz em seguida"). Converter as convertíveis encurta os 124s de
relógio *e* tira instabilidade de runner carregado — que é o mesmo motivo pelo
qual `_diary_page` em `test_thresholds.py` já foi reescrito para esperar em vez
de supor.

### 10. `test_diary_page.py` tem 1.199 linhas e sete assuntos

Persistência, fechar o pergaminho, aparência, ferramentas da mesa, painéis,
calendário, busca. O arquivo já se divide sozinho em tarjas de seção, e
`tests/qml/` já é organizado por tela (`test_password`, `test_settings`,
`test_thresholds`). Cortar nas tarjas seguiria o que a pasta já faz.

---

## O que eu deixaria como está

- As docstrings longas de `test_thresholds.py` e `test_settings.py`. São longas
  porque contam o defeito que o teste existe para impedir, e é a parte que
  ninguém reconstrói depois.
- `test_theme.py` reimplementar `channels()` em vez de importar `_to_rgb`: teste
  que reusa a implementação que testa não testa nada.
- `test_nothing_inside_a_panel_closes_it`, com o `try/except RuntimeError` e a
  contagem de cliques. É feio e está certo — a docstring explica que a sonda
  eventualmente atravessa até as varetas, e o teste julga o que conseguiu
  alcançar em vez de fingir que alcançou tudo.
