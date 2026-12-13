import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame

from Calculator.GraphCalculator import GraphCalculator
from Store.StoreClass import Store
from main import App


class GraphTest(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.graph = self.store.create_graph("test")
        self.calculator = GraphCalculator()
        for index, name in enumerate("ABC"):
            self.graph.add_vertex(name, "content", [index * 100, 0])

    def test_weighted_path(self):
        self.graph.add_edge("long", "A", "B", True)
        self.graph.add_edge("short", "A", "B", True)
        self.graph.add_edge("loop", "B", "B")
        self.graph.add_edge("last", "C", "B")
        self.graph.set_edge_weight("long", 12)
        self.graph.set_edge_weight("short", 0)
        self.graph.set_edge_weight("last", 10000001)
        self.graph.paint_edge("long", (20, 30, 40))
        result = self.calculator.find_min_path(self.graph, "A", "C")
        self.assertEqual(result.edges, ["short", "last"])
        self.assertEqual(result.weight, 10000001)
        self.assertEqual(self.graph.edges[0].color, (20, 30, 40))
        self.assertIsNone(self.calculator.find_min_path(self.graph, "C", "A"))
        self.assertEqual(self.calculator.find_min_path(self.graph, "A", "A").weight, 0)
        with self.assertRaises(ValueError):
            self.calculator.find_min_path(self.graph, "A", "X")
        with self.assertRaises(ValueError):
            self.graph.set_edge_weight("short", -1)

    def test_route_cache_follows_edits(self):
        graph = self.graph
        graph.add_edge("road", "B", "A", True)
        query = self.calculator.find_min_path
        self.assertIsNone(query(graph, "A", "B"))
        graph.edges[0].oriented = False
        result = query(graph, "A", "B")
        result.edges.clear()
        self.assertEqual(query(graph, "A", "B").edges, ["road"])
        graph.edges[0].weight = 0
        self.assertEqual(query(graph, "A", "B").weight, 0)
        graph.rename_edge("road", "bridge")
        self.assertEqual(query(graph, "A", "B").edges, ["bridge"])
        graph.delete_vertex("A")
        with self.assertRaises(ValueError):
            query(graph, "A", "B")

    def test_direction_and_components(self):
        self.graph.add_edge("a", "A", "B", True)
        matrix = self.calculator.get_adjacency_matrix(self.graph)
        self.assertEqual(matrix, [[0, 1, 0], [0, 0, 0], [0, 0, 0]])
        self.assertEqual(self.calculator.colorize_subgraphs(self.graph), 2)
        self.assertIsNotNone(self.graph.vertexes[2].color)
        self.graph.set_edge_weight("a", 9)
        self.graph.connect_vertexes(self.graph.vertexes)
        self.graph.connect_vertexes(self.graph.vertexes)
        self.assertEqual(len(self.graph.edges), 3)
        self.assertEqual(self.graph.edges[0].weight, 9)
        self.assertTrue(self.graph.edges[0].oriented)

    def test_complete_ignores_parallel_edges_and_loops(self):
        for name, a, b in (("one", "A", "B"), ("two", "B", "A"), ("three", "B", "C"), ("loop", "C", "C")):
            self.graph.add_edge(name, a, b, True)
        self.assertFalse(self.calculator.check_is_the_graph_complete(self.graph))
        self.graph.add_edge("last", "C", "A")
        self.assertTrue(self.calculator.check_is_the_graph_complete(self.graph))
        self.graph.delete_vertex("B")
        self.assertEqual([edge.identifier for edge in self.graph.edges], ["loop", "last"])

    def test_numbered_names_do_not_collide(self):
        self.graph.rename_vertex("A", "v2")
        self.graph.rename_vertex("B", "v2_")
        self.graph.add_edge("e1_", "v2_", "v2", True)
        self.graph.add_edge("e1", "C", "v2")
        self.graph.rename_all_vertexes()
        self.graph.rename_all_edges()
        self.assertEqual(self.calculator.find_min_path(self.graph, "v2", "v1").edges, ["e1"])
        self.assertEqual(self.calculator.find_min_path(self.graph, "v1", "v3").edges, ["e2"])

    def test_random_graph(self):
        empty = self.store.graph_create_erdos_renyi_model(0, 0)
        self.calculator.graph_make_circle(empty)
        self.assertEqual(len(self.store.graph_create_erdos_renyi_model(5, 0).edges), 0)
        self.assertEqual(len(self.store.graph_create_erdos_renyi_model(5, 1).edges), 10)
        with self.assertRaises(ValueError):
            self.store.graph_create_erdos_renyi_model(5, 1.1)

    def test_examples(self):
        for name, vertices, edges in (("example", 29, 203), ("MyGraph", 29, 203),
                                      ("heart", 22, 204), ("heart_.json", 22, 204),
                                      ("example_", 29, 203), ("MyGraph_", 29, 203)):
            graph = Store().import_graph(name)
            self.assertEqual((len(graph.vertexes), len(graph.edges)), (vertices, edges))

    def test_graph_files(self):
        self.graph.add_edge("road", "A", "B", True)
        self.graph.set_edge_weight("road", 15)
        self.graph.set_vertex_content("A", "Участок")
        self.graph.paint_vertex("A", (1, 22, 3))
        with tempfile.TemporaryDirectory() as folder:
            current = Path.cwd()
            try:
                os.chdir(folder)
                Path("graph").mkdir()
                self.store.export_graph_json("test")
                self.store.export_graph_gepp("test")
                with self.assertRaises(ValueError):
                    self.store.export_graph_json("test")
                for name in ("test", "test.json", "test.gepp"):
                    store = Store()
                    graph = store.import_graph(name)
                    self.assertEqual(len(store.graphs), 1)
                    self.assertEqual(graph.vertexes[0].content, "Участок")
                    self.assertEqual(graph.vertexes[0].color, (1, 22, 3))
                    self.assertEqual(graph.edges[0].weight, 15)
                    self.assertTrue(graph.edges[0].oriented)
                    with self.assertRaises(ValueError):
                        store.import_graph(name)
                Path("graph/bad.json").write_text('{"identifier":"bad","vertexes":[],"edges":'
                                                 '[{"identifier":"e","vertex_identifier_first":"A",'
                                                 '"vertex_identifier_second":"B"}]}')
                with self.assertRaises(ValueError):
                    self.store.import_graph("bad")
                self.assertIs(self.store.current_graph, self.graph)
                self.assertEqual(len(self.store.graphs), 1)
                with self.assertRaises(ValueError):
                    self.store.create_graph("../outside")
            finally:
                os.chdir(current)


class EditorTest(unittest.TestCase):
    def setUp(self):
        self.app = App()
        self.app.store.import_graph("routes")
        self.app.draw()
        self.handler = self.app.events_handler
        self.display = self.handler.display_handler

    def key(self, key, text=""):
        self.display.keyboard_down(pygame.event.Event(pygame.KEYDOWN, key=key, unicode=text))
        self.app.draw()

    def click(self, target, ctrl=False):
        if isinstance(target, str):
            button = self.handler.button(target)
            self.assertTrue(button.visible)
            target = [coordinate + 5 for coordinate in button.position]
        with patch("pygame.mouse.get_pos", return_value=target):
            self.display.selection_subgraph = ctrl
            self.display.right_mouse_down()
            self.display.right_mouse_up()
        self.app.draw()

    def test_select_route_and_edit_weight(self):
        graph = self.app.store.current_graph
        for name in ["Depot", "Site"]:
            self.click(self.app.renderer.screen_position(graph.get_vertex_by_identifier(name)), ctrl=True)
        self.key(pygame.K_p)
        self.assertEqual(self.app.renderer.route.weight, 9)
        self.click("EDGE COMMANDS")
        self.click((self.app.renderer.screen_position(graph.get_vertex_by_identifier("Hub")) +
                    self.app.renderer.screen_position(graph.get_vertex_by_identifier("Gate"))) / 2)
        self.click("edge set weight")
        self.key(pygame.K_1, "1")
        self.key(pygame.K_4, "4")
        self.key(pygame.K_RETURN)
        self.assertEqual(self.app.renderer.route.weight, 12)
        self.assertEqual(self.app.renderer.route.vertexes, ["Depot", "West", "Park", "Site"])
        self.key(pygame.K_ESCAPE)
        self.assertIsNone(self.app.renderer.route)

    def test_commands_switch_and_delete(self):
        for command in ("graph create erdos renyi 6 1", "graph rename all edges",
                        "graph make circle", "render"):
            self.handler.command(command)
        self.assertEqual(len(self.app.store.current_graph.edges), 15)
        self.handler.command("graph choose routes")
        self.handler.command("find min path Depot Site")
        self.handler.command("edge set weight access 14")
        self.app.draw()
        self.assertEqual(self.app.renderer.route.weight, 12)
        self.handler.command("graph delete")
        self.app.draw()
        self.assertIsNone(self.app.renderer.route)
        self.handler.command("graph delete")
        self.app.draw()
        self.assertIsNone(self.app.renderer.graph)
        self.handler.command("graph import example")
        self.app.draw()
        self.assertEqual(self.app.renderer.graph.identifier, "example")

    def test_text_does_not_trigger_shortcuts(self):
        self.click(self.app.renderer.screen_position(self.app.store.current_graph.vertexes[0]))
        self.click("VERTEX COMMANDS")
        self.click("vertex content")
        for c in "open":
            self.key(ord(c), c)
        self.key(pygame.K_RETURN)
        self.assertEqual(self.app.store.current_graph.vertexes[0].content, "open")
        self.assertEqual(len(self.app.store.graphs), 1)
        self.assertEqual(len(self.app.store.current_graph.edges), 8)

    def test_frame_and_shortcuts(self):
        renderer = self.app.renderer
        graph = self.app.store.current_graph
        self.app.find_path("Depot", "Site")
        self.app.draw()
        with patch("pygame.display.flip") as flip:
            self.app.draw()
            flip.assert_not_called()

        def pixels():
            return pygame.image.tobytes(self.app.display, "RGB")

        before = pixels()
        for step in (10, 20):
            graph.vertexes[0].position[1] += step
            self.app.draw()
        moved = pixels()
        self.assertNotEqual(before, moved)
        renderer.invalidate()
        self.app.draw()
        self.assertEqual(moved, pixels())

        shortcuts = {key: rect.center for rect, key in renderer.shortcuts}
        self.click(shortcuts[pygame.K_w])
        self.click(shortcuts[pygame.K_l])
        self.assertFalse(renderer.show_weights)
        self.assertFalse(renderer.show_labels)
        self.assertEqual(renderer.route.weight, 9)
        self.click(shortcuts[pygame.K_ESCAPE])
        self.assertIsNone(renderer.route)

    def test_graph_chip_and_removed_endpoint(self):
        button = self.handler.button("graph choose")
        self.app.draw()
        self.assertEqual(button.position[0] + button.width, self.app.display.get_width() - 19)
        self.handler.command("graph rename routes afternoon")
        self.app.draw()
        self.assertEqual(button.content[0]["string"], "afternoon")
        self.app.find_path("Depot", "Site")
        self.app.store.current_graph.delete_vertex("Site")
        self.app.draw()
        self.assertIsNone(self.app.renderer.route)
        self.assertIn("Site", self.app.renderer.message)

    def test_sections_do_not_cover_each_other(self):
        for size in ((800, 660), (1060, 740), (1366, 768)):
            self.app.display = pygame.display.set_mode(size, pygame.RESIZABLE)
            for section in ("graph", "edge", "vertex"):
                self.handler.section = section
                self.app.draw()
                rectangles = []
                for entry in self.handler.buttons:
                    button = entry["button"]
                    if not button.visible:
                        continue
                    rect = pygame.Rect(button.position, (button.width, button.height))
                    self.assertTrue(self.app.display.get_rect().contains(rect), entry["type"])
                    self.assertEqual(rect.collidelist(rectangles), -1, entry["type"])
                    rectangles.append(rect)

    def test_entry_point(self):
        result = subprocess.run([sys.executable, "-B", "main.py", "--path", "Depot", "Site"],
                                input="edge set weight access 14\nquit\n", text=True,
                                capture_output=True, check=True, timeout=15)
        self.assertIn("Cost 9  |  Depot -> Hub -> Gate -> Site", result.stdout)
        self.assertIn("Cost 12  |  Depot -> West -> Park -> Site", result.stdout)


if __name__ == "__main__":
    unittest.main()
