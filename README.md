# EnvFactory

EnvFactory reads an OpenAPI description of a web API, works out which calls depend on which, checks those dependencies by calling a local test server, and samples sequences of calls that an agent could be trained on.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
[![Docs](https://img.shields.io/badge/docs-online-blue)](https://automate-capture.github.io/envfactory/)

**Status:** an experimental implementation, installed from source, not published to PyPI. The repository has a small test file (`tests/test_envfactory.py`, 19 test functions) that runs against one example API; it has not been tried on other API descriptions, and it records no results from training an agent.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/figures/pipeline-dark.svg">
    <img src="docs/assets/figures/pipeline-light.svg" alt="EnvFactory reads an OpenAPI file, infers which endpoint produces the value another endpoint needs, checks each dependency by calling the endpoints on a local sandbox server, and samples call sequences along the confirmed edges. The example trace creates a project, creates a task in it with the project id, and reads the task back with the task id." width="820">
  </picture>
</p>

## The idea

An agent that uses tools has to call an API in the right order: you cannot create a task before the project that holds it exists, and you need the new task's id to read it back. Training such an agent needs many realistic call sequences, and writing them by hand does not scale.

EnvFactory gets them from the API description. It looks for places where a response field (`id`, `task_id`) matches the name of a path parameter in another call, treating that as a *dependency*: the first call must run before the second and supplies its input. It then tries each dependency for real against a sandbox server and marks it *confirmed* when the dependent call succeeds. Finally it walks the graph of confirmed dependencies at random, filling in each call with values from earlier responses, and records each walk as a trace.

## Install

```bash
pip install git+https://github.com/Automate-Capture/envfactory.git
pip install pyyaml networkx faker flask
```

Python 3.10 or later. The distribution and the Python package are both named `envfactory`. The second line is needed because `pyproject.toml` declares only `requests`, while the code also imports `yaml`, `networkx`, `faker` and `flask`.

To work on it locally:

```bash
git clone https://github.com/Automate-Capture/envfactory.git
cd envfactory
pip install -e ".[dev]" pyyaml networkx faker flask
pytest tests/ -v
```

## Try it

The repository ships a five-endpoint example API, `tests/fixtures/task_api.yaml` (create a project, create, list, get and delete tasks). This follows the test in `tests/test_envfactory.py`:

```python
from envfactory import EnvironmentVerifier, TrajectorySynthesizer
from envfactory.sandbox_server import SandboxServer
from envfactory.schema_ingestion import SchemaIngester

spec = SchemaIngester().load("tests/fixtures/task_api.yaml")

# verify() starts its own sandbox, calls each endpoint, and stops it again.
dag = EnvironmentVerifier().verify(spec)
print(dag.confirmed_edges)      # list of (producer, consumer) operation ids

# Sampling replays calls against a running server.
sandbox = SandboxServer()
base_url = sandbox.start()
try:
    sampler = TrajectorySynthesizer(base_url)   # the class is TrajectorySampler
    traces = sampler.sample(dag, min_depth=2, max_depth=3, n_trajectories=3)
    for trace in traces:
        print(trace.depth, [step.endpoint_id for step in trace.steps])
finally:
    sandbox.stop()
```

This prints the confirmed dependencies, then one line per trace with its length and the endpoint names in order. The traces are random, so they differ between runs.

**A limit to know about.** The sandbox server (`sandbox_server.py`) is a fixed in-memory task-management API with five routes under `/projects` and `/tasks`. It does not read your specification. When you verify a different API, its calls are sent to those same routes, so calls to any other path return an error and their dependencies stay unconfirmed. Verifying an arbitrary API against a matching server is not implemented.

## How it works

| Step | Class | What it does |
|---|---|---|
| Read | `SchemaIngester.load` | Parses an OpenAPI 3 or Swagger 2 file, or URL, into a `NormalizedSpec` of `EndpointDef` objects. `$ref` references are resolved. |
| Infer | `DependencyInferrer.infer` | Builds a directed graph (`networkx.DiGraph`) with one node per endpoint. For each path parameter it picks the best-matching field in a successful (2xx) response of another endpoint, by name similarity and type. It also links `POST` endpoints to the `PUT`, `PATCH` and `DELETE` endpoints under their path. |
| Verify | `EnvironmentVerifier.verify` | Runs the endpoints in dependency order against the sandbox using generated fake request bodies, stores each response in a `SessionState`, and marks an edge `confirmed` when the dependent call returns 2xx. A failure is retried once with a value of the same name from any other endpoint. Returns a `VerifiedDAG` with `graph`, `session_state`, `failures`, and the `confirmed_edges` and `unconfirmed_edges` properties. |
| Sample | `TrajectorySampler.sample` | Random walks over the graph, preferring confirmed edges and weighting by match score. Returns a list of `ExecutionTrace`, each holding `ExecutionStep` records (endpoint, resolved URL, request body, status code, response, resolved parameters). |

`from envfactory import EnvFactory` is another name for `EnvironmentVerifier`, and `TrajectorySynthesizer` is another name for `TrajectorySampler`.

## What was not measured

The repository contains no measurement of how well inferred dependencies match the true ones, how varied the traces are, or whether an agent trained on them improves. The word "calibrated" in the project description and the docs site has no counterpart in the code: nothing calibrates the traces.

## Reference

### Modules

All under `src/envfactory/`.

| Module | Contents |
|---|---|
| `schema_ingestion` | `SchemaIngester`, `NormalizedSpec`, `EndpointDef`, `ParamDef` |
| `dependency_inference` | `DependencyInferrer` |
| `environment_verifier` | `EnvironmentVerifier`, `VerifiedDAG` |
| `session_state` | `SessionState` (`store`, `get`, `has`, `resolve_params`, `all_values`), `UnresolvableParameterError` |
| `trajectory_sampler` | `TrajectorySampler`, `ExecutionTrace`, `ExecutionStep` |
| `sandbox_server` | `SandboxServer` (`start()` returns the base URL, `stop()`): a Flask app run in a thread on `127.0.0.1` |

### Session state

```python
from envfactory.session_state import SessionState

state = SessionState()
state.store("createProject", "id", "abc123")
state.get("createProject", "id")                  # "abc123"
# state.resolve_params(endpoint, dag) fills an endpoint's path and query
# parameters from confirmed edges, and raises UnresolvableParameterError
# if a required one cannot be found.
```

## Documentation and paper

- [Documentation site](https://automate-capture.github.io/envfactory/)
- The repository's own write-up, "EnvFactory: Scaling Tool-Use Agents via Executable Environments Synthesis and Robust RL" (Young, 2026), is in [`paper/`](paper/) as [LaTeX source](paper/main.tex) and [PDF](paper/EnvFactory-Young2026.pdf). The repository does not name an earlier paper that this code implements.
- The figure is rebuilt by `docs/assets/figures/src/figures.py`.

## Licence

[MIT](LICENSE) © Andrew Young / Automate Capture Research

```bibtex
@software{envfactory,
  title  = {EnvFactory: Synthetic Environments for Tool-Use Agent Training},
  author = {Young, Andrew},
  year   = {2026},
  url    = {https://github.com/Automate-Capture/envfactory}
}
```

This is an experimental implementation produced by an autonomous research pipeline. Published code alone does not establish independent reproduction or production readiness.
