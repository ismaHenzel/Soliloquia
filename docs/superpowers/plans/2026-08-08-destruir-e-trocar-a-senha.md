# Destruir e trocar a senha Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Dar ao diário duas operações que só ele poderia fazer — acabar consigo
mesmo e trocar a própria fechadura — no fim do pergaminho da direita, cada uma
atrás da senha atual.

**Architecture:** As duas abrem uma tela de janela inteira. A forma dessas telas
(fundo sangrado, pergaminho que desenrola, linha de erro, tremor) sai do
`PasswordScroll` para um `Threshold` compartilhado, e as três telas passam a ser
páginas finas sobre ele. No Python, nada é decriptado: a chave e as páginas já
estão em memória, então trocar a senha é derivar de novo e gravar, e destruir é
apagar dois arquivos na ordem certa.

**Tech Stack:** PySide6 (Qt 6), Python 3.12+, pytest, ruff, uv, PyInstaller.

Spec: [`2026-08-08-destruir-e-trocar-a-senha-design.md`](../specs/2026-08-08-destruir-e-trocar-a-senha-design.md)

## Global Constraints

- **Skills, invocadas antes da primeira linha, não depois:** `writing-python`
  para todo `.py`; `qt-qml` para todo `.qml`; `qt-qml-review` antes de cada
  commit que mexa em `.qml`. As duas de QML são do plugin
  `qt-development-skills`.
- **Código, nomes e comentários em inglês.** Mensagens de commit em português.
- **Baseline: 479 testes passando em ~70s** (`uv run pytest -q`). O número sobe
  quando a task acrescenta testes, e nunca desce.
- **Todo `.qml` novo entra no `qmldir` e no `docs/mapa.html` na mesma task.**
  Não é zelo: `tests/contracts/test_qmldir.py` e `tests/contracts/test_map.py`
  ficam vermelhos até isso acontecer.
- **Toda chave de texto nova entra nos três idiomas** (`pt`, `en`, `es`) em
  `src/diario/core/strings.py`, na mesma task. `tests/core/test_strings.py`
  reprova uma que falte, e reprova também uma chave que o store emita ou o QML
  peça sem existir.
- **Imports internos absolutos** (`from diario.core.page import Page`).
- **`uv run ruff format . && uv run ruff check .` limpo** ao fim de cada task.
- **Cada task termina em commit**, com a suíte verde.

## O que já existe e não se reescreve

- `Parchment` aceita `horizontal`, `rollProgress`, `closable`,
  `closeDescription`, e emite `closeRequested` e `rolledShut`.
- `DiaryStore` guarda `_Sealed(key, salt)` enquanto destrancado, e `_save_sync()`
  grava o que está em memória.
- `_write_encrypted` rotaciona o `.bak` a cada gravação.
- O rodapé discreto do diário é `DiaryPage.toastKey` + `toastDetail`.

---

### Task 1: `InkAction`, a palavra que se pode apertar

O `SelectionActions` já traz esse controle como `component Option` inline. As
duas linhas do painel e os quatro botões das telas novas precisam dele. Extrair
antes evita escrever a quarta cópia.

Sem comportamento novo: os testes da barra de seleção que já existem são a
testemunha.

**Files:**
- Create: `src/diario/qml/Diario/shared/InkAction.qml`
- Modify: `src/diario/qml/Diario/pages/diary/components/SelectionActions.qml`
- Modify: `src/diario/qml/Diario/qmldir`
- Modify: `docs/mapa.html`

**Interfaces:**
- Consumes: nada.
- Produces: `InkAction` — `required property string label`,
  `required property string description`, `signal activated()`. As tasks 4, 5 e 6
  usam os três.

- [ ] **Step 1: Confirmar o baseline**

Run: `uv run pytest -q`
Expected: `479 passed`

- [ ] **Step 2: Criar o componente**

Create `src/diario/qml/Diario/shared/InkAction.qml`:

```qml
import QtQuick
import Diario

// A word with enough room around it to be aimed at, rather than a word.
//
// A MouseArea and not a HoverHandler, because one of its homes is the bar over
// the text field: a handler would let the field's own I-beam and its
// click-to-place-the-caret reach straight through it. Only an item that takes
// the press stops that.
Item {
    id: root

    required property string label
    required property string description

    signal activated()

    implicitWidth: caption.implicitWidth + 20
    implicitHeight: caption.implicitHeight + 12

    Accessible.role: Accessible.Button
    Accessible.name: root.description
    Accessible.onPressAction: root.activated()

    Text {
        id: caption

        anchors.centerIn: parent
        text: root.label
        textFormat: Text.PlainText
        font.pixelSize: Theme.fieldSize
        color: Theme.ink
        opacity: target.containsMouse ? 1 : 0.75

        Accessible.ignored: true

        Behavior on opacity { NumberAnimation { duration: 120 } }
    }

    MouseArea {
        id: target

        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor

        onClicked: root.activated()
    }
}
```

- [ ] **Step 3: Declarar no `qmldir`**

Em `src/diario/qml/Diario/qmldir`, acrescente na lista do bloco `shared/`,
mantendo-a alfabética entre `InkField` e `LanguagePicker`:

```
InkAction 1.0 shared/InkAction.qml
```

- [ ] **Step 4: Fazer o `SelectionActions` usar o componente**

Em `src/diario/qml/Diario/pages/diary/components/SelectionActions.qml`:

Troque as duas ocorrências de `Option {` por `InkAction {` (linhas 46 e 60), e
**apague o bloco inteiro** `// A word with enough room around it...` mais
`component Option: Item { ... }` (linhas 71–111), deixando o `}` final do
arquivo.

- [ ] **Step 5: Rodar os testes da barra de seleção**

Run: `uv run pytest tests/qml/test_diary_page.py -q -k selection_bar`
Expected: `4 passed` — `test_the_selection_bar_appears_only_with_a_selection`,
`..._takes_the_click_itself`, `..._creates_a_chapter`, `..._takes_a_chapter_back`.

Se `..._takes_the_click_itself` falhar, a `MouseArea` do `InkAction` não veio
junto: é ela que impede o I-beam do editor de atravessar a barra.

- [ ] **Step 6: Pôr no mapa**

Em `docs/mapa.html`, na constante `INDEX`, logo depois da linha de
`shared/InkField.qml`:

```js
    ["shared/InkAction.qml", Q, "Uma palavra com espaço em volta para ser mirada: as ações da barra de seleção e das telas de senha.", [], "diary", "d-sel"],
```

E na região `d-sel`, acrescente ao fim do `what`:

```
" As duas palavras são InkAction, o mesmo controle que as telas de senha usam."
```

- [ ] **Step 7: Rodar a suíte e o lint**

```bash
uv run pytest -q
uv run ruff format . && uv run ruff check .
uv run pyside6-qmllint -I src/diario/qml $(find src/diario/qml -name '*.qml')
```
Expected: `479 passed`; ruff limpo; qmllint só com o aviso conhecido
`ChapterFormatter is not resolved`.

- [ ] **Step 8: Revisar o QML**

Invoque a skill `qt-qml-review` sobre
`src/diario/qml/Diario/shared/InkAction.qml` e
`src/diario/qml/Diario/pages/diary/components/SelectionActions.qml`.
Aplique o que ela apontar com confiança alta; anote o resto no relatório.

- [ ] **Step 9: Commit**

```bash
git add -A
git commit -m "refactor: solte do SelectionActions a palavra que se pode apertar

Ela era um component inline, e as duas linhas novas do painel mais os
quatro botões das telas de senha fariam dela quatro cópias. A barra de
seleção continua sendo a testemunha de que nada mudou."
```

---

### Task 2: `Threshold`, a forma de uma tela de janela inteira

O `PasswordScroll` tem sessenta linhas de fundo, pergaminho, desenrolar e tremor
que as duas telas novas precisam iguais. Elas saem para um componente, e o
`PasswordScroll` fica com o que é dele: a senha.

