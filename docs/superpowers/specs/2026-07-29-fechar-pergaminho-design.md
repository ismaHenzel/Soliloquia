# Fechar o pergaminho: trancar o diário e sair

## Objetivo

Clicar numa das madeiras de um pergaminho enrola o papel até as duas se
encostarem. O que vem depois depende de qual pergaminho:

- **na página do diário**, a tela escurece, o diário é trancado — chave e texto
  claro fora da memória — e a tela de senha volta com o seu próprio pergaminho
  desenrolando;
- **na tela de senha**, a tela escurece e o aplicativo fecha.

## Comportamento

O ponteiro sobre qualquer uma das duas madeiras vira mãozinha. Não há outra
pista visual: é o mesmo grau de discrição das `EdgeZone`, que só revelam a seta
no hover.

Ao toque, o papel se enrola em 750 ms (`Easing.InOutQuad`). A madeira que fica
parada é a primeira — a de cima no diário, a da esquerda na senha; a outra viaja
até encostar nela. As duas ficam juntas por 120 ms, e então:

| | página do diário | tela de senha |
|---|---|---|
| antes de enrolar | o editor perde o foco | o formulário é desabilitado |
| depois das madeiras se juntarem | escurece em 260 ms | escurece em 260 ms |
| no escuro | `DiaryStore.lock()` | `Qt.quit()` |
| e então | clareia em 450 ms enquanto o pergaminho da senha desenrola em 700 ms | — |

Desabilitar o formulário não é zelo: um Enter no meio da animação destrancaria o
diário e trocaria a tela por baixo do véu, e o `Qt.quit()` chegaria depois — o
aplicativo abriria o diário e sairia.

O desenrolar da tela de senha roda também na abertura do aplicativo, decisão
aceita em troca de não precisar de um sinalizador de "chegamos aqui por um
fecho".

## Componentes

### `RollerGrip.qml` — a pega

Um `Item` invisível com cursor de mão, `Accessible.role: Button` e um sinal
`activated()` — a mesma forma que a `EdgeZone` já tinha. São duas por
pergaminho, uma sobre cada madeira, e por isso é arquivo próprio.

### `Parchment.qml` — o estado de enrolado e o gesto

Uma propriedade `rollProgress` (0 aberto, 1 fechado), da qual derivam três
efeitos:

- **a madeira de trás viaja.** `rollTravel = (horizontal ? width : height) − 2 ×
  rollerSize`, e o segundo `Roller` recua `rollTravel × rollProgress`. Em
  `rollProgress = 1` ele fica exatamente adjacente ao primeiro.
- **o papel encurta.** A margem final do `ShaderEffect` cresce na mesma medida.
  Quando fechado, a folha restante mede `rollerSize` e fica inteiramente
  coberta pelas duas madeiras empilhadas — nenhuma nesga de papel escapa.
- **o conteúdo é recortado, não amassado.** Um `Item { clip: true }` colado ao
  papel encolhe com ele; dentro dele o conteúdo guarda o tamanho de quando está
  aberto (`openContentLength`) e fica preso à borda da madeira parada. O texto
  não se move e vai sendo tapado, como uma persiana.

O recorte não é enfeite: se o conteúdo encolhesse junto com o papel, o
`ColumnLayout` e o `TextArea` da página do diário refluiriam a cada quadro da
animação. Com o tamanho congelado, o encolhimento se limita ao `ShaderEffect` e
ao `Item` que recorta.

A janela de recorte guarda a margem do lado parado e nenhuma do lado que viaja.
Com margem nos dois lados — como o conteúdo sempre teve — o texto sumia 65 px
antes da madeira que o engolia, e a página parecia estar sendo apagada à frente
do rolo em vez de passar por baixo dele.

A mecânica é a mesma nas duas orientações. Em `horizontal: true` o eixo é o x, a
madeira da esquerda fica parada e a da direita viaja — que é o desenrolar da
tela de senha.

