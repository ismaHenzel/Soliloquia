# Três idiomas: o diário fala português, inglês e espanhol

## Objetivo

O diário inteiro passa a falar uma língua entre três — português, inglês e
espanhol — escolhida em dois lugares:

- **Na tela da senha**, no pé do pergaminho: no primeiro cadastro e também ao
  destrancar, porque essa é a única tela alcançável com o diário fechado.
- **No painel de aparência** (`Ctrl+,`), como sétimo ajuste.

**Uma língua só, inclusive a data.** A escolha muda os rótulos, os erros, a
acessibilidade, o calendário da busca *e* a data escrita no alto da folha:
"20 de julho de 2026" vira "20 July 2026" ou "20 de julio de 2026". Não há
mistura — um diário meio traduzido é pior que um não traduzido.

Este spec cumpre o que o
[menu de aparência](2026-08-01-menu-de-aparencia-design.md) deixou marcado:
*"o seletor nasce junto do segundo idioma, quando ele passa a fazer alguma
coisa"*. Passou.

## Modelo

### Dicionários, e não Qt Linguist

O caminho oficial do Qt seria `qsTr()` com `.ts`/`.qm`, `lupdate`, `lrelease` e
um `QTranslator`. Ele é recusado aqui por três razões deste projeto:

1. **Ele acrescenta um segundo artefato binário compilado à mão.** O primeiro é
   o `parchment.frag.qsb`, que falha em silêncio quando alguém esquece de
   regerá-lo — *"um uniforme ignorado compila perfeitamente e o pergaminho
   continua o de antes"* — e custou um teste dedicado para ser pego. Um `.qm`
   esquecido tem exatamente a mesma forma de falha.
2. **A troca ao vivo já é de graça no padrão que o projeto usa.** Um sinal e
   todo binding se reavalia: é o mecanismo que `Preferences.palette` usa quando
   se troca claro por noturno. Com `.qm` seria `engine.retranslate()` e um
   caminho novo.
3. **Ele não ajuda na data**, que é a string mais visível do app.
   `format_date_pt` continuaria sendo tabela em Python de qualquer maneira.
   Com dicionários, o nome do mês e o rótulo do botão moram no mesmo lugar.

O que se perde é o ferramental que aponta string faltando. Isso volta como dois
testes (paridade e uso, abaixo) que quebram o build em vez de imprimir um
aviso — e que conferem contra os dados de verdade, não contra uma descrição de
tipos gerada que pode estar velha.

A conta muda com o tamanho: `lupdate` ganha valor quando há dezenas de idiomas
e um tradutor externo. São três idiomas e ~50 chaves.

### O `DiaryStore` para de falar humano

Hoje o store produz texto para gente ler: `errorOccurred("Senha incorreta")`,
`currentDate == "20 de julho de 2026"`. Traduzir isso tem duas saídas, e a
escolhida é a que **tira** responsabilidade do módulo mais crítico do projeto
em vez de acrescentar.

A alternativa recusada era dar ao `DiaryStore` uma propriedade `language`. Ela
faria o módulo que cuida de criptografia, autosave e estado ganhar uma
preocupação de apresentação, obrigaria a enfiar o idioma em cada chamada, e
faria o teste de "senha errada é recusada" depender de um idioma para rodar.

Em vez disso, a fronteira muda de lugar:

| Antes | Depois |
|---|---|
| `errorOccurred("Senha incorreta")` | `errorOccurred("wrongPassword", "")` |
| `errorOccurred(f"Não foi possível ler o diário: {exc}")` | `errorOccurred("readFailed", str(exc))` |
| `currentDate == "20 de julho de 2026"` | `currentDate == "2026-07-20"` |
| `Occurrence.label` — título **ou** data pronta | `Occurrence.title: str \| None` |

**O store devolve fatos — ISO e chaves; o `Strings` transforma fato em frase.**
`diary_store.py` e `search.py` deixam de importar `format_date_pt` e passam a
não conhecer língua nenhuma. Os dois arquivos encolhem.

O `detail` de `errorOccurred` carrega o que não se traduz: a mensagem do
sistema operacional dentro da exceção. O QML monta
`Strings.text[key] + (detail ? ": " + detail : "")`.

Sobra uma frase fora dessa fronteira: o aviso de que o diário já está aberto
noutra janela (`main.py:27`), mostrado num `QMessageBox` **antes** de o engine
subir, quando não há singleton nenhum. Ela é traduzida por
`strings.text_for(preferences.language)` direto, com o `Preferences`
construído antes do teste do lock — ler um JSON pequeno não custa nada, e o
aviso tem de sair na língua de quem escolheu.

