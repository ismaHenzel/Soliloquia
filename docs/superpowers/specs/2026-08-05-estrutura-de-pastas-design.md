# Estrutura de pastas: páginas no QML, camadas no Python

## Objetivo

O `src/` cresceu plano. São 22 arquivos QML num diretório só e 14 módulos
Python noutro, sem nenhuma segmentação — e a v1 precisa de uma revisão final
que começa por conseguir navegar isso.

Este spec faz **uma mudança estrutural e nada mais**: cada arquivo é *movido*,
não reescrito. A suíte roda verde antes e depois, sem uma asserção editada. Se
uma asserção precisar mudar, é sinal de que deixou de ser uma mudança
estrutural.

Três perguntas passam a ter resposta olhando a árvore:

- **Onde mexo para consertar isto que vi na tela?** — a interface vira pastas
  por contenção: uma página contém os seus pedaços.
- **Isto é utilitário ou é o diário?** — o Python vira camadas: o que fala com
  o QML, e o que é função pura.
- **Quebrei X na interface; que código é o responsável?** — a fronteira entre
  os dois lados são cinco nomes, e cada nome é um arquivo.

Fora do escopo: quebrar arquivos grandes, os pendentes do
[`python-refactor-plan.md`](../../python-refactor-plan.md) e qualquer item do
[roadmap](../../roadmap.md). Cada um ganha o seu spec depois.

## Modelo

### O QML vira um módulo de verdade

Hoje o `qmldir` não declara módulo: é uma listagem de diretório, e os tipos se
resolvem por estarem todos na mesma pasta. É exatamente isso que impede
subpastas — o import implícito de um arquivo QML cobre **apenas o próprio
diretório**.

A escolha é declarar um módulo identificado, `module Diario`, com um `qmldir`
único na raiz do módulo apontando para as subpastas. Todo arquivo escreve
`import Diario` e enxerga os 22 tipos, esteja onde estiver. O engine passa a
carregar por nome:

```python
engine.addImportPath(str(QML_DIR))          # src/diario/qml
engine.loadFromModule("Diario", "Main")
```

O `Main.qml` **passa a ser declarado no `qmldir`**, o que hoje não é: ele era
alcançado por caminho de arquivo, e `loadFromModule` o alcança por nome.

A propriedade que isso compra é a que torna o resto barato: **nenhum arquivo
QML sabe onde outro mora.** Mover um componente entre pastas é editar uma linha
do `qmldir`. As pastas passam a ser navegação pura, com zero acoplamento — e um
rearranjo futuro custa o `qmldir`, não uma varredura de imports.

O módulo em disco e os tipos que o Python registra **convivem sob o mesmo
URI**. Verificado: um `Diario` de arquivos com subpastas, mais os
`@QmlElement` do Python, resolvem juntos em tempo de execução e no `qmllint`.

### Duas alternativas medidas e recusadas

Ambas foram implementadas e rodadas antes da decisão, não descartadas no papel.

**Manter o `qmldir` plano da raiz apontando para as subpastas.** Seria a
mudança mais barata: zero alteração fora do `qmldir`. **Não funciona.** O tipo
listado é encontrado por quem está na raiz, mas dentro dele nada resolve:

```
Type DiaryPage unavailable
pages/diary/DiaryPage.qml:3: Widget is not a type
```

**Um `qmldir` por pasta, com imports relativos** (`import "../../shared"`).
Funciona, e não exigiria tocar em `main.py` nem nos testes. Recusada por dois
motivos.

O primeiro é uma forma de falha, não um gosto: **sem o `qmldir` na pasta, o
singleton resolve para `undefined` e a aplicação carrega normalmente.** Sem
erro, sem aviso — o `Theme` vira nada e a tela sai despintada. É a mesma classe
de falha contra a qual este projeto já se defende de propósito: o `.qsb`
esquecido que *"compila perfeitamente"*, e a chave de idioma que *"renderiza
vazio e não diz nada"*. Ambas custaram um teste dedicado. Não vale introduzir
uma terceira.

