# Menu de aparência: a mesa do outro lado da tela

## Objetivo

Um segundo pergaminho, saindo da borda **direita**, onde se ajusta como o
diário se parece:

- **Luz** — claro (o de hoje) ou noturno (pergaminho negro, letra clara).
- **Mão** — a fonte em que o diário é escrito, entre um punhado de fontes
  embutidas.
- **Tamanho** — o mesmo que o `Ctrl++` já move, agora com um número visível.
- **Tinta** — a cor da letra.
- **Pergaminho** — a cor do papel.

O `Ctrl+P` da esquerda serve para **alcançar** uma página; este serve para
**mudar** como todas elas aparecem. São dois assuntos, dois pergaminhos, duas
bordas.

**Idioma fica de fora deste spec.** Nenhuma string passa por `qsTr()` hoje, e
"português do Brasil" como única opção significaria construir `.ts`, `lupdate`,
`QTranslator` e re-tradução ao vivo para uma lista de um item. O seletor nasce
junto do segundo idioma, quando ele passa a fazer alguma coisa.

Este spec também consome, de passagem, a queixa registrada no
`docs/roadmap.md:52` — *"o projeto não tem tela de configuração e não quer
botões"*. Passa a ter uma; e continua sem botões.

## Modelo

### O papel e a caneta são escolhidos; a moldura é derivada

