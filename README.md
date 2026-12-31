# Shared Calc

Solve small linear systems and quadratics, check stock movements, solve a missing count and verify one-variable linear equations. This desktop skill needs Python 3.10 or later and uses only the standard library. The command reads one UTF-8 JSON object from standard input and writes JSON to standard output. It does not read source documents, save history or contact services.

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

## Structured algebra

Send one object per invocation. Each JSON line below is a separate example. Do not supply expression text as a coefficient. Use only the exact fields shown.

```jsonl
{"algebra":{"base":"-2/3","exponent":3}}
{"algebra":{"domain":"R","quadratic":[2,-2,-1]}}
{"algebra":{"domain":"Q","vars":["x","y"],"rows":[[1,1,5],[1,-1,1]]}}
{"algebra":{"domain":"R","vars":["x","y"],"rows":[[1,2,3]]}}
```

- Scalars are JSON integers with magnitude below 10^12 or strings of 1–12 ASCII digits with optional leading minus and optional / followed by 1–12 digits for a positive denominator. Convert exact decimals to fractions. No floats, booleans, variable denominators or formulas. Algebra rational outputs use reduced strings such as "3" and "-2/3".
- Power takes a rational base and a JSON integer exponent from 0 through 32. Reject 0^0. The first example gives status value and value "-8/27". Powers are separate from expression syntax.
- Domain is mandatory for equations. R means real, Q rational, Z integer and N0 nonnegative integer for every variable. Preserve the requested domain. Ask when ambiguous. Never discard constraints or round a solution into the domain.
- Quadratic [a,b,c] means a*x^2 + b*x + c = 0, including a=0. Status finite gives a roots array in increasing order, repeated roots once. Each irrational root is an object representing center + sign × sqrt(radicand), with the positive square root and integer sign ±1. The second example gives 1/2 ± sqrt(3/4). Keep the symbolic form. Status all means every element of the domain satisfies the equation.
- Systems use 1–8 distinct case-sensitive variable names matching [A-Za-z][A-Za-z0-9_]{0,15}. Supply 1–12 rows [a1,...,an,b] for a1*x1 + ... + an*xn = b. Keep zero coefficients. Every vector follows vars order. Status unique gives solution ["3","2"] in example three. Status infinite gives point and basis. Example four gives [3,0] + t × [-2,1]. Use one independent parameter in the requested field per basis vector. Report the full family.
- Status no_solution means no solution in that domain. Status unsupported gives a reason. Consistent rank-deficient systems over Z or N0 yield integer_family, even when constraints might leave zero or one solution. Other simple domain labels yield domain. A constraints field yields constraints. Arbitrary inequalities, mixed domains, nonlinear systems and complex roots are outside scope. Do not transform a nonlinear problem into a linear one by dropping terms.
- Power results and stored elimination entries are limited to 1024 bits per reduced numerator and denominator. A size_limit or verification_failed response gives no mathematical conclusion. All supported candidate roots, solution points and basis directions are checked against the original coefficients. Directions must give zero on the left of every homogeneous row.
- Exit 0 includes unsupported. Check status before reporting any answer. Invalid requests, including zero denominators and malformed rows, return error and exit 2. Never report a rejected request as a contradiction.

## Verification

The legacy expression and balances contracts remain unchanged. Algebra uses exact fractions, Gauss-Jordan elimination with row swaps, and integer square-root tests. No floating-point approximation is used. The local calculator has no third-party dependencies.

## Tests

Run `python -I -B -S tests/test_algebra.py` for algebra and CLI checks.

Run `python -I -B -S tests/test_shared_calc.py` from this directory. No packages or network connection are required.

## Distribution

Shared Calc 0.2.0 is distributed under the [MIT license](LICENSE) by Omnissia. The desktop skill requires local execution. No account, API key or server is needed by the calculator.
