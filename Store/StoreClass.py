import json
import pickle

############################################################
###### STORE KEEPS SEVERAL GRAPHS AND OTHER VARIABLES ######
############################################################
import random
from itertools import combinations
from pathlib import Path

MAX_COORDS_FOR_RANDOM_GRAPH = 3000


class GraphReader(pickle.Unpickler):
    # ## Earlier GEPP files used getattr(Graph, "Vertex") for nested classes.
    @staticmethod
    def graph_class(parent, name):
        if parent is Graph and name in ("Vertex", "Edge"):
            return Graph.Vertex if name == "Vertex" else Graph.Edge
        raise pickle.UnpicklingError("Unknown graph class")

    def find_class(self, module, name):
        if module == "Store.StoreClass":
            classes = {"Graph": Graph, "Graph.Vertex": Graph.Vertex, "Graph.Edge": Graph.Edge}
            if name in classes:
                return classes[name]
        if module == "builtins" and name == "getattr":
            return self.graph_class
        raise pickle.UnpicklingError("Unknown GEPP type")


def graph_file(identifier, extension):
    if not isinstance(identifier, str) or not identifier or identifier.strip() != identifier or identifier.endswith(".") or \
            any(symbol in identifier for symbol in '<>:"/\\|?*') or Path(identifier).is_reserved():
        raise ValueError("Enter a graph name without a path")
    folder = Path("graph").resolve()
    path = folder / f"{identifier}.{extension}"
    if path.is_symlink() or path.resolve().parent != folder:
        raise ValueError("Invalid graph file")
    return path