O segundo é que `import "../../shared"` recoloca a profundidade dentro de cada
arquivo — precisamente o acoplamento que a segmentação deveria eliminar. A
documentação do Qt classifica esses módulos localizados como *legacy* e
desaconselha.

### Páginas no QML, camadas no Python

As duas árvores usam critérios diferentes, e isso é deliberado.

**No QML a relação é de contenção.** O `DiaryPage` contém o `SettingsScroll`,
que contém o `SwatchRow`. Cada pedaço tem exatamente um dono, e contenção tem
raiz — cabe em pastas aninhadas sem esforço. Vale notar que `search/` e
`settings/` **não são telas**: são os dois pergaminhos que deslizam sobre a
página do diário, e portanto ficam dentro dela.

**No Python a relação é de dependência.** Um `DiaryStore` serve as duas páginas
e o `Main`; cinco módulos puros o alimentam. Dependência não tem raiz.

Aplicar páginas ao Python foi testado no papel e produz uma árvore que se
contradiz: `diary_store.py` importa `chapters`, `edits` e `search`, então
colocá-los sob `pages/diary/` faria um módulo compartilhado depender de uma
página específica — a seta ao contrário. Corrigindo a seta, doze dos catorze
arquivos caem em `shared/` e `pages/password/` fica vazia, porque a tela da
senha só fala com `DiaryStore` e `Strings`, ambos compartilhados. O balde
reaparece contendo justamente os arquivos que mais importam.

Nomear as duas árvores igual é que seria a mentira.

### A fronteira são cinco nomes

Todo `.qml` só alcança o Python por um destes cinco tipos, e é isso que torna
"quebrou X, olhe Y" mecânico:

| Pasta QML | fala com | portanto não é |
|---|---|---|
| `shared/` | `Preferences` | o resto |
| `pages/password/` | `DiaryStore`, `Strings` | os dois de desenho |
| `.../search/` | `DiaryStore`, `Preferences`, `Strings` | os dois de desenho |
| `.../settings/` | `Preferences`, `Strings` | `DiaryStore` |
| `pages/diary/` | os cinco | — |
| `Main.qml` | `DiaryStore` | o resto |

`HighlightMarker` e `ChapterFormatter` são alcançados **apenas** pelo
`DiaryPage.qml`: são os dois únicos módulos que desenham em vez de guardar.

E sete arquivos QML — `Parchment`, `Roller`, `RollerGrip`, `InkField`, `Pick`,
`EdgeZone`, `DeskTool` — não tocam backend nenhum. Um defeito neles é, por
construção, só de QML. É uma propriedade que vale preservar de propósito.

A regra de navegação em uma frase: **o nome que você leu no QML é o nome do
arquivo em `bridge/`; o que ele importa de `core/` é o resto da história.**

### Assets: uma resolução, num arquivo só

`assets/` **não se move**. As fontes são carregadas pelo Python
(`QFontDatabase`, em `main.py`) e as imagens pelo QML: é o único diretório que
os dois lados dividem, e pertence ao pacote, não ao módulo QML.

O que muda é como o QML chega nele. Hoje são cinco caminhos relativos crus —
`"../assets/diary_bg.jpg"` no `DiaryPage`, os dois fundos no `PasswordScroll`,
o óculos e a pena. Com a nova profundidade virariam `"../../../../assets/"`, e
voltariam a quebrar a cada arquivo que mudasse de pasta — reintroduzindo, pela
porta dos fundos, o acoplamento de profundidade que o módulo eliminou.

A resolução passa a acontecer **uma vez só**, no `Theme` — que já é
declaradamente *"o vocabulário pelo qual as telas leem a aparência"*:

```qml
readonly property url assets: Qt.resolvedUrl("../../../assets/")
```

Os cinco usos viram `Theme.assets + "diary_bg.jpg"`. A profundidade deixa de
existir em qualquer arquivo que não seja o `Theme`.

O `parchment.frag.qsb` viaja junto com o `Parchment.qml` para `shared/`: a
linha `fragmentShader: "parchment.frag.qsb"` fica intacta, por ser relativa ao
próprio componente. A fonte `.frag` continua em `src/diario/shaders/`.