O `Theme.qml` de hoje são quinze constantes escritas à mão, e a primeira coisa
que os números revelam é que **`ink` e `handwriting` são duas coisas
diferentes**: a letra que se escreve é preto puro (`#000000` — *"the parchment
shader already warms it"*), enquanto a moldura impressa do pergaminho é sépia
(`#3a2418`). Confundir as duas ou muda a cor do texto de hoje, ou faz os títulos
não seguirem a escolha de ninguém.

Então são **duas coisas escolhidas** — o papel e a caneta — e o resto da paleta
é derivado **do papel**, que é o que a torna coerente nos dois modos: moldura
escura em folha clara, moldura clara em folha escura.

| Constante | Valor hoje | De onde vem |
|---|---|---|
| `paper` | `#d8c192` | **escolhido** |
| `handwriting` | `#000000` | **escolhido** (a caneta) |
| `ink` | `#3a2418` | do papel: matiz −19°, saturação ×1.81, valor ×0.268 |
| `roll` | `#c2a163` | do papel: saturação ×1.51, valor 13.9% em direção à moldura |
| `gold` | `#c9a96b` | do papel: saturação ×1.44, valor 9.5% em direção à moldura |
| `inkMuted` | `#5e4726` | a moldura 75% em direção ao matiz do papel, valor 22.9% |
| `inkFaint` | `#803a2418` | a moldura a 50% de alfa |
| `rollLine` | `#663a2418` | a moldura a 40% de alfa |
| `selection` | `#805e4726` | `inkMuted` a 50% de alfa |

No modo noturno a moldura inverte o sentido — valor 88% em direção ao branco,
saturação ×0.55 para o quente não virar berrante — e todo o resto acompanha
sem mudar de fórmula.

```python
def palette(mode: str, paper: str, pen: str) -> dict[str, str]:
    """A paleta inteira a partir do papel, da caneta e do modo."""
```

A aritmética é em HSV (`colorsys`, da biblioteca padrão): é o que faz "escurecer
mantendo a cor" ser uma multiplicação em vez de três.

As cores derivadas podem carregar alfa, no formato `#aarrggbb` que o Qt já
entende — `inkFaint` e `rollLine` são exatamente isso hoje. O campo do menu, que
é entrada de gente, aceita só `#rrggbb`.

O que **não** é derivado:

- `desk` e a imagem de fundo — a onda de Hokusai é a mesma nos dois modos; o
  que muda é o véu por cima dela. Hoje o véu é `Theme.deskTint` com um
  `opacity: 0.35` solto no `DiaryPage`; a opacidade passa a vir **embutida no
  alfa** da cor (`#591a1206` no claro, ~`#bf0a0a0a` no noturno), o `DiaryPage`
  perde o número mágico, e `palette()` continua devolvendo só cores.
- `danger` (o vermelho do aviso de senha) e `scrim` (o preto que cobre a tela
  ao trancar) — significam perigo e ausência, não decoração, e não seguem o
  gosto de ninguém.

**Teste que ancora tudo isso:** `palette("light", "#d8c192", "#000000")` tem que
reproduzir as constantes de hoje. As fórmulas acima foram calibradas contra elas
e erram no máximo **2 pontos de RGB** (`roll`; as outras erram 0 ou 1), então o
teste vale com tolerância 3. É o que impede o tema novo de mudar, sem querer, a
cara do diário atual.

### Cada modo lembra o seu par

```json
{"fontSize": 38, "mode": "night", "hand": "tangerine",
 "light": {"paper": "#d8c192", "pen": "#000000"},
 "night": {"paper": "#141414", "pen": "#f0e6d2"}}
```

Trocar de modo troca **qual par está no ar**; mexer numa cor mexe na do modo em
que se está. Nenhuma das duas escolhas vence a outra, e voltar para o claro
devolve o bege que ficou lá. Um pergaminho verde de dia e negro de noite é a
mesma pessoa com dois gostos, não uma contradição a resolver.

### As mãos

Quatro fontes, todas OFL, todas registradas em `assets/ART_SOURCES.md` e
`assets/OFL.txt` como as imagens e a Tangerine já são:

| id | Família (como o Qt a nomeia) | O que é | Escala |
|---|---|---|---|
| `tangerine` | `Tangerine` | a de hoje: caligrafia fina, o padrão | 1.000 |
| `fell` | `IM FELL English` | tipo impresso do século XVII | 0.546 |
| `garamond` | `EB Garamond` | serifada de livro | 0.640 |
| `caveat` | `Caveat` | letra de mão moderna | 0.640 |

As escalas já estão medidas: são a razão entre a altura-de-x da Tangerine e a de
cada mão, em negrito, no mesmo `pixelSize` — o número que faz as quatro
renderem do mesmo tamanho aparente. Repare no nome que o Qt dá à IM Fell:
`IM FELL English`, com FELL em maiúsculas.

Duas escritas e duas impressas. A escolha vale para **toda a escrita à mão** —
o texto, o título da página, as abas do painel de busca — porque é uma mão só;
um título em Tangerine sobre um corpo em Garamond seriam duas pessoas
escrevendo a mesma página.

`main.py` deixa de ter a lista `FONT_FILES` e passa a registrar
`theme.HANDS` — os arquivos param de existir em dois lugares.

### O tamanho: um número no menu, outro no disco

Hoje `fontSize` é o `pixelSize` cru da Tangerine: padrão 38, faixa 16–72, passo
2, movido pelo `Ctrl++`/`Ctrl+-`. **O disco continua guardando exatamente
isso** — nenhuma conversão na leitura, nenhum `preferences.json` existente
muda de significado.

O menu, porém, mostra a escala familiar (12, 14, 16…), porque 38 não quer dizer
nada para quem escolhe tamanho de letra em qualquer outro programa. Duas
funções puras fazem a ponte:

```python
APARENTE_POR_ARMAZENADO: Final = 14 / 38   # 0.368

def stored_to_apparent(size: int) -> int      # 38 -> 14
def apparent_to_stored(size: int) -> int      # 14 -> 38, preso em 16..72
```

A constante foi calibrada por medição: a altura-de-x da Tangerine em negrito é
0.2559 do `pixelSize`, a da fonte de interface é 0.5359, e um tamanho em pontos
vale 4/3 de pixel a 96 DPI — o que dá 0.358. `14/38` fica a 3% disso **e** faz o
padrão de hoje ser exato nos dois sentidos (38 → 14 → 38), o que nenhum decimal
redondo consegue.

A faixa 16–72 vira **6–27** no menu. A seta anda de 1 em 1 na escala do menu; o
`Ctrl++` continua andando de 2 em 2 na do disco. As duas sobem, e nenhuma
precisa saber da outra.

**E o fator de cada mão.** A Tangerine é minúscula por pixel; uma Garamond a 38
px sairia gigante. Cada mão carrega uma escala, e o que o editor consome é
`handPixelSize = fontSize × escala da mão` — Tangerine 1.0 (por definição:
é a régua), as outras medidas com `QFontMetrics.xHeight()` na implementação e
fixadas como constante, com o número medido anotado no comentário. Assim o
número do menu quer dizer *este tamanho aparente*, e trocar de mão não faz a
página saltar.

Duas consequências que precisam ser escritas, ou passam batidas:

- `DiaryPage.fontSize` deixa de ser `Preferences.fontSize` e passa a ser
  `Preferences.handPixelSize` — é ele que alimenta a fonte do editor e o
  `baseSize` do `ChapterFormatter`. O `Ctrl++`/`Ctrl+-` continua escrevendo em
  `Preferences.fontSize`, do outro lado da conversão.
- `Theme.titleFont` (44) e `Theme.subtitleFont` (28) são tamanhos escolhidos
  **para a Tangerine**, e essas duas fontes declaram `family: handFont`. Elas
  passam pela mesma escala, senão trocar de mão estoura os títulos. Os tamanhos
  que não são da mão — `fieldSize`, `noticeSize`, `toastSize` — ficam como
  estão: são texto de interface na fonte do sistema, e não seguem a caligrafia.

## Arquitetura

### `src/diario/theme.py` — novo, puro, sem Qt

Na linhagem de `crypto.py` e `chapters.py`: testável sem `QApplication`.

- `HANDS` — as quatro mãos: id, família, arquivo, escala.
- `SWATCHES` — os poços de cor oferecidos, por modo (ver abaixo).
- `palette(mode, paper, pen) -> dict[str, str]`.
- `stored_to_apparent`, `apparent_to_stored`, `clamp_apparent`.
- `parse_color(text) -> str | None` — aceita `#rrggbb`, devolve `None` no lixo.
- `defaults_for(mode) -> dict[str, str]` — o par padrão de cada modo.

Aritmética de RGB em tuplas, sem `QColor`: é meia dúzia de linhas e mantém o
módulo fora do Qt.

### `src/diario/preferences.py` — estendido

Continua o **único** que escreve o `preferences.json`. Ganha:

- `mode`, `hand`, `paperColor`, `penColor` (com `Signal` cada, como `fontSize`).
- `palette` — `Property(dict)` com a paleta inteira em hexadecimais.
- `handFamily` e `handPixelSize` — derivados, o que o QML consome.
- `swatches` — `Property(dict)` com os poços do modo atual, para o QML desenhar.

A leitura passa a ser **por chave**: cada uma parseia e cai no seu padrão
sozinha. Uma cor corrompida não leva junto a fonte e o tamanho, e um arquivo
antigo — só com `fontSize` — carrega inteiro, porque as chaves que faltam são
exatamente as que têm padrão.

### `src/diario/qml/Theme.qml` — de constantes a vocabulário

```qml
readonly property color paper: Preferences.palette.paper
readonly property color roll:  Preferences.palette.roll
// ...
readonly property string handFont: Preferences.handFamily
```

Os nomes ficam todos onde já estão, então **nenhuma das telas existentes é
tocada** — elas já leem `Theme`. É o barato do plano: a paleta vira viva num
arquivo só.

### O shader

`parchment.frag` troca os dois `vec3` fixos por uniforms, na única ordem que a
documentação do `ShaderEffect` permite (uniforms próprios **depois** de
`qt_Matrix` em 0 e `qt_Opacity` em 64):

```glsl
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 paperColor;
    vec4 edgeColor;
};
```

`Parchment.qml` declara `property color paperColor: Theme.paper` e
`property color edgeColor: Theme.ink` no `ShaderEffect`; o Qt casa propriedade
com membro **pelo nome**. Cores chegam pré-multiplicadas — para cores opacas
isso é a identidade, e o shader usa `.rgb`.

O grão, as manchas e a borda rasgada continuam calculados **por cima** da cor
escolhida, então papel preto envelhece igual ao bege.

Recompilar e commitar o `.qsb`, como já é o costume do projeto:

```
uv run pyside6-qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 \
    -o src/diario/qml/parchment.frag.qsb src/diario/shaders/parchment.frag
```

### O painel

`SettingsScroll.qml` — o mesmo `Parchment` deitado do `FilterScroll`,
`closable: false`, saindo da direita:

```qml
x: root.open ? root.parent.width - root.width : root.parent.width
```

Mesma largura e altura do painel da esquerda. Sem abas: uma coluna de cinco
linhas, rótulo à esquerda e controle à direita, cada uma aplicando **ao vivo**.
O projeto não tem botão de OK e não vai ganhar um.

Componentes novos, um por trabalho:

- `SettingsScroll.qml` — o pergaminho e as cinco linhas.
- `SwatchRow.qml` — os discos de cor mais o campo `#rrggbb`. Usado duas vezes
  (tinta e pergaminho).
- `SizeStepper.qml` — o número entre dois galões, e digitável.
- `HandList.qml` — as mãos, cada nome escrito na própria fonte: a amostra é o
  rótulo, e não há como escolher errado sem ver.

A linha **Luz** (Claro / Noturno) fica inline no `SettingsScroll`: parece as
abas do `FilterScroll`, mas uma aba é uma vista e um modo é uma escolha —
`Accessible.PageTab` contra `Accessible.RadioButton`. São doze linhas
semelhantes que **significam** coisas diferentes, e o projeto já decidiu antes
que uma affordance não deve querer dizer duas coisas.

### Os poços de cor

Cinco de cada, por modo. O primeiro de cada fileira é o padrão daquele modo.

| | Tinta (a caneta) | Pergaminho |
|---|---|---|
| **Claro** | nanquim `#000000`, sépia `#3a2418`, ferrogálica `#1f2a44`, sanguínea `#6b2a1f`, oliva `#2f3d22` | pergaminho `#d8c192`, marfim `#e8ddc4`, areia `#cbb488`, rosa antigo `#dcc3b0`, verde-chá `#c8cbb0` |
| **Noturno** | cal `#f0e6d2`, branco `#ffffff`, âmbar `#e8c07a`, azul-gelo `#cfe0f0`, cinza `#c9c9c9` | carvão `#141414`, tinta `#101823`, ardósia `#1e1e1e`, sépia escura `#241a10`, quase-preto `#0a0a0a` |

O primeiro poço de tinta do modo claro é o **preto de hoje**, não a sépia: a
sépia é a moldura impressa, e a caneta sempre foi preta.

### Os atalhos, e quem cede a vez

- **`Ctrl+Vírgula`** abre e fecha o painel de aparência.
- Abrir um painel **fecha o outro**: os dois cobrem as `EdgeZone` e nenhum dos
  dois é lugar de ler página.
- `Escape` fecha o que estiver aberto (a regra que hoje é `filters.open` passa
  a olhar os dois).
- Enquanto qualquer painel estiver aberto: `EdgeZone` desligadas, `←`/`→` sem
  virar página, `Ctrl+M` inerte. Com o painel da esquerda, `←`/`→` continuam
  trocando de vista; com o da direita, não fazem nada — não há vistas.

## O que pode dar errado

| Situação | O que acontece |
|---|---|
| `preferences.json` ilegível | tudo no padrão, sem diálogo de erro — a regra que o arquivo já segue |
| uma chave corrompida | só ela cai no padrão; as outras sobrevivem |
| arquivo antigo (só `fontSize`) | carrega inteiro; as chaves que faltam têm padrão |
| mão desconhecida no arquivo | volta para a Tangerine |
| arquivo de fonte ausente no sistema | o Qt cai na família seguinte; nada quebra |
| hexadecimal pela metade sendo digitado | o campo guarda o texto e só aplica quando vira `#rrggbb` completo — a página não pisca a cada tecla |
| tinta da cor do papel: o texto some | sem guarda de contraste, que seria paternalismo. Os poços são **discos**, não palavras: continuam visíveis em qualquer paleta, e um clique traz o padrão de volta. A saída de emergência é desenhada, não escrita |
| `home` sem permissão de escrita | a falha continua engolida: nada pode impedir alguém de escrever no diário |

## Testes

**`tests/test_theme.py`** — puro, sem Qt:

- `palette()` no padrão reproduz as constantes de hoje dentro de poucos pontos
  de RGB. *(É o teste que protege a cara do diário atual.)*
- `parse_color` recusa lixo, aceita `#rrggbb`, é indiferente a maiúsculas.
- `stored_to_apparent`/`apparent_to_stored` vão e voltam sem deriva, e prendem
  nos limites.
- O par padrão do noturno tem contraste suficiente entre papel e tinta.

**`tests/test_preferences.py`** — estendido:

- as chaves novas dão a volta pelo disco;
- um arquivo só com `fontSize` ainda carrega;
- lixo numa chave não derruba as outras;
- caminho não gravável não levanta exceção.

**QML** (`tests/test_settings_qml.py`, no molde do `test_diary_page_qml.py`):

- `Ctrl+Vírgula` abre e fecha;
- abrir um painel fecha o outro e desliga as `EdgeZone`;
- escolher Noturno muda `Theme.paper`;
- o campo hexadecimal só aplica quando completo;
- a seta do tamanho move o `Preferences.fontSize` na escala do menu.

**Dois testes de pixel**, porque foi olhando pixel que este projeto já pegou um
realce invisível:

- Escolher Noturno **escurece o pergaminho de verdade**. É o único teste que
  pega um `.qsb` recompilado errado: uniforms ignorados não quebram nada na
  compilação, só continuam pintando bege.
- Cada mão, no mesmo tamanho do menu, rende a mesma altura-de-x dentro de uma
  tolerância — o que garante que trocar de mão não faz a página saltar.

## Fora de escopo

- **Idioma** — spec próprio, junto do segundo idioma.
- **Fontes do sistema** — a lista é a das mãos embutidas, para que o diário
  fique igual em qualquer máquina e nenhuma escolha caia mal no pergaminho.
- **Roda de matiz** — os discos mais o campo hexadecimal cobrem tanto o gosto
  quanto a precisão; um seletor completo seria a maior peça de UI do projeto.
- **Tema seguindo o sistema operacional** — o diário decide a própria luz.