Sem comportamento novo. `tests/qml/test_password.py` é a testemunha, e **nenhuma
asserção dele pode ser editada**. Se uma precisar, pare: deixou de ser extração.

**Files:**
- Create: `src/diario/qml/Diario/shared/Threshold.qml`
- Modify: `src/diario/qml/Diario/pages/password/PasswordScroll.qml`
- Modify: `src/diario/qml/Diario/qmldir`
- Modify: `docs/mapa.html`

**Interfaces:**
- Consumes: nada da task 1.
- Produces: `Threshold` — `required property url background`;
  `property real sheetHeight: 280`; `property bool closable: false`;
  `property string closeDescription: ""`; conteúdo padrão (os filhos vão para uma
  `Column` centrada); `signal rolledShut()`; `function shake()`.
  As tasks 4, 5 e 6 constroem sobre ele.

- [ ] **Step 1: Criar o componente**

Create `src/diario/qml/Diario/shared/Threshold.qml`:

```qml
pragma ComponentBehavior: Bound

import QtQuick
import Diario

// The shape every full-window screen shares: a backdrop dimmed behind a scroll
// lying on its side, which unrolls itself on arrival and shakes when what was
// typed into it was refused.
//
// It knows nothing about passwords, about the store, or about which screen it
// is. What goes inside is the caller's, and so is the decision that something
// was wrong -- this only knows how to say so with a movement.
Item {
    id: root

    required property url background

    // The sheet's height. The default is the unlock scroll's; a screen with
    // more in it raises this rather than re-deriving the proportion.
    property real sheetHeight: 280

    // Both rods become a way out when the caller wants one.
    property bool closable: false
    property string closeDescription: ""

    default property alias content: form.data

    // Raised once the two rods have met, for the caller to leave by.
    signal rolledShut()

    function shake() {
        shakeAnim.restart()
    }

    Image {
        id: backdrop

        anchors.fill: parent
        source: root.background
        sourceSize.width: root.width
        sourceSize.height: root.height
        fillMode: Image.PreserveAspectCrop
        asynchronous: true

        onStatusChanged: if (backdrop.status === Image.Error)
                             console.warn("threshold backdrop failed to load:",
                                          backdrop.source)
    }

    Rectangle {
        anchors.fill: parent
        color: Theme.scrim
        opacity: 0.45
    }

    Parchment {
        id: scroll

        horizontal: true
        rollProgress: 1
        closable: root.closable
        closeDescription: root.closeDescription
        anchors.centerIn: parent
        width: Math.min(parent.width * 0.62, 560)

        // The fixed height is the intended proportion; the second term only
        // takes over if the form ever outgrows it.
        height: Math.max(root.sheetHeight, form.implicitHeight + 120)
        transform: Translate { id: shakeShift }

        Component.onCompleted: unroll.start()

        // The scroll may still be opening when a rod is tapped, and both
        // animations drive the same number: the entrance has to give way.
        onCloseRequested: {
            unroll.stop()
            scroll.close()
        }
        onRolledShut: root.rolledShut()

        Column {
            id: form

            // An Enter landing mid-animation would act and swap the screen
            // underneath, and the closing would arrive afterwards.
            enabled: !scroll.closing
            anchors.centerIn: parent
            spacing: 10
        }
    }

    // The scroll opens itself: arriving from a screen just closed this carries
    // that gesture through, and on a cold start it is the app's first breath.
    NumberAnimation {
        id: unroll

        target: scroll
        property: "rollProgress"
        to: 0
        duration: 700
        easing.type: Easing.OutQuad
    }

    SequentialAnimation {
        id: shakeAnim

        loops: 2

        NumberAnimation {
            target: shakeShift
            property: "x"
            from: 0
            to: -10
            duration: 40
        }
        NumberAnimation {
            target: shakeShift
            property: "x"
            from: -10
            to: 10
            duration: 80
        }
        NumberAnimation {
            target: shakeShift
            property: "x"
            from: 10
            to: 0
            duration: 40
        }
    }
}
```

- [ ] **Step 2: Declarar no `qmldir`**

Em `src/diario/qml/Diario/qmldir`, no bloco `shared/`:

```
Threshold 1.0 shared/Threshold.qml
```

- [ ] **Step 3: Reescrever o `PasswordScroll` sobre o `Threshold`**

Substitua **todo** o conteúdo de
`src/diario/qml/Diario/pages/password/PasswordScroll.qml` por:

```qml
pragma ComponentBehavior: Bound

import QtQuick
import Diario

Item {
    id: root

    readonly property bool registering: DiaryStore.state === "first_run"

    // The key and the detail are held; the line itself is a binding on
    // `Strings.text`, so it retranslates on its own. The language picker sits
    // eight points under this red line -- assigning a finished string would
    // leave "Wrong password" standing on an otherwise Portuguese scroll.
    // The detail is the operating system's own message out of an exception,
    // and is deliberately left as it came.
    property string errorKey: ""
    property string errorDetail: ""
    readonly property string errorText: {
        if (root.errorKey === "")
            return ""
        const said = Strings.text[root.errorKey]
        return root.errorDetail === "" ? said : said + ": " + root.errorDetail
    }

    // Raised once the two rods have met. Main.qml darkens the screen and leaves.
    signal quitRequested()

    Threshold {
        id: threshold

        anchors.fill: parent
        background: root.registering ? Theme.assets + "register_bg.jpg"
                                     : Theme.assets + "unlock_bg.jpg"
        sheetHeight: root.registering ? 400 : 280
        closable: true
        closeDescription: Strings.text.closeAndQuit

        onRolledShut: root.quitRequested()

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "Diário Antigo"
            textFormat: Text.PlainText
            font: Theme.titleFont
            color: Theme.ink
        }

        Text {
            readonly property bool subtitleShown: true

            anchors.horizontalCenter: parent.horizontalCenter
            text: root.registering ? Strings.text.createPassword
                                   : Strings.text.enterPassword
            textFormat: Text.PlainText
            font: Theme.subtitleFont
            color: Theme.ink
        }

        InkField {
            id: password

            anchors.horizontalCenter: parent.horizontalCenter
            focus: true

            onAccepted: root.submit()
        }

        InkField {
            id: confirmation

            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.registering
            placeholderText: Strings.text.confirmPassword
            placeholderTextColor: Theme.inkFaint

            onAccepted: root.submit()
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.registering
            width: 280
            wrapMode: Text.WordWrap
            horizontalAlignment: Text.AlignHCenter
            text: Strings.text.noRecovery
            textFormat: Text.PlainText
            font.pixelSize: Theme.fineSize
            color: Theme.inkMuted
        }

        Text {
            readonly property bool errorShown: true

            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.errorText !== ""
            width: 280
            wrapMode: Text.WordWrap
            horizontalAlignment: Text.AlignHCenter
            text: root.errorText
            textFormat: Text.PlainText
            font.pixelSize: Theme.noticeSize
            font.bold: true
            color: Theme.danger
        }

        LanguagePicker {
            readonly property bool languagesShown: true

            anchors.horizontalCenter: parent.horizontalCenter
        }
    }

    Connections {
        target: DiaryStore

        // The store reports what went wrong, not how to say it: the key is
        // kept as it came, for `errorText` to look up in whatever language is
        // in force at the moment it is read.
        function onErrorOccurred(key, detail) {
            root.errorKey = key
            root.errorDetail = detail
            password.text = ""
            confirmation.text = ""
            password.forceActiveFocus()
            threshold.shake()
        }
    }

    function submit() {
        // Clearing the error means clearing the key: the line is a binding.
        root.errorKey = ""
        root.errorDetail = ""
        if (root.registering) {
            if (password.text !== confirmation.text) {
                root.errorKey = "passwordsDoNotMatch"
                confirmation.text = ""
                threshold.shake()
                return
            }
            DiaryStore.createPassword(password.text)
        } else {
            DiaryStore.unlock(password.text)
        }
    }
}
```

- [ ] **Step 4: Rodar a testemunha**