## As árvores

### QML

```
src/diario/qml/Diario/
├── qmldir                     o índice: 22 tipos, cada um com seu caminho
├── diario.qmltypes            gerado, versionado
├── Main.qml
│
├── shared/                    o que mais de uma página usa
│   ├── Theme.qml              (singleton)
│   ├── Parchment.qml
│   ├── parchment.frag.qsb
│   ├── Roller.qml
│   ├── RollerGrip.qml
│   ├── InkField.qml
│   ├── Pick.qml
│   └── LanguagePicker.qml
│
└── pages/
    ├── diary/
    │   ├── DiaryPage.qml
    │   └── components/
    │       ├── EdgeZone.qml
    │       ├── DeskTool.qml
    │       ├── SelectionActions.qml
    │       ├── search/            o pergaminho da esquerda (Ctrl+P)
    │       │   ├── FilterScroll.qml
    │       │   ├── CalendarPane.qml
    │       │   ├── SearchPane.qml
    │       │   ├── ChapterPane.qml
    │       │   └── ResultList.qml
    │       └── settings/          o pergaminho da direita (Ctrl+,)
    │           ├── SettingsScroll.qml
    │           ├── SizeStepper.qml
    │           ├── SwatchRow.qml
    │           └── HandList.qml
    └── password/
        └── PasswordScroll.qml
```

**A regra:** `shared/` é o que mais de uma página usa; `pages/<x>/components/`
é o que só aquela página usa; um subgrupo nasce quando o pedaço tem pedaços.

O `qmldir` vira o único lugar onde o critério de corte está escrito, e por isso
o índice legível do app:

```
module Diario
typeinfo diario.qmltypes
depends QtQuick

Main                1.0 Main.qml
singleton Theme     1.0 shared/Theme.qml
Parchment           1.0 shared/Parchment.qml
...
DiaryPage           1.0 pages/diary/DiaryPage.qml
FilterScroll        1.0 pages/diary/components/search/FilterScroll.qml
SettingsScroll      1.0 pages/diary/components/settings/SettingsScroll.qml
```

`pages/password/` com um arquivo só é intencional: mantém a simetria que o
`Loader` do `Main` já expressa, e é onde o auto-trancar do roadmap vai mexer.

### Python

```
src/diario/
├── __init__.py
├── main.py                    a entrada
├── qmlmodule.py               identidade do módulo + provide/provided
│
├── bridge/                    a fronteira: um arquivo por tipo que o QML vê
│   ├── diary_store.py         DiaryStore
│   ├── preferences.py         Preferences
│   ├── strings.py             Strings          (era strings_qml.py)
│   ├── highlight_marker.py    HighlightMarker
│   └── chapter_format.py      ChapterFormatter
│
└── core/                      puro: nenhum import de PySide6
    ├── crypto.py
    ├── page.py
    ├── chapters.py
    ├── edits.py
    ├── search.py
    ├── strings.py             as tabelas dos três idiomas
    └── theme.py
```

O sufixo `_qml` some de `strings_qml.py` porque a pasta já diz isso. Os dois
`strings.py` convivem em pacotes distintos e a leitura fica exata:
`core.strings` são as tabelas, `bridge.strings` é o tipo que o QML enxerga.

`main.py` e `qmlmodule.py` ficam na raiz por não pertencerem a nenhuma das duas
camadas: um é a entrada, o outro é a identidade do módulo que ambas as camadas
referenciam.

Os imports continuam **absolutos** (`from diario.core.page import Page`). A
restrição documentada no `qmlmodule.py` segue valendo: o
`pyside6-metaobjectdump` não segue import relativo nu, e o `main.py` roda como
script de topo sob o PyInstaller.

### Testes

