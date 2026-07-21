# Diário Antigo — Design

**Data:** 2026-07-19
**Status:** Aprovado em brainstorming, aguardando plano de implementação

## Visão geral

Aplicativo desktop de diário pessoal, inspirado nos diários de Marco Aurélio e
Santo Agostinho. Visual de pergaminho antigo, escrita em fonte cursiva clássica,
sem botões. Uma página por dia; abre sempre na página de hoje; navegação para
trás pelas páginas já escritas. Todo o conteúdo é armazenado localmente,
criptografado com AES-256 — a senha é pedida a cada abertura e não há
recuperação.

**Stack:** Python 3.12+ · PySide6 (QML para toda a UI) · biblioteca
`cryptography` (AES-256-GCM + scrypt, via OpenSSL) · multiplataforma
(Linux, Windows, macOS). Todo o código (funções, classes, variáveis) em
inglês; a interface exibida ao usuário em português.

## Modelo do diário

- **Uma página por data.** Só existem páginas de dias em que houve escrita,
  mais a de hoje (criada ao abrir o app).
- **Somente a página de hoje é editável.** Páginas passadas são imutáveis
  ("tinta seca"), com uma exceção: destaques podem ser adicionados/removidos
  em qualquer página.
- **Destaques:** selecionar um trecho e pressionar `Ctrl+M` aplica/remove um
  sublinhado ondulado em tinta sépia. Persistem como intervalos
  (`start`, `end`) por página.

## Arquitetura

```
src/diario/
  main.py          # bootstrap: QGuiApplication + QQmlApplicationEngine
  crypto.py        # funções puras de criptografia
  diary_store.py   # DiaryStore(QObject) — único objeto exposto ao QML
  qml/
    Main.qml           # janela, estados (cadastro/desbloqueio/diário)
    Parchment.qml      # pergaminho procedural (reutilizado em 2 tamanhos)
    DiaryPage.qml      # página: data + texto + destaques + navegação
    PasswordScroll.qml # mini pergaminho de senha (modos cadastro/desbloqueio)
  shaders/         # fragment shader do papel (compilado via qsb)
  assets/          # fonte Tangerine (OFL) + 2 gravuras ukiyo-e (domínio público)
tests/             # pytest sobre crypto.py e diary_store.py
```

### `crypto.py`

Funções puras, sem estado:

- `derive_key(password: str, salt: bytes) -> bytes` — scrypt calibrado para
  ~100ms (custo proposital contra força bruta).
- `encrypt(key: bytes, plaintext: bytes) -> bytes` — AES-256-GCM, nonce novo
  a cada chamada.
- `decrypt(key: bytes, blob: bytes) -> bytes` — levanta exceção se a senha
  estiver errada ou o arquivo tiver sido adulterado (tag de autenticação GCM).

### `diary_store.py`

`DiaryStore(QObject)`, único ponto de contato do QML com o backend:

- **Estados:** `FIRST_RUN` (sem arquivo) / `LOCKED` / `UNLOCKED`.
- **Slots:** `create_password(pwd)`, `unlock(pwd)`, `page_text(i)`,
  `set_today_text(text)`, `toggle_highlight(page, start, end)`.
- **Propriedades notificáveis:** `state`, `pageCount`, `currentIndex`,
  `pageDate`, etc.
- **Autosave:** debounce de 2s após a última tecla; a serialização,
  criptografia e escrita rodam em **thread de trabalho** (a thread da UI só
  entrega o snapshot do texto). Salvamento final ao fechar o app.

## Armazenamento e criptografia

- **Arquivo único** em `QStandardPaths.AppDataLocation`
  (ex.: `~/.local/share/DiarioAntigo/diary.enc`).
- **Formato binário:** `magic ("DIAR") + versão (u16) + salt (16B) +
  nonce (12B) + ciphertext‖tag GCM`.
- **Plaintext (existe apenas em memória):** JSON —
  `{"pages": [{"date": "YYYY-MM-DD", "text": "...", "highlights": [[start, end], ...]}]}`.
- **Nenhum texto em claro jamais toca o disco.** A chave derivada vive só em
  memória enquanto o app está aberto.
- **Escrita atômica** (arquivo temporário + `fsync` + `os.replace` — mesma
  garantia do `QSaveFile`, mas utilizável na thread de trabalho); a cada
  salvamento bem-sucedido o arquivo anterior vira `diary.enc.bak`.
- **Sem recuperação de senha.** Decisão explícita do usuário: esqueceu a
  senha, perdeu o diário. O fluxo de cadastro avisa isso com clareza.
