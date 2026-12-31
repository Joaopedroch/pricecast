# The frozen files

These are the files of [the plan](../../war-to-plate-plan.md), byte for byte.
The plan was written as `plano-final.md`. Its page quotes it, and the folders here keep the names it uses.
Do not edit them: their hashes are in section 9 of the plan.

| File | What it is |
| --- | --- |
| `plano-final.sha256` | Hash of the plan and the time it was frozen |
| `scripts/preparo/` | Downloads, hauls, tables, limits and the first four steps of the chain |
| `scripts/teste-final/teste.py` | The test |
| `scripts/teste-final/projeto.json` | The limits, computed from prices before the war |
| `dados/SHA256SUMS` | Hashes of the 56 input files. The files are not here |
| `dados/resultado-guerra.txt` | Output of the one official run |

The code looks for its files in one fixed folder under the home folder.
[`tools/war_to_plate.py`](../../../tools/war_to_plate.py) gives it that folder inside `prices/` and runs it.
The commands are in [the study](../../war-to-plate.md#repeat-it).

The output prints the centre of each range next to the range, and the centre of each check.
Do not quote a centre alone.
[The study](../../war-to-plate.md#result) says why.
