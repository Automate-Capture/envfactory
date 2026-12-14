# EnvFactory

EnvFactory reads an OpenAPI description of a web API, works out which calls depend on which, checks those dependencies by calling a local test server, and samples sequences of calls that an agent could be trained on.

**Status:** an experimental implementation, installed from source and not published to PyPI. It has a small test file (19 tests) that runs against one example API. It has not been tried on other API descriptions, and the repository records no results from training an agent.

![EnvFactory pipeline](assets/figures/pipeline-light.svg)

## The idea

An agent that uses tools has to call an API in the right order: a task cannot be created before the project that holds it, and the new task's id is needed to read it back. Training such an agent needs many call sequences, and writing them by hand does not scale.

EnvFactory takes them from the API description:

1. **Read.** `SchemaIngester` parses an OpenAPI 3 or Swagger 2 file into endpoint definitions.
2. **Infer.** `DependencyInferrer` matches a path parameter of one call (such as `task_id`) to a response field of another call (such as `id`) by name similarity and type. Each match is a candidate dependency.
3. **Verify.** `EnvironmentVerifier` runs the calls against a sandbox server in dependency order. A dependency is marked *confirmed* when the dependent call returns a 2xx status.
4. **Sample.** `TrajectorySampler` does weighted random walks over the graph, preferring confirmed edges, and records each walk as a trace.

## Install

```bash
pip install git+https://github.com/Automate-Capture/envfactory.git
```

Python 3.10 or later. See [Installation](getting-started/installation.md) and the [Quick Start](getting-started/quick-start.md).

## A limit to know about

The sandbox server is a fixed in-memory task-management API with five routes under `/projects` and `/tasks`. It does not read your specification. When you verify a different API, its calls go to those same routes, so calls to any other path fail and their dependencies stay unconfirmed. Verifying an arbitrary API against a matching server is not implemented.

## What was not measured

The repository contains no measurement of how well inferred dependencies match the true ones, how varied the traces are, or whether an agent trained on them improves.

## Links

- [Source on GitHub](https://github.com/Automate-Capture/envfactory)
- [Architecture](architecture.md), [API reference](reference.md), [Research notes](research.md)
