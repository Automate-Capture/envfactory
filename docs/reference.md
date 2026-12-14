# API Reference

All modules are under `src/envfactory/`. The names below are the ones the code defines. `EnvFactory` is another name for `EnvironmentVerifier`, and `TrajectorySynthesizer` is another name for `TrajectorySampler`; both aliases are exported from `envfactory`.

## `schema_ingestion`

### `SchemaIngester.load(path_or_url: str) -> NormalizedSpec`

Reads an OpenAPI 3 or Swagger 2 document from a file path or a URL (YAML or JSON) and returns a `NormalizedSpec`.

```python
from envfactory.schema_ingestion import SchemaIngester

spec = SchemaIngester().load("tests/fixtures/task_api.yaml")
print(len(spec.endpoints))                       # 5
print([ep.operation_id for ep in spec.endpoints])
```

Data classes: `NormalizedSpec(title, version, base_url, endpoints)`, `EndpointDef(method, path, operation_id, path_params, query_params, request_body_schema, response_schemas)`, `ParamDef(name, location, schema_type, required, schema)`.

## `dependency_inference`

### `DependencyInferrer.infer(endpoints: list[EndpointDef]) -> nx.DiGraph`

Returns a graph with one node per `operation_id`. Edges run from the endpoint that produces a value to the one that needs it and carry `param_name`, `source_field`, `score`, `confirmed` and `parameter_bindings`.

```python
from envfactory.dependency_inference import DependencyInferrer
from envfactory.schema_ingestion import SchemaIngester

spec = SchemaIngester().load("tests/fixtures/task_api.yaml")
graph = DependencyInferrer().infer(spec.endpoints)
for producer, consumer, data in graph.edges(data=True):
    print(producer, "->", consumer, data["param_name"], data["score"])
```

## `environment_verifier`

### `EnvironmentVerifier(sandbox: SandboxServer | None = None)`

### `EnvironmentVerifier.verify(spec: NormalizedSpec) -> VerifiedDAG`

Infers the graph and checks it by calling the endpoints on a sandbox server. Without a `sandbox` argument it starts and stops its own.

```python
from envfactory import EnvironmentVerifier
from envfactory.schema_ingestion import SchemaIngester

spec = SchemaIngester().load("tests/fixtures/task_api.yaml")
dag = EnvironmentVerifier().verify(spec)
print(dag.confirmed_edges)
print(dag.unconfirmed_edges)
print(dag.failures)
```

### `VerifiedDAG`

A data class with `graph` (`nx.DiGraph`), `session_state` (`SessionState`), `failures` (list of dicts with `consumer`, `producer`, `param`, `status`), and two properties, `confirmed_edges` and `unconfirmed_edges`, each a list of `(producer, consumer)` pairs. They are properties, not methods: write `dag.confirmed_edges`, not `dag.confirmed_edges()`.

## `sandbox_server`

### `SandboxServer(host="127.0.0.1", port=0)`

`start() -> str` starts a Flask server in a thread and returns its base URL (port 0 picks a free port). `stop() -> None` shuts it down. The server has five fixed routes and no other methods: `POST /projects`, `POST /projects/<project_id>/tasks`, `GET /projects/<project_id>/tasks`, `GET /tasks/<task_id>` and `DELETE /tasks/<task_id>`.

```python
import requests
from envfactory.sandbox_server import SandboxServer

server = SandboxServer()
base = server.start()
try:
    project = requests.post(f"{base}/projects", json={"name": "demo"}).json()
    task = requests.post(f"{base}/projects/{project['id']}/tasks", json={"title": "t"}).json()
    print(requests.get(f"{base}/tasks/{task['id']}").status_code)   # 200
finally:
    server.stop()
```

## `session_state`

### `SessionState`

`store(endpoint_id, field_name, value)`, `get(endpoint_id, field_name)` (returns `None` if absent), `has(endpoint_id, field_name)`, `all_values()` (a copy of the dictionary) and `resolve_params(endpoint, dag) -> dict`.

### `UnresolvableParameterError(endpoint_id, param_name)`

Raised by `resolve_params` when a required path parameter has no stored value on any incoming edge.

```python
from envfactory.session_state import SessionState

state = SessionState()
state.store("createProject", "id", "abc123")
print(state.get("createProject", "id"))      # abc123
```

## `trajectory_sampler`

### `TrajectorySampler(base_url: str)`

### `TrajectorySampler.sample(dag, min_depth=2, max_depth=5, n_trajectories=5) -> list[ExecutionTrace]`

Random walks over `dag.graph`, calling each endpoint on the server at `base_url`. The server must be running and must serve the routes of the endpoints in the graph.

`ExecutionTrace` has `steps` (list of `ExecutionStep`), `success` (false if any step returned 400 or more) and the property `depth` (number of steps). `ExecutionStep` has `endpoint_id`, `method`, `path`, `resolved_url`, `request_body`, `status_code`, `response_data` and `resolved_params`.

See the [Quick Start](getting-started/quick-start.md) for a complete run.