class Store:
    def __init__(self):
        self.graphs = list()
        self.buttons = list()
        self.current_graph = None
        self.current_vertex = None
        self.current_edge = None
        self.current_button = None
        self.current_vertex_info = None
        self.current_edge_info = None
        self.current_button_info = None
        self.vertex_to_rename = None
        self.edge_to_rename = None
        # subgraph
        self.current_subgraph_vertexes = list()
        self.current_subgraph_edges = list()
        self.subgraph_area = {"x1": 0, "y1": 0, "x2": 0, "y2": 0, "started": False}

    # ## GRAPH
    def create_graph(self, identifier):
        graph_file(identifier, "json")
        if self.get_graph_with_id(identifier):
            raise ValueError("Such graph already exists")
        graph = Graph()
        graph.set_identifier(identifier)
        self.graphs.append(graph)
        self.set_current_graph(identifier)
        return graph

    def graph_create_erdos_renyi_model(self, n_vertexes, p_edges_chance_to_be):
        n = int(n_vertexes)
        p = float(p_edges_chance_to_be)
        if n < 0 or not 0 <= p <= 1:
            raise ValueError("Expected n >= 0 and 0 <= p <= 1")
        index = 0
        while self.get_graph_with_id(f"erdos_renyi_model_{index}"):
            index += 1
        graph = self.create_graph(f"erdos_renyi_model_{index}")
        for i in range(1, n + 1):
            vertex = Graph.Vertex()
            vertex.identifier = f"v{i}"
            vertex.content = "content"
            vertex.position = [random.randint(-MAX_COORDS_FOR_RANDOM_GRAPH, MAX_COORDS_FOR_RANDOM_GRAPH)
                               for axis in range(2)]
            graph.vertexes.append(vertex)
        for first, second in combinations(graph.vertexes, 2):
            if random.random() < p:
                edge = Graph.Edge()
                edge.identifier = f"e_{first.identifier}_{second.identifier}"
                edge.vertex_identifier_first = first.identifier
                edge.vertex_identifier_second = second.identifier
                graph.edges.append(edge)
        graph.calculate_graph_borders()
        return graph

    def graph_rename(self, graph_identifier, graph_identifier_new):
        graph_file(graph_identifier_new, "json")
        graph = self.get_graph(graph_identifier)
        if graph_identifier != graph_identifier_new and self.get_graph_with_id(graph_identifier_new):
            raise ValueError("Such graph already exists")
        graph.identifier = graph_identifier_new

    def get_graph(self, identifier):
        graphs = self.get_graph_with_id(identifier)
        if not graphs:
            raise ValueError(f"No graph named {identifier}")
        return graphs[0]

    def clear_selection(self):
        for item in self.current_subgraph_vertexes + self.current_subgraph_edges:
            item.active = False
        for item in (self.current_vertex_info, self.current_edge_info):
            if item is not None:
                item.show_info = False
        self.current_vertex = self.current_edge = None
        self.current_vertex_info = self.current_edge_info = None
        self.vertex_to_rename = self.edge_to_rename = None
        self.current_subgraph_vertexes.clear()
        self.current_subgraph_edges.clear()
        self.reset_subgraph_area()

    def set_current_graph(self, identifier):
        graph = self.get_graph(identifier)
        self.clear_selection()
        self.current_graph = graph
        graph.calculate_graph_borders()

    def export_graph_gepp(self, identifier):
        graph = self.get_graph(identifier)
        self.save_graph(identifier, "gepp", pickle.dumps(graph))

    def export_graph_json(self, identifier):
        graph = self.get_graph(identifier)
        data = {
            "identifier": graph.identifier,
            "vertexes": [{"identifier": v.identifier, "content": v.content,
                          "position": v.position, "color": v.color} for v in graph.vertexes],
            "edges": [{"identifier": e.identifier, "vertex_identifier_first": e.vertex_identifier_first,
                       "vertex_identifier_second": e.vertex_identifier_second, "weight": e.weight,
                       "oriented": e.oriented, "color": e.color} for e in graph.edges]
        }
        result = json.dumps(data, indent=4, ensure_ascii=False, allow_nan=False)
        self.save_graph(identifier, "json", (result + "\n").encode("utf-8"))

    @staticmethod
    def save_graph(identifier, extension, content):
        # ## Do not overwrite a bundled example or truncate an existing file.
        target = graph_file(identifier, extension)
        if target.stem.casefold() in {"example", "mygraph", "heart", "example_", "mygraph_", "heart_", "routes"}:
            raise ValueError("Rename this example before exporting")
        try:
            with target.open("xb") as file:
                file.write(content)
        except FileExistsError:
            raise ValueError("File already exists. Rename the graph before exporting") from None

    @staticmethod
    def read_color(color):
        if color is None:
            return None
        if not isinstance(color, (tuple, list)) or len(color) != 3 or not all(type(c) is int and 0 <= c <= 255 for c in color):
            raise ValueError("Expected RGB values from 0 to 255")
        return tuple(color)

    def import_graph(self, identifier):
        # ## Load exactly one format and validate it before changing the store.
        explicit = identifier.endswith((".json", ".gepp"))
        name, extension = identifier.rsplit(".", 1) if explicit else (identifier, "json")
        path = graph_file(name, extension)
        if extension == "json" and not path.exists():
            # ## The two old example_.json and MyGraph_.json files were identical.
            if name == "MyGraph_":
                path = graph_file("example_", "json")
            elif not explicit:
                path = graph_file(name, "gepp")
        if path.suffix == ".json":
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        else:
            with path.open("rb") as file:
                try:
                    old = GraphReader(file).load()
                except (AttributeError, TypeError, IndexError, EOFError, pickle.UnpicklingError) as ex:
                    raise ValueError("Invalid GEPP file") from ex
            if type(old) is not Graph:
                raise ValueError("Invalid GEPP graph")
            try:
                data = {"identifier": old.identifier, "vertexes": [vars(v) for v in old.vertexes],
                        "edges": [vars(e) for e in old.edges]}
            except (AttributeError, TypeError) as ex:
                raise ValueError("Invalid GEPP data") from ex

        graph = Graph()
        # ## Reuse the validated path only if the stored id matches it exactly.
        if path.suffix != ".json" or path.stem != data["identifier"]:
            graph_file(data["identifier"], "json")
        graph.set_identifier(data["identifier"])
        if self.get_graph_with_id(graph.identifier):
            raise ValueError(f"Graph {graph.identifier} already exists")
        if not isinstance(data.get("vertexes"), list) or not isinstance(data.get("edges"), list):
            raise ValueError("Invalid graph lists")
        if not all(isinstance(item, dict) for item in data["vertexes"] + data["edges"]):
            raise ValueError("Invalid vertex or edge")
        # ## Build temporary indexes once, not once per vertex and edge.
        vertex_names = set()
        edge_names = set()
        for vertex in data["vertexes"]:
            graph._append_vertex(vertex["identifier"], vertex.get("content", ""), vertex["position"], vertex_names)
            vertex_names.add(vertex["identifier"])
            graph.vertexes[-1].color = self.read_color(vertex.get("color"))
        for edge in data["edges"]:
            graph._append_edge(edge["identifier"], edge["vertex_identifier_first"],
                               edge["vertex_identifier_second"], edge.get("oriented", False),
                               vertex_names, edge_names)
            edge_names.add(edge["identifier"])
            graph.edges[-1].weight = Graph.read_weight(edge.get("weight", 1))
            graph.edges[-1].color = self.read_color(edge.get("color"))
        self.graphs.append(graph)
        self.set_current_graph(graph.identifier)
        return graph

    def delete_graph(self, identifier):
        graph = self.get_graph(identifier)
        self.graphs.remove(graph)
        if self.current_graph is graph:
            self.clear_selection()
            self.current_graph = self.graphs[0] if self.graphs else None

    def get_graph_with_id(self, identifier):
        return [graph for graph in self.graphs if graph is not None and graph.identifier == identifier]

    def reset_subgraph_area(self):
        self.subgraph_area = {"x1": 0, "y1": 0, "x2": 0, "y2": 0, "started": False}