```
tests/
├── conftest.py                    na raiz: as fixtures valem para tudo abaixo
│
├── helpers/                       ferramenta, não teste
│   ├── pixels.py
│   ├── qmltree.py
│   └── quit_probe.py              script rodado em subprocesso
│
├── core/                          espelha src/diario/core
│   ├── test_crypto.py
│   ├── test_page.py
│   ├── test_chapters.py
│   ├── test_edits.py
│   ├── test_search.py
│   ├── test_theme.py
│   └── test_strings.py
│
├── bridge/                        espelha src/diario/bridge
│   ├── test_diary_store.py
│   ├── test_preferences.py
│   ├── test_highlight_marker.py
│   └── test_chapter_format.py
│
├── qml/                           espelha src/diario/qml/Diario
│   ├── test_parchment.py          shared/Parchment
│   ├── test_diary_page.py         pages/diary
│   ├── test_settings.py           .../components/settings
│   └── test_password.py           pages/password
│
└── contracts/                     o que cruza as camadas de propósito
    ├── test_smoke.py
    ├── test_hands.py
    ├── test_pure_core.py          NOVO
    └── test_qmldir.py             NOVO
```

`contracts/` existe porque `test_smoke.py` e `test_hands.py` não pertencem a
camada nenhuma: eles verificam que as camadas se encaixam — que as fontes
nomeadas em `core/theme.py` são carregáveis por `main.py`, que a superfície que
o QML espera importa. Pô-los em `core/` ou `bridge/` seria mentir sobre o que
testam.

Os arquivos de teste de QML perdem o sufixo `_qml`, redundante dentro de
`qml/`, pela mesma lógica que o tira de `strings_qml.py`.

**`test_strings.py` é o caso que não fecha limpo.** Ele testa as tabelas dos
três idiomas (puro, `core/`) *e* varre o QML provando que toda chave pedida
existe (contrato). Fica inteiro em `core/`: partir um arquivo de 200 linhas
passa do "mover" que este spec promete. Fica anotado como candidato a virar
`contracts/test_string_keys.py` depois.

## A fiação

**`main.py`** — `ASSETS_DIR` intacto. `QML_DIR` deixa de ser a base de um
caminho de arquivo e passa a ser um caminho de import (`addImportPath` +
`loadFromModule`). Os cinco imports com `# noqa: F401`, que existem só para os
decoradores `@QmlElement` rodarem, apontam para `diario.bridge.*`.

**`gen_qmltypes.py`** — duas mudanças, uma delas subtrai código:

- `SOURCES` deixa de ser lista escrita à mão e passa a ser todo `.py` de
  `bridge/`. A lista não pode mais divergir da realidade.
- `write_qmldir()` **é apagada**. O `qmldir` passa a ser escrito à mão, porque
  lista os 22 tipos; ele carrega `typeinfo diario.qmltypes` e `depends QtQuick`
  de forma permanente. O gerador escreve só o `.qmltypes`, dentro do módulo.
- `tools/qmltypes/` é removido.

O `.qmltypes` gerado **continua versionado**, agora dentro do `src/`. É o que
permite rodar o lint sem rodar o gerador; custa poucos KB no bundle.

Ele precisa morar dentro do módulo, e isso não é preferência: **dois módulos de
mesmo URI em caminhos de import distintos não se fundem** — o segundo é
ignorado, e o `qmllint` enxergaria ou os tipos do Python ou os do QML, nunca os
dois. Verificado.

**qmllint** — de dois `-I` para um, checando QML e Python no mesmo passe. O
README é atualizado, junto com o caminho de saída do comando do `pyside6-qsb`.

**`pyproject.toml`** — duas mudanças:

- `pythonpath = ["tests"]` em `[tool.pytest.ini_options]`. Sem isso nada roda:
  hoje `from pixels import ...` funciona porque o pytest põe `tests/` no path,
  e com os testes uma pasta abaixo ele passa a pôr `tests/core/`. Os imports
  viram `from helpers.pixels import ...`.
- O ignore `"src/diario/*" = ["N802", "N815"]` vira `"src/diario/**/*.py"`,
  senão o ruff passa a reclamar de cada slot em camelCase dentro de `bridge/`.

**`diario.spec`** — inalterado: já copia `src/diario/qml` inteiro, e a subárvore
vai junto. `bridge/` e `core/` ganham `__init__.py`; o hatchling já os inclui
via `packages = ["src/diario"]`.

## Testes

