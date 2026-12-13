# GraphEditor: files and internals

[Run GraphEditor](../README.md#start) · [User guide](guide.md) · [Checks](#checks)

## JSON format

Put graph files in [graph/](../graph/). Use UTF-8 and keep the file stem and
graph identifier the same for new files. For example, this is a complete `ramp.json`:

```json
{
  "identifier": "ramp",
  "vertexes": [
    {"identifier": "A", "content": "Entrance", "position": [0, 0]},
    {"identifier": "B", "position": [240, 120], "color": [60, 175, 145]}
  ],
  "edges": [
    {
      "identifier": "up",
      "vertex_identifier_first": "A",
      "vertex_identifier_second": "B",
      "oriented": true,
      "weight": 7
    }
  ]
}
```

Run `python3 main.py --graph ramp.json --path A B` to see cost **7**.
Use `py -3.11` instead of `python3` on Windows.

- The keys are `vertexes` and `edges`, both arrays. Each list needs unique,
  nonblank string identifiers. Edge endpoints refer to vertex identifiers.
- `position` has two numbers, each between −10⁹ and 10⁹. Vertex `content` defaults
  to an empty string. An optional `color` is `null` or three integers from 0 to 255.
- `oriented` is a JSON boolean, default `false`. When true the edge runs from
  `vertex_identifier_first` to `vertex_identifier_second`. Use non-negative
  integer weights (default 1, zero allowed). Parallel edges and loops are valid.
- JSON stores the graph, not the selection, camera, theme or route overlay.
  The loader validates records before adding a graph to the store. It uses
  the **internal identifier** to detect already open graphs.
- Extensionless names favor JSON. To select a specific file, include its
  extension, e.g. [heart_.json](../graph/heart_.json). Legacy GEPP is pickle-based:
  only load trusted files. Prefer JSON for sharing and review.

## From an edit to a frame

1. [main.py](../main.py) opens the window, imports the chosen graph and optionally
   requests a path. `--snapshot` writes the initial frame and exits before the event loop.
2. [EventsHandler](../Handler/EventsHandlerClass.py) queues input from the terminal.
   The main loop handles [commands](../Handler/Commands.py) and [buttons](../Handler/CustomButtonClass.py)
   on the same thread as drawing. Quoted arguments are split with `shlex.split`.
3. [Store](../Store/StoreClass.py) owns open graphs, selections and file I/O.
   The graph keeps the two endpoints of every edge by name. Renaming a vertex
   rewrites those references. Import builds temporary sets of known identifiers.
4. [GraphCalculator](../Calculator/GraphCalculator.py) uses Dijkstra's algorithm
   with a heap. It records the actual edge, so two parallel edges can cost
   different amounts. The last query compares endpoints, vertex names and edge
   identifiers, endpoints, weights and directions. A repeat still scans these
   values; it skips the search, not the comparison.
5. [GraphRenderer](../Renderer/GraphRendererClass.py) draws the route on top of
   existing colors. It compares frame state before presenting a new frame and
   reuses fixed lines when only a small group moves. A graph with more than
   25 edges opens with ordinary weights hidden.

A missing endpoint cancels the request. A valid but unreachable target gives
**No path** and stays active, so adding an edge can reveal a route. Coordinates
do not affect cost. Weak components and completeness ignore direction. The
incidence matrix is unsigned: a loop has one `1` in its endpoint column.

## Checks

Run these from the repository root using Python 3.11:

```sh
python3 -m unittest -v test_graph
python3 -B benchmark.py
```

[Tests](../test_graph.py) use an off-screen display and include a subprocess
launch of `main.py`. For a manual check, run [the detour](../README.md#try-a-detour):
the cost must change from 9 to 12 without another path request. Press **Esc**
and confirm the edited weight is still 14. Try switching between Graph, Vertex
and Edge at 800 × 660 and at the default 1060 × 740.

[benchmark.py](../benchmark.py) reports median milliseconds per operation after
warm-up, not monitor FPS. It uses the six-vertex delivery graph (cost 9) and a
temporary 20 × 20 grid (400 vertices, 1,121 edges, cost 76). Compare runs on
the same machine and interpreter.

| Field | Measured operation |
| --- | --- |
| `load` | Import JSON into a fresh store. |
| `unchanged` | Request a draw with no changes. |
| `drag` | Move a vertex by one unit and redraw. |
| `repeat path` | Repeat the same route query. |
| `edit` | Change an edge weight, update the path and redraw. |

## Refresh the screenshots

Use fresh output names. `--snapshot` refuses to overwrite an existing file.
For interactive captures, **Print Screen** writes a time-stamped PNG to
`screenshots/`. Check the frame before replacing its counterpart in [images/](images/).

| View | Reproduce |
| --- | --- |
| [Delivery](images/routes.png) | `python3 main.py --path Depot Site --snapshot route.png` |
| [Detour](images/detour.png) | Start with the same path without `--snapshot`, type `edge set weight access 14` in the terminal, resize to 804 × 660, click the logo and open Edge. |
| [Heart](images/heart.png) | `python3 main.py --graph heart_.json`, press **L**, then open Vertex. |
| [Components](images/components.png) | `python3 main.py --graph example_.json`, press **L**, then select **Color components**. Colors are random. |