O gesto de fechar também vive aqui, porque os dois pergaminhos fecham exatamente
igual: `close()` toca a animação de 750 ms mais a pausa e emite `rolledShut()`;
`closing` fica ligado desde o começo, para que um segundo toque não reinicie o
gesto pela metade e para que as telas saibam ficar paradas. Já `rollProgress`
continua público e escrevível: é por ele que a tela de senha faz a sua entrada,
que não é o mesmo gesto e tem o seu próprio tempo.

O sinal `closeRequested()` não é ligado a `close()` aqui de propósito. O que um
toque significa — e o que precisa acontecer antes — é assunto de cada tela.

### `DiaryPage.qml`

`closable: true`, e no `onCloseRequested` tira o foco do editor antes de fechar.
Enquanto `parchment.closing`, as `EdgeZone`, os atalhos e o
`onCurrentPageChanged` ficam desligados — uma virada de página tardia
reiniciaria a animação de virar no meio do fecho, e o `lock()` emite
`currentPageChanged` ao limpar as páginas. No `onRolledShut`, emite
`lockRequested()`.

### `PasswordScroll.qml`

Começa em `rollProgress: 1` e anima para 0 ao completar. No `onCloseRequested`
para essa animação de entrada antes de fechar: o pergaminho pode ainda estar se
abrindo quando uma madeira é tocada, e as duas animações escrevem o mesmo
número. No `onRolledShut`, emite `quitRequested()`.

### `Main.qml` — o escurecimento

O véu preto mora aqui, acima do `Loader`: dentro das telas ele seria destruído
junto com a própria tela que deveria estar escondendo. Duas sequências, o mesmo
véu — uma termina em `lock()` e clareia, a outra termina em `Qt.quit()`.

As telas alcançam essas animações por id, de dentro do `Component` que as
define; é para isso que o arquivo declara `pragma ComponentBehavior: Bound`.
Esta é a única lógica que `Main.qml` ganha, e é navegação entre telas de topo:
continua sendo um arquivo de bootstrap.

### `diary_store.py` — o slot `lock()`

Na ordem:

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
- `lock()` com o diário já trancado é inócuo;
- escrever depois de `lock()` não alcança o arquivo.

No QML (`tests/test_diary_page_qml.py`):

- os dois pergaminhos têm uma pega por madeira, cada uma com o seu nome;
- em `rollProgress = 1`, a madeira de trás fica adjacente à da frente;
- o papel encurta enquanto a altura do conteúdo não muda;
- acionar qualquer uma das duas pegas do diário termina em `state == "locked"`
  com a tela de senha de volta;
- o formulário da senha fica desabilitado enquanto o pergaminho se fecha, e o
  diário não abre no caminho da saída;
- uma madeira tocada durante o desenrolar de entrada ainda fecha o pergaminho;
- um teste de pixel, no espírito dos que já existem, provando que a metade de
  baixo do pergaminho realmente muda enquanto enrola. Toda essa animação pode
  passar em teste de propriedade e continuar invisível na tela — foi o que
  aconteceu com o marca-texto.

A saída do aplicativo tem processo próprio (`tests/quit_probe.py`), e o código
de saída dele é a asserção. Um `exec()` de verdade dentro da suíte compartilhada
não serve: depois que o quit derruba o que Qt não reconstrói, o primeiro quadro
da janela seguinte sai errado e os testes de pixel adiante quebram sem motivo
aparente. As esperas dos testes que fecham um pergaminho sem querer sair param
assim que a condição se cumpre, justamente para não atravessar o `Qt.quit()` que
vem a seguir.

## Convenções seguidas

Strings de interface ficam literais em português: o projeto não usa `qsTr()` em
nenhum arquivo. As animações usam `NumberAnimation` como o resto do projeto
(`turnAnim`, `toast`, `shake`), não os `Animator` de thread de render, que não
se combinam com o `ScriptAction` no meio das sequências do véu.
