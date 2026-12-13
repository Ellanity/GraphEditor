# GraphEditor

Edit directed and undirected graphs in a desktop window. Change the cost of an edge
and watch the cheapest route move. Use the same graph to inspect weakly connected
components, compare directions or print an incidence matrix.

[Window controls](docs/guide.md#window-controls) · [Console commands](docs/guide.md#console-commands) · [JSON format and algorithms](docs/development.md) · [Tests](docs/development.md#checks)

![GraphEditor highlighting Depot, Hub, Gate and Site. The route costs 9, compared with 18 for the direct edge.](docs/images/routes.png)

## Start

Run these commands from the project folder. Keep the terminal open next to the
editor: it accepts commands while you work. Tested with Python 3.11 and pygame 2.6.1.

**Windows**

```powershell
py -3.11 -m pip install -r requirements.txt
py -3.11 main.py --path Depot Site
```

**Linux / macOS**

```sh
python3 -m pip install -r requirements.txt
python3 main.py --path Depot Site
```

Without `--path`, the editor opens [routes.json](graph/routes.json) without a highlight.
Hold **Ctrl**, click **Depot** and then **Site**, and press **P** to get the same result.

## Try a detour

The direct edge costs **18**. Going through Hub and Gate costs **4 + 2 + 3 = 9**.

1. Click the edge from **Hub** to **Gate** (weight **2**).
2. Open **Edge → Set weight**, type `14` and press **Enter**.
3. The route switches to **Depot → West → Park → Site**, cost **3 + 4 + 5 = 12**.

Or make the same edit in the terminal running GraphEditor:

```text
edge set weight access 14
```

![Compact light view with the Edge panel open. Hub to Gate now costs 14, and the lower route costs 12.](docs/images/detour.png)

Click the GraphEditor logo to change theme. Press **Esc** to clear the highlight;
it does not undo the edit. To keep the new weights, use **Graph → Rename graph**,
enter a new name and choose **Save as JSON**. Files go to [graph/](graph/).
The editor never overwrites an existing file.

## Explore a dense graph

In a new session, open the heart example and press **L** to hide ordinary vertex
labels. **W** toggles weights and **F** fits the graph. On Windows, replace
`python3` with `py -3.11` in these and the following examples.

```sh
python3 main.py --graph heart_.json
```

![The heart example with labels hidden: 22 vertices, 204 edges and the Vertex panel.](docs/images/heart.png)

Try [coloring components](docs/guide.md#find-disconnected-groups) to see which
vertices belong together, or [build a graph from scratch](docs/guide.md#build-a-one-way-link).

## Save a screenshot or run the tests

```sh
python3 main.py --path Depot Site --snapshot route.png
python3 -m unittest -v test_graph
python3 -B benchmark.py
```

The snapshot command saves the first frame to a **new** PNG and exits.
Use **Print Screen** in the editor for a picture of the current view.
See [checks and benchmark](docs/development.md#checks) for the test setup and timing units.

[Apache License 2.0](LICENSE) · Copyright © 2022 Paplauski Eldar

<eldarpoplauski111@gmail.com>
