# Revisão de código limpo

Três leituras do mesmo repositório, em ângulos diferentes. Nenhuma delas aponta
um defeito de comportamento: `ruff` passa limpo e a suíte passa — com a
ressalva sobre o número que está no fim desta página.

| arquivo | ângulo | serve para |
|---|---|---|
| [`catalogo.md`](catalogo.md) | **por regra** — as 66 do `python-clean-code`, uma a uma | saber o estado geral, e o que é sistemático contra o que é pontual |
| [`src/revisao.md`](src/revisao.md) | **por pasta** — `src/diario/` e `tools/` | mexer no código de produção |
| [`tests/revisao.md`](tests/revisao.md) | **por pasta** — `tests/` | mexer na suíte |

Os dois de pasta trazem o raciocínio longo e as medições (o custo de `fold()`, o
compartilhamento de dicionários em `chapters.py`). O de catálogo é o índice, e
diz onde cada regra cai.

## O que já foi feito

A branch `refatoracao-clean-code` executou
[o plano que sai desta revisão](../superpowers/plans/2026-08-12-refatoracao-clean-code.md)
— oito tasks, cada uma com teste visto falhar antes de passar. Fechou as duas
guardas cegas, instalou a cobertura, deu nome ao trio de `edits.py`, acertou o
contrato de `chapters.py`, tornou o `fold()` 20× mais barato, cortou o
acoplamento `G13` e tirou a camada de recuo inalcançável de `language_by_id`.
Cada item fechado traz, no lugar onde estava escrito, o commit que o fechou.

**Duas coisas que a execução ensinou e que não estavam aqui:**

- O item 2 (`fold`) foi consertado **errado na primeira tentativa**, e o defeito
  passou por mim, pelo plano e pela aprovação: conferir que o comprimento total
  não muda **não** protege deslocamento. A revisão pegou. Está escrito no lugar.
- O baseline de "525 verdes" que estes documentos citam **não é verdade nesta
  máquina**: dois testes de geometria em `tests/qml/test_diary_page.py` falham, e
  falham desde muito antes desta revisão. Vale olhar.

**O que sobra, por onde começar:** `G22` (a dependência temporal do `main.py`) e
`G30` (a extração da persistência do `diary_store`, que pede plano próprio).
