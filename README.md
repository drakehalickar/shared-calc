# Shared Calc

Check stock movements, solve a missing count and verify one-variable linear equations. This desktop skill needs Python 3.10 or later and uses only the standard library. The command reads one UTF-8 JSON object from standard input and writes JSON to standard output. It does not read source documents, save history or contact services.

## Try it from the plugin root

PowerShell (use an installed Python 3.10+ interpreter)

```powershell
'{"balances":[{"opening":12,"received":2,"issued":5,"closing":10},{"opening":12,"received":null,"issued":5,"closing":9}]}' | python -I -B -S skills/shared-calc/scripts/shared_calc.py
```

The first row reports a mismatch, expected 9 and recorded 10. The second solves received as 2. An impossible count yields `infeasible` with the rejected candidate. Missing values are JSON null. A complete row that agrees yields `balanced`. Each row is independent. There is no assumption about the order of transactions within the period.

POSIX shell

```sh
printf '%s\n' '{"expression":"5*x+3=2*x+2"}' | python3 -I -B -S skills/shared-calc/scripts/shared_calc.py
```

Expected output

```json
{"both_sides":"4/3","x":"-1/3"}
```

## Contract

- Arithmetic returns `value`. Equality checks return `equal`, `left` and `right`. A unique solution includes substitution verification. A contradiction or identity returns `solutions` set to `none` or `infinite`.
- Numeric output is text, in exact decimal form up to 24 places or as a reduced fraction. Equation roots are rational. Only inventory quantities have integer and range constraints.
- Input limits and supported operations are in [the skill](skills/shared-calc/SKILL.md). Decimal commas are accepted. Thousands separators are unsupported. Exit 0 means the calculation ran, including mismatches. Exit 2 means the input was rejected. No partial batch results are emitted.
- Check assumptions and source quality separately. The script cannot establish that a recorded movement occurred. The host application controls its own processing of conversation data.

## Tests

Run `python -I -B -S tests/test_shared_calc.py` from this directory. No packages or network connection are required.

## Distribution

Shared Calc 0.1.1 is published under the [MIT license](LICENSE) by Omnissia. The desktop skill requires local execution. No account, API key or server is needed by the calculator.