Run: `uv run pytest tests/qml/test_password.py -q`
Expected: todos passando, sem uma asserção editada.

Se algum falhar por não achar um item: os marcadores `subtitleShown`,
`errorShown` e `languagesShown` são como os testes localizam esses três `Text`.
Eles têm que sobreviver à mudança de lugar, e no bloco acima sobrevivem.

- [ ] **Step 5: Provar que o tremor continua ligado**

O tremor não tem teste próprio, e sair do arquivo é justamente onde ele se
perderia em silêncio. Confira à mão que a chamada existe:

```bash
grep -n 'threshold.shake()' src/diario/qml/Diario/pages/password/PasswordScroll.qml
```
Expected: duas linhas — uma no `onErrorOccurred`, outra no `submit`.

- [ ] **Step 6: Pôr no mapa**

Em `docs/mapa.html`, na `INDEX`, depois da linha de `shared/Theme.qml`:

```js
    ["shared/Threshold.qml", Q, "A forma de uma tela de janela inteira: fundo, pergaminho deitado, desenrolar e o tremor da recusa.", [], "locked", "pw-sheet"],
```

E na região `pw-sheet`, acrescente `"shared/Threshold.qml"` ao array `also`.

- [ ] **Step 7: Suíte, lint e revisão**

```bash
uv run pytest -q
uv run ruff format . && uv run ruff check .
uv run pyside6-qmllint -I src/diario/qml $(find src/diario/qml -name '*.qml')
```
Expected: `479 passed`; ruff limpo; qmllint sem novidade.

Depois invoque `qt-qml-review` sobre `shared/Threshold.qml` e
`pages/password/PasswordScroll.qml`.

- [ ] **Step 8: Commit**

```bash
git add -A
git commit -m "refactor: dê um nome à forma que toda tela de janela inteira tem

Fundo, pergaminho deitado, desenrolar e tremor eram sessenta linhas
dentro da tela de senha, e as duas telas novas precisam das mesmas.
Agora são um Threshold, e a tela de senha ficou com o que é dela."
```

---

### Task 3: Os três slots do store

Nada de QML. Comportamento novo de verdade, então TDD de verdade: o teste
primeiro, visto falhar, e o passo de falsificação no fim.

**Files:**
- Modify: `src/diario/bridge/diary_store.py`
- Modify: `src/diario/core/strings.py`
- Test: `tests/bridge/test_diary_store.py`

**Interfaces:**
- Consumes: nada.
- Produces: `DiaryStore.verifyPassword(str) -> bool`,
  `DiaryStore.changePassword(str) -> bool`, `DiaryStore.destroy() -> bool`, e
  `backup_of(Path) -> Path` no mesmo módulo. As tasks 5 e 6 chamam os três
  primeiros pelo QML.

- [ ] **Step 1: Escrever os testes, antes de qualquer implementação**

Acrescente ao fim de `tests/bridge/test_diary_store.py`:

```python
# ------------------------------------------------- changing the password


def test_the_right_password_is_recognised(tmp_path):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    store.createPassword("segredo")

    assert store.verifyPassword("segredo") is True
    assert store.verifyPassword("outra") is False
    assert store.verifyPassword("") is False


def test_a_locked_diary_recognises_nothing(tmp_path):
    """There is no key in memory to compare against, and no file is read."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")

    assert store.verifyPassword("segredo") is False


def test_the_new_password_opens_the_diary_and_the_old_one_does_not(tmp_path):
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")

    assert store.changePassword("outra") is True
    store.finalize()

    reopened = DiaryStore(data_file=path)
    assert reopened.unlock("outra") is True
    assert reopened.currentText == "meu texto secreto"

    stale = DiaryStore(data_file=path)
    assert stale.unlock("segredo") is False


def test_the_old_password_is_left_no_copy_to_open(tmp_path):
    """The .bak is a whole diary under the password just abandoned."""
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    store.createPassword("segredo")
    store.setCurrentText("primeiro")
    store.saveNow()
    store.setCurrentText("segundo")

    store.changePassword("outra")

    assert not backup_of(path).exists()


def test_an_empty_new_password_is_refused(tmp_path):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    store.createPassword("segredo")

    assert store.changePassword("") is False
    assert store.verifyPassword("segredo") is True, "the old key was thrown away"


# ------------------------------------------------------ destroying it all


def test_destroying_takes_both_files(tmp_path):
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    store.createPassword("segredo")
    store.setCurrentText("primeiro")
    store.saveNow()
    store.setCurrentText("segundo")
    store.saveNow()

    assert store.destroy() is True

    assert not path.exists()
    assert not backup_of(path).exists(), "the diary is still on disk, encrypted"


def test_destroying_starts_the_diary_over(tmp_path):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")

    store.destroy()

    assert store.state == "first_run"
    assert store.pageCount == 0
    assert store.currentText == ""


def test_a_write_in_flight_does_not_bring_the_diary_back(tmp_path):
    """The one ordering that matters.

    A save already on the worker finishes after the files are unlinked and
    writes the diary straight back, which is a destruction that undoes itself
    a moment later. Draining before deleting is what stops it.
    """
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")
    store.saveNow()  # queued on the worker, may not have landed yet

    store.destroy()

    assert not path.exists()
    assert not backup_of(path).exists()


def test_a_diary_created_after_a_destruction_still_reaches_the_disk(tmp_path):
    """`shutdown` closes the executor for good; without a new one the save is
    a no-op and the loss is silent."""
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    store.createPassword("segredo")
    store.destroy()

    assert store.createPassword("nova") is True
    store.setCurrentText("começando de novo")
    store.finalize()

    reopened = DiaryStore(data_file=path)
    assert reopened.unlock("nova") is True
    assert reopened.currentText == "começando de novo"
```

E acrescente `backup_of` ao import do topo do arquivo, ao lado de `DiaryStore`:

```python
from diario.bridge.diary_store import DiaryStore, backup_of
```

- [ ] **Step 2: Rodar e ver falhar**

Run: `uv run pytest tests/bridge/test_diary_store.py -q -k "password or destroy"`
Expected: FALHA — `ImportError: cannot import name 'backup_of'`.

- [ ] **Step 3: `backup_of`, e o `_rotate_backup` passando por ele**

Em `src/diario/bridge/diary_store.py`, acrescente `import hmac` ao bloco de
imports da biblioteca padrão, e substitua `_rotate_backup`:

```python
def backup_of(path: Path) -> Path:
    """Where `_rotate_backup` keeps the previous good file."""

    return path.with_suffix(path.suffix + ".bak")


def _rotate_backup(path: Path) -> None:
    """Keep the previous good file as `<name>.bak` before it is overwritten."""

    if path.exists():
        shutil.copy2(path, backup_of(path))
```

- [ ] **Step 4: Os três slots**

Em `src/diario/bridge/diary_store.py`, logo depois do `lock()` (que termina com
`self._announce_reload()`), acrescente:

