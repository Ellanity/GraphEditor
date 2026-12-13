# Working with GraphEditor

[Start the editor](../README.md#start) · [Window controls](#window-controls) · [Console commands](#console-commands) · [File format](development.md#json-format)

## Build a one-way link

Type these commands **in the terminal running the editor**, one per line.
They create a new graph in memory. The delivery example stays open.

```text
graph create shuttle
vertex create A "North stop" 0 0
vertex create B "South stop" 240 120
edge create outbound A B True
edge set weight outbound 7
find min path A B
find min path B A
```

The first trip costs **7**. The return trip says **No path**: the arrow points
from A to B. Click the edge and press **N**, or type:

```text
edge change oriented state outbound
```

The edge now works in both directions. The active B → A request updates to **7**.
Press **F** if you need to center the graph after adding vertices.

## Save and reopen

Choose **Graph → Save as JSON**. To perform the entire round trip from the
terminal instead, run this once after the previous example:

```text
graph export json
graph delete shuttle
graph import shuttle.json
find min path B A
```

Check for `graph/shuttle.json` before closing the graph. **Close graph** requires
two clicks; `graph delete` is immediate. Both discard the in-memory copy only.
Reopening restores the two vertices, the direction and weight, but not the route
highlight. The last command should give **7** again.

- **File already exists** or **Rename this example before exporting**: use a fresh
  name, e.g. `graph rename shuttle shuttle_v2`, then export again.
- **Graph … already exists**: the graph is already open. Click its name in the
  upper right or use `graph choose shuttle`. Save unsaved edits before closing.
- **No vertex named …**: check the current graph, case and spelling. A route uses
  vertex identifiers (`A`, `B`), not the content (`North stop`, `South stop`).
- **No path**: check the arrow direction and selection order. A single connected
  component does not guarantee a return trip.

## Find disconnected groups

Start a fresh session from the project folder. On Windows use `py -3.11` instead of `python3`.

```sh
python3 main.py --graph example_.json
```

Press **L** and choose **Graph → Color components**. The dense circle and the
smaller network get separate colors. Colors vary each time. This operation ignores
arrow direction, includes isolated vertices and changes the saved colors if you export.
Use **Graph → Reset colors** to remove them.

![The 29-vertex MyGraph example split into two weakly connected components, with weights and labels hidden.](images/components.png)

The graph name is **MyGraph** because the file stores that identifier.
For a different experiment, enter `graph create erdos renyi 10 0.25`, then
`graph make circle`. Each distinct pair of vertices has a 25% chance of an edge.

## Window controls

Use **Graph**, **Vertex** and **Edge** to open or collapse a tool group.
Hold the right mouse button on a tool, vertex or edge to inspect it.
The shortcuts in the bottom strip are also clickable.

| Action | Control |
| --- | --- |
| Select or move | Left-click or drag a vertex. Click an edge to select it. |
| Add to a selection | Ctrl + left-click. Hold Ctrl while dragging a selected vertex to move the group. |
| Select an area | Hold left Shift and move the pointer across the area, then release. |
| Add a vertex | Double-click an empty part of the canvas. |
| Pan / zoom | Drag empty space / roll the wheel over the canvas. |
| Switch graphs | Click a name in the upper right. Scroll over the list to reach more names. |
| Find the cheapest route | Ctrl + click exactly two vertices in order, then **P**. |
| Connect selected vertices | **E** adds missing connections without replacing existing edges. |
| Change direction | **N** toggles directed/undirected; **O** reverses directed edges. |
| Rename a vertex | Select one vertex and press **I**. |
| Finish or cancel input | **Enter** accepts, **Backspace** edits and **Esc** cancels. |
| Clear selection and path | **Esc** outside a text field. Clicking empty space clears the selection only. |
| Remove selected items | **Delete**. Removing a vertex removes its incident edges. |
| Fit / fullscreen | **F** fits the graph; **F11** toggles fullscreen. |
| Declutter | **L** hides labels except selected and route vertices. **W** toggles weights except on the route. |
| Change theme / take a screenshot | Click the GraphEditor logo / press **Print Screen** to save a PNG in `screenshots/`. |

## Console commands

Brackets mark optional arguments. Omit `[graph]` to use the current graph.
Quote names or content containing spaces. Use a graph name or file name without
a directory path. Both creation and import select the new graph.

| Graphs and files | Result |
| --- | --- |
| `graph create name` / `graph choose name` | Create an empty graph / switch to an open graph. |
| `graph print in store` / `graph print current` | List open graph names / show the current name. |
| `graph rename old new` | Change the name in memory, not the file on disk. |
| `graph export json [graph]` / `graph export [graph]` | Write a new JSON file. |
| `graph export gepp [graph]` | Save in the legacy format. Only import GEPP files you trust. |
| `graph import file` | Load from `graph/`. Without an extension, try JSON before GEPP. |
| `graph delete [graph]` | Close without saving. |
| `graph create erdos renyi n p` | Generate an undirected graph; n ≥ 0, 0 ≤ p ≤ 1. |
| `render` / `quit` | Request a redraw / exit without saving. |

| Vertices and edges in the current graph | Result |
| --- | --- |
| `vertex create id content x y` | Add a vertex with integer coordinates. |
| `vertex content id text` / `vertex find by content text` | Change content / mark exact matches in magenta. |
| `edge create id from to [True/False]` | Add a named edge. Default: undirected, weight 1. Use `True` for a one-way edge. |
| `edge create from to` | Add an undirected edge with an automatic name. |
| `edge set weight id weight` | Use a non-negative integer. |
| `edge change oriented state id` | Toggle directed/undirected. |
| `vertex rename old new` / `edge rename old new` | Change an identifier. |
| `vertex paint id r g b` / `edge paint id r g b` | Set RGB channels from 0 to 255. Omit all three to clear. |
| `vertex delete id` / `edge delete id` | Remove the named item. |

| Analysis and layout | Result |
| --- | --- |
| `find min path from to` | Show the cheapest route in the current graph. |
| `incidence matrix [graph]` | Print one row per edge and one column per vertex. |
| `graph check complete [graph]` | Test whether every distinct pair is connected directly, ignoring direction. |
| `graph make complete [graph]` | Add missing edges across the whole graph. |
| `graph make circle [graph]` | Arrange the vertices on a circle. |
| `graph colorize subgraphs [graph]` / `graph reset color [graph]` | Color weak components / clear colors. Both clear the route. |
| `graph rename all vertexes [graph]` / `graph rename all edges [graph]` | Renumber vertices from `v1` or edges from `e1`. |

[Back to GraphEditor](../README.md)
