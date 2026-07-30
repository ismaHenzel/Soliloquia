# Fechar o pergaminho para trancar o diário

## Objetivo

Clicar na madeira de cima do pergaminho, na página do diário, enrola o papel de
baixo para cima até as duas madeiras se encostarem. A tela escurece, o diário é
trancado — chave e texto claro fora da memória — e a tela de senha volta com o
seu próprio pergaminho desenrolando.

## Comportamento

1. O ponteiro sobre a madeira de cima vira mãozinha. Não há outra pista visual:
   é o mesmo grau de discrição das `EdgeZone`, que só revelam a seta no hover.
2. Ao toque, o editor perde o foco e o papel se enrola em 750 ms
   (`Easing.InOutQuad`). A madeira de cima fica parada; a de baixo sobe.
3. As duas madeiras ficam juntas por 120 ms.
4. A tela escurece até o preto em 260 ms.
5. `DiaryStore.lock()` grava, descarta a chave e as páginas, e volta ao estado
   `locked`.
6. A tela clareia em 450 ms enquanto o pergaminho da senha desenrola em 700 ms
   por baixo.

O desenrolar da tela de senha roda também na abertura do aplicativo, decisão
aceita em troca de não precisar de um sinalizador de "chegamos aqui por um
fecho".

## Componentes

### `Parchment.qml` — o estado de enrolado

Uma propriedade crua `rollProgress` (0 aberto, 1 fechado), **sem animação
embutida**: o tempo pertence a cada tela, porque as duas coreografias são
diferentes (a página do diário fecha, a de senha abre).

Dela derivam três efeitos:

- **a madeira de trás viaja.** `rollTravel = (horizontal ? width : height) − 2 ×
  rollerSize`, e o segundo `Roller` recua `rollTravel × rollProgress`. Em
  `rollProgress = 1` ele fica exatamente adjacente ao primeiro.
- **o papel encurta.** A margem final do `ShaderEffect` cresce na mesma medida.
  Quando fechado, a folha restante mede `rollerSize` e fica inteiramente
  coberta pelas duas madeiras empilhadas — nenhuma nesga de papel escapa.
- **o conteúdo é recortado, não amassado.** Um `Item { clip: true }` colado ao
  papel encolhe com ele; dentro dele o conteúdo guarda o tamanho de quando está
  aberto (`openContentWidth`/`openContentHeight`, derivados do tamanho total e
  das margens) e fica preso à borda da madeira parada. O texto não se move e
  vai sendo tapado, como uma persiana.

O recorte não é enfeite: se o conteúdo encolhesse junto com o papel, o
`ColumnLayout` e o `TextArea` da página do diário refluiriam a cada quadro da
animação. Com o tamanho congelado, o encolhimento se limita ao `ShaderEffect` e
ao `Item` que recorta.

A mecânica é a mesma nas duas orientações. Em `horizontal: true` o eixo é o x, a
madeira da esquerda fica parada e a da direita viaja — que é o desenrolar da
tela de senha.

Para o toque, três membros novos: `closable` (liga um alvo de input invisível
sobre a madeira parada, com cursor de mão, `Accessible.role: Button` e
`Accessible.onPressAction`), `closeDescription` (o nome acessível) e o sinal
`closeRequested()`. `Roller.qml` não muda: continua sendo só desenho, sem saber
de input.

### `DiaryPage.qml` — a coreografia do fechar

`closable: true` e `closeDescription: "Fechar e trancar o diário"` no
pergaminho. Um `closing` guarda contra o clique repetido e desliga, enquanto
corre, as `EdgeZone`, os atalhos e o `onCurrentPageChanged` — uma virada de
página tardia reiniciaria a animação de virar no meio do fecho, e o `lock()` do
passo 5 emite `currentPageChanged` ao limpar as páginas.

A sequência anima `parchment.rollProgress` de 0 a 1, faz a pausa e emite
`lockRequested()`.

### `Main.qml` — o escurecimento

O véu preto mora aqui, acima do `Loader`: dentro da `DiaryPage` ele seria
destruído junto com a página na troca de tela, e o corte reapareceria. Uma
`SequentialAnimation` escurece, chama `DiaryStore.lock()` e clareia. A
`DiaryPage` alcança essa animação por escopo léxico, de dentro do `Component`
que a define — sem `Loader.item` nem `Connections` dinâmica.

Isto é a única lógica que `Main.qml` ganha, e é navegação entre telas de topo:
continua sendo um arquivo de bootstrap.

### `PasswordScroll.qml` — desenrola ao nascer

Começa em `rollProgress: 1` e anima para 0 ao completar.

### `diary_store.py` — o slot `lock()`

Não existe hoje. Na ordem:

1. para o autosave;
2. grava de forma síncrona, ainda no estado `unlocked`, porque `_can_save()`
   exige exatamente isso;
3. descarta `_sealed`, `_pages` e `_index`;
4. vai para `locked` e anuncia a recarga.

Descartar é o ponto da feature: trancar com o texto claro ainda em RAM não
trancaria nada. Uma gravação assíncrona já em voo não se machuca — ela recebeu
a própria cópia da chave e do payload. Chamar com o diário já trancado não faz
nada.

## Testes

No store (`tests/test_diary_store.py`):

- `lock()` grava o texto pendente antes de apagar a memória;
- depois de `lock()`, `state == "locked"` e `currentText` está vazio;
- `unlock()` em seguida devolve o texto;
- `lock()` com o diário já trancado é inócuo.

No QML (`tests/test_diary_page_qml.py`):

- em `rollProgress = 1`, a madeira de trás fica adjacente à da frente;
- acionar `closeRequested` na página do diário termina, passada a animação, em
  `state == "locked"` com a tela de senha de volta;
- a tela de senha não tem madeira clicável (`closable` falso);
- um teste de pixel, no espírito dos que já existem, provando que a metade de
  baixo do pergaminho realmente muda enquanto enrola. Toda essa animação pode
  passar em teste de propriedade e continuar invisível na tela — foi o que
  aconteceu com o marca-texto.

## Convenções seguidas

Strings de interface ficam literais em português: o projeto não usa `qsTr()` em
nenhum arquivo. As animações usam `NumberAnimation` como o resto do projeto
(`turnAnim`, `toast`, `shake`), não os `Animator` de thread de render, que não
se combinam com o `ScriptAction` no meio da sequência do véu.
