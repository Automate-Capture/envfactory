#!/usr/bin/env python3
"""README figures for envfactory. Run: python3 figures.py (writes next to src/)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from figkit import Fig  # noqa: E402

OUT = Path(__file__).resolve().parent.parent


def pipeline() -> Fig:
    """An API description becomes a checked dependency graph and then a sampled call sequence."""
    f = Fig(
        830, 404,
        "EnvFactory reads an OpenAPI file, infers which endpoint produces the value another "
        "endpoint needs, checks each dependency by calling the endpoints on a local sandbox "
        "server, and samples call sequences along the confirmed edges. The example trace "
        "creates a project, creates a task in it with the project id, and reads the task "
        "back with the task id.",
    )
    f.tag(24, 22, "From an API description to a training trace")
    y, h, w, gap = 44, 62, 160, 44
    xs = [24 + i * (w + gap) for i in range(4)]
    f.box(xs[0], y, w, h, "OpenAPI file", "5 endpoints", id="spec")
    f.box(xs[1], y, w, h, "Infer", "DependencyInferrer", id="inf")
    f.box(xs[2], y, w, h, "Verify", "EnvironmentVerifier", kind="accent", id="ver")
    f.box(xs[3], y, w, h, "Sample", "TrajectorySampler", id="smp")
    for a, b in [("spec", "inf"), ("inf", "ver"), ("ver", "smp")]:
        f.link(a, b)
    notes = [
        "Reads OpenAPI 3 or Swagger 2 into a list of endpoints.",
        "Links an endpoint's path parameter to a response field of the same name.",
        "Calls the endpoints on a local sandbox. An edge is confirmed if the call returns 2xx.",
        "Walks the graph at random, favouring confirmed edges.",
    ]
    for i, n in enumerate(notes):
        f.text(xs[i] + w / 2, y + h + 20, n, "note", "middle", width=w + 10)

    f.group(24, 208, 782, 150, "One sampled trace (an ExecutionTrace)")
    bw, bh, by = 190, 62, 240
    bx = [48, 48 + bw + 80, 48 + 2 * (bw + 80)]
    f.box(bx[0], by, bw, bh, "createProject", "POST /projects", id="a", mono=True)
    f.box(bx[1], by, bw, bh, "createTask", "POST /projects/{id}/tasks", id="b", mono=True)
    f.box(bx[2], by, bw, bh, "getTask", "GET /tasks/{task_id}", id="c", mono=True)
    f.link("a", "b", "id", accent=True)
    f.link("b", "c", "task_id", accent=True)
    f.text(24 + 391, 346, "Each step records the URL it called, the request body, and the status code returned.", "note", "middle")
    f.text(24, 392, "The value a call returns is fed into the next call that needs it.", "say")
    return f


if __name__ == "__main__":
    print(pipeline().save(OUT / "pipeline"))
