# Roadmap

Funcionalidades aceitas em princípio e **ainda não desenhadas**. Cada item
registra o porquê, o que o código já oferece de graça, o que falta construir e
as decisões de gesto que faltam tomar — o desenho de *onde* e *como* cada uma
entra na tela é justamente o que este documento deixa em aberto.

Nada aqui é um spec. Quando uma destas for escolhida, ela passa pelo
brainstorming normal e ganha o seu próprio
`docs/superpowers/specs/YYYY-MM-DD-<tema>-design.md`.

---

## 1. Auto-trancar por inatividade

### Por quê

Fechar o pergaminho já tranca o diário — chave e texto claro fora da memória —
mas só quando a pessoa se lembra de fechar. Levantar da mesa deixa o diário
aberto na tela, e aí a criptografia protege apenas o diário fechado. É o item
de maior valor por linha escrita: o gesto de trancar já existe inteiro, falta
só quem o dispare sozinho.

### O que já existe

- `DiaryStore.lock()` (`src/diario/diary_store.py:296`) — grava o pendente e
  descarta `_sealed`, `_pages` e `_index`.
- A sequência `putAway` em `src/diario/qml/Main.qml:43` — escurece, chama
  `lock()`, clareia com o pergaminho da senha desenrolando.
- `Parchment.close()` e o sinal `rolledShut()`, com `closing` desligando as
  `EdgeZone`, os atalhos e o `onCurrentPageChanged` enquanto o papel enrola.
- `Preferences` (`src/diario/preferences.py`) — o molde para guardar uma
  configuração nova em `preferences.json`, com `parse_*` puro, clamp e default.

Um `QTimer` reiniciado a cada tecla e chamando o mesmo caminho de fecho é,
mecanicamente, quase tudo.

### O que falta construir

- Onde o cronômetro mora: no `DiaryStore` (que já tem o `_autosave` como
  precedente de timer) ou no QML, junto do gesto que ele imita.
- Uma preferência de tempo limite, se o tempo for configurável — falta só a
  chave: o padrão de ficar em texto puro, sem nada do que se escreveu, é o
  mesmo que `Preferences` já segue para tudo que guarda hoje.

### Em aberto

- **O que conta como inatividade.** Só teclas no editor, ou também mover o
  mouse e virar páginas? Uma página passada sendo lida devagar não gera tecla
  nenhuma, e trancar no meio de uma leitura seria pior que não trancar.
- **Quanto tempo**, e se isso é ajustável ou uma constante. Desde o menu de
  aparência (`Ctrl+,`) o projeto tem onde pôr um ajuste destes, e o
  `preferences.json` já guarda mais que o tamanho da letra — o que sobra é
  decidir se o tempo merece uma linha lá.
- **Se avisa antes.** Trancar sem aviso pode engolir uma frase pela metade —
  ainda que `lock()` grave antes de apagar, quem estava pensando perde o fio.
  Um pergaminho que começa a enrolar sozinho e para se você tocar numa tecla é
  aviso e ação na mesma animação.
- **Perder o foco da janela e minimizar** são gatilhos da mesma família e
  precisam ser decididos junto: trancar ao trocar de janela é bem mais
  agressivo que trancar depois de dez minutos parado.
