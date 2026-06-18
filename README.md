# Covaric

**Covaric** is a combinatorial test design (CTD) tool: it takes a model of a
system's parameters, their values, and the constraints between them, and
generates a small set of test cases that covers every *t*-way interaction
(pairwise by default). A handful of well-chosen tests can exercise every pair
(or triple, etc.) of parameter values, which empirically catches the large
majority of interaction faults for a tiny fraction of the cost of exhaustive
testing.

```
covaric generate --model examples/ecommerce.txt --strength 2
```

## Why combinatorial testing

Empirical studies of fault databases (Kuhn, Wallace & Gallo; summarized in the
NIST work below) found that most software failures are triggered by a single
parameter or by the interaction of two parameters, and that essentially all
observed failures were triggered by interactions of six or fewer parameters.
A *t*-way **covering array** guarantees that every combination of values for
every *t* parameters appears in at least one test, so a pairwise (t=2) suite is
both small and high-yield.

## Features

- **Model layer** — parameters (name + discrete values) and a System Under Test
  that bundles parameters with constraints.
- **Constraints** — forbidden combinations and `IF ... THEN ...` dependency
  rules, with equality / inequality / set-membership conditions.
- **Engine** — an **IPOG** (In-Parameter-Order-General) generator that builds a
  *t*-way covering array of any strength, honoring constraints.
- **Must-run scenarios (seeding)** — pin partial scenarios that are guaranteed
  to appear in the suite and emitted first, in a user-defined order (the
  "seeding" feature of PICT / NIST ACTS); seeds count toward coverage so the
  suite stays minimal.
- **Coverage** — measures the exact percentage of valid *t*-way interactions a
  test set covers and emits a green / red interaction matrix report.
- **Export** — Gherkin (`Given`/`When`/`Then`) feature files and a skeletal
  `pytest` scaffold.
- **CLI** — `covaric generate | coverage | export`, plus `projects | models`
  to work against models saved in a remote Covaric server.

## Quick start

```bash
pip install -e .
covaric generate --model examples/ecommerce.txt --strength 2
covaric coverage --model examples/ecommerce.txt --strength 2
covaric export --model examples/ecommerce.txt --strength 2 --format gherkin
```

### Working with saved (remote) models

The same commands can source a model saved through the web app instead of a
local file. Point `--server` at your deployment (or set `COVARIC_API`; it
defaults to the hosted instance), browse with `projects` / `models`, then
reference a model by `Project/Model` name. The model's saved strength, must-run
seeds, and workflow are inherited automatically (override with `--strength` /
`--seed`):

```bash
covaric projects
covaric models --project ReserveFlow
covaric generate --remote "ReserveFlow/Lifecycle"          # inherits saved seeds
covaric coverage --remote "ReserveFlow/Lifecycle"
covaric export   --remote "ReserveFlow/Lifecycle" --format gherkin -o suite.feature
```

## Model format

Covaric reads a simple PICT-inspired text format (its structure is modeled on
the public Microsoft PICT model grammar — see PROVENANCE) and an equivalent
JSON format. Example (`examples/ecommerce.txt`):

```
# Parameters: "Name: v1, v2, ..."
OS:        Windows, macOS, Linux
Browser:   Chrome, Firefox, Safari
Payment:   Card, PayPal, Crypto

# Constraints
IF [OS] = "Windows" THEN [Browser] <> "Safari";
[Payment] = "Crypto", [OS] = "macOS";   # forbidden combination
```

---

## PROVENANCE

> **Clean-room statement (engine & model).** Covaric's **generation algorithm,
> parameter/constraint model, and coverage *measurement*** are derived **only**
> from published computer-science literature and permissively licensed
> open-source reference tools, all listed below. **No proprietary or commercial
> combinatorial-testing product's documentation, UI, source, or other material
> was consulted or used** for the engine, model, constraints, or coverage math.
> In particular, none of that is sourced from Hexawise.
>
> **Disclosure (UI / framing only).** Two *presentation-layer* aspects of the
> web UI ([`ui/`](ui/)) took **conceptual** inspiration from public Hexawise blog
> posts, read only to understand general UX and messaging:
>
> * the interactive coverage-matrix view — from
>   ["Introducing the Hexawise Coverage Matrix"](https://hexawise.com/posts/introducing-the-hexawise-coverage-matrix);
> * the efficiency / value-add framing ("more coverage in fewer tests") behind
>   the efficiency panel — from
>   ["The secret behind Hexawise's test design"](https://hexawise.com/posts/the-secret-behind-hexawise-s-test-design).
>
> No Hexawise code, markup, styling, assets, or numbers were used. The
> implementations, data models, the `/api/coverage` matrix/efficiency payloads,
> and **every metric shown** are entirely original and computed by Covaric's own
> clean-room engine and coverage measurement (the efficiency rationale is
> grounded in the public NIST fault-distribution data already cited below). This
> disclosure exists so the provenance record stays honest about what informed
> which layer.

**Initial commit date-stamp: 2026-06-11.**

The engine, model, constraint handling, and coverage measurement are built from
these public sources:

1. **Lei, Kacker, Kuhn, Okun & Lawrence — "IPOG: A General Strategy for T-Way
   Software Testing"** (14th IEEE Intl. Conf. and Workshops on the Engineering
   of Computer-Based Systems, ECBS 2007), pp. 549–556.
   *The core horizontal-growth / vertical-growth covering-array algorithm in
   [`covaric/engine/ipog.py`](covaric/engine/ipog.py) is a direct implementation
   of the IPOG-Test procedure described in this paper.*

2. **NIST ACTS / Automated Combinatorial Testing for Software**
   (R. Kuhn, R. Kacker, Y. Lei). NIST's public ACTS documentation and the
   accompanying technical reports describe mixed-strength coverage and the
   constraint-handling model that informs
   [`covaric/constraints/`](covaric/constraints/) and the validity filtering in
   the engine and coverage modules.
   <https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software>

3. **Kuhn, Kacker & Lei — "Introduction to Combinatorial Testing"**
   (CRC Press / NIST Special Publication 800-142, *Practical Combinatorial
   Testing*). Source for the fault-distribution rationale, the definition of
   covering arrays, and coverage-measurement concepts used in
   [`covaric/coverage/`](covaric/coverage/).

4. **Microsoft PICT** — Pairwise Independent Combinatorial Testing tool,
   MIT-licensed, <https://github.com/microsoft/pict>.
   *Studied for its publicly documented model-file grammar (`Param: v1, v2`,
   `IF [A]=".." THEN [B]<>".."`) and the structure of its constraint
   exclusion model. Covaric's text model format in
   [`covaric/model/loader.py`](covaric/model/loader.py) is inspired by this
   public grammar; no PICT source code was copied.*

Each module header cites the specific source it draws from.

## License

MIT — see `LICENSE`.