```python
    @Slot(str, result=bool)
    def verifyPassword(self, password: str) -> bool:
        """Whether `password` is the one this diary is sealed with.

        Derives with the salt already in memory: no read, no decryption. And
        `compare_digest` rather than `==`, because comparing secrets by
        equality answers in how long it takes how much of the guess was right.
        """
        if self._state != STATE_UNLOCKED or self._sealed is None:
            return False

        return hmac.compare_digest(
            crypto.derive_key(password, self._sealed.salt), self._sealed.key
        )

    @Slot(str, result=bool)
    def changePassword(self, password: str) -> bool:
        """Seal the diary again under a new password.

        Nothing is decrypted: the pages are already here. A new salt, a new
        key, one write.

        The old `.bak` goes afterwards. It is a whole diary under the password
        being abandoned, and leaving it would make the change a gesture -- the
        corruption message this app shows names that very file as the way
        back. The cost is a short while with no copy, until the next save
        writes one under the new key.
        """
        if not password:
            self.errorOccurred.emit("emptyPassword", "")
            return False
        if self._state != STATE_UNLOCKED or self._sealed is None:
            return False

        salt = crypto.generate_salt()
        self._sealed = _Sealed(crypto.derive_key(password, salt), salt)
        self._save_sync()
        backup_of(self._data_file).unlink(missing_ok=True)

        return True

    @Slot(result=bool)
    def destroy(self) -> bool:
        """Erase the diary from the disk and from memory, and start over.

        The order is the whole of it:

        1. stop the timer, so nothing new is scheduled;
        2. change the state, so `_can_save` refuses anything new;
        3. drain the worker, so a write already in flight lands *before* the
           files go -- one that landed after would put the diary back;
        4. only then delete, both files;
        5. wipe what is in memory;
        6. give the session a new worker, because `shutdown` closes the old one
           for good and a password created a moment from now has to be able to
           save.

        The screen does not swap here: `Main.qml` is showing a threshold, and a
        threshold outranks the state. It swaps when the caller closes it.
        """
        if self._closed:
            return False

        self._autosave.stop()
        self._set_state(STATE_FIRST_RUN)
        self._executor.shutdown(wait=True)
        self._executor = ThreadPoolExecutor(max_workers=1)

        try:
            self._data_file.unlink(missing_ok=True)
            backup_of(self._data_file).unlink(missing_ok=True)
        except OSError as exc:
            self.errorOccurred.emit("destroyFailed", str(exc))
            return False

        self._pages = []
        self._index = 0
        self._sealed = None
        self._corrupted = False

        self._announce_reload()

        return True
```

- [ ] **Step 5: A chave nova nos três idiomas**

`destroy` emite `destroyFailed`, e `test_every_key_the_store_reports_exists`
varre o código do store atrás de `.emit("chave")`. Sem a chave nas três tabelas
esse teste fica vermelho.

Em `src/diario/core/strings.py`, acrescente a `TEXTS`, junto das outras
mensagens de falha de cada idioma:

```python
        # pt
        "destroyFailed": "Não foi possível apagar o diário",
        # en
        "destroyFailed": "The diary could not be erased",
        # es
        "destroyFailed": "No se pudo borrar el diario",
```

- [ ] **Step 6: Rodar e ver passar**

```bash
uv run pytest tests/bridge/test_diary_store.py -q -k "password or destroy"
uv run pytest tests/core/test_strings.py -q
```
Expected: os dois verdes.

- [ ] **Step 7: Falsificar a ordem do `destroy`**

O teste da gravação em voo é a razão de os seis passos existirem. Prove que ele
prende:

```bash
uv run python - <<'EOF'
from pathlib import Path
p = Path("src/diario/bridge/diary_store.py")
s = p.read_text()
s = s.replace("""        self._executor.shutdown(wait=True)
        self._executor = ThreadPoolExecutor(max_workers=1)
""", "")
p.write_text(s)
EOF
uv run pytest tests/bridge/test_diary_store.py -q -k "in_flight or after_a_destruction"
```
Expected: **FALHA** em pelo menos um dos dois. Se os dois passarem, os testes não
prendem a ordem e é isso que precisa ser consertado, não o código. Desfaça:

```bash
git checkout src/diario/bridge/diary_store.py
```

- [ ] **Step 8: Falsificar o `.bak`**

```bash
uv run python - <<'EOF'
from pathlib import Path
p = Path("src/diario/bridge/diary_store.py")
s = p.read_text()
s = s.replace('        backup_of(self._data_file).unlink(missing_ok=True)\n\n        return True',
              '\n        return True', 1)
p.write_text(s)
EOF
uv run pytest tests/bridge/test_diary_store.py -q -k old_password_is_left_no_copy
```
Expected: **FALHA**. Desfaça com `git checkout src/diario/bridge/diary_store.py`.

- [ ] **Step 9: Suíte, lint, revisão**

```bash
uv run pytest -q
uv run ruff format . && uv run ruff check .
```
Expected: `489 passed` (os 479 mais os dez novos); ruff limpo.

Invoque `writing-python` para reler `diary_store.py` e os testes novos.

- [ ] **Step 10: Commit**

```bash
git add -A
git commit -m "feat: deixe o diário trocar a própria fechadura e acabar consigo

Nada é decriptado: as páginas já estão em memória, então trocar a senha é
derivar de novo e gravar. E conferir a senha compara digests com
compare_digest, porque comparar segredo com == responde no tempo quanto
do palpite estava certo.

Destruir apaga os dois arquivos: o .bak é um diário inteiro sob a senha
que se acabou de abandonar. A ordem dos seis passos existe contra uma
corrida -- apagar antes de drenar deixa uma gravação em voo recriar o
arquivo, e a destruição se desfaz sozinha um instante depois."
```

---

### Task 4: A seção no painel, e as duas telas se abrindo

A partir daqui é interface. Esta task entrega o caminho inteiro **vazio**:
as duas palavras no fim do painel, os dois sinais, o eixo novo do `Main`, e duas
telas que abrem e cancelam sem fazer mais nada. As tasks 5 e 6 as preenchem.

**Files:**
- Create: `src/diario/assets/destroy_bg.jpg`
- Create: `src/diario/qml/Diario/pages/destroy/DestroyScroll.qml`
- Create: `src/diario/qml/Diario/pages/password/ChangePasswordScroll.qml`
- Create: `tests/qml/test_thresholds.py`
- Modify: `src/diario/core/strings.py`
- Modify: `src/diario/qml/Diario/Main.qml`
- Modify: `src/diario/qml/Diario/pages/diary/DiaryPage.qml`
- Modify: `src/diario/qml/Diario/pages/diary/components/settings/SettingsScroll.qml`
- Modify: `src/diario/qml/Diario/qmldir`
- Modify: `src/diario/assets/ART_SOURCES.md`
- Modify: `docs/mapa.html`

**Interfaces:**
- Consumes: `InkAction` (task 1) e `Threshold` (task 2).
- Produces: `Main.threshold` — string, `""` | `"destroy"` | `"changePassword"`;
  `DiaryPage.destroyRequested()` e `DiaryPage.passwordChangeRequested()`;
  `DestroyScroll` e `ChangePasswordScroll`, cada um com `signal dismissed()`.
  As tasks 5 e 6 preenchem as duas telas.

- [ ] **Step 1: Baixar e preparar a imagem**

```bash
curl -sS -A "diario-antigo (asset)" \
  -o /tmp/seppuku.jpg \
  https://upload.wikimedia.org/wikipedia/commons/e/ec/Seppuku-2.jpg
uv run python - <<'EOF'
from PySide6.QtGui import QImage
img = QImage("/tmp/seppuku.jpg")
img.save("src/diario/assets/destroy_bg.jpg", "JPG", 82)
print(img.width(), "x", img.height())
EOF
ls -lh src/diario/assets/destroy_bg.jpg
```
Expected: `1104 x 1539`, e o arquivo na faixa de 300–400 KB, como os outros três
fundos. Se sair acima de 500 KB, baixe a qualidade para 75 e repita.

- [ ] **Step 2: Registrar a procedência**

Em `src/diario/assets/ART_SOURCES.md`, depois da linha do `register_bg.jpg`:

```markdown
- `destroy_bg.jpg` — Utagawa Kunikazu (歌川国員), aluno de Kunisada, série
  *Tōsei buyūden* ("Histórias de guerreiros de hoje"), era Kaei (anos 1850).
  Domínio público (PD-Art, PD-old-70). Via Wikimedia Commons:
  File:Seppuku-2.jpg (1104×1539), recomprimido para ficar na faixa dos outros
  fundos.
```

- [ ] **Step 3: As chaves nos três idiomas**

Em `src/diario/core/strings.py`, acrescente a cada um dos três dicionários de
`TEXTS`. Português:

