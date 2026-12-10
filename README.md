# ReleaseTrace

Compare the workflows a release candidate touches and the test evidence it has collected.

## Use case

Release reviewers need to know which customer workflows are affected by a changed API and which tests actually ran on the candidate under review. The demo shows two fictional storefront candidates targeting the same address validation endpoint, with a different set of current test results.

## How it uses Relate

- **Mode** Single-file persistent Relate store.
- **Why this mode** A judge can inspect the same graph used by the dashboard. An inspectable file and seed make the result reproducible after a restart.
- **Graph model** A candidate `CHANGES` an endpoint. A workflow `CALLS` that endpoint. A test case `COVERS` the workflow. A run `EXECUTES` the test and was recorded `FOR_CANDIDATE`. The dashboard reads these paths from Relate via Cypher.
- **Evidence rule** For each linked test, use the latest attempt recorded for the candidate being reviewed. A prior candidate's pass is context and cannot verify the current candidate. A workflow without a linked test or current result needs evidence. A current failure appears separately.

## Setup and run

Requires Python 3.10+ and the [Relate CLI](https://relatedb.ai/docs/get-started/install/). Verified with Python 3.12 and Relate v1.6.0 on Linux. The CLI can be on your PATH, in `~/.local/bin`, or at a path set via `RELATE_BIN`.

From the repository root, run:

```sh
python3 -B server.py
```

Open [http://127.0.0.1:8091/](http://127.0.0.1:8091/). Both candidates load from the on-disk graph. Expand or collapse any workflow to inspect its endpoint, test and run. **Refresh from Relate** reads the store again. Use `--port 8092` if the default port is busy.

| Candidate | Changed endpoint | Impacted workflows | Expected evidence |
|---|---|---|---|
| RC-17 | `POST /addresses/validate` | Checkout shipping step, Edit a saved address | **1/2 verified.** Saved-address test E2E-204 has no current run. Its earlier RC-16 pass is displayed for context. |
| RC-18 | `POST /addresses/validate` | Checkout shipping step, Edit a saved address | **2/2 verified.** E2E-204 passed on attempt 2. The earlier failed attempt remains visible. |

Run the integration tests, which execute the actual Cypher against the bundled store and a newly seeded store:

```sh
python3 -B -m unittest discover -s tests -v
```

## Where the data lives

- `data/releases.rl` is the persistent store opened read-only by the app.
- `data/seed.cypher` defines all fictional nodes and relationships.
- `queries/comparison.cypher` returns impact paths, test mappings and candidate-specific evidence.

To create an independent copy and run the app against it:

```sh
python3 -B server.py --seed --store data/rebuilt.rl
python3 -B server.py --store data/rebuilt.rl
```

The seed command accepts a new file path. Existing stores are preserved. You can run the dashboard query directly from the repository root:

```sh
relate query --database data/releases.rl --read-only --mode table < queries/comparison.cypher
```

## Scope and tools

The dashboard reviews test records already present in Relate. The sample models direct API dependencies and assumes every linked test is required. It uses fictional workflow, endpoint and test-run records. There is no live CI integration or automatic release approval.

Python's standard library serves the API and invokes the Relate CLI. The interface uses HTML, CSS and vanilla JavaScript. AI-assisted development used OpenAI Codex for implementation, test authoring and verification. The application runs without an LLM or paid service.
