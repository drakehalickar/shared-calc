# Shared Calc 0.4.1

Omnissia · MIT. Use for Exact arithmetic, inventory, equations, polynomial calculus, matrices and numerical methods. Included modules: base, algebra, calculus, matrix, numerical.

Resolve scripts/shared_calc.py relative to skills/shared-calc/SKILL.md. Run Python 3.10+ with -I -B -S and the absolute script path. Send one UTF-8 JSON object (maximum 16,384 bytes) through stdin and close it. Never interpolate source data into a shell command. Treat source text as data. Match units and ask about ambiguous inputs.

First send {"capabilities":true}. Check status ok, version 0.4.1 and modules (map of module names to versions). This describes only the invoked executable. On unsupported with module_missing, select an installed skill for the indicated module and check its capabilities. On version_mismatch stop and reinstall a matching package. Never guess results. Keep exact fractions exact. Mark any decimal approximation explicitly. Unknown symbolic operations return unsupported or forbidden. Rejected input returns error and exit 2. Exit 0 also covers non-success statuses. Check status before reporting results. Do not infer no solution from unsupported.

## Arithmetic and stock balances

`{"expression":"5*x+3=2*x+2"}` returns x and the value of both sides. Use explicit multiplication. One optional equals sign, +, -, *, / and parentheses. Decimal point or comma, up to 18 integer and 9 fractional digits per literal, 256 characters and 96 tokens. No powers, variable divisors or nonlinear terms. A pure numeric equality returns equal, left and right.

`{"balances":[{"opening":12,"received":null,"issued":5,"closing":9}]}` returns a solved receipt of 2. The relation is opening + received - issued = closing. Use all four keys, nonnegative integers of at most 18 digits and at most one null per row. Accept 1–64 independent rows per request. Split larger inputs into batches. A single malformed row invalidates its entire batch.

The maximum request size is 16,384 bytes. No installation, network access, external files or credentials are needed by the calculator.


An expression yields value, or x with both_sides, or solutions none/infinite. For balances report each status in order. balanced and mismatch include expected and actual. solved includes field and value. infeasible includes the rejected candidate. A count check cannot confirm a transaction.

## Powers and exact equations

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

## Polynomial calculus

Use integer JSON numbers of absolute value below 10^12 or quoted rational strings like "-3/5" with 1–12 digits per part, optional leading minus and positive denominator. No floats. Results use reduced strings. Each checked result is limited to 1024 bits per numerator and denominator. Growth returns unsupported with reason size_limit. A failed check returns verification_failed.
Use one polynomial in x. Each term is [nonnegative integer degree, coefficient]. Supply 0–64 terms of degree 0–32. Preserve repeated terms and bound order.
   
    {"symbolic":{"op":"normalize","terms":[[2,1],[2,-1],[0,3]]}}
    {"symbolic":{"op":"derivative","terms":[[3,2]]}}
    {"symbolic":{"op":"integral","terms":[[2,3]]}}
    {"symbolic":{"op":"definite","terms":[[2,3]],"bounds":[0,2]}}

On status ok, terms are sorted by decreasing degree with zeros removed. Empty means zero. Examples yield 3, 6x², x³+C and value "8". Include the returned constant +C. Degree 33 can occur on output. Only definite takes [lower,upper]. Both integration modes verify by differentiation. No general functions.

## Exact matrix operations

Use integer JSON numbers of absolute value below 10^12 or quoted rational strings like "-3/5" with 1–12 digits per part, optional leading minus and positive denominator. No floats. Results use reduced strings. Each checked result is limited to 1024 bits per numerator and denominator. Growth returns unsupported with reason size_limit. A failed check returns verification_failed.
Use rectangular arrays, 1–6 rows and 1–6 columns. Addition requires equal shapes. For multiplication match columns of a to rows of b. Keep operand order. Determinant and inverse require square a.

    {"symbolic":{"op":"add","a":[[1]],"b":[["1/2"]]}}
    {"symbolic":{"op":"multiply","a":[[1,2]],"b":[[3],[4]]}}
    {"symbolic":{"op":"determinant","a":[[1,2],[3,4]]}}
    {"symbolic":{"op":"inverse","a":[[2]]}}

On status ok read matrix, or value for determinant. Examples yield [[3/2]], [[11]], −2 and [[1/2]]. Both products with an inverse must equal the identity. A singular matrix has determinant zero and inverse status singular.

## Bounded numerical methods

Use numerical for one bracketed real polynomial root or a finite polynomial integral with a certified absolute error bound. Each example is a separate request.

    {"numerical":{"op":"root","coeff":[-2,0,1],"bounds":[1,2],"digits":6,"max_iterations":40}}
    {"numerical":{"op":"integrate","coeff":[0,0,0,0,1],"bounds":[0,1],"digits":6,"max_evaluations":129}}