```python
        # the diary itself
        "theDiary": "O diário",
        "changePassword": "Trocar a senha",
        "destroyDiary": "Destruir o diário",
        "destroyTitle": "Destruir o diário",
        "destroyAsk": "Informe a senha para continuar",
        "destroySure": "Isto apaga tudo o que foi escrito, para sempre. Não há cópia e não há volta.",
        "destroyConfirm": "Destruir",
        "changePasswordTitle": "Trocar a senha",
        "currentPasswordAsk": "Informe a senha atual",
        "newPassword": "A senha nova",
        "confirmNewPassword": "confirme a senha nova",
        "changeConfirm": "Trocar",
        "passwordChanged": "A senha foi trocada",
        "keepGoing": "Continuar",
        "goBack": "Voltar",
        "cancel": "Cancelar",
```

Inglês:

```python
        "theDiary": "The diary",
        "changePassword": "Change the password",
        "destroyDiary": "Destroy the diary",
        "destroyTitle": "Destroy the diary",
        "destroyAsk": "Enter the password to go on",
        "destroySure": "This erases everything written, for good. There is no copy and no way back.",
        "destroyConfirm": "Destroy",
        "changePasswordTitle": "Change the password",
        "currentPasswordAsk": "Enter the current password",
        "newPassword": "The new password",
        "confirmNewPassword": "confirm the new password",
        "changeConfirm": "Change",
        "passwordChanged": "The password was changed",
        "keepGoing": "Continue",
        "goBack": "Back",
        "cancel": "Cancel",
```

Espanhol:

```python
        "theDiary": "El diario",
        "changePassword": "Cambiar la contraseña",
        "destroyDiary": "Destruir el diario",
        "destroyTitle": "Destruir el diario",
        "destroyAsk": "Escriba la contraseña para continuar",
        "destroySure": "Esto borra todo lo escrito, para siempre. No hay copia ni vuelta atrás.",
        "destroyConfirm": "Destruir",
        "changePasswordTitle": "Cambiar la contraseña",
        "currentPasswordAsk": "Escriba la contraseña actual",
        "newPassword": "La contraseña nueva",
        "confirmNewPassword": "confirme la contraseña nueva",
        "changeConfirm": "Cambiar",
        "passwordChanged": "La contraseña fue cambiada",
        "keepGoing": "Continuar",
        "goBack": "Volver",
        "cancel": "Cancelar",
```

- [ ] **Step 4: As duas telas, ainda vazias**

Create `src/diario/qml/Diario/pages/destroy/DestroyScroll.qml`:

```qml
pragma ComponentBehavior: Bound

import QtQuick
import Diario

// Ending the diary, on a print of a man ending himself. The image is the whole
// of the warning: no sentence on this screen says as much as it does.
Item {
    id: root

    // Raised when this screen is done with, whatever the reason: `Main.qml`
    // puts the threshold away and the state below decides what shows.
    signal dismissed()

    Threshold {
        id: threshold

        anchors.fill: parent
        background: Theme.assets + "destroy_bg.jpg"
        sheetHeight: 320

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Strings.text.destroyTitle
            textFormat: Text.PlainText
            font: Theme.titleFont
            color: Theme.ink
        }

        InkAction {
            anchors.horizontalCenter: parent.horizontalCenter
            label: Strings.text.cancel
            description: Strings.text.cancel

            onActivated: root.dismissed()
        }
    }
}
```

Create `src/diario/qml/Diario/pages/password/ChangePasswordScroll.qml`:

```qml
pragma ComponentBehavior: Bound

import QtQuick
import Diario

// Giving the diary a password again, on the print of the first day, because it
// is the same act.
Item {
    id: root

    // Carries the key of what to say on the diary's own footer, or "" for
    // nothing to say. `Main.qml` hands it to the page.
    signal dismissed(string noticeKey)

    Threshold {
        id: threshold

        anchors.fill: parent
        background: Theme.assets + "register_bg.jpg"
        sheetHeight: 360

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Strings.text.changePasswordTitle
            textFormat: Text.PlainText
            font: Theme.titleFont
            color: Theme.ink
        }

        InkAction {
            anchors.horizontalCenter: parent.horizontalCenter
            label: Strings.text.cancel
            description: Strings.text.cancel

            onActivated: root.dismissed("")
        }
    }
}
```

- [ ] **Step 5: Declarar as duas no `qmldir`**

Em `src/diario/qml/Diario/qmldir`:

```
ChangePasswordScroll 1.0 pages/password/ChangePasswordScroll.qml
DestroyScroll 1.0 pages/destroy/DestroyScroll.qml
```

- [ ] **Step 6: Os dois sinais no `DiaryPage`**

Em `src/diario/qml/Diario/pages/diary/DiaryPage.qml`, logo depois de
`signal lockRequested()`:

```qml
    // Both are answered by Main.qml, which is the only thing that can put a
    // screen in front of this one. The panel raises them without knowing that.
    signal destroyRequested()
    signal passwordChangeRequested()
```

- [ ] **Step 7: O eixo novo do `Main`**

Em `src/diario/qml/Diario/Main.qml`, dentro do `Window`, antes do `Loader`:

```qml
    // Which threshold is open, or "" for none. The two of them are modes of an
    // unlocked session and not states of the store, so they cannot be read off
    // `DiaryStore.state` -- it says "unlocked" the whole time either is up.
    // A threshold outranks the state: that is what lets `destroy()` set the
    // state to first_run without the screen changing under the hand that
    // called it.
    property string threshold: ""
```

E o `sourceComponent` do `Loader` passa a ser:

```qml
        sourceComponent: {
            if (root.threshold === "destroy")
                return destroyScreen
            if (root.threshold === "changePassword")
                return changePasswordScreen
            return DiaryStore.state === "unlocked" ? diaryPage : passwordScreen
        }
```

E os `Component` no fim do arquivo passam a ser:

```qml
    Component {
        id: passwordScreen

        PasswordScroll {
            onQuitRequested: leave.start()
        }
    }

    Component {
        id: diaryPage

        DiaryPage {
            onLockRequested: putAway.start()
            onDestroyRequested: root.threshold = "destroy"
            onPasswordChangeRequested: root.threshold = "changePassword"
        }
    }

    Component {
        id: destroyScreen

        DestroyScroll {
            onDismissed: root.threshold = ""
        }
    }

    Component {
        id: changePasswordScreen

        ChangePasswordScroll {
            onDismissed: (noticeKey) => {
                root.threshold = ""
                root.pendingNotice = noticeKey
            }
        }
    }
```

E, junto da propriedade `threshold`:

```qml
    // What the diary should say on its footer once it is back on screen. Held
    // here because the page that shows it does not exist yet at the moment the
    // threshold closes.
    property string pendingNotice: ""
```

O `diaryPage` recebe o aviso ao nascer:

```qml
        DiaryPage {
            Component.onCompleted: {
                if (root.pendingNotice !== "") {
                    toastKey = root.pendingNotice
                    root.pendingNotice = ""
                }
            }

            onLockRequested: putAway.start()
            onDestroyRequested: root.threshold = "destroy"
            onPasswordChangeRequested: root.threshold = "changePassword"
        }
```

- [ ] **Step 8: A seção no painel**

Em `src/diario/qml/Diario/pages/diary/components/settings/SettingsScroll.qml`,
acrescente ao `root` os dois sinais, junto de `chooseMode`/`chooseEdges`:

```qml
    signal destroyRequested()
    signal passwordChangeRequested()
```

E, dentro do `GridLayout` `rows`, depois do bloco do `LanguagePicker`:

```qml
            // The panel stops being about how the diary looks here. A rule
            // across both columns says so, because the two words below undo
            // the diary rather than dress it.
            Rectangle {
                Layout.columnSpan: 2
                Layout.fillWidth: true
                Layout.topMargin: 6
                Layout.preferredHeight: 1
                color: Theme.inkFaint
            }

            RowLabel { text: Strings.text.theDiary }

            Column {
                spacing: 6

                InkAction {
                    label: Strings.text.changePassword
                    description: Strings.text.changePassword

                    onActivated: root.passwordChangeRequested()
                }

                InkAction {
                    label: Strings.text.destroyDiary
                    description: Strings.text.destroyDiary

                    onActivated: root.destroyRequested()
                }
            }
```

