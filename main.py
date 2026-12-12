import argparse
import pickle
import sys
from pathlib import Path

import pygame
from Renderer.GraphRendererClass import GraphRenderer
from Handler.EventsHandlerClass import EventsHandler
from Store.StoreClass import Store
from Calculator.GraphCalculator import GraphCalculator

DISPLAY_WIDTH = 1060
DISPLAY_HEIGHT = 740


class App:
    def __init__(self):
        pygame.display.init()
        pygame.font.init()
        self.display = pygame.display.set_mode((DISPLAY_WIDTH, DISPLAY_HEIGHT), pygame.RESIZABLE)
        pygame.display.set_caption("GraphEditor :D")
        pygame.display.set_icon(pygame.image.load("img/icon.png"))
        self.clock = pygame.time.Clock()
        self.store = Store()
        self.renderer = GraphRenderer(self.display)
        self.graph_calculator = GraphCalculator()
        self.events_handler = EventsHandler(self)
        self.route_request = None
        self.route_state = None

    def stop(self):
        pygame.quit()
        sys.exit()

    def clear_path(self):
        self.route_request = self.route_state = None
        self.renderer.set_route()

    def find_path(self, first, second):
        self.clear_path()
        self.renderer.message = ""
        self.route_request = (self.store.current_graph, first, second)
        self.update_path()

    def update_path(self):
        if not self.route_request:
            return
        graph, first, second = self.route_request
        if graph is None or self.store.current_graph is not graph:
            self.clear_path()
            return
        # ## Recalculate only after a change to the network, not while dragging.
        state = ([v.identifier for v in graph.vertexes],
                 [(e.identifier, e.vertex_identifier_first, e.vertex_identifier_second,
                   e.weight, e.oriented) for e in graph.edges])
        if state == self.route_state:
            return
        try:
            route = self.graph_calculator.find_min_path(graph, first, second)
        except ValueError:
            self.clear_path()
            raise
        self.route_state = state
        text = f"No path: {first} -> {second}"
        if route:
            text = f"Cost {route.weight}  |  " + " -> ".join(route.vertexes)
        self.renderer.set_route(route, text)
        print(text)

    def draw(self):
        self.renderer.set_graph(self.store.current_graph)
        self.events_handler.update_buttons()
        self.events_handler.command("render")

    def run(self, graph="routes", path=None, snapshot=None):
        self.store.import_graph(graph)
        if path:
            self.find_path(*path)
        self.draw()
        if snapshot:
            target = Path(snapshot)
            if target.suffix.lower() != ".png":
                raise ValueError("Snapshot file must end with .png")
            with target.open("xb") as output:
                pygame.image.save(self.display, output, "graph.png")
            return
        self.events_handler.check_events()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Edit and analyse a graph from the graph folder")
    parser.add_argument("--graph", default="routes", help="graph name, e.g. example or heart")
    parser.add_argument("--path", nargs=2, metavar=("FROM", "TO"), help="highlight the cheapest route")
    parser.add_argument("--snapshot", help="save the first view as a new PNG and exit")
    args = parser.parse_args()
    try:
        App().run(args.graph, args.path, args.snapshot)
    except (ValueError, OSError, KeyError, TypeError, AttributeError, EOFError, pickle.UnpicklingError, pygame.error) as ex:
        parser.error(str(ex))
    finally:
        pygame.quit()
