# Destruir o diário e trocar a senha

## Objetivo

Duas coisas que o diário ainda não sabe fazer, e que só ele poderia: **acabar
consigo mesmo** e **trocar a própria fechadura**.

Hoje a senha escolhida no primeiro dia é definitiva, e a única forma de começar
do zero é achar `diary.enc` no sistema de arquivos e apagá-lo à mão — junto com
o `.bak` que quase ninguém sabe que existe. As duas operações passam a morar
onde a pessoa procuraria: no pergaminho da direita.

As duas são irreversíveis de formas diferentes. Destruir apaga o diário para
sempre; trocar a senha invalida a única chave que existia. Nenhuma das duas tem
desfazer, e o desenho abaixo é em boa parte sobre isso.

Fora do escopo: regra de força de senha, recuperação de senha esquecida (o app
não tem, por desenho — veja o aviso na tela de registro), exportar o diário
antes de destruir, e o auto-trancar do [roadmap](../../roadmap.md).

## Modelo

### O painel deixa de ser só aparência

O pergaminho da direita se descreve como *"como o diário se parece"*. Destruir e
trocar a senha não são aparência, e misturá-los com a cor da tinta poria "apagar
tudo" ao lado de uma escolha sem consequência.

Eles entram no **mesmo pergaminho**, no fim, atrás de um separador e de um
título próprio — **O diário**. Um lugar só para procurar, sem inventar uma
terceira tela nem um terceiro atalho, e sem fingir que as duas coisas são do
mesmo tipo que as sete linhas acima.

O painel já rola quando as linhas não cabem (`Flickable` sobre `rows`), então as
duas linhas novas não custam layout: custam rolagem, que é o que já acontece
desde a sétima linha.

### As duas telas são limiares, não diálogos

Um `MessageDialog` resolveria, e é o que quase todo app faria. Recusado por dois
motivos.

O primeiro é que o app não tem nenhum: tudo se passa em pergaminho, e uma caixa
de sistema seria a primeira coisa na tela que não pertence ao mundo do diário.

O segundo é peso. Destruir o diário merece **sair do diário**: a janela inteira
troca, a página some de vista, e o que aparece é uma xilogravura de seppuku com
um pergaminho pedindo a senha. É o mesmo gesto que destrancar, invertido. Um
diálogo por cima da página trataria o ato como se fosse mais uma edição.

Vale para as duas telas: janela inteira, imagem de fundo, pergaminho por cima.

### A guarda são dois passos, e o primeiro é a senha

O diário já está destrancado quando o painel abre — quem chegou até ali não
precisou de senha. A ameaça real não é a mão distraída, é a cadeira vazia: um
diário deixado aberto e alguém passando.

Por isso o primeiro passo é **a senha atual**, nas duas telas. Errada, o
pergaminho treme e a linha de erro aparece, exatamente como ao destrancar.

Conferir a senha **não lê o disco e não decripta nada**: a chave derivada está
em memória (`_Sealed`), então basta derivar com o mesmo sal e comparar. A
comparação é `hmac.compare_digest`, não `==` — comparar segredo com `==` vaza o
tempo, e não custa nada não fazer isso.

Depois da senha, destruir pede **mais uma confirmação** na mesma tela: *tem
certeza*. Dois passos e não um porque acertar a senha prova quem é, não prova
que se quis. Trocar a senha não repete a pergunta: o segundo passo dela já é
escrever a senha nova duas vezes, que é confirmação suficiente para um ato que
não apaga nada.

### Uma casca, três telas

`PasswordScroll` já tem tudo que as duas telas novas precisam: fundo sangrado,
pergaminho que se desenrola ao aparecer, campo de tinta, linha de erro e o
tremor da senha errada. São umas sessenta linhas de animação e estado.

Essas sessenta linhas viram **`shared/Threshold.qml`**, e as três telas passam a
fornecer só o que difere — imagem, título, campos, ações. Uma cópia do
maquinário em vez de três.

As alternativas foram medidas e recusadas. Escrever as duas telas novas do zero
não tocaria no caminho de destrancar, mas deixaria três cópias do tremor: a
primeira pessoa a ajustar a duração dele vai ajustar uma e esquecer duas. Somar
dois modos ao `PasswordScroll` levaria o arquivo de 231 para umas 400 linhas e
poria ramos na tela que guarda os dados — é o "um arquivo fazendo quatro
trabalhos" que o [spec da estrutura](2026-08-05-estrutura-de-pastas-design.md)
recusou por princípio.

O custo real de extrair é que o caminho de destrancar é mexido. Ele é coberto
por `tests/qml/test_password.py`, e essa suíte é a testemunha da extração: ela
roda verde antes e depois, sem asserção editada.