Quem distingue título de data no resultado da busca é o `ResultList.qml` — que
**já** faz essa distinção hoje, nas linhas 26-27 (`label` contra `dateLabel`).
A mudança expõe uma diferença que o QML já tratava.

### O idioma é argumento, de propósito

```qml
text: Strings.dateOf(DiaryStore.currentDate, Preferences.language)
```

Um `Slot` chamado dentro de um binding **não registra dependência** no QML: a
data não se retraduziria sozinha ao trocar de idioma. Passar
`Preferences.language` explicitamente faz o binding ler uma propriedade
notificável, e ele reavalia.

O efeito colateral é bom: a linha diz que a data depende do idioma. Não é
cerimônia, é a dependência escrita onde ela existe.

**As listas da busca não precisam disso.** Elas vêm de `Slot`s imperativos
(`listChapters`, a busca por palavra), que não reavaliam — mas abrir o painel
de aparência fecha o da busca, e vice-versa. O painel de busca está
necessariamente fechado quando alguém troca de idioma, e reconsulta ao abrir.

### Dois singletons, sem misturar

- **`Preferences.language`** guarda a escolha e a persiste, exatamente como já
  faz com `hand`, `mode` e `tornEdges`. Também expõe `languages` (a lista, para
  o seletor — no molde de `Preferences.hands`) e `locale`.
- **`Strings`** é uma vista pura sobre ela: recebe o `Preferences` no
  construtor e liga `languageChanged` no seu próprio `textChanged`. Não guarda
  nada, não escreve nada. Expõe `text` — um `QVariantMap` com as frases do
  idioma em vigor, que o QML lê como `Strings.text.wrongPassword` — e o `Slot`
  `dateOf(iso, language)`.

`Preferences` continua sendo *o que a pessoa escolheu e onde isso é gravado*;
`Strings` é *o que o app diz na língua dela*. Somar as ~50 chaves de texto às
283 linhas de `preferences.py` faria um arquivo com dois assuntos.

### `strings.py`, sem Qt

No molde do `theme.py`: tabelas e funções puras, testáveis sem event loop.

```python
LANGUAGES: Final[tuple[Language, ...]] = (
    {"id": "pt", "name": "Português", "locale": "pt_BR"},
    {"id": "en", "name": "English",   "locale": "en_US"},
    {"id": "es", "name": "Español",   "locale": "es_ES"},
)
```

O `locale` alimenta os três `Qt.locale("pt_BR")` hoje fixos no
`CalendarPane.qml` (linhas 59, 76 e 103), via `Preferences.locale`.

`TEXTS` são três dicionários chave→frase. `MONTHS` e o formato da data por
idioma:

| Idioma | 2026-07-20 |
|---|---|
| pt | 20 de julho de 2026 |
| es | 20 de julio de 2026 |
| en | 20 July 2026 |

A forma britânica em inglês, e não "July 20, 2026": mantém o mesmo desenho das
outras duas — dia, mês, ano — e combina com o registro clássico do app.

Duas funções puras:

- `language_by_id(value)` — defensiva, espelhando `theme.hand_by_id`.
- `language_for_locale("pt_BR") -> "pt"` — pura, sem importar Qt, rodando no
  pytest sem tela. Quem chama `QLocale.system().name()` e passa o resultado é o
  `Preferences`.

**O padrão da primeira abertura é o idioma do sistema, com fallback para
inglês.** Um sistema em `es_AR` abre em espanhol, `en_GB` em inglês, `pt_PT` em
português; um sistema em alemão ou japonês abre em **inglês**, não em
português. O mesmo vale sempre que o `preferences.json` não trouxer um
`language` utilizável — quem já usa o computador na própria língua não precisa
tocar no seletor.

### Uma chave faltando é bug, não dado podre

`preferences.json` ganha `"language"` e continua **defensivo**: um valor
estragado cai no seu próprio padrão sem derrubar o resto do arquivo. É dado de
disco, e disco corrompe.

As tabelas de `strings.py` são o contrário: **sem fallback silencioso.** Uma
chave que falta ali é bug de código-fonte, e cair no inglês por baixo do pano
esconderia justamente o que precisa aparecer. Os dois testes de paridade e uso
(abaixo) fazem disso uma falha de build.

A regra de `preferences.py` — *"um preferences.json nunca deve valer um
traceback"* — vale para o que vem de fora do repositório. As tabelas vêm de
dentro.

## As telas

### Um `Pick` compartilhado

O `Pick` (a palavra que ganha um traço embaixo quando escolhida) hoje é um
componente *inline* dentro do `SettingsScroll.qml`, onde o `PasswordScroll` não
alcança. Ele sai para `Pick.qml`, sem mudar de comportamento.

