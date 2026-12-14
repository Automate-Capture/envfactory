# Research Notes

## The problem

A tool-using agent has to call an API in a valid order: some calls need a value that an earlier call returned, such as a project id before a task can be created. Training or testing such an agent needs call sequences that respect those orderings, and writing them by hand for each API is slow.

## What this repository does about it

EnvFactory guesses the orderings from an OpenAPI description, tries them against a local server, and samples call sequences along the ones that worked. See [Architecture](architecture.md) for the steps.

The guess is a name heuristic. It matches a path parameter (for example `task_id`) to a response field of another endpoint (for example `id` or `task_id`) by name similarity and type. The check is whether the dependent call returns a 2xx status on the sandbox server. Because that server is a fixed task-management API, the check is meaningful only for APIs with the same routes.

## What was measured

The repository has 19 tests in `tests/test_envfactory.py`. They run the pipeline on one five-endpoint example (`tests/fixtures/task_api.yaml`) and check that the endpoints are parsed, that creating a project feeds creating a task, that the sandbox server answers, and that sampled traces are produced. There is no measurement of dependency accuracy, trace diversity, or the effect of training an agent on the traces.

## What is not in the code

Earlier versions of these notes described features that the code does not have: formal correctness guarantees, calibration of trajectories, reinforcement-learning feedback, immutable environment snapshots, a Gym-style step interface, and export to dataset formats. None of these exists. The paper in `paper/` carries a dated correction note about its own claims.

## Related work

The repository does not implement a particular earlier paper. Work on the same problem includes Toolformer (Schick et al., 2023, arXiv:2302.04761), which trains a model to decide when to call tools; ReAct (Yao et al., 2022, arXiv:2210.03629), which interleaves reasoning with actions; Gorilla (Patil et al., 2023, arXiv:2305.15334), which trains a model on API calls; and ToolLLM (Qin et al., 2023, arXiv:2307.16789), which builds a large set of real API calls for training. These are cited as background; EnvFactory has not been compared with any of them.