###############################
###### GRAPH MAIN STRUCT ######
###############################
class Graph:
    def __init__(self):
        self.identifier = None
        self.vertexes = list()
        self.edges = list()
        self.borders = list()
        # self.calculate_graph_borders()

    def set_identifier(self, identifier):
        self.identifier = identifier
        if identifier is None:
            raise ValueError("Graph identifier is empty")

    def calculate_graph_borders(self):
        if len(self.vertexes) == 0:
            self.borders = [0, 0, 0, 0]
        else:
            self.borders = [self.vertexes[0].position[0], self.vertexes[0].position[0],
                            self.vertexes[0].position[1], self.vertexes[0].position[1]]
        for vertex in self.vertexes:
            # X
            if vertex.position[0] < self.borders[0]:
                self.borders[0] = vertex.position[0]
            if vertex.position[0] > self.borders[1]:
                self.borders[1] = vertex.position[0]
            # Y
            if vertex.position[1] < self.borders[2]:
                self.borders[2] = vertex.position[1]
            if vertex.position[1] > self.borders[3]:
                self.borders[3] = vertex.position[1]

    def reset_graph_color(self):
        for vertex in self.vertexes:
            vertex.color = None
        for edge in self.edges:
            edge.color = None

    ######################
    ###### VERTEXES ######
    ######################

    class Vertex:
        def __init__(self):
            self.identifier = None
            self.content = None
            self.position = list()
            # other
            self.active = False
            self.show_info = False
            self.move_shift_start = [0, 0]
            self.move_shift_finish = [0, 0]
            self.move_state = False
            self.color = None

        # STANDARD
        def set_identifier(self, identifier):
            self.identifier = identifier

        def set_content(self, content):
            self.content = content

        def set_position(self, position):
            self.position = position

        def change_the_active_state(self):
            self.active = not self.active

        def reset(self):
            self.identifier = None
            self.content = None
            self.position.clear()
            # other
            self.active = False
            self.move_state = False
            self.reset_shift()

        # MOVEMENT
        def reset_shift(self):
            self.move_shift_start = [0, 0]
            self.move_shift_finish = [0, 0]

        def set_shift(self, shift_start, shift_finish):
            self.move_shift_start = shift_start
            self.move_shift_finish = shift_finish

        def recalculate_position(self, scale=1):
            if self.position is None:
                return
            shift_x = (self.move_shift_finish[0] - self.move_shift_start[0]) * scale
            shift_y = (self.move_shift_finish[1] - self.move_shift_start[1]) * scale
            self.position[0] += shift_x
            self.position[1] += shift_y

        def change_move_state(self):
            self.move_state = not self.move_state

    # STANDARD
    def add_vertex(self, identifier, content, position):
        self._append_vertex(identifier, content, position, (v.identifier for v in self.vertexes))
        self.calculate_graph_borders()

    def _append_vertex(self, identifier, content, position, vertex_names):
        # not empty vertex
        if not isinstance(identifier, str) or not identifier.strip():
            raise ValueError("New vertex identifier is empty")
        if not isinstance(content, str):
            raise ValueError("Vertex content must be text")
        if not isinstance(position, (list, tuple)) or len(position) != 2 or not all(
                type(c) in (int, float) and abs(c) <= 10 ** 9 for c in position):
            raise ValueError("Expected x and y coordinates within +/- 1000000000")

        # no vertexes with same identifier already in graph
        if identifier in vertex_names:
            raise ValueError("Vertex with same identifier already in graph")

        vertex = self.Vertex()
        vertex.set_identifier(identifier=identifier)
        vertex.set_content(content=content)
        vertex.set_position(position=list(position))
        self.vertexes.append(vertex)

    def delete_vertex(self, identifier):
        if identifier is None:
            raise ValueError("The identifier of the vertex being deleted is empty")

        self.edges[:] = [edge for edge in self.edges if identifier not in
                         (edge.vertex_identifier_first, edge.vertex_identifier_second)]

        for vertex in self.vertexes:
            if vertex.identifier == identifier:
                self.vertexes.remove(vertex)
                self.calculate_graph_borders()
                break

    def get_vertex_by_identifier(self, identifier):
        for vertex in self.vertexes:
            if vertex.identifier == identifier:
                return vertex
        return None

    def change_vertex_active_state(self, identifier):
        vertex = self.get_vertex_by_identifier(identifier)
        if vertex is not None:
            vertex.change_the_active_state()

    def rename_vertex(self, identifier, identifier_new):
        if identifier == identifier_new:
            return
        if not identifier_new.strip() or self.get_vertex_by_identifier(identifier_new):
            raise ValueError("Enter a unique vertex name")
        # ## rename end points firstly in edges
        for edge in self.edges:
            if edge.vertex_identifier_first == identifier:
                edge.vertex_identifier_first = identifier_new
            if edge.vertex_identifier_second == identifier:
                edge.vertex_identifier_second = identifier_new
        # ## rename vertex
        for vertex in self.vertexes:
            if vertex.identifier == identifier:
                vertex.identifier = identifier_new
                return

    def rename_all_vertexes(self):
        names = {v.identifier: f"v{i}" for i, v in enumerate(self.vertexes, 1)}
        for vertex in self.vertexes:
            vertex.identifier = names[vertex.identifier]
        for edge in self.edges:
            edge.vertex_identifier_first = names[edge.vertex_identifier_first]
            edge.vertex_identifier_second = names[edge.vertex_identifier_second]

    def rename_all_edges(self):
        for index, edge in enumerate(self.edges, 1):
            edge.identifier = f"e{index}"

    def paint_vertex(self, identifier, color):
        for vertex in self.vertexes:
            if vertex.identifier == identifier:
                vertex.color = color
                return

    def set_vertex_content(self, identifier, content):
        for vertex in self.vertexes:
            if vertex.identifier == identifier:
                vertex.content = content
                return

    ###################
    ###### EDGES ######
    ###################

    class Edge:
        def __init__(self):
            self.identifier = None
            self.vertex_identifier_first = None
            self.vertex_identifier_second = None
            self.weight = 1
            # other
            self.active = False
            self.show_info = False
            self.show_info_position = [0, 0]
            self.oriented = False
            self.color = None

        # STANDARD
        def set_identifier(self, identifier):
            self.identifier = identifier

        def set_vertex_identifier_first(self, vertex_identifier):
            self.vertex_identifier_first = vertex_identifier

        def set_vertex_identifier_second(self, vertex_identifier):
            self.vertex_identifier_second = vertex_identifier

        def change_the_orientation_state(self):
            self.oriented = not self.oriented

        def reset(self):
            self.identifier = None
            self.vertex_identifier_first = None
            self.vertex_identifier_second = None
            self.oriented = False
            self.weight = 1

    # STANDARD
    def add_edge(self, identifier, vertex_identifier_first, vertex_identifier_second, oriented=False):
        self._append_edge(identifier, vertex_identifier_first, vertex_identifier_second, oriented,
                          {v.identifier for v in self.vertexes}, (e.identifier for e in self.edges))

    def _append_edge(self, identifier, vertex_identifier_first, vertex_identifier_second,
                     oriented, vertex_names, edge_names):
        # not empty edge
        if not isinstance(identifier, str) or not identifier.strip():
            raise ValueError("New edge identifier is empty")
        if type(oriented) is not bool:
            raise ValueError("Expected True or False")
        if vertex_identifier_first is None:
            raise ValueError("New edge vertex_identifier_first is empty")
        if vertex_identifier_second is None:
            raise ValueError("New edge vertex_identifier_second is empty")
        # no edges with same identifier already in graph
        if identifier in edge_names:
            raise ValueError("Edge with same identifier already in graph")

        if vertex_identifier_first not in vertex_names or vertex_identifier_second not in vertex_names:
            raise ValueError("Both end points must exist")

        edge = self.Edge()
        edge.set_identifier(identifier=identifier)
        edge.set_vertex_identifier_first(vertex_identifier=vertex_identifier_first)
        edge.set_vertex_identifier_second(vertex_identifier=vertex_identifier_second)
        if oriented:
            edge.change_the_orientation_state()
        self.edges.append(edge)

    def delete_edge(self, identifier):
        if identifier is None:
            raise ValueError("The identifier of the edge being deleted is empty")
        for edge in self.edges:
            if edge.identifier == identifier:
                self.edges.remove(edge)
                return

    def get_edge_by_identifier(self, identifier):
        for edge in self.edges:
            if edge.identifier == identifier:
                return edge
        return None

    def change_edge_oriented_state(self, identifier):
        edge = self.get_edge_by_identifier(identifier)
        if not edge:
            raise ValueError(f"No edge named {identifier}")
        edge.change_the_orientation_state()

    def paint_edge(self, identifier, color):
        for edge in self.edges:
            if edge.identifier == identifier:
                edge.color = color

    def rename_edge(self, identifier, identifier_new):
        if identifier == identifier_new:
            return
        if not identifier_new.strip() or self.get_edge_by_identifier(identifier_new):
            raise ValueError("Enter a unique edge name")
        for edge in self.edges:
            if edge.identifier == identifier:
                edge.identifier = identifier_new
                return

    @staticmethod
    def read_weight(weight):
        if isinstance(weight, str) and weight.isdecimal():
            weight = int(weight)
        if type(weight) is not int or weight < 0:
            raise ValueError("Expected a non-negative integer weight")
        return weight

    def set_edge_weight(self, identifier, weight):
        edge = self.get_edge_by_identifier(identifier)
        if edge is None:
            raise ValueError(f"No edge named {identifier}")
        edge.weight = self.read_weight(weight)

    def connect_vertexes(self, vertexes):
        # ## Preserve existing weights, directions and parallel edges.
        connected = {frozenset((edge.vertex_identifier_first, edge.vertex_identifier_second))
                     for edge in self.edges}
        identifiers = {edge.identifier for edge in self.edges}
        index = len(self.edges) + 1
        for first, second in combinations(vertexes, 2):
            if frozenset((first.identifier, second.identifier)) in connected:
                continue
            while f"e{index}" in identifiers:
                index += 1
            edge = self.Edge()
            edge.identifier = f"e{index}"
            edge.vertex_identifier_first = first.identifier
            edge.vertex_identifier_second = second.identifier
            self.edges.append(edge)
            index += 1

    @staticmethod
    def next_identifier(prefix, items):
        identifiers = {item.identifier for item in items}
        index = len(items) + 1
        while f"{prefix}{index}" in identifiers:
            index += 1
        return f"{prefix}{index}"