Nasce um `LanguagePicker.qml` — a fileira dos três `Pick`s ligada a
`Preferences.language` — usado pelas duas telas. Um controle, dois lugares, sem
chance de divergirem.

### Tela da senha

O `LanguagePicker` no pé da `Column`, abaixo do aviso e do erro:

```
|         Diário Antigo         |
|    Crie a senha do seu diário |
|    [___________________]      |
|    [___________________]      |
|    Não há recuperação...      |
|                               |
|  Português  English  Español  |
|  ---------                    |
```

Aparece nas duas variantes da tela, cadastro e destranque. É a única tela
alcançável com o diário trancado: quem escolheu errado não deveria precisar
destrancar para consertar a tela que pede a senha.

A altura do pergaminho já é `Math.max(400, form.implicitHeight + 120)` — ela
absorve a linha nova sem tocar em nada.

### Painel de aparência

Uma sétima `SettingRow`, rotulada "Idioma", por último. O `Flickable` e o
`minimumWidth`/`minimumHeight` calculados a partir de `rows.implicit*` se
ajustam sozinhos — e o comentário na linha 69 do arquivo já reservou o lugar:
*"é aqui que vai o sétimo ajuste, em vez de por cima da borda"*.

O painel fica visivelmente mais largo, porque a fileira de três nomes de idioma
é a linha mais larga do painel. Isso é o `minimumWidth` funcionando, não um
defeito.

Idioma não é bem "aparência", e este é o único painel de configuração que
existe. Criar um segundo painel para uma linha seria pior; ele fica aqui.

### A coluna de rótulos de 96px precisa parar de ser constante

O `SettingRow` alinha todos os controles numa coluna de largura 96, um número
**medido**: "Pergaminho", o rótulo mais largo, dá 94.2 pontos em Tangerine
bold 28.

A tradução quebra isso. Em inglês os rótulos viram "Light", "Handwriting",
"Size", "Ink", "Parchment", "Edges", "Language" — e "Handwriting" passa dos 96,
empurrando o controle para fora da linha.

A intenção do 96 continua certa: os controles de todas as linhas começam na
mesma coluna, para o painel ler como uma tabela e não como sete linhas soltas.
O que não pode mais é o número ser escrito à mão. Passa a ser a largura
**medida** do rótulo mais largo do idioma em vigor, via `TextMetrics`. Mesma
intenção, agora resistente a idioma.

### Os nomes dos idiomas não se traduzem

"Português", "English" e "Español" aparecem sempre na própria língua, em
qualquer idioma da interface. Quem abriu o app em espanhol por engano precisa
reconhecer "Português" para voltar — um seletor que se traduz junto é uma
armadilha.

É a mesma regra que os nomes das mãos (`Tangerine`, `EB Garamond`) já seguem
por serem nomes próprios.

## Testes

- **Paridade:** os três dicionários de `TEXTS` têm exatamente o mesmo conjunto
  de chaves.
- **Uso:** todo `Strings.text.X` que aparece no QML existe nas tabelas.

  Juntos, os dois cobrem o que o `lupdate` do Qt Linguist cobriria, e quebram o
  build em vez de imprimir um aviso. O projeto já tem teste desse feitio: o
  `test_parchment_qml.py` confere os uniformes do shader contra o QML.

- `language_for_locale`, incluindo o fallback para inglês em locale
  desconhecido.
- A data formatada, um caso por idioma.
- `test_preferences.py`, que fixa as chaves que `preferences.json` pode conter,
  ganha `language`.
- Os testes do store passam a afirmar `["wrongPassword"]` em vez de
  `["Senha incorreta"]` — deixam de depender da prosa, o que os melhora por si
  só.
- Testes QML: a sétima linha do painel de aparência, e o seletor nas duas
  variantes da tela da senha.
- `uv run python tools/gen_qmltypes.py` seguido de `pyside6-qmllint`, exigidos
  pelo README depois de `Property`/`Signal`/`Slot` novos — e aqui a assinatura
  de `errorOccurred` muda.

## Fora do escopo

- **README e specs seguem em português.** São documentação de projeto, não
  interface. O README apenas ganha a descrição do ajuste novo e a menção à
  chave `language` no `preferences.json`.
- **Nomes das mãos**, intactos.
- **O texto que a pessoa escreveu**, jamais tocado: a tradução não chega perto
  do conteúdo do diário, nem do `diary.enc`.
- **Um quarto idioma** não é previsto aqui. O mecanismo aceita um, mas a
  escolha de dicionários em vez de `.ts`/`.qm` foi feita para três; passar de
  meia dúzia é motivo para revisitar.
