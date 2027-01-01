# Can unsold tomatoes help predict next month's shop price in São Paulo?

**We could line up the prices, but couldn't measure the surplus.** At CEAGESP's São Paulo terminal (ETSP), the kilos called *commercialized* come from paperwork at the gate. Using that weight as sales would subtract arrivals from themselves. We found no independent monthly weight of tomatoes sold or left over.

We checked the sources below on 31 December 2026 for [#17](https://github.com/Tokens4Humanity/pricecast/issues/17). The question is whether unsold tomatoes at this one market help predict the percentage change in shop prices across the São Paulo metropolitan area.

## What do the records measure?

| Quantity | Public record | What is missing |
| --- | --- | --- |
| Arrivals | [CEAGESP's 2023 report][etsp], p. 2, describes incoming invoices and price surveys. From [3 August 2026][invoice] invoices must specify variety, quantity and unit. | We couldn't check how complete the records were before or after the change. |
| Sales | [Conab's monthly Prohort file][prohort] lists kilos (`qtd_comercializada_kg`) and value (`valor_comercializado`) by market, product, origin and month. [Conab standard 30.305][standard], PDF pp. 3, 8 and 10, effective 20 September 2023, combines gate quantities with surveyed prices. | No separate weight sold to buyers, returns or stock carried into the next month. |
| Donations | [The food bank][annual] reports nearly 2,000 tonnes from ETSP traders in 2025. The 4,300 tonnes on the same page cover the whole network. | Neither figure separates tomatoes or months. The bank can redistribute donated food for people to eat. |
| Discards | On [23 February 2021][january] the ETSP bank reported 134 tonnes collected in January and **about** 130 donated after sorting. | Mixed produce, outside our window. No specific weight for discarded tomatoes or losses outside the bank. The rounded figures cannot give an exact discard weight. |
| Shop prices | [IBGE, IPCA table 7060][shop], area 3501, item 7212, variable 63. | No link from a shop to a particular shipment or weight sold. |

As a cross-check, we summed the rows for `CEAGESP - SAO PAULO` in 2023 whose product name starts with `TOMATE`. That includes cherry and sweet grape, seven varieties in all. The 3,092 rows came to just **18 kg more** than the 255,258.59 tonnes in [CEAGESP's report][etsp], p. 4. The value came to R$1,662,331.18 more than the total on p. 8. These are differences between sources. The [report appeared on 21 February 2024][release] and we used a later Prohort file.

## Which months line up?

Using the [price study's](pass-through.md) narrower tomato definition, January 2022 through November 2026 gives 59 monthly changes in each series. December 2021 provides the first wholesale comparison. That leaves 58 pairs of a wholesale change and the following month's shop change. The last 12 targets would be December 2025 through November 2026.

Those are **reference months**. Conab asks markets to send the file by the fifth working day of the next month where possible (PDF p. 10). The system updates overnight (p. 14). The download lacks a first publication date for each observation. We cannot assume November's figures were known on 30 November. We didn't fit or score a forecast.

### Repeat the count

Create a `prices` folder at the repository root if needed. Download [ProhortMensal.txt][prohort] (about 498 MB) to `prices/ProhortMensal.txt` and save the [IBGE response][shop] as `prices/shop.json`. From the repository root, pass their paths to Python 3.11 or later. Conab replaces the file. The copy last modified 30 December 2026 had SHA-256 `93c6fb8748f5a117b0a4bb3c4f9db61bdc5e90988c179d42d7acbd7b702f83f6`. The [terms](conab-prices.md#terms) explain why we link to the data.

```sh
python - prices/ProhortMensal.txt prices/shop.json <<'PY'
import json
import sys
from collections import Counter

sys.path.insert(0, "tools")
import pass_through as study

with open(sys.argv[1], encoding="cp1252") as lines:
    records = study.read_ceasa(lines)
wholesale = study.wholesale_changes(records["Tomato", "3501"], Counter())
with open(sys.argv[2], encoding="utf-8") as lines:
    shops = study.shop_changes(json.load(lines))["3501"]

start = study.month_number("202201")
end = study.month_number("202611")
months = set(range(start, end + 1))
targets = {m for m in months & shops.keys() if m > start and m - 1 in wholesale}
print(len(months & wholesale.keys()), len(months & shops.keys()))
print(len(targets), len(targets & set(range(end - 11, end + 1))))
PY
```

Expect `59 59` and `58 12`.

## What would make a test possible?

The [food bank's July 2025 rules][rules] give a starting point. The donation receipt (FIS-R-111) and daily stock sheet track product and weight, separately from seizures (PDF p. 8). Staff record discarded products and their residual weights (p. 10) and enter each movement for the monthly close (p. 12). We found the instructions but no public monthly extract for tomatoes.

For a **bank-only** test, ask for monthly ETSP tomato kilos received from traders, distributed, discarded at sorting and held in stock, with the first publication date of each figure. Leave missing months blank and request no names. A bank's intake can change with collection capacity. To measure **market-wide** surplus we would also need independent sales, opening and closing stock, returns and other destinations.

With timely records, hold back the last 12 target months. Compare next-month shop price errors from a model with month of year and known wholesale price changes against the same model with the extra measure. Score both by mean absolute error in percentage points. Use the same forecast dates, months and price information for both runs.

[etsp]: https://ceagesp.gov.br/wp-content/uploads/2024/02/2023-anual-Relat%C3%B3rio-de-comercializa%C3%A7%C3%A3o-no-ETSP.pdf
[release]: https://ceagesp.gov.br/comunicacao/noticias/relatorio-comercializacao-etsp-2023/
[invoice]: https://ceagesp.gov.br/comunicacao/canal-do-comerciante/a-partir-de-03-08-notas-fiscais-que-entram-na-ceagesp-terao-de-especificar-variedade-quantidade-e-unidade-de-medida/
[prohort]: https://portaldeinformacoes.conab.gov.br/downloads/arquivos/ProhortMensal.txt
[standard]: https://www.gov.br/conab/pt-br/acesso-a-informacao/institucional/atos-normativos/normas-da-organizacao/operacoes/30-305_norma_captacao_divulgacao_dados_comercializacao_20_9_23.pdf
[annual]: https://ceagesp.gov.br/comunicacao/informe-ceagesp-edicao-impressa/doacoes-bca-e-conab/
[january]: https://ceagesp.gov.br/comunicacao/noticias/banco-ceagesp-de-alimentos-doou-130-toneladas-em-janeiro/
[shop]: https://servicodados.ibge.gov.br/api/v3/agregados/7060/periodos/202201-202612/variaveis/63?localidades=N7%5B3501%5D&classificacao=315%5B7212%5D
[rules]: https://ceagesp.gov.br/wp-content/uploads/2025/09/NP-OP-046-Banco-Ceagesp-de-Alimentos.pdf
