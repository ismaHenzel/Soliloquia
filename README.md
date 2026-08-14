# Soliloquia

Diário pessoal de desktop com visual de pergaminho antigo, inspirado nos
diários de Marco Aurélio e Santo Agostinho. Uma página por dia, escrita em
Tangerine sobre papel envelhecido, tudo criptografado com AES-256-GCM.

## About

Long before anyone wrote for an audience, people wrote to be alone with
themselves. Marcus Aurelius kept his notes on campaign, addressed to no one.
Augustine wrote his confessions as an argument with his own memory. Soliloquia
is a diary built for that kind of writing — the laments, the doubts and the
thoughts you put down not to be read, but to face yourself.

It gives you one page per day on aged parchment, written in a real handwriting
face, with wavy highlights for the lines that matter and chapters that grow out
of the text itself. Every page is encrypted on disk with AES-256-GCM, unlocked
by a password only you hold: no account, no server, nothing leaving your
machine. There is no password recovery, and that is the point — the only reader
is you.

Speaks Portuguese, English and Spanish.

## Uso

- Na primeira execução, crie a senha do diário. **Não há recuperação:**
  se esquecer a senha, o diário está perdido para sempre.
- O app abre na página de hoje. **Todas as páginas são editáveis:** um capítulo
  começado ontem ainda recebe texto hoje, na página de ontem.
- **Navegação:** clique nas bordas esquerda/direita da janela, ou use as
  setas ← → (na página de hoje, pressione `Esc` antes, para soltar o cursor
  do texto).
  Depois de clicar dentro do texto, pressione `Esc` antes de usar as setas.
- **Destaques:** selecione um trecho e pressione `Ctrl+M` para aplicar ou
  remover um sublinhado ondulado. Funciona também em páginas passadas.
- **Capítulos:** selecione um trecho e escolha "Criar Capítulo" na barra que
  aparece embaixo dele. O trecho vira o título — maior, com uma régua sépia — e
  o texto seguinte pertence a ele até o próximo capítulo ou até você usar
  "Finalizar Capítulo" no botão direito. O nome do capítulo é o próprio texto:
  corrigir o título o renomeia em toda parte. Selecionar de novo um título já
  marcado troca esse mesmo botão por "Desmarcar Capítulo" — a volta de um
  capítulo criado por engano, que leva o capítulo e não o que está escrito.
- **Na mesa:** um óculos no canto inferior esquerdo abre a busca e um tinteiro
  no canto inferior direito abre a aparência — os mesmos painéis dos atalhos
  abaixo, para quem prefere o mouse.
- **Busca (`Ctrl+P`):** um pergaminho sai da lateral esquerda com três vistas —
  um calendário (clique num dia escrito para ir até ele), uma busca por palavra
  (que ignora acento e caixa e leva direto ao trecho) e a lista de capítulos.
  `←` `→` trocam de vista, `Esc` ou `Ctrl+P` fecham.
- **Aparência (`Ctrl+,`):** um pergaminho sai da borda direita — abri-lo fecha
  o da busca, e vice-versa — com oito linhas: a **luz** (claro ou noturno),
  a **mão** entre quatro caligrafias embutidas (a lista mostra três e rola até
  as outras), o **tamanho** da letra, a **cor da caneta**, a **cor do papel**
  (cada cor tem cinco poços prontos e um campo para o hexadecimal exato), as
  **bordas** da folha, recortadas como papel rasgado ou retas, o **idioma** e,
  atrás de um traço no pé, **o diário** — as duas ações do item abaixo, que já
  não são aparência.
  As bordas valem para a página do diário; os dois painéis continuam
  rasgados, por serem móveis da mesa e não a página escrita. Cada modo lembra
  o seu próprio par de cores: escolher um pergaminho verde de dia não briga
  com o couro escuro da noite, e trocar de luz devolve o que ficou lá da
  última vez. `Esc` ou `Ctrl+,` fecham.
- **Trocar a senha e destruir o diário:** as duas palavras no pé do pergaminho
  de aparência. Cada uma abre uma tela de janela inteira e **pede a senha
  atual** antes de qualquer coisa — o diário já estava aberto, então quem
  sentasse na cadeira teria chegado até ali sem provar nada. Só depois vem o
  segundo passo: a nova senha, escrita duas vezes, ou a pergunta se é isso
  mesmo. `Esc` volta um passo e, no primeiro, sai da tela e devolve o diário
  com o texto onde estava.
- **Destruir apaga para sempre**, o `diary.enc` e a cópia `.bak` junto, sem
  recuperação nenhuma: o diário volta a pedir uma senha nova, como na primeira
  execução. Se algo impedir o apagamento — pasta somente-leitura, arquivo em
  uso — a tela continua ali e diz o que o sistema respondeu, em vez de dar o
  diário por destruído.
- **Trocar a senha apaga o `.bak`.** Ele é um diário inteiro sob a senha
  abandonada, e deixá-lo ali faria da troca um gesto — a mensagem de arquivo
  corrompido manda restaurar justamente esse arquivo. Até a gravação seguinte,
  portanto, não há cópia de segurança nenhuma.
