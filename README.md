# GraphEditor

Edit directed and undirected graphs, compare weighted routes and inspect connected components.

Before first start (from the project folder):
```
python3 -m pip install -r requirements.txt
```
Start:
```
python3 main.py
```
On Windows use `py -3.11` instead of `python3`. Tested with Python 3.11 and pygame 2.6.1.

## Example: choose a delivery route

Start with `python3 main.py --path Depot Site` or Ctrl + left-click Depot and Site, then press P.
The direct edge costs 18. Depot -> Hub -> Gate -> Site costs only 9.
Enter the following in the terminal of the running editor:
```
edge set weight access 14
```
The route changes to Depot -> West -> Park -> Site, cost 12. You can also left-click the
edge between Hub and Gate, open Edge, click Set weight, type 14 and press Enter.
The highlighted path is an overlay: it does not replace your own graph colors.
Click the GraphEditor logo to change theme. The bottom keys also work as buttons.
For dense graphs, press L to leave only selected and route vertex labels, W to toggle
non-route weights and F to fit the graph again.

Save the changed graph under a new name and load it again:
```
graph rename routes delivery
graph export json
graph delete
graph import delivery
find min path Depot Site
```
The files are stored in `graph/`. Choose a new name before exporting again. Existing files
and the bundled examples are not overwritten. JSON is preferred when both formats exist.
Use an explicit extension to choose a format. Use GEPP only for your own trusted legacy graphs.
Graph import and creation select the new graph. Quote names or content containing spaces.

## More examples

```
python3 main.py --graph example
python3 main.py --graph heart
python3 main.py --path Depot Site --snapshot route.png
python3 -m unittest -v test_graph
```
The snapshot command saves a new PNG and exits. The tests use an off-screen display.
Edge weights are non-negative integers. For route finding the arrow points from v1 to v2.
Connectivity and completeness ignore direction. The incidence matrix is unsigned.

## Local benchmark

Run `python3 -B benchmark.py` (Python 3.11) from the project folder. This compares the
delivery example with a temporary, deterministic 20 x 20 grid, without changing saved files.
Each value is the median time per operation in milliseconds after warm-up: JSON import,
an unchanged view, moving a vertex with redraw, repeating the same route query and
changing a weight with route update and redraw. These off-screen timings are not monitor FPS.

Interaction via the command line
```
,____________________________,________________,__________________________________,
|      Command title         |   Arguments    |          Description             |
|____________________________|________________|__________________________________|
| # ## common                |                |                                  |
| render                     | -              | display current graph            |
| quit                       | -              | close editor                     |
|____________________________|________________|__________________________________|
| # ## graph                 |                | commands for work with graph’s   |
| graph create               | id             | create graph in store            |
| graph choose               | id             | set graph as current             |
| graph delete               | id*            | delete graph from store          |
| graph rename               | id id_new      | rename graph                     |
| graph reset color          | id*            | clear colors and route overlay   |
| graph export json          | id*            | save graph as JSON               |
| graph export gepp          | id*            | save graph as GEPP               |
| graph import               | file_name      | upload graph from file           |
| graph create erdos renyi   | n p            | random graph, e.g. 10 0.25       |
| graph colorize subgraphs   | id*            | color weakly connected components|
| graph print in store       | -              | print all graphs ids from store  |
| graph print current        | -              | print current graph id           |
|____________________________|________________|__________________________________|
| # ## vertex                |                | commands for current graph       |
| vertex create              | id content x y | create vertex                    |
| vertex delete              | id             | delete vertex                    |
| vertex paint               | id r g b       | set color for vertex             |
| vertex content             | id content     | set for vertex with id content   |
| vertex rename              | id id_new      | rename vertex                    |
|____________________________|________________|__________________________________|
| # ## edge                  |                | commands for current graph       |
| edge create                | id v1 v2 True  | create edge, True if oriented    |
| edge delete                | id             | delete edge                      |
| edge paint                 | id r g b       | set color for edge               |
| edge rename                | id id_new      | rename edge                      |
| edge set weight            | id weight      | set weight to edge               |
| edge change oriented state | id             | change oriented state            |
|____________________________|________________|__________________________________|
| # ## additional            |                | events for lab                   |
| incidence matrix           | id*            | print incidence matrix           |
| find min path              | v1 v2          | print min path between vertexes  |
| graph check complete       | id*            | print if graph is complete       |
| graph make complete        | id*            | add edges to make graph complete |
| graph make circle          | id*            | shape of the graph becomes round |
| graph rename all vertexes  | id*            | names all vertices in order      |
| graph rename all edges     | id*            | names all edges in order         |
| vertex find by content     | content        | find in current graph vertex     |
|____________________________|________________|__________________________________|
| * - optional                                                                   |
|________________________________________________________________________________|
```
Interaction via window
Click Graph, Vertex or Edge to expand or collapse the group. Right-click and hold
for details. Click a blank area to clear the selection. The Close graph button
requires two clicks and only removes the graph from memory.
```
,________________________________________________________________________________,
|    Hotkey    |                        What does it do                          |
|______________|_________________________________________________________________|
| LMB          | - if pressed in an empty space, moves the camera                |
|              | - if a vertex is clicked, moves the vertex                      |
|              | - double-clicking on an empty space creates a vertex            |
|              | - buttons clicks                                                |
|______________|_________________________________________________________________|
| RMB          | - if a vertex or edge is clicked, shows info                    |
|______________|_________________________________________________________________|
| Mouse Wheel  | - change camera scale                                           |
|              | - scrolls through the graphs in the storage                     |
|______________|_________________________________________________________________|
| Ctrl + LMB   | - add vertices or edges to the current selection                |
|              | - if you select a vertex of a subgraph and move it, the entire  |
|              | subgraph will move                                              |
|______________|_________________________________________________________________|
| LSHIFT       | - allows you to select a subgraph by selecting an area          |
|______________|_________________________________________________________________|
| I            | - rename the selected vertex; Enter accepts, Esc cancels        |
|______________|_________________________________________________________________|
| P            | - shortest path from the first selected vertex to the second    |
|______________|_________________________________________________________________|
| F / W        | - fit graph in the window / toggle edge weights                 |
|______________|_________________________________________________________________|
| L            | - toggle labels, keeping the route and selected vertices named  |
|______________|_________________________________________________________________|
| Esc          | - clear selection and path, or cancel input                     |
|______________|_________________________________________________________________|
| DEL          | - deleting selected vertexes and edges                          |
|______________|_________________________________________________________________|
| E            | - add missing edges without changing existing weights           |
|______________|_________________________________________________________________|
| N            | - changes the orientation status of the selected edges          |
|______________|_________________________________________________________________|
| O            | - changes the orientation direction of the selected edges       |
|______________|_________________________________________________________________|
| PrtScreen    | - makes screenshot, save it in png                              |
|______________|_________________________________________________________________|
```

Copyright © 2022 Paplauski Eldar

<contacts: eldarpoplauski111@gmail.com>