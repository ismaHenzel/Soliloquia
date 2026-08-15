# Asset provenance

- `Tangerine-Regular.ttf`, `Tangerine-Bold.ttf` — Tangerine, by Toshi Omagari.
  SIL Open Font License 1.1 (see `OFL.txt`). Source: google/fonts repository.
- `unlock_bg.jpg` — Utagawa Kuniyoshi, *Tokuda Magodayū Shigemori* (series
  "Taiheiki eiyūden", ~1848). Public domain. British Museum copy, via
  Wikimedia Commons: File:No. 37 Tokuda Magodayu Shigemori 徳田孫太夫重盛
  (BM 2008,3037.15237).jpg
- `diary_bg.jpg` — Katsushika Hokusai, *Kanagawa oki nami ura* ("Under the
  Wave off Kanagawa", the Great Wave), from the series "Thirty-six Views of
  Mount Fuji", c. 1831. Public domain. Downloaded from
  https://www.jinsai.org/pt-BR/wp-content/uploads/2018/07/01-A-Grande-Onda-de-Kanagawa.jpg
  (4335×2990) and downscaled to 1800px wide to keep the bundle small.
- `register_bg.jpg` — Torii Kiyobei (Kiyomasu II), lady reading a scroll
  (Edo period, hand-colored print). Public domain artwork. A high-resolution
  monochrome scan of the same print exists at the Library of Congress
  (Wikimedia Commons: File:Reading a love letter LCCN2008680284.jpg, 4363×7629)
  and is a drop-in replacement.
- `destroy_bg.jpg` — Utagawa Kunikazu (歌川国員), aluno de Kunisada, série
  *Tōsei buyūden* ("Histórias de guerreiros de hoje"), era Kaei (anos 1850).
  Domínio público (PD-Art, PD-old-70). Via Wikimedia Commons:
  File:Seppuku-2.jpg (1104×1539), recomprimido para ficar na faixa dos outros
  fundos.

- `glasses.png` — ícone "glasses" (id 3015225) do Flaticon:
  https://www.flaticon.com/free-icon/glasses_3015225
- `quill.png` — ícone "quill" (id 2633006) do Flaticon:
  https://www.flaticon.com/free-icon/quill_2633006

  Os dois estão sob a **Flaticon Free License**, que permite uso pessoal e
  comercial **mediante atribuição ao autor do ícone e ao Flaticon**. O crédito
  ainda está incompleto: falta o nome de cada autor, que aparece na página do
  ícone e não pôde ser lido daqui (o site responde 403 a requisições fora do
  navegador). Abra os dois endereços acima e complete a linha abaixo antes de
  distribuir o app:

  > Ícones de _(autor do óculos)_ e _(autor da pena)_, via Flaticon.

  A alternativa, se o crédito incomodar, é redesenhar os dois em QML vetorial e
  soltar a dependência.

- `icon.png` — o ícone do app, gerado a partir de `quill.png`: a pena tingida
  de sépia sobre um quadrado de cantos redondos cor de pergaminho. O comando
  que o reconstrói está no README, na seção "Packaging". **Herda a licença de
  `quill.png`, e com ela a atribuição ainda incompleta acima** — e a herda no
  lugar mais visível que existe, porque é este arquivo que aparece no menu de
  aplicativos de quem instalar o release. Completar o crédito deixou de ser
  dívida de documentação: é pré-requisito de publicar o tarball.

## Fontes

| Arquivo | Família | Origem | Licença |
|---|---|---|---|
| `Tangerine-Regular.ttf`, `Tangerine-Bold.ttf` | Tangerine | Google Fonts (`ofl/tangerine`) | SIL OFL 1.1 |
| `IMFeENrm28P.ttf` | IM FELL English | Google Fonts (`ofl/imfellenglish`) | SIL OFL 1.1 |
| `EBGaramond[wght].ttf` | EB Garamond | Google Fonts (`ofl/ebgaramond`) | SIL OFL 1.1 |
| `Caveat[wght].ttf` | Caveat | Google Fonts (`ofl/caveat`) | SIL OFL 1.1 |

As três últimas foram baixadas de `raw.githubusercontent.com/google/fonts/main`.
Os arquivos com colchetes no nome são fontes variáveis, e o nome é o do upstream.
O texto da licença está em `OFL.txt`, e vale para todas.
