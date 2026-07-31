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
- Uma preferência de tempo limite, se o tempo for configurável — `Preferences`
  hoje só guarda `fontSize`, e o padrão do arquivo é ser o único em texto puro
  sem nada do que se escreveu.

### Em aberto

- **O que conta como inatividade.** Só teclas no editor, ou também mover o
  mouse e virar páginas? Uma página passada sendo lida devagar não gera tecla
  nenhuma, e trancar no meio de uma leitura seria pior que não trancar.
- **Quanto tempo**, e se isso é ajustável ou uma constante. Sendo ajustável,
  falta decidir por onde se ajusta: o projeto não tem tela de configuração e
  não quer botões.
- **Se avisa antes.** Trancar sem aviso pode engolir uma frase pela metade —
  ainda que `lock()` grave antes de apagar, quem estava pensando perde o fio.
  Um pergaminho que começa a enrolar sozinho e para se você tocar numa tecla é
  aviso e ação na mesma animação.
- **Perder o foco da janela e minimizar** são gatilhos da mesma família e
  precisam ser decididos junto: trancar ao trocar de janela é bem mais
  agressivo que trancar depois de dez minutos parado.

---

## 2. Chegar numa página distante

Um problema, duas entradas possíveis: **por data** e **por busca de palavra**.
Ficam no mesmo item porque, por baixo, são a mesma tela e a mesma máquina —
uma lista de datas candidatas que ao ser escolhida salta para a página.

### Por quê

A navegação é `←` `→` de uma página em uma, e as `EdgeZone` viram uma página
por clique. Depois de um ano de escrita, alcançar março são trezentos cliques.
É o único problema do app que **piora com o uso**: cada dia escrito afasta um
pouco mais o passado.

Busca e exportação estavam em "fora de escopo (YAGNI)" no spec de 2026-07-19.
O YAGNI valia contra o diário de cinco páginas, não contra o de quinhentas —
mas a decisão de reabrir isso é consciente, não um esquecimento do spec.

### O que já existe

- Quando destrancado, `_pages` tem **todo o texto claro em memória**. Buscar é
  varrer uma lista de dicionários: não há I/O, não há decriptação por página,
  não há índice para manter. É de graça.
- `format_date_pt()` (`src/diario/diary_store.py:90`) já escreve a data por
  extenso em português, do jeito que o cabeçalho mostra.
- `Parchment.qml` funciona em `horizontal: true` e já é reutilizado em dois
  tamanhos — a `PasswordScroll` é a prova de que um pergaminho pequeno com um
  campo de texto dentro dele já é um padrão do projeto.
- `turnAnim` (`src/diario/qml/DiaryPage.qml:151`) anima qualquer troca de
  página vinda de `currentPageChanged`, venha ela de onde vier.

### O que falta construir

No store, três coisas que hoje não existem:

- **Saltar para um índice.** Só há `goPrevious()` e `goNext()`
  (`src/diario/diary_store.py:345-358`), e `currentIndex` é uma `Property` de
  leitura. Falta um `goToIndex(int)` ou `goToDate(str)`.
- **Expor as datas escritas.** Nenhuma propriedade lista as páginas; o QML só
  alcança a página corrente. Um calendário ou uma lista precisa do conjunto de
  datas que existem — lembrando que só existem páginas dos dias em que houve
  escrita, mais a de hoje.
- **A busca em si**, como função pura sobre `list[Page]`, testável sem senha e
  sem arquivo — o mesmo corte que `load_pages()` e `toggle_range()` já usam.

### Em aberto — e é aqui que está o desenho

- **Uma entrada ou duas.** Se a mesma tela aceita "12 de março" e "gratidão",
  ela precisa adivinhar o que foi digitado. Se são duas telas, são dois gestos
  para inventar e memorizar.
- **Por onde ela chega.** As opções que o projeto já sugere, nenhuma óbvia:
  um atalho (a linguagem do `Ctrl+M` e do `Ctrl+±`); a data do cabeçalho
  virando alvo de hover (bonito, mas é a única coisa clicável dentro do papel);
  uma terceira `EdgeZone` no topo ou na base (coerente com o que existe, mas as
  bordas de cima e de baixo são onde estão as madeiras do pergaminho, que agora
  fecham o diário — dois gestos discretos disputando a mesma região).
- **Como ela aparece.** Um pergaminho pequeno por cima, como a senha; ou a
  própria página enrolando para dar lugar à lista. O segundo é mais bonito e
  reusa o `rollProgress`, mas mistura o gesto de fechar com o de navegar.
- **O que a lista mostra.** Datas por extenso, ou a data mais o trecho onde a
  palavra aparece? Trecho com a palavra em volta é muito mais útil e é a
  primeira vez que o app mostraria texto de uma página fora dela.
- **Se a busca acha o que está destacado.** Os destaques são intervalos por
  página; procurar "só nos trechos que eu marquei" é uma feature diferente e
  provavelmente melhor do que a busca livre — decidir se cabe, e se cabe agora.
- **Se navegar por data pode alcançar um dia sem página.** Um calendário mostra
  o mês inteiro e convida a clicar num dia vazio, que não existe como página e
  não pode ser criado (só hoje é editável). Ou os dias vazios não são
  clicáveis, ou não há calendário — só a lista do que foi escrito.

---

## Nota sobre a suíte

`uv run pytest` não terminou em 600 s aqui e foi morto (exit 143), então o
estado atual dos testes está desconhecido — os testes de pixel do QML são o
custo. Quem for mexer em qualquer coisa deste roadmap vai rodar a suíte muitas
vezes; vale medir onde está o tempo antes.
