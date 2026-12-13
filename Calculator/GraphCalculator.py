import heapq
from collections import namedtuple
import math
import random


PathResult = namedtuple("PathResult", "vertexes edges weight")


class GraphCalculator:
    def __init__(self):
        self.graph = None
        self.last_query = None
        self.last_path = None

    def set_graph(self, graph):
        self.graph = graph

    def get_incidence_matrix(self, graph):
        matrix = list()
        for edge in graph.edges:
            edge_row = list()
            for vertex in graph.vertexes:
                if str(edge.vertex_identifier_first) == str(vertex.identifier) \
                        or str(edge.vertex_identifier_second) == str(vertex.identifier):
                    edge_row.append("1")
                else:
                    edge_row.append("0")
            matrix.append(edge_row)
        return matrix

    def get_adjacency_matrix(self, graph):
        index = {vertex.identifier: i for i, vertex in enumerate(graph.vertexes)}
        matrix = [[0] * len(index) for vertex in graph.vertexes]
        for edge in graph.edges:
            first = index[edge.vertex_identifier_first]
            second = index[edge.vertex_identifier_second]
            matrix[first][second] = 1
            if not edge.oriented:
                matrix[second][first] = 1
        return matrix

    def check_is_the_graph_complete(self, graph):
        pairs = {frozenset((e.vertex_identifier_first, e.vertex_identifier_second))
                 for e in graph.edges if e.vertex_identifier_first != e.vertex_identifier_second}
        count = len(graph.vertexes)
        return len(pairs) == count * (count - 1) // 2

    def graph_make_complete(self, graph):
        graph.connect_vertexes(graph.vertexes)

    def get_adjacency_list(self, graph):
        adjacency = {vertex.identifier: [] for vertex in graph.vertexes}
        for edge in graph.edges:
            first = edge.vertex_identifier_first
            second = edge.vertex_identifier_second
            if edge.weight < 0:
                raise ValueError("Edge weights must be non-negative")
            adjacency[first].append((second, edge))
            if not edge.oriented and first != second:
                adjacency[second].append((first, edge))
        return adjacency

    def find_min_path(self, graph, vertex_first, vertex_second):
        # ## The editor can mutate edges directly. Compare values, not a graph id.
        # Coordinates, selection and user colors do not affect the shortest path.
        query = (vertex_first, vertex_second, [v.identifier for v in graph.vertexes],
                 [(e.identifier, e.vertex_identifier_first, e.vertex_identifier_second,
                   e.weight, e.oriented) for e in graph.edges])
        if query != self.last_query:
            self.last_path = self._dijkstra(graph, vertex_first, vertex_second)
            self.last_query = query
        if self.last_path is None:
            return None
        path = self.last_path
        return PathResult(path.vertexes.copy(), path.edges.copy(), path.weight)

    def _dijkstra(self, graph, vertex_first, vertex_second):
        # ## Dijkstra. Store the actual edge, not just its end points:
        # a graph can have parallel edges with different weights.
        adjacency = self.get_adjacency_list(graph)
        for identifier in (vertex_first, vertex_second):
            if identifier not in adjacency:
                raise ValueError(f"No vertex named {identifier}")
        distance = {vertex_first: 0}
        previous = {}
        queue = [(0, vertex_first)]
        while queue:
            weight, vertex = heapq.heappop(queue)
            if weight != distance[vertex]:
                continue
            if vertex == vertex_second:
                break
            for neighbour, edge in adjacency[vertex]:
                new_weight = weight + edge.weight
                if new_weight < distance.get(neighbour, math.inf):
                    distance[neighbour] = new_weight
                    previous[neighbour] = (vertex, edge.identifier)
                    heapq.heappush(queue, (new_weight, neighbour))
        else:
            return None

        vertexes = [vertex_second]
        edges = []
        while vertexes[-1] != vertex_first:
            vertex, edge = previous[vertexes[-1]]
            vertexes.append(vertex)
            edges.append(edge)
        return PathResult(vertexes[::-1], edges[::-1], distance[vertex_second])

    def graph_make_circle(self, graph):
        if len(graph.vertexes) < 2:
            return
        graph.calculate_graph_borders()
        x1, x2, y1, y2 = graph.borders
        circle_radius = max(80, (x2 - x1) / 2, (y2 - y1) / 2)
        x_circle_center = (x1 + x2) / 2
        y_circle_center = (y1 + y2) / 2

        # x = r * cos(t) + x_center ; y = r * sin(t) + y_center ; 0 ≤ t < 2pi
        pi = math.pi
        indentation_between_vertices_in_radians = (2 * pi) / len(graph.vertexes)
        for index, vertex in enumerate(graph.vertexes):
            vertex_radian = indentation_between_vertices_in_radians * index
            vertex.position[0] = circle_radius * math.cos(vertex_radian) + x_circle_center
            vertex.position[1] = circle_radius * math.sin(vertex_radian) + y_circle_center

        graph.calculate_graph_borders()

    def colorize_subgraphs(self, graph):
        # ## Weak components include isolated vertexes.
        neighbours = {vertex.identifier: [] for vertex in graph.vertexes}
        for edge in graph.edges:
            neighbours[edge.vertex_identifier_first].append(edge.vertex_identifier_second)
            neighbours[edge.vertex_identifier_second].append(edge.vertex_identifier_first)
        colors = {}
        count = 0
        for vertex in graph.vertexes:
            if vertex.identifier in colors:
                continue
            count += 1
            color = tuple(random.randint(100, 230) for channel in range(3))
            stack = [vertex.identifier]
            while stack:
                identifier = stack.pop()
                if identifier not in colors:
                    colors[identifier] = color
                    stack.extend(neighbours[identifier])
        for vertex in graph.vertexes:
            vertex.color = colors[vertex.identifier]
        for edge in graph.edges:
            edge.color = colors[edge.vertex_identifier_first]
        return count