- **Escala:** 5 anos de escrita diária generosa ≈ 9MB; decriptar + parsear é
  imperceptível no startup (o scrypt de ~100ms domina) e o autosave em thread
  não engasga a UI. O campo de versão permite migrar para arquivos por ano se
  um dia for necessário.

## Interface

### Janela e pergaminho

- Janela redimensionável (~1000×800), fundo de mesa escura amadeirada com
  gradiente radial; pergaminho central (~70% da largura, quase toda a altura).
- **Pergaminho 100% procedural** (`Parchment.qml`, sem imagens): corpo do
  papel via `ShaderEffect` (fbm noise — cor base #c9a96b→#b8945a, manchas de
  envelhecimento, fibra, vinheta), bordas laterais levemente onduladas
  (recorte no shader), rolos no topo e na base (gradientes cilíndricos com
  sombra sobre o papel), sombra externa sobre a mesa. Shader compilado via
  `qsb`; escala perfeita em qualquer resolução/HiDPI.

### Tipografia

- **Tangerine** (Google Fonts, licença OFL, embutida): **Bold ~30px** para o
  corpo (o Regular é fino demais), ~44px para o cabeçalho.
- Tinta sépia escura (#3a2418), levemente translúcida.
- Cabeçalho de cada página: data por extenso em português
  ("19 de julho de 2026") com filete decorativo abaixo.

### Página e navegação

- Página de hoje: `TextArea` editável; páginas passadas: `TextArea` com
  `readOnly: true` (precisa permitir seleção, para o `Ctrl+M` de destaque, e
  ter documento para o `QSyntaxHighlighter`). Ambos dentro de `Flickable`
  (rolagem vertical se o texto exceder).
- **Sem botões.** Navegação por: setas ← → do teclado, e zonas de clique
  invisíveis nas bordas laterais da janela (fora da área de texto); ao pairar,
  um discreto indicador de canto de página aparece.
- Limites: → para na página de hoje; ← para na primeira página escrita.
- Transição de página: deslizar + esmaecer, ~250ms.
- **Destaques:** `Ctrl+M` na seleção alterna o destaque; renderização por
  `QSyntaxHighlighter` anexado ao `QQuickTextDocument` — sublinhado ondulado
  (estilo nativo do Qt) em tinta sépia.

### Telas de senha

Mesma moldura nas duas: gravura ukiyo-e cobrindo a janela (esmaecida para
contraste) + mini pergaminho horizontal centralizado (mesmo componente
procedural) com o texto em Tangerine. Campos de senha mascarados (●).

- **Cadastro** (primeira execução) — fundo: gravura de Torii Kiyobei, dama
  lendo um pergaminho. Senha + confirmação; aviso explícito: *"Não há
  recuperação. Se esquecer a senha, o diário estará perdido para sempre."*
  Prossegue apenas se as senhas coincidirem e não forem vazias.
- **Desbloqueio** — fundo: gravura de Kuniyoshi, samurai. Campo único; Enter
  desbloqueia; senha errada → mini pergaminho treme e mostra "Senha
  incorreta". Sem limite de tentativas.
- As gravuras serão obtidas em alta resolução de acervos de domínio público
  (Met, Library of Congress, Wikimedia Commons) — não os arquivos comprimidos
  dos blogs de referência.

## Tratamento de erros

- **Senha errada:** exceção da tag GCM → mensagem no mini pergaminho, campo
  limpo.
- **Arquivo corrompido:** o app avisa, **se recusa a sobrescrever** e orienta
  sobre o `diary.enc.bak`.
- **Duas instâncias:** `QLockFile`; a segunda instância avisa e fecha.
- **Falha de escrita** (disco cheio etc.): a escrita atômica descarta o
  arquivo temporário parcial, o arquivo anterior permanece intacto, o app
  avisa discretamente.

## Testes

`pytest` sobre o backend (onde mora o risco):

- `crypto.py`: roundtrip; senha errada levanta exceção; blob adulterado
  (bit invertido) levanta exceção; salt/nonce nunca se repetem.
- `diary_store.py`: criar → escrever → salvar → recarregar; página de hoje
  criada na abertura; páginas passadas imutáveis; destaques persistem;
  rotação do `.bak`.
- UI: verificação manual (app visual de usuário único; automatizar QML aqui
  seria custo sem retorno).

## Build e distribuição

- Projeto gerenciado com `uv` (`pyproject.toml`); desenvolvimento:
  `uv run diario`.
- Empacotamento final: **PyInstaller**, spec único para Linux/Windows/macOS
  (etapa final do plano de implementação).

## Fora de escopo (YAGNI)

- Busca no texto, exportação, sincronização/nuvem, múltiplos diários,
  temas alternativos, edição de páginas passadas, recuperação de senha,
  troca de senha.
