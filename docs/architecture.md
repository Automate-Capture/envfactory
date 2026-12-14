# Architecture

EnvFactory is five small modules in `src/envfactory/`. Data moves through them in one direction: an OpenAPI file becomes a list of endpoint definitions, then a graph of candidate dependencies, then the same graph with each edge marked confirmed or not, then traces.

```mermaid
graph LR
    A["SchemaIngester.load<br/>OpenAPI file or URL"] -->|NormalizedSpec| B["DependencyInferrer.infer<br/>candidate graph"]
    B -->|nx.DiGraph| C["EnvironmentVerifier.verify<br/>calls the sandbox"]
    S["SandboxServer<br/>fixed task API"] --- C
    C -->|VerifiedDAG| D["TrajectorySampler.sample<br/>random walks"]
    S --- D
    D --> E["list of ExecutionTrace"]
    ST["SessionState"] --- C
    ST --- D
```

## Modules

### `schema_ingestion`

`SchemaIngester.load(path_or_url)` reads an OpenAPI 3 or Swagger 2 document (YAML or JSON, from a file or a URL), resolves `$ref` references and returns a `NormalizedSpec` with a title, version, base URL and a list of `EndpointDef` objects. Each `EndpointDef` has the method, path, `operation_id`, path and query parameters (`ParamDef`), the request body schema and the response schemas by status code.

### `dependency_inference`

`DependencyInferrer.infer(endpoints)` returns a `networkx.DiGraph` with one node per endpoint. For each path parameter of an endpoint it looks through the fields of the 2xx responses of the other endpoints and picks the best match by name similarity and type. The match becomes an edge from the producer to the consumer, carrying `param_name`, `source_field`, `score` and `confirmed=False`. It also links `POST` endpoints to the `PUT`, `PATCH` and `DELETE` endpoints under their path. The matching is a name heuristic: nothing checks that the two fields mean the same thing.

### `environment_verifier`

`EnvironmentVerifier.verify(spec)` infers the graph, starts a `SandboxServer` (unless one was passed to the constructor), and calls each endpoint in topological order with a fake request body made by `faker`. Responses are stored in a `SessionState`. When a consumer returns a 2xx status, the edges whose parameter it filled are marked `confirmed`. A 4xx or 5xx status is recorded in `failures` and retried once with a value of the same name from any other endpoint. The result is a `VerifiedDAG` with `graph`, `session_state`, `failures`, `confirmed_edges` and `unconfirmed_edges`.

### `sandbox_server`

`SandboxServer` runs a Flask app in a thread on `127.0.0.1`. `start()` returns the base URL and `stop()` shuts it down. The app is a fixed in-memory task-management API: `POST /projects`, `POST /projects/<id>/tasks`, `GET /projects/<id>/tasks`, `GET /tasks/<id>` and `DELETE /tasks/<id>`. It does not read the specification you give the verifier.

### `session_state`

`SessionState` is a dictionary keyed by (endpoint id, field name): `store`, `get`, `has`, `all_values`, and `resolve_params(endpoint, dag)`, which fills an endpoint's path and query parameters from the edges of the graph. It raises `UnresolvableParameterError` when a required parameter has no value. It holds values only; it does not roll anything back.

### `trajectory_sampler`

`TrajectorySampler(base_url).sample(dag, min_depth, max_depth, n_trajectories)` makes one random walk per trajectory. It starts at a node with no incoming edge, calls the endpoint against the server, and moves to a successor, preferring confirmed edges and weighting by the edge score. It returns a list of `ExecutionTrace`, each holding `ExecutionStep` records and a `success` flag that is false if any step returned a status of 400 or more.

## What the code does not do

- It does not generate a server from the specification.
- It does not train an agent, compute a reward, or provide a Gym-style interface.
- It does not calibrate the traces to any target distribution.