E, no `DiaryPage.qml`, o `SettingsScroll` repassa os dois:

```qml
        onPasswordChangeRequested: {
            settings.close()
            root.passwordChangeRequested()
        }
        onDestroyRequested: {
            settings.close()
            root.destroyRequested()
        }
```

- [ ] **Step 9: Escrever os testes do caminho**

Create `tests/qml/test_thresholds.py`:

```python
"""The two screens reached from the foot of the appearance panel.

They are modes of an unlocked session rather than states of the store, so the
window has to be asked which threshold is open -- `DiaryStore.state` says
"unlocked" the whole time either of them is on screen.
"""

from helpers.qmltree import find as _find
from helpers.qmltree import find_all as _find_all
from helpers.qmltree import has_property as _has_property
from helpers.qmltree import spin as _spin
from helpers.qmltree import until as _until
from PySide6.QtCore import QMetaObject

from diario.bridge.diary_store import DiaryStore
from diario.core.strings import TEXTS


def _settings(root):
    return _find(root, _has_property("swatchesShown"))


def _open_settings(root):
    panel = _settings(root)
    QMetaObject.invokeMethod(panel, "toggle")
    assert _until(lambda: panel.property("open") is True)
    _spin()
    return panel


def test_the_panel_offers_both_at_its_foot(tmp_path, ui):
    """Named by key rather than by sentence: the app starts in English unless
    the machine says otherwise, so asserting on Portuguese would pass or fail
    by locale."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    panel = _open_settings(root)
    labels = {
        child.property("label")
        for child in _find_all(panel, _has_property("label"))
    }

    for key in ("changePassword", "destroyDiary"):
        wording = {table[key] for table in TEXTS.values()}
        assert labels & wording, f"no word in the panel says {key}"


def test_asking_to_destroy_opens_the_destroy_screen(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    page = _find(root, _has_property("fontSize"))
    QMetaObject.invokeMethod(page, "destroyRequested")
    _spin()

    assert root.property("threshold") == "destroy"
    assert store.state == "unlocked", "the store has no business changing yet"


def test_asking_to_change_the_password_opens_that_screen(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    page = _find(root, _has_property("fontSize"))
    QMetaObject.invokeMethod(page, "passwordChangeRequested")
    _spin()

    assert root.property("threshold") == "changePassword"


def test_cancelling_a_threshold_gives_the_diary_back(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")
    _spin()

    page = _find(root, _has_property("fontSize"))
    QMetaObject.invokeMethod(page, "destroyRequested")
    _spin()

    root.setProperty("threshold", "")
    _spin()

    assert _find(root, _has_property("fontSize")) is not None, "the page never came back"
    assert store.currentText == "meu texto secreto", "the text did not survive"
```

- [ ] **Step 10: Rodar e ver falhar, depois passar**

```bash
uv run pytest tests/qml/test_thresholds.py -q
```
Antes dos steps 4–8: FALHA. Depois deles: `4 passed`.

- [ ] **Step 11: Pôr no mapa**

Em `docs/mapa.html`, na `INDEX`, depois da linha de `pages/password/PasswordScroll.qml`:

```js
    ["pages/password/ChangePasswordScroll.qml", Q, "Trocar a senha: a atual, depois a nova duas vezes.", ["DiaryStore", "Strings"], "diary", "t-diary"],
    ["pages/destroy/DestroyScroll.qml", Q, "Destruir o diário: a senha, depois a certeza.", ["DiaryStore", "Strings"], "diary", "t-diary"],
```

E acrescente a região nova ao painel de aparência, ao fim do array
`SCREENS.diary.settings.regions`:

```js
          { id: "t-diary", name: "O diário: trocar a senha e destruir", box: [6, 96, 88, 3], cls: "fill-gold",
            file: "pages/diary/components/settings/SettingsScroll.qml", tag: "O diário",
            what: "As duas palavras no pé do pergaminho, atrás de um traço que diz que aqui o painel deixa de ser aparência. Cada uma abre uma tela de janela inteira, e o caminho passa pelo DiaryPage e pelo Main — o painel não sabe que elas existem.",
            also: ["pages/destroy/DestroyScroll.qml", "pages/password/ChangePasswordScroll.qml", "shared/Threshold.qml", "shared/InkAction.qml"],
            types: ["Strings"] },
```

Ajuste as caixas de `t-lang` para `[6, 85, 88, 8]` para abrir espaço.

- [ ] **Step 12: Suíte, lint, revisão, proxy**

```bash
uv run pytest -q
uv run ruff format . && uv run ruff check .
uv run pyside6-qmllint -I src/diario/qml $(find src/diario/qml -name '*.qml')
timeout 120 uv run python /tmp/claude-1000/-home-linuxzinho-coding-diario-antigo/7da2e9c3-e2c3-48b1-9f6a-76c63dbbaccb/scratchpad/visual_proxy.py
```
Expected: `493 passed`; ruff limpo; qmllint sem novidade; o proxy verde.

Invoque `qt-qml-review` sobre os arquivos QML tocados.

- [ ] **Step 13: Commit**

```bash
git add -A
git commit -m "feat: abra no pé do painel o caminho para as duas telas novas

Um traço, o título O diário, e duas palavras. O painel raia os dois
pedidos sem saber que existem telas: quem responde é o Main, que ganhou
um segundo eixo -- um limiar aberto vence o estado do store, e é isso
que vai permitir ao destroy mudar o estado sem trocar a tela debaixo da
mão que o chamou.

As telas abrem e cancelam, e não fazem mais nada ainda."
```

---

### Task 5: A tela de destruir

**Files:**
- Modify: `src/diario/qml/Diario/pages/destroy/DestroyScroll.qml`
- Test: `tests/qml/test_thresholds.py`

**Interfaces:**
- Consumes: `DiaryStore.verifyPassword`, `DiaryStore.destroy` (task 3);
  `Threshold`, `InkAction`; `signal dismissed()` (task 4).
- Produces: nada que outra task use.

- [ ] **Step 1: Escrever os testes**

Acrescente a `tests/qml/test_thresholds.py`:

```python
def _destroy_screen(root):
    return _find(root, _has_property("asking"))


def _open_destroy(root):
    page = _find(root, _has_property("fontSize"))
    QMetaObject.invokeMethod(page, "destroyRequested")
    _spin()
    screen = _destroy_screen(root)
    assert screen is not None, "the destroy screen never loaded"
    return screen


def test_the_wrong_password_does_not_get_past_the_first_step(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    screen = _open_destroy(root)
    screen.setProperty("typed", "errada")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()

    assert screen.property("asking") is True, "a wrong password reached the question"
    assert store.state == "unlocked"


def test_the_right_password_reaches_the_question_but_destroys_nothing(tmp_path, ui):
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    root = ui.load(store)
    store.createPassword("segredo")
    store.saveNow()
    _spin()

    screen = _open_destroy(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()

    assert screen.property("asking") is False, "the question never came"
    assert path.exists(), "the diary went before anybody said yes"


def test_confirming_destroys_the_diary_and_asks_for_a_new_password(tmp_path, ui):
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")
    store.saveNow()
    _spin()

    screen = _open_destroy(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    QMetaObject.invokeMethod(screen, "confirm")
    _spin(600)

    assert not path.exists()
    assert store.state == "first_run"
    assert root.property("threshold") == "", "the threshold stayed up"
    assert _find(root, _has_property("registering")) is not None, (
        "the screen that asks for a new password never came"
    )


def test_escape_backs_out_of_the_destroy_screen(tmp_path, ui):
    """Escape closes every other panel in this app; a screen that swallowed it
    would be the first thing here with no way out but the mouse."""
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    root = ui.load(store)
    store.createPassword("segredo")
    store.saveNow()
    _spin()

    screen = _open_destroy(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    assert screen.property("asking") is False

    QMetaObject.invokeMethod(screen, "back")
    _spin()
    assert screen.property("asking") is True, "escape did not step back"

    QMetaObject.invokeMethod(screen, "back")
    _spin()
    assert root.property("threshold") == "", "escape did not leave"
    assert path.exists(), "backing out destroyed the diary"
```