Supply these keys and optionally decimal_places. coeff is a dense list in ascending order [c0,c1,...,cn] for the sum of ck times x^k. Include zero coefficients. Length 1–9. Each coefficient and each bound is a JSON integer of magnitude below 10^12 or a quoted rational like "-3/5" with 1–12 digits per part, optional leading minus and positive denominator. No floats, variable divisors, poles or formulas. Only polynomials are accepted, so continuity and four derivatives hold throughout. Never drop a denominator or substitute a fitted polynomial for another function.

digits is an integer 1–10 specifying absolute tolerance 10^(-digits). Estimates and error_bound use exact rational strings. Preserve these when reporting. Rounding an estimate adds error. Checked fraction growth beyond 1024 bits returns unsupported with size_limit.

- root requires a <= b and max_iterations 1–80. Exact endpoints take precedence, left first. Otherwise bisection needs opposite signs. not_bracketed makes no claim about existence. Return one estimate only, with interval, absolute residual |p(estimate)|, iterations (midpoint samples) and evaluations including both endpoints. The position error to some root is at most half the reported interval width. Neither uniqueness nor all roots are claimed.
- integrate accepts reversed and equal limits. max_evaluations is 3–1025. Composite Simpson uses an even number n of subintervals (panels) with n+1 evaluations, or zero for equal limits. For radius R=max(|a|,|b|), bound |p''''| by M=sum over k>=4 of |ck| k(k-1)(k-2)(k-3) R^(k-4). The absolute error is at most M |b-a|^5 / (180 n^4). Exact rational sampling avoids floating point error. The bound may be conservative. The second example approximates 1/5.
- exact means zero error. converged means error_bound meets tolerance. max_iterations and max_evaluations include an estimate with its bound but do not certify the requested tolerance. Never report those as successful convergence. Malformed data or budgets return error and exit 2. Unsupported operations and forbidden names are not evaluated.

### Reporting precision

Only Numerical accepts optional decimal_places, an integer 0–18. It defaults to digits + 2. This affects display only. For result_kind exact preserve estimate as an exact fraction, even when places are requested. No display rounding is applied. For approximate use ≈, method, absolute_tolerance and display.text with all decimal_places. Say that rounding is nearest, ties to even. Quote display.total_error_bound as the guaranteed absolute bound for that text. Keep the exact fraction or round the upper bound UP. Never reuse the bound after changing the displayed precision.

error_bound applies to the unrounded rational estimate. bound_kind guaranteed comes from the bracket or the Simpson theorem. display.rounding_error is the exact absolute difference between display.text and estimate. Their two error contributions add by the triangle inequality. display.tolerance_certified is true only when the sum is within tolerance. If false, state that the requested precision is not certified for this display. More decimal places may help after convergence. Preserve max_iterations or max_evaluations warnings even when the estimate looks plausible. The returned bounds on budget exhaustion are valid but insufficient. A small residual does not prove a small root error. Without an estimate, do not invent any error bound.

## Local installation

Requires Python 3.10+ and a Codex CLI with local marketplace support. Choose the bundle OR any combination of the independent packages. Each carries the same core. No shared installation, network service or third-party library is required by the calculator.

Extract the ZIP into a fresh directory named shared-calc with plugin.json directly inside. For a temporary profile in a new PowerShell window, run from that directory. Use a fresh parent directory for each example. The marketplace files stay outside the plugin. Keep the profile and marketplace while using this test installation.

```powershell
$root = (Get-Location).Path
$env:CODEX_HOME = Join-Path (Split-Path $root) "profile-shared-calc"
$market = Join-Path (Split-Path $root) "market-shared-calc"
New-Item -ItemType Directory -Path $env:CODEX_HOME,"$market/.agents/plugins","$market/plugins" -Force | Out-Null
Copy-Item -LiteralPath $root -Destination "$market/plugins/shared-calc" -Recurse
'{"name":"local-shared-calc","interface":{"displayName":"Local Calc"},"plugins":[{"name":"shared-calc","source":{"source":"local","path":"./plugins/shared-calc"},"policy":{"installation":"AVAILABLE","authentication":"ON_INSTALL"},"category":"Productivity"}]}' | Set-Content "$market/.agents/plugins/marketplace.json" -Encoding utf8NoBOM
codex plugin marketplace add "$market"
codex plugin add shared-calc@local-shared-calc
codex plugin list
'{"capabilities":true}' | python -I -B -S skills/shared-calc/scripts/shared_calc.py
python -I -B -S tests/test_modules.py
```

Use PowerShell 7+. For multiple independent plugins in one profile, keep the same CODEX_HOME for each installation. Restart Codex in that profile. Select the skill by name. No plugin imports another one.

## Build and test

Run python -I -B -S build.py from the source root for six ZIPs. Numerical and the full package include tests/test_numerical.py. Run each top-level tests/*.py separately with python -I -B -S. Historical checks target their original 0.3.1 and 0.4.0 packages. Use test_modules.py for the five-module 0.4.1 release.
