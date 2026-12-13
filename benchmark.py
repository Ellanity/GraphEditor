"""Time local graph operations without the monitor or the event-loop frame cap."""
import contextlib
import io
import json
import os
import statistics
import tempfile
import time
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

from Calculator.GraphCalculator import GraphCalculator
from Store.StoreClass import Store
from main import App


def median_ms(action, count=5, batches=9):
    action()
    samples = []
    for _ in range(batches):
        start = time.perf_counter_ns()
        for i in range(count):
            action()
        samples.append((time.perf_counter_ns() - start) / count / 1000000)
    return statistics.median(samples)


def grid(size):
    vertexes, edges = [], []
    for row in range(size):
        for column in range(size):
            i = row * size + column
            vertexes.append({"identifier": str(i), "position": [column * 39, row * 34], "content": "grid"})
            for dx, dy in ((1, 0), (0, 1), (1, 1)):
                if column + dx >= size or row + dy >= size:
                    continue
                end = i + dx + dy * size
                edges.append({"identifier": f"e{len(edges)}", "vertex_identifier_first": str(i),
                              "vertex_identifier_second": str(end), "oriented": bool((i + end) % 2),
                              "weight": (end + i * 7) % 13 + 1})
    return {"identifier": "grid", "vertexes": vertexes, "edges": edges}


def measure(app, name, first, last, expected):
    with tempfile.TemporaryDirectory() as folder:
        if name == "grid":
            target = Path(folder, "graph", "grid.json")
            target.parent.mkdir()
            target.write_text(json.dumps(grid(20)), encoding="utf8")
        with contextlib.chdir(folder if name == "grid" else Path.cwd()):
            graph = app.store.import_graph(name)
            load = median_ms(lambda: Store().import_graph(name), 1 if name == "grid" else 5, 7)

    position = graph.vertexes[0].position
    origin = position[1]

    def drag():
        position[1] = origin + 1 if position[1] == origin else origin
        app.draw()

    def query():
        return app.graph_calculator.find_min_path(graph, first, last)

    def edit():
        edge = graph.edges[1]
        graph.set_edge_weight(edge.identifier, 13 if edge.weight != 13 else 4)
        app.draw()

    with contextlib.redirect_stdout(io.StringIO()):
        app.find_path(first, last)
        app.draw()
        assert query().weight == expected
        redraw = median_ms(app.draw)
        move = median_ms(drag)
        route = median_ms(query, 15 if name == "grid" else 200)
        change = median_ms(edit, 4)
        assert graph.edges[1].weight == 13
        assert app.renderer.route == GraphCalculator().find_min_path(graph, first, last)

    print(f"{name}: {len(graph.vertexes)} vertices, {len(graph.edges)} edges, initial cost {expected}")
    print(f"  load {load:.4f}  unchanged {redraw:.4f}  drag {move:.4f}  repeat path {route:.4f}  edit {change:.4f}")


if __name__ == "__main__":
    editor = App()
    print("Median ms per operation, off-screen", editor.display.get_size())
    measure(editor, "routes", "Depot", "Site", 9)
    measure(editor, "grid", "0", "399", 76)