- [ ] **Step 2: Rodar e ver falhar**

Run: `uv run pytest tests/qml/test_thresholds.py -q -k "step or question or Confirming or confirming"`
Expected: FALHA — o `asking` não existe.

- [ ] **Step 3: Escrever a tela**

Substitua **todo** o conteúdo de
`src/diario/qml/Diario/pages/destroy/DestroyScroll.qml`:

```qml
pragma ComponentBehavior: Bound

import QtQuick
import Diario

// Ending the diary, on a print of a man ending himself. The image carries the
// warning: no sentence here says as much as it does.
//
// Two steps and not one. The password proves who is at the keyboard -- the
// diary was already open, so anyone sitting down would have got this far --
// and the question after it is the one that asks whether this was meant.
Item {
    id: root

    // Which of the two steps is on screen. Named for what it does rather than
    // for a number, so the tests read as the screen reads.
    property bool asking: true

    // The field's text, lifted to the root so a test can put a password in
    // without pretending to be a keyboard.
    property alias typed: password.text

    property string errorKey: ""
    readonly property string errorText: root.errorKey === ""
                                        ? "" : Strings.text[root.errorKey]

    signal dismissed()

    function submit() {
        root.errorKey = ""
        if (!DiaryStore.verifyPassword(password.text)) {
            root.errorKey = "wrongPassword"
            password.text = ""
            threshold.shake()
            return
        }
        root.asking = false
    }

    function confirm() {
        DiaryStore.destroy()
        root.dismissed()
    }

    // One step back, or out. Escape reaches this, and so does the second word
    // of the row, so both mean the same thing wherever you are.
    function back() {
        if (root.asking)
            root.dismissed()
        else
            root.asking = true
    }

    Shortcut {
        sequence: "Escape"

        onActivated: root.back()
    }

    Threshold {
        id: threshold

        anchors.fill: parent
        background: Theme.assets + "destroy_bg.jpg"
        sheetHeight: 340

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Strings.text.destroyTitle
            textFormat: Text.PlainText
            font: Theme.titleFont
            color: Theme.ink
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            width: 320
            wrapMode: Text.WordWrap
            horizontalAlignment: Text.AlignHCenter
            text: root.asking ? Strings.text.destroyAsk : Strings.text.destroySure
            textFormat: Text.PlainText
            font.pixelSize: root.asking ? Theme.fineSize : Theme.noticeSize
            font.bold: !root.asking
            color: root.asking ? Theme.inkMuted : Theme.danger
        }

        InkField {
            id: password

            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.asking
            focus: true

            onAccepted: root.submit()
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.errorText !== ""
            text: root.errorText
            textFormat: Text.PlainText
            font.pixelSize: Theme.noticeSize
            font.bold: true
            color: Theme.danger
        }

        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 18

            InkAction {
                label: root.asking ? Strings.text.keepGoing
                                   : Strings.text.destroyConfirm
                description: label

                onActivated: root.asking ? root.submit() : root.confirm()
            }

            InkAction {
                label: root.asking ? Strings.text.cancel : Strings.text.goBack
                description: label

                onActivated: root.back()
            }
        }
    }
}
```

- [ ] **Step 4: Rodar e ver passar**

Run: `uv run pytest tests/qml/test_thresholds.py -q`
Expected: `8 passed`.

- [ ] **Step 5: Falsificar a guarda da senha**

```bash
uv run python - <<'EOF'
from pathlib import Path
p = Path("src/diario/qml/Diario/pages/destroy/DestroyScroll.qml")
s = p.read_text()
p.write_text(s.replace("if (!DiaryStore.verifyPassword(password.text)) {", "if (false) {"))
EOF
uv run pytest tests/qml/test_thresholds.py -q -k wrong_password
```
Expected: **FALHA**. Desfaça:
`git checkout src/diario/qml/Diario/pages/destroy/DestroyScroll.qml`

- [ ] **Step 6: Suíte, lint, revisão, proxy**

```bash
uv run pytest -q
uv run ruff format . && uv run ruff check .
uv run pyside6-qmllint -I src/diario/qml $(find src/diario/qml -name '*.qml')
timeout 120 uv run python /tmp/claude-1000/-home-linuxzinho-coding-diario-antigo/7da2e9c3-e2c3-48b1-9f6a-76c63dbbaccb/scratchpad/visual_proxy.py
```
Expected: `497 passed`; tudo limpo.

Invoque `qt-qml-review` sobre `pages/destroy/DestroyScroll.qml`.

- [ ] **Step 7: Commit**

```bash
git add -A
git commit -m "feat: deixe o diário ser destruído, atrás da senha e de uma pergunta

A senha prova quem está no teclado -- o diário já estava aberto, então
quem sentasse na cadeira teria chegado até aqui. A pergunta depois dela é
a que checa se foi de propósito.

A xilogravura de Kunikazu carrega o aviso; nenhuma frase desta tela diz
tanto quanto ela."
```

---

### Task 6: A tela de trocar a senha

**Files:**
- Modify: `src/diario/qml/Diario/pages/password/ChangePasswordScroll.qml`
- Test: `tests/qml/test_thresholds.py`

**Interfaces:**
- Consumes: `DiaryStore.verifyPassword`, `DiaryStore.changePassword` (task 3);
  `Threshold`, `InkAction`; `signal dismissed(string noticeKey)` e
  `Main.pendingNotice` (task 4).
- Produces: nada que outra task use.

- [ ] **Step 1: Escrever os testes**

Acrescente a `tests/qml/test_thresholds.py`:

```python
def _change_screen(root):
    return _find(root, _has_property("confirming"))


def _open_change(root):
    page = _find(root, _has_property("fontSize"))
    QMetaObject.invokeMethod(page, "passwordChangeRequested")
    _spin()
    screen = _change_screen(root)
    assert screen is not None, "the change-password screen never loaded"
    return screen


def test_the_wrong_current_password_does_not_reach_the_new_one(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    screen = _open_change(root)
    screen.setProperty("typed", "errada")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()

    assert screen.property("confirming") is False


def test_new_passwords_that_disagree_are_refused(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    screen = _open_change(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    assert screen.property("confirming") is True

    screen.setProperty("fresh", "uma")
    screen.setProperty("again", "outra")
    QMetaObject.invokeMethod(screen, "commit")
    _spin()

    assert store.verifyPassword("segredo") is True, "the password changed anyway"


def test_changing_the_password_returns_to_the_diary_and_says_so(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")
    _spin()

    screen = _open_change(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    screen.setProperty("fresh", "nova")
    screen.setProperty("again", "nova")
    QMetaObject.invokeMethod(screen, "commit")
    _spin(600)

    assert store.verifyPassword("nova") is True
    assert store.verifyPassword("segredo") is False
    assert root.property("threshold") == ""

    page = _find(root, _has_property("fontSize"))
    assert page is not None, "the diary never came back"
    assert page.property("toastKey") == "passwordChanged"
    assert store.currentText == "meu texto secreto"


def test_escape_backs_out_of_the_change_screen(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    screen = _open_change(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    assert screen.property("confirming") is True

    QMetaObject.invokeMethod(screen, "back")
    _spin()
    assert screen.property("confirming") is False, "escape did not step back"

    QMetaObject.invokeMethod(screen, "back")
    _spin()
    assert root.property("threshold") == "", "escape did not leave"
    assert store.verifyPassword("segredo") is True, "backing out changed the password"
```

- [ ] **Step 2: Rodar e ver falhar**

Run: `uv run pytest tests/qml/test_thresholds.py -q -k "current_password or disagree or returns_to_the_diary"`
Expected: FALHA — `confirming` não existe.

- [ ] **Step 3: Escrever a tela**

Substitua **todo** o conteúdo de
`src/diario/qml/Diario/pages/password/ChangePasswordScroll.qml`:

```qml
pragma ComponentBehavior: Bound

import QtQuick
import Diario

// Giving the diary a password again, on the print of the first day, because it
// is the same act.
//
// The current password first, for the same reason the destroy screen asks: the
// diary was already open. Then the new one twice, which is the registration's
// own rule and needs no third question -- nothing is erased here.
Item {
    id: root

    // Past the current password and on to the new one.
    property bool confirming: false

    property alias typed: current.text
    property alias fresh: chosen.text
    property alias again: repeated.text

    property string errorKey: ""
    readonly property string errorText: root.errorKey === ""
                                        ? "" : Strings.text[root.errorKey]

    signal dismissed(string noticeKey)

    function submit() {
        root.errorKey = ""
        if (!DiaryStore.verifyPassword(current.text)) {
            root.errorKey = "wrongPassword"
            current.text = ""
            threshold.shake()
            return
        }
        root.confirming = true
    }

    function commit() {
        root.errorKey = ""
        if (chosen.text !== repeated.text) {
            root.errorKey = "passwordsDoNotMatch"
            repeated.text = ""
            threshold.shake()
            return
        }
        if (!DiaryStore.changePassword(chosen.text)) {
            root.errorKey = "emptyPassword"
            threshold.shake()
            return
        }
        root.dismissed("passwordChanged")
    }

    // One step back, or out -- the same wherever you are, by Escape or by the
    // second word of the row.
    function back() {
        if (root.confirming)
            root.confirming = false
        else
            root.dismissed("")
    }

    Shortcut {
        sequence: "Escape"

        onActivated: root.back()
    }

    Threshold {
        id: threshold

        anchors.fill: parent
        background: Theme.assets + "register_bg.jpg"
        sheetHeight: 380

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Strings.text.changePasswordTitle
            textFormat: Text.PlainText
            font: Theme.titleFont
            color: Theme.ink
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: root.confirming ? Strings.text.newPassword
                                  : Strings.text.currentPasswordAsk
            textFormat: Text.PlainText
            font: Theme.subtitleFont
            color: Theme.ink
        }

        InkField {
            id: current

            anchors.horizontalCenter: parent.horizontalCenter
            visible: !root.confirming
            focus: !root.confirming

            onAccepted: root.submit()
        }

        InkField {
            id: chosen

            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.confirming
            focus: root.confirming

            onAccepted: root.commit()
        }

        InkField {
            id: repeated

            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.confirming
            placeholderText: Strings.text.confirmNewPassword
            placeholderTextColor: Theme.inkFaint

            onAccepted: root.commit()
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.errorText !== ""
            width: 280
            wrapMode: Text.WordWrap
            horizontalAlignment: Text.AlignHCenter
            text: root.errorText
            textFormat: Text.PlainText
            font.pixelSize: Theme.noticeSize
            font.bold: true
            color: Theme.danger
        }

        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 18

            InkAction {
                label: root.confirming ? Strings.text.changeConfirm
                                       : Strings.text.keepGoing
                description: label

                onActivated: root.confirming ? root.commit() : root.submit()
            }

            InkAction {
                label: root.confirming ? Strings.text.goBack : Strings.text.cancel
                description: label

                onActivated: root.back()
            }
        }
    }
}
```

- [ ] **Step 4: Rodar e ver passar**

Run: `uv run pytest tests/qml/test_thresholds.py -q`
Expected: `12 passed`.

- [ ] **Step 5: Falsificar a guarda das senhas que não coincidem**

```bash
uv run python - <<'EOF'
from pathlib import Path
p = Path("src/diario/qml/Diario/pages/password/ChangePasswordScroll.qml")
s = p.read_text()
p.write_text(s.replace("if (chosen.text !== repeated.text) {", "if (false) {"))
EOF
uv run pytest tests/qml/test_thresholds.py -q -k disagree
```
Expected: **FALHA**. Desfaça:
`git checkout src/diario/qml/Diario/pages/password/ChangePasswordScroll.qml`

- [ ] **Step 6: Suíte, lint, revisão, proxy**

```bash
uv run pytest -q
uv run ruff format . && uv run ruff check .
uv run pyside6-qmllint -I src/diario/qml $(find src/diario/qml -name '*.qml')
timeout 120 uv run python /tmp/claude-1000/-home-linuxzinho-coding-diario-antigo/7da2e9c3-e2c3-48b1-9f6a-76c63dbbaccb/scratchpad/visual_proxy.py
```
Expected: `501 passed`; tudo limpo.

Invoque `qt-qml-review` sobre `pages/password/ChangePasswordScroll.qml`.

- [ ] **Step 7: Commit**

```bash
git add -A
git commit -m "feat: deixe a senha ser trocada sem o diário ser aberto de novo

A atual primeiro, pelo mesmo motivo do destruir: o diário já estava
aberto. Depois a nova duas vezes, que é a regra do registro e basta --
aqui nada é apagado, então não há terceira pergunta.

Volta para o diário com o aviso no rodapé. Silêncio depois de mexer numa
senha é o que faz alguém trocá-la de novo por via das dúvidas."
```

---

### Task 7: Fechar

**Files:**
- Modify: `docs/mapa.html` (se a revisão apontar algo)
- Verify: `diario.spec`

- [ ] **Step 1: A suíte inteira, duas vezes**

```bash
uv run pytest -q
uv run pytest -q
```
Expected: `501 passed` nas duas. Duas vezes porque
`tests/qml/test_settings.py::test_the_label_column_is_measured_rather_than_written_down`
é intermitente e conhecido; se for ele que falhar, rode isolado para confirmar e
**relate**, não conserte.

- [ ] **Step 2: A coleta**

Run: `uv run pytest --collect-only -q | tail -3`
Expected: `501 tests collected`. Menor significa pasta não coletada.

- [ ] **Step 3: O contrato do mapa**

Run: `uv run pytest tests/contracts/ -q`
Expected: verde — todo `.qml` novo está no mapa e no `qmldir`, e todo caminho
citado existe.

- [ ] **Step 4: O empacotamento**

```bash
uv run pyinstaller --noconfirm diario.spec 2>&1 | tail -3
ls dist/diario-antigo/_internal/qml/Diario/pages/destroy/
ls dist/diario-antigo/_internal/assets/destroy_bg.jpg
QT_QPA_PLATFORM=offscreen timeout 20 ./dist/diario-antigo/diario-antigo 2>&1; echo "EXIT=$?"
```
Expected: build sem erro; `DestroyScroll.qml` e a imagem no bundle;
**`EXIT=124`** (o `timeout` matando um processo que ficou de pé) é sucesso.
`EXIT=1` significa que o engine não carregou.

- [ ] **Step 5: O olho humano**

Este é o único passo que a máquina não faz. Peça:

```bash
uv run diario
```

- destrancar, `Ctrl+,`, rolar até o pé do pergaminho: o traço, **O diário**, e as
  duas palavras;
- *Trocar a senha*: a tela do primeiro dia, senha errada treme, senha certa leva
  aos dois campos, trocar volta ao diário com o aviso no rodapé;
- fechar o app, reabrir, destrancar com a senha nova;
- `Ctrl+,`, *Destruir o diário*: a xilogravura aparece **inteira e nítida**,
  senha, a pergunta em vermelho, *Voltar* desfaz, *Destruir* leva à tela de
  criar senha.

- [ ] **Step 6: Commit final, se algo foi ajustado**

```bash
git add -A
git commit -m "chore: feche o destruir e o trocar a senha"
```

---

## Encerramento

```bash
uv run pytest -q                    # 501 passed
uv run ruff check .                 # sem erros
uv run python tools/gen_qmltypes.py # cinco classes
uv run pyside6-qmllint -I src/diario/qml $(find src/diario/qml -name '*.qml')
git log --oneline -8
```

O gerador tem que continuar achando **cinco** classes: nenhuma task acrescenta
tipo à fronteira, só slots aos que já existem. Seis significaria que alguma
coisa foi parar em `bridge/` sem querer.