### A palavra pressionável já existe, inline

`SelectionActions.qml` traz um `component Option` que é, nas palavras do próprio
arquivo, *"uma palavra com espaço em volta para ser mirada, em vez de uma
palavra"*. É exatamente o controle que as duas linhas do painel e os quatro
botões das telas novas precisam.

Ele sobe para **`shared/InkAction.qml`** e o `SelectionActions` passa a usá-lo.
O nome acompanha o `InkField`: os dois são coisas escritas em tinta no
pergaminho, uma que recebe e outra que age. Sem isso seriam mais quatro cópias
de um controle que já está escrito.

### Como o `Main` sabe qual tela mostrar

Hoje o `Loader` do `Main.qml` escolhe por `DiaryStore.state`: `unlocked` dá a
página, o resto dá a tela de senha. As duas telas novas **não são estados do
store** — são modos de uma sessão destrancada, e o store continua `unlocked`
enquanto elas estão na frente.

Então o `Main` ganha um segundo eixo: uma propriedade que diz qual limiar está
aberto (nenhum, destruir, ou trocar a senha). Vazia, o `Loader` decide como
hoje. Preenchida, ela vence.

Quem a preenche é o `DiaryPage`, por sinal, no mesmo padrão do `lockRequested`
que já existe e que o `Main` já escuta. O painel não conhece o `Main`, e o
`Main` não conhece o painel.

### O que destruir apaga

**Os dois arquivos.** Apagar só o `diary.enc` deixaria o diário inteiro em
disco, cifrado com a senha que a pessoa acabou de decidir abandonar — e a
mensagem de arquivo corrompido do próprio app ensina, em voz alta, a restaurar
exatamente esse `.bak`. Destruir pela metade seria pior do que não oferecer.

Também sai da memória: as páginas e a chave derivada.

### A ordem dentro do destruir é o desenho

Ingênuo, `destroy()` apagaria os arquivos e limparia o estado. Isso tem uma
corrida: uma gravação já em voo no executor termina **depois** da exclusão e
recria o arquivo. O diário destruído voltaria sozinho, com o conteúdo de
segundos atrás.

A ordem que fecha isso:

1. **Parar o autosave.** Nenhuma gravação nova é agendada por tempo.
2. **Mudar o estado para `first_run`.** `_can_save()` passa a devolver falso, e
   nenhuma gravação nova é submetida por nada.
3. **Drenar o executor** (`shutdown(wait=True)`). As que estavam em voo terminam
   — ainda escrevendo o arquivo, o que é inofensivo, porque ele será apagado a
   seguir.
4. **Apagar** `diary.enc` e `diary.enc.bak`.
5. **Limpar** páginas, chave, índice e a marca de corrompido.
6. **Recriar o executor**, porque `shutdown` o fecha para sempre e a sessão
   continua: criar uma senha nova logo em seguida precisa poder salvar.

O passo 6 é fácil de esquecer e falha em silêncio — o app parece funcionar, e o
diário novo simplesmente não chega ao disco.

`finalize()`, que roda no `aboutToQuit`, não desfaz nada disso: ele só grava se
`_can_save()`, e o estado já é `first_run`.

### O `.bak` na troca de senha

`_write_encrypted` rotaciona o backup a cada gravação: o arquivo que estava lá
vira `.bak` antes de o novo ser escrito. Numa troca de senha isso significa que
**o `.bak` fica cifrado com a senha antiga**, e quem a souber continua abrindo
uma cópia completa do diário.

Isso esvaziaria a operação. O `.bak` é apagado logo depois de a gravação com a
chave nova terminar.

O custo é uma janela curta sem cópia de segurança, até a próxima gravação criar
um `.bak` novo com a chave nova. A alternativa — regravar o backup com a chave
nova — nunca ficaria sem rede, mas faria a troca escrever dois arquivos e
deixaria o passo menos atômico que o resto do store. A janela curta é o preço
mais barato dos dois.

## A fiação

### QML

```
src/diario/qml/Diario/
├── shared/
│   ├── Threshold.qml           NOVO  a forma de uma tela de janela inteira
│   └── InkAction.qml           NOVO  uma palavra que se pode apertar
├── pages/
│   ├── password/
│   │   ├── PasswordScroll.qml        passa a ser fino, sobre o Threshold
│   │   └── ChangePasswordScroll.qml  NOVO
│   └── destroy/
│       └── DestroyScroll.qml   NOVO
```