O que quebra ao mover, e precisa ser consertado:

- **`test_strings.py` é o mais perigoso.** Ele varre `QML_DIR.glob("*.qml")`
  para provar que toda chave pedida pelo QML existe. Com subpastas o `glob`
  passa a enxergar só o `Main.qml` — e o teste **continua verde**, checando 1
  arquivo em vez de 22. Vira `rglob`.
- **`test_parchment_qml.py`** escreve um `ProbeSheet.qml` dentro da pasta do
  QML e depende da resolução por diretório, o que o comentário no arquivo diz
  em voz alta. Passa a escrever num diretório temporário, com `addImportPath` e
  `import Diario` — e para de sujar o `src/`.
- **`conftest.py` e `quit_probe.py`** trocam `engine.load(url)` por
  `loadFromModule`.
- **`test_diary_page.py`** localiza o `quit_probe.py` por `Path(__file__).parent`
  — vira `parent.parent / "helpers"`.
- Os imports de `diario.X` viram `diario.bridge.X` / `diario.core.X` em toda a
  suíte.

Dois testes **novos**, ambos guardando falha silenciosa — a forma de defeito
que este projeto já conhece:

- **`contracts/test_pure_core.py`** — nenhum módulo de `core/` importa PySide6.
  Sem isso a camada é convenção e se perde com o tempo. E já quase escorregou:
  hoje `preferences.py` importa `diary_store.py` apenas para achar um caminho de
  arquivo.
- **`contracts/test_qmldir.py`** — todo `.qml` em disco está declarado no
  `qmldir`, e todo caminho declarado existe. Um arquivo esquecido ali é
  invisível, sem erro nenhum.

## Ordem de execução

Passos independentes, cada um com a suíte verde ao final. Se algo quebrar, o
passo culpado é óbvio.

1. **O módulo, com os arquivos ainda planos.** Os 22 `.qml` descem um nível
   para `qml/Diario/` — o diretório precisa ter o nome do módulo, porque é
   assim que o engine o localiza a partir do caminho de import. O `qmldir`
   ganha `module Diario`, `typeinfo`, `depends` e a linha do `Main`; `main.py`,
   `conftest.py` e `quit_probe.py` passam a `addImportPath` +
   `loadFromModule`; o `.qmltypes` muda de lugar e `write_qmldir()` some.
   Nenhuma subpasta ainda: este passo isola a troca de mecanismo.
2. **Distribuir o QML** por `shared/` e `pages/`, ajustando só caminhos no
   `qmldir`.
3. **`Theme.assets`** e os cinco usos.
4. **`bridge/` + `core/`**, com os imports acompanhando.
5. **`tests/`** para a nova árvore, mais `pythonpath` e o ignore do ruff.
6. **Ferramentas e documentação**: `gen_qmltypes.py` lendo `bridge/`, README,
   `diario.spec` conferido.
7. **Os dois testes novos.**

Tudo com `git mv`: `git log --follow` continua contando a história de cada
arquivo, que num projeto com estas mensagens de commit é patrimônio.

A prova de que nada mudou são os 17 arquivos de teste que já existem —
incluindo as checagens de pixel para a onda do sublinhado e o recorte do
pergaminho — verdes antes e depois, sem asserção editada. Os dois testes novos
do passo 7 são acréscimo, não testemunha. Mais o `qmllint` limpo e o app aberto
uma vez à mão, porque a suíte roda offscreen.

## Fora do escopo

- Quebrar `DiaryPage.qml` (518 linhas), `diary_store.py` (501) e
  `test_diary_page.py` (1007). A pasta certa para os pedaços só fica óbvia
  depois de quebrar, mas misturar mover com reescrever tornaria os dois
  irrevisáveis.
- Os pendentes do `python-refactor-plan.md`.
- Separar `core/` em domínio e utilitário — `crypto`, `theme` e `edits` são
  maquinário sem opinião sobre diário, enquanto `page`, `chapters` e `search`
  *são* o diário. Sete arquivos ainda não pedem a divisão.
- Partir `test_strings.py`.
- Qualquer item do roadmap.
