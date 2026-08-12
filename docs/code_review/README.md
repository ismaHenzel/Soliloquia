# Revisão de código limpo

Três leituras do mesmo repositório, em ângulos diferentes. Nenhuma delas aponta
um defeito de comportamento: `ruff` passa limpo e a suíte dá 525 verdes.

| arquivo | ângulo | serve para |
|---|---|---|
| [`catalogo.md`](catalogo.md) | **por regra** — as 66 do `python-clean-code`, uma a uma | saber o estado geral, e o que é sistemático contra o que é pontual |
| [`src/revisao.md`](src/revisao.md) | **por pasta** — `src/diario/` e `tools/` | mexer no código de produção |
| [`tests/revisao.md`](tests/revisao.md) | **por pasta** — `tests/` | mexer na suíte |

Os dois de pasta trazem o raciocínio longo e as medições (o custo de `fold()`, o
compartilhamento de dicionários em `chapters.py`). O de catálogo é o índice, e
diz onde cada regra cai.

**Por onde começar, se for mexer:** as duas guardas cegas (`STORE_KEYS` e
`test_smoke`), porque hoje alguém pode apagar comportamento e a suíte fica verde;
depois `G13` e `G22`, que são os dois acoplamentos que nenhum teste alcança.