- **Idioma:** o diário fala português, inglês ou espanhol, e a escolha vale
  para tudo — os painéis, os avisos e a data escrita no alto da folha. O
  seletor fica no pé do pergaminho que pede a senha e na última linha do
  pergaminho de aparência. Na primeira abertura o idioma é o do sistema; um
  sistema que fale outra língua abre em inglês.
- **Tamanho da letra:** `Ctrl +` aumenta e `Ctrl -` diminui a escrita
  (de 16 a 72 px). O tamanho escolhido é lembrado e vale nas próximas
  aberturas — é o mesmo ajuste da linha "Tamanho" no pergaminho de aparência,
  só que ali o número usa a régua que se reconhece de outros programas (14 por
  padrão), em vez do tamanho em pixels que o disco guarda.
- O texto é salvo automaticamente (sempre criptografado) enquanto você
  escreve e ao fechar. O arquivo fica em
  `~/.local/share/Soliloquia/diary.enc` (Linux), com uma cópia de
  segurança `.bak` da gravação anterior — que trocar a senha apaga, veja
  acima.
- Na mesma pasta fica `preferences.json`, com o tamanho da letra, a luz, a mão,
  o idioma, as bordas e o par de cores de cada modo. É o único arquivo em texto
  puro: não guarda nada do que você escreve.

## Desenvolvimento

```bash
uv sync --all-groups   # instala dependências
uv run soliloquia          # roda o app
uv run pytest          # roda os testes
uv run pytest --cov    # roda os testes e mede a cobertura
uv run ruff format .   # formata o Python
uv run ruff check .    # lint
```

A cobertura é instrumento, não meta: nenhum percentual reprova o build. Ela
serve para a pergunta "o que eu vou mexer tem teste?", que se faz antes de
mexer. Ela também não vê a falha mais comum aqui — uma linha executada por um
teste que não exige nada dela conta como coberta.

### O mapa da tela

[`docs/mapa.html`](docs/mapa.html) responde "quebrou isto na tela, qual arquivo
desenha?". Abre com duplo clique, sem servidor: clicando numa região das duas
telas, ela diz o arquivo QML responsável, os tipos de fronteira que ela alcança
e os módulos de `core/` por trás deles.

**Ele faz parte do projeto e tem que ser atualizado junto.** Um componente
novo, um arquivo movido, um pedaço da tela que passou a ser desenhado por outro
lugar, um painel com uma forma nova de abrir ou fechar — tudo isso entra no
mapa no mesmo commit da mudança. Um mapa errado não reclama: a página continua
renderizando e manda quem lê para um caminho que parou de existir.

`tests/contracts/test_map.py` cobre metade disso, falhando nos dois sentidos —
um `.qml` ou módulo em disco que ninguém nomeou no mapa, e um caminho nomeado
no mapa que não está em disco. A outra metade nenhum teste alcança: se os
óculos passarem a abrir a aparência, o mapa vai seguir dizendo que abrem a
busca, e a suíte fica verde.

### Verificação do QML

`DiaryStore`, `Preferences` e `HighlightMarker` chegam ao QML como o módulo
`Diary`, mas eles só existem quando o Python importa os decoradores
`@QmlElement`. O qmllint lê arquivos, não um interpretador rodando, então ele
precisa de uma descrição dos tipos em disco:

```bash
uv run python tools/gen_qmltypes.py   # regenera src/qml/Diary/
uv run pyside6-qmllint -I src/qml $(find src/qml -name '*.qml')
```

A descrição de tipos é gerada **dentro** do módulo, junto com o `qmldir` que
declara os arquivos QML. Dois módulos de mesmo nome em caminhos de import
diferentes não se fundem: separá-los faria o qmllint enxergar ou os tipos do
Python, ou os do QML, nunca os dois.

Rode o gerador sempre que mudar uma `Property`, `Signal` ou `Slot` exposta ao
QML — senão o qmllint checa o QML contra uma API desatualizada.

O `qmllint` do sistema (`/usr/bin/qmllint`) pode ser o do Qt 5, que só confere
sintaxe e passa em tudo. Use o `pyside6-qmllint` do venv.

### O shader do pergaminho

`src/shaders/parchment.frag` é a fonte; o que o QML carrega é o pacote
compilado ao lado dele, versionado. Depois de mexer no `.frag`:

```bash
uv run pyside6-qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 \
  -o src/qml/Diary/shared/parchment.frag.qsb \
  src/shaders/parchment.frag
```

Esqueça esse passo e nada quebra: um uniforme ignorado compila perfeitamente e
o pergaminho continua o de antes. É o que `tests/qml/test_parchment.py` pega.

## Empacotamento

```bash
uv run pyinstaller soliloquia.spec   # gera dist/soliloquia/
```

Rode o comando na plataforma alvo (Linux, Windows ou macOS) — PyInstaller
não faz cross-build.

## Licenças de assets

Veja `src/assets/ART_SOURCES.md` (fonte Tangerine sob SIL OFL 1.1;
gravuras ukiyo-e em domínio público).
