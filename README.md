# Diário Antigo

Diário pessoal de desktop com visual de pergaminho antigo, inspirado nos
diários de Marco Aurélio e Santo Agostinho. Uma página por dia, escrita em
Tangerine sobre papel envelhecido, tudo criptografado com AES-256-GCM.

## Uso

- Na primeira execução, crie a senha do diário. **Não há recuperação:**
  se esquecer a senha, o diário está perdido para sempre.
- O app sempre abre na página de hoje — a única editável.
- **Navegação:** clique nas bordas esquerda/direita da janela, ou use as
  setas ← → (na página de hoje, pressione `Esc` antes, para soltar o cursor
  do texto).
- **Destaques:** selecione um trecho e pressione `Ctrl+M` para aplicar ou
  remover um sublinhado ondulado. Funciona também em páginas passadas.
- O texto é salvo automaticamente (sempre criptografado) enquanto você
  escreve e ao fechar. O arquivo fica em
  `~/.local/share/DiarioAntigo/diary.enc` (Linux), com uma cópia de
  segurança `.bak` da gravação anterior.

## Desenvolvimento

```bash
uv sync --all-groups   # instala dependências
uv run diario          # roda o app
uv run pytest          # roda os testes
```

## Empacotamento

```bash
uv run pyinstaller diario.spec   # gera dist/diario-antigo/
```

Rode o comando na plataforma alvo (Linux, Windows ou macOS) — PyInstaller
não faz cross-build.

## Licenças de assets

Veja `src/diario/assets/ART_SOURCES.md` (fonte Tangerine sob SIL OFL 1.1;
gravuras ukiyo-e em domínio público).