**`Threshold.qml`** — recebe a imagem de fundo, o título, o subtítulo e o corpo
(os campos e as ações, como conteúdo padrão). Oferece o desenrolar ao aparecer,
a linha de erro e o `shake()` que o chamador dispara quando a senha não confere.
Não sabe nada de senha, de store, nem de qual tela é.

**`DestroyScroll.qml`** — dois passos numa tela só. Passo um: um `InkField` e as
ações *Continuar* / *Cancelar*. Passo dois: a pergunta, e *Destruir* / *Voltar*.
Fundo `destroy_bg.jpg`.

**`ChangePasswordScroll.qml`** — passo um: a senha atual. Passo dois: a senha
nova e a confirmação, os mesmos dois campos do registro. Fundo `register_bg.jpg`,
o mesmo do primeiro dia, porque é o mesmo ato: dar uma senha ao diário.

Trocada a senha, a tela se fecha pedindo o aviso: ela emite o fim do limiar
carregando a chave `passwordChanged`, e o `Main` — que já é quem troca as telas
— a entrega ao `toastKey` da página do diário, o mesmo rodapé discreto que as
falhas de gravação usam. Sem isso a troca acontece em silêncio, e silêncio
depois de mexer numa senha é o que faz alguém trocá-la duas vezes por via das
dúvidas.

**`Main.qml`** — a propriedade do limiar aberto e o `Loader` decidindo por ela
antes do estado.

**`DiaryPage.qml`** — `destroyRequested()` e `passwordChangeRequested()`,
irmãos do `lockRequested()`.

**`SettingsScroll.qml`** — o separador, o título **O diário** e as duas
`InkAction`.

**`SelectionActions.qml`** — o `component Option` inline sai; passa a usar
`InkAction`.

### Python

Três `Slot` novos em `bridge/diary_store.py`. Nenhuma mudança em `core/crypto.py`:
a troca de senha é uma derivação nova, não uma operação nova.

```python
@Slot(str, result=bool)
def verifyPassword(self, password: str) -> bool
```
Falso se o diário não estiver destrancado. Deriva com o sal em memória e compara
com `hmac.compare_digest`.

```python
@Slot(str, result=bool)
def changePassword(self, password: str) -> bool
```
Falso para senha vazia ou diário trancado. Sal novo, chave nova, `_save_sync()`,
e o `.bak` apagado depois. O texto claro já está em memória: nada é decriptado.

```python
@Slot(result=bool)
def destroy(self) -> bool
```
Os seis passos na ordem acima. Emite os sinais de mudança para o QML acompanhar.

### Assets

`destroy_bg.jpg` — Utagawa Kunikazu (歌川国員), aluno de Kunisada, era Kaei
(anos 1850), da série *Tōsei buyūden*. Domínio público (PD-Art, PD-old-70), via
Wikimedia Commons, `File:Seppuku-2.jpg`, 1104×1539.

É xilogravura ukiyo-e, da mesma tradição e quase da mesma década dos outros três
fundos — Kuniyoshi no destrancar, Hokusai na mesa, Kiyomasu II no registrar. Não
destoa por acidente: destoaria se não fosse.

O original tem 847 KB, contra 317–513 KB dos outros. Recomprimir para a mesma
faixa antes de versionar. `ART_SOURCES.md` ganha a linha.

### Textos

Chaves novas em `core/strings.py`, nos três idiomas no mesmo commit:

| Chave | Onde |
|---|---|
| `theDiary` | o título da seção nova |
| `changePassword`, `destroyDiary` | as duas linhas do painel |
| `destroyTitle`, `destroyAsk`, `destroySure`, `destroyConfirm` | a tela de destruir |
| `changePasswordTitle`, `currentPasswordAsk`, `newPassword`, `confirmNewPassword`, `changeConfirm` | a tela de troca |
| `passwordChanged` | o aviso no rodapé do diário, depois da troca |
| `keepGoing`, `goBack`, `cancel` | as ações comuns às duas telas |

As ações de cada passo, para não sobrar chave nem faltar: destruir mostra
*`keepGoing` / `cancel`* no primeiro passo e *`destroyConfirm` / `goBack`* no
segundo; trocar mostra *`keepGoing` / `cancel`* e depois *`changeConfirm` /
`goBack`*.

Reaproveitadas sem mudança: `wrongPassword`, `emptyPassword`,
`passwordsDoNotMatch`.

## Testes

**`tests/bridge/test_diary_store.py`**

- `verifyPassword` aceita a senha certa e recusa a errada; recusa com o diário
  trancado.
- Depois da troca: um store novo abre com a senha nova, **não** abre com a
  velha, e o conteúdo das páginas está intacto.
- Depois da troca, o `.bak` não existe — e portanto a senha velha não abre
  cópia nenhuma.
