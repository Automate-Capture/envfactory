# Quick Start

This page follows the test in `tests/test_envfactory.py` and uses the example API in `tests/fixtures/task_api.yaml` (create a project; create, list, get and delete tasks). Run it from the repository root after [installing](installation.md).

## Verify dependencies and sample call sequences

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

The first line printed is the list of confirmed dependencies. For the example file it is:

```text
[('createProject', 'listTasks'), ('createProject', 'createTask'), ('listTasks', 'getTask'), ('listTasks', 'deleteTask')]
```

Then one line per trace gives its length and the endpoint names in order, for example `2 ['createProject', 'createTask']`. The traces are random, so they differ between runs. The Flask sandbox also logs each request it receives to the console.

## Session state

`SessionState` stores values taken from responses, keyed by endpoint and field:

```python
from envfactory.session_state import SessionState

state = SessionState()
state.store("createProject", "id", "abc123")
state.get("createProject", "id")      # "abc123"
state.has("createProject", "id")      # True
```

`state.resolve_params(endpoint, dag)` fills an endpoint's path and query parameters from the edges of a graph and raises `UnresolvableParameterError` if a required one cannot be found.

## Limits

The sandbox is a fixed task-management API and does not follow your specification, so only an API with the same routes can have its dependencies confirmed. See the [home page](../index.md#a-limit-to-know-about).