- `destroy` apaga os dois arquivos, põe o estado em `first_run` e limpa as
  páginas da memória.
- **`destroy` com uma gravação em voo não deixa o arquivo voltar.** É o teste
  que justifica a ordem dos seis passos, e o único que falharia numa
  implementação ingênua.
- `createPassword` logo depois de `destroy` salva de verdade — prova o passo 6.

**`tests/qml/test_destroy.py`** e **`tests/qml/test_change_password.py`**

- As duas linhas aparecem no fim do painel.
- Acionar cada uma troca a janela para a tela certa.
- Senha errada treme e **não** avança de passo.
- Senha certa avança; cancelar volta ao diário sem tocar em nada.
- Confirmar destrói e a tela de criar senha aparece.
- Na troca: senhas novas que não coincidem são recusadas; a senha vazia também.

**Já cobertos, sem escrever nada:** `tests/core/test_strings.py` reprova uma
chave que falte em um dos três idiomas ou que o QML peça e não exista;
`tests/contracts/test_qmldir.py` reprova um `.qml` novo fora do índice; e
`tests/contracts/test_map.py` reprova os arquivos novos ausentes do mapa.

**A testemunha da extração:** `tests/qml/test_password.py` roda verde antes e
depois do `Threshold`, sem asserção editada. Se uma precisar mudar, a extração
deixou de ser extração.

## Documentação

Obrigações do [`CLAUDE.md`](../../../CLAUDE.md), no mesmo commit da mudança:

- **`docs/mapa.html`** — as duas telas novas, os dois componentes
  compartilhados, a seção nova do painel, e as duas telas como regiões
  clicáveis.
- **`src/diario/assets/ART_SOURCES.md`** — a linha do Kunikazu.
- **`core/strings.py`** — as chaves nos três idiomas.
- **`README.md`** — sem mudança: nada no fluxo de rodar, verificar ou empacotar
  muda.

## Como escrever

Cada linguagem tem uma skill que manda nela, e ela é invocada **antes** de a
primeira linha ser escrita — não depois, como conferência.

**Python** — `writing-python`. Vale para todo `.py` tocado aqui: os três slots
do store e os testes de `bridge/`. Ela cobre escrever, refatorar *e* revisar,
então serve nas duas pontas: escreve-se com ela e relê-se com ela.

**QML** — `qt-qml` (plugin `qt-development-skills`). Vale para o `Threshold`, o
`InkAction`, as duas telas novas e as mudanças no `Main`, no `DiaryPage`, no
`SettingsScroll` e no `PasswordScroll`.

**Revisão do QML** — `qt-qml-review`, do mesmo plugin, antes de cada commit que
mexa em `.qml`. Ela é read-only e roda lint determinístico mais análise
dirigida a bindings, layout, loaders, delegates, estados e desempenho. Duas
dessas seis são exatamente onde este trabalho mora: os limiares são `Loader` e
máquina de estados.

Ela **não substitui** o `pyside6-qmllint` do
[`CLAUDE.md`](../../../CLAUDE.md): aquele resolve os tipos Python contra o
`.qmltypes` gerado, que é uma checagem que nenhuma análise de QML puro alcança.
Os dois rodam.

**O que deliberadamente não se usa:** `qt-qml-test`. Ele gera Qt Quick Test
(`TestCase`, `SignalSpy`, `tryCompare`) em arquivos `.qml`, e esta suíte dirige
o QML a partir do pytest, com a árvore real e os helpers de `tests/helpers/`.
Testes num segundo estilo, rodados por um segundo mecanismo, custariam mais do
que o que dariam. Os testes de QML deste plano seguem `tests/qml/` como está.

## Ordem de execução

Cada passo com a suíte verde ao final.

1. **`InkAction`**, extraído do `SelectionActions`. Nenhum comportamento novo; a
   suíte de seleção é a testemunha.
2. **`Threshold`**, extraído do `PasswordScroll`. Nenhum comportamento novo;
   `test_password.py` é a testemunha.
3. **Os três slots no store**, com os testes de `bridge/` — inclusive o da
   gravação em voo. Nada de QML ainda.
4. **A seção no painel** e os dois sinais do `DiaryPage`, ligados a telas ainda
   vazias.
5. **`DestroyScroll`**, com a imagem e os dois passos.
6. **`ChangePasswordScroll`**.
7. **Mapa, `ART_SOURCES` e a passada de olho** no app aberto.

Os passos 1 e 2 são movimentação e vêm primeiro de propósito: se a suíte quebrar
neles, o culpado é a extração e não a funcionalidade nova.
