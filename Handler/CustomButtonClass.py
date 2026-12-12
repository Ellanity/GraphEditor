from copy import copy

import pygame
from Renderer.GraphRendererClass import get_font


class CustomButton:
    def __init__(self, event_handler):
        # main
        self.event_handler = event_handler
        self.on_click = None
        self.on_press = None
        self.content = list()  # list of dicts  {string, color(r,g,b), size}
        self.position = [5, 5]
        self.width = 0
        self.height = 0
        # additional
        self.font = None
        self.theme = None  # self.event_handler.app.renderer.theme
        self.background_color = (255, 255, 255)
        self.border_color = (0, 0, 0)
        self.text_color = (0, 0, 0)
        self.text_margin_horizontal = 6
        self.text_margin_vertical = 3
        self.padding = 5
        self.text_size = 16
        #
        self.visible = True
        self.active = False
        self.current = False
        self.panel_width = 0
        self.show_info = False
        self.info = []

    def check_intersection(self, position):
        if self.position[0] < position[0] < self.position[0] + self.width and \
                self.position[1] < position[1] < self.position[1] + self.height:
            return True
        return False

    def click(self, ):
        if self.on_click is not None:
            self.on_click()
        else:
            self.on_click_self()

    def press(self):
        if self.on_press is not None:
            self.on_press()

    def update(self):
        if self.theme is not None:
            self.set_theme(self.theme)
        self.update_self()

    def set_position(self, position):
        self.position = position

    def add_content(self, content):
        self.content.append(content)

    def set_content(self, content):
        self.content = content

    def set_theme(self, theme):
        self.theme = theme
        self.background_color = theme.BUTTON_COLOR_AREA
        self.border_color = theme.BUTTON_COLOR_TEXT
        self.text_color = theme.BUTTON_COLOR_TEXT
        self.font = theme.FONT

        if self.active or self.current:
            self.background_color = theme.AREA_COLOR_ACTIVE
            self.border_color = theme.CIRCLE_COLOR_ACTIVE
            self.text_color = theme.CIRCLE_COLOR_ACTIVE

    def render(self):
        self.set_theme(self.event_handler.app.renderer.theme)
        texts_to_draw = list()
        font = get_font(self.font, self.text_size)
        limit = (self.panel_width or 248) // font.size("M")[0] - 2
        for text in self.content:
            label = text["string"]
            if len(label) > limit:
                label = label[:9] + "..." + label[-(limit - 12):]
            texts_to_draw.append(font.render(label, True, self.text_color))
        # ## draw bg
        max_width_of_text = 0
        for text in texts_to_draw:
            if text.get_width() >= max_width_of_text:
                max_width_of_text = text.get_width()
        sum_height_of_text = 0
        for text in texts_to_draw:
            sum_height_of_text += text.get_height()

        bg_width = max(self.panel_width, max_width_of_text + self.text_margin_horizontal * 2)
        bg_height = sum_height_of_text + self.text_margin_vertical * 2 * (len(texts_to_draw) + 1)
        self.width = bg_width
        if not self.panel_width and isinstance(self, ButtonGraphChoose):
            self.position[0] = self.event_handler.app.display.get_width() - self.width - 8
        self.height = bg_height
        bg_rectangle = (self.position[0], self.position[1], bg_width, bg_height)
        pygame.draw.rect(self.event_handler.app.display, self.background_color, bg_rectangle, border_radius=4)
        if self.active or self.current:
            pygame.draw.rect(self.event_handler.app.display, self.border_color, bg_rectangle, 1, border_radius=4)
        # ## find location of texts
        for text in texts_to_draw:
            text_x = self.position[0] + self.text_margin_horizontal
            text_y = self.position[1] + self.text_margin_vertical
            for text_ in texts_to_draw:
                text_y += self.text_margin_vertical
                if text_ != text:
                    text_y += text_.get_height() + self.text_margin_vertical
                else:
                    break
            self.event_handler.app.display.blit(text, (text_x, text_y))

    def update_self(self):
        pass

    def on_click_self(self):
        pass


class ButtonGraphInfo(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.on_click = self.event_handler.app.renderer.change_theme
        self.text_size = 18
        self.info = ["> Main info about current graph", "> Also it can change program color theme"]

    def update_self(self):
        if self.event_handler.app.store.current_graph is None:
            self.set_content([{"string": "No graph selected"}])
            return
        content = list()
        content.append({'string': f"Graph: {self.event_handler.app.store.current_graph.identifier}"})
        content.append({'string': f"Vertices: {len(self.event_handler.app.store.current_graph.vertexes)}"})
        content.append({'string': f"Edges: {len(self.event_handler.app.store.current_graph.edges)}"})
        content.append({'string': f"Scale: {int(self.event_handler.app.renderer.camera.scale * 100)}%"})
        self.set_content(content)


#####################
### GRAPH BUTTONS ###
#####################
class ButtonGraphCommands(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.info = ["> Click to show or hide graph commands"]

    def update_self(self):
        self.current = self.event_handler.section == "graph"
        prefix = "-" if self.current else "+"
        self.content = [{"string": f"{prefix} GRAPH COMMANDS"}]

    def on_click_self(self):
        self.event_handler.section = None if self.current else "graph"


class ButtonGraphCreate(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"graph create"}]
        self.info = ["> An empty graph is created"]

    def on_click_self(self):
        store = self.event_handler.app.store
        store.create_graph(store.current_graph.next_identifier("Graph_", store.graphs)
                           if store.current_graph else "Graph_1")


class ButtonGraphCreateErdosRenyiModel(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"graph create erdos-renyi"}]
        self.info = ["> A random graph is created according to the model with parameters",
                     "> to complete the input of one parameter, enter, space",
                     "> n - count of vertexes",
                     "> p - probability of existence of each of all possible edges"]

    def update_self(self):
        if self.event_handler.display_handler.typing_erdos_renyi_model_args:
            args = str(self.event_handler.display_handler.typing_erdos_renyi_model_args_text).split(" ")
            if len(args) >= 2:
                self.content = [{'string': f"random: n={args[0]} p={args[1]}"}]
            elif len(args) == 1:
                self.content = [{'string': f"random: n={args[0]} p="}]
            else:
                self.content = [{'string': f"random: n="}]

        else:
            self.content = [{'string': f"graph create erdos-renyi"}]

    def on_click_self(self):
        if not self.event_handler.display_handler.typing_erdos_renyi_model_args:
            self.event_handler.display_handler.typing_erdos_renyi_model_args = True
            self.event_handler.display_handler.typing_erdos_renyi_model_args_text = ""
        else:
            args = self.event_handler.display_handler.typing_erdos_renyi_model_args_text.split()
            if len(args) != 2:
                raise ValueError("Enter n and p, e.g. 10 0.4")
            self.event_handler.app.store.graph_create_erdos_renyi_model(*args)
            self.event_handler.display_handler.typing_erdos_renyi_model_args = False


class ButtonGraphColorizeSubgraphs(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"graph colorize subgraphs"}]
        self.info = ["> Colorize subgraphs"]

    def on_click_self(self):
        if self.event_handler.app.store.current_graph is not None:
            app = self.event_handler.app
            app.clear_path()
            count = app.graph_calculator.colorize_subgraphs(app.store.current_graph)
            app.renderer.notify(f"Components: {count}")


class ButtonGraphExportGepp(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"graph export gepp"}]
        self.info = ["> Export graph in gepp file"]

    def on_click_self(self):
        app = self.event_handler.app
        app.store.export_graph_gepp(app.store.current_graph.identifier)
        app.renderer.notify(f"Saved graph/{app.store.current_graph.identifier}.gepp")


class ButtonGraphExportJson(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"graph export json"}]
        self.info = ["> Export graph in json file"]

    def on_click_self(self):
        app = self.event_handler.app
        app.store.export_graph_json(app.store.current_graph.identifier)
        app.renderer.notify(f"Saved graph/{app.store.current_graph.identifier}.json")


class ButtonGraphImport(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"graph import"}]
        self.info = ["> Import graph from any type of file"]

    def update_self(self):
        if self.event_handler.display_handler.typing_graph_to_import:
            self.content = [{'string': f"import: {self.event_handler.display_handler.typing_graph_to_import_text}"}]
        else:
            self.content = [{'string': f"graph import"}]

    def on_click_self(self):
        if not self.event_handler.display_handler.typing_graph_to_import:
            self.event_handler.display_handler.typing_graph_to_import = True
        else:
            app = self.event_handler.app
            graph = app.store.import_graph(self.event_handler.display_handler.typing_graph_to_import_text)
            app.renderer.notify(f"Loaded {graph.identifier}")
            self.event_handler.display_handler.typing_graph_to_import = False
            self.event_handler.display_handler.typing_graph_to_import_text = ""
            self.content = [{'string': f"graph import"}]


class ButtonGraphFindMinPath(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': "find shortest path   [P]"}]
        self.info = ["> Find min path between first and second vertexes", "> Ctrl + click two vertices in order, then press P"]

    def update_self(self):
        if len(self.event_handler.app.store.current_subgraph_vertexes) == 2 and self.position[0] > 0:
            v1 = self.event_handler.app.store.current_subgraph_vertexes[0].identifier
            v2 = self.event_handler.app.store.current_subgraph_vertexes[1].identifier
            self.content = [{'string': f"path: {v1} -> {v2}   [P]"}]
        else:
            self.content = [{'string': "find shortest path   [P]"}]

    def on_click_self(self):
        if len(self.event_handler.app.store.current_subgraph_vertexes) == 2:
            v1 = self.event_handler.app.store.current_subgraph_vertexes[0].identifier
            v2 = self.event_handler.app.store.current_subgraph_vertexes[1].identifier
            self.event_handler.app.find_path(v1, v2)
        else:
            self.event_handler.app.renderer.notify("Ctrl + click two vertices, then press P")


class ButtonGraphMakeCircle(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"graph make circle"}]
        self.info = ["> Converts the image of the graph into a circle",
                     "> choosing the maximum radius",
                     "> and the same indentation between the vertices "]

    def on_click_self(self):
        self.event_handler.app.graph_calculator.graph_make_circle(self.event_handler.app.store.current_graph)
        self.event_handler.app.renderer.fit_graph()


class ButtonGraphMakeComplete(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"graph make complete"}]
        self.info = ["> make graph complete..."]

    def on_click_self(self):
        self.event_handler.app.graph_calculator.graph_make_complete(self.event_handler.app.store.current_graph)


class ButtonGraphRename(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"graph rename"}]
        self.info = ["> Type a unique name and press Enter"]

    def update_self(self):
        if self.event_handler.display_handler.renaming_graph:
            self.content = [{'string': f"graph renaming: {self.event_handler.display_handler.renaming_graph_text}"}]
        else:
            self.content = [{'string': f"graph rename"}]

    def on_click_self(self):
        if not self.event_handler.display_handler.renaming_graph:
            self.event_handler.display_handler.renaming_graph = True
            self.event_handler.display_handler.renaming_graph_text = ""
        else:
            store = self.event_handler.app.store
            store.graph_rename(store.current_graph.identifier, self.event_handler.display_handler.renaming_graph_text)
            self.event_handler.display_handler.renaming_graph = False


class ButtonGraphRenameAllEdges(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"graph rename all edges"}]
        self.info = ["> Makes normal names for edges"]

    def on_click_self(self):
        if self.event_handler.app.store.current_graph is None:
            return
        self.event_handler.app.store.current_graph.rename_all_edges()


class ButtonGraphRenameAllVertexes(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"graph rename all vertexes"}]
        self.info = ["> Makes normal names for vertexes"]

    def on_click_self(self):
        if self.event_handler.app.store.current_graph is None:
            return
        self.event_handler.app.store.current_graph.rename_all_vertexes()


class ButtonGraphResetColor(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"graph reset color"}]
        self.info = ["> All vertexes and edges become normal color"]

    def on_click_self(self):
        self.event_handler.app.clear_path()
        self.event_handler.app.store.current_graph.reset_graph_color()


class ButtonGraphChoose(CustomButton):
    def __init__(self, event_handler, graph):
        super().__init__(event_handler)
        self.graph = graph
        self.height_shift = 0
        self.info = ["> U can choose this graph"]

    def update_self(self):
        self.position[0] = self.event_handler.app.display.get_width() - self.width - 5
        height = 5
        for button in self.event_handler.buttons:
            if button["button"] is self:
                break
            if button["type"] == "graph choose":
                height += 33
        self.position[1] = height + self.height_shift
        self.current = self.graph is self.event_handler.app.store.current_graph
        self.content = [{"string": self.graph.identifier}]

    def on_click_self(self):
        self.event_handler.app.store.set_current_graph(self.graph.identifier)


class ButtonGraphDelete(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"graph delete"}]
        self.info = ["> Remove from memory, not from disk", "> Click twice to confirm"]
        self.pending = None
        self.deadline = 0

    def update_self(self):
        self.position[1] = self.event_handler.app.display.get_height() - 36
        if self.pending is not self.event_handler.app.store.current_graph or pygame.time.get_ticks() >= self.deadline:
            self.pending = None
        self.content = [{"string": "confirm delete" if self.pending else "graph delete"}]

    def on_click_self(self):
        store = self.event_handler.app.store
        if self.pending is store.current_graph and pygame.time.get_ticks() < self.deadline:
            store.delete_graph(store.current_graph.identifier)
            self.pending = None
        else:
            self.pending = store.current_graph
            self.deadline = pygame.time.get_ticks() + 2500


#####################
### EDGES BUTTONS ###
#####################
class ButtonEdgeCommands(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.info = ["> Click to show or hide edge commands"]

    def update_self(self):
        self.current = self.event_handler.section == "edge"
        prefix = "-" if self.current else "+"
        self.content = [{"string": f"{prefix} EDGE COMMANDS"}]

    def on_click_self(self):
        self.event_handler.section = None if self.current else "edge"


class ButtonEdgeCreate(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"edge create"}]
        self.info = ["> Edges are created between all selected vertexes",
                     "> [all vertexes in subgraph]",
                     "> Better use E button on your keyboard"]

    def on_click_self(self):
        if self.event_handler.app.store.current_graph is None:
            return
        store = self.event_handler.app.store
        store.current_graph.connect_vertexes(store.current_subgraph_vertexes)


class ButtonEdgeChangeOrientationSide(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': "reverse direction    [O]"}]
        self.info = ["> Change orientation of all selected edges [O on keyboard]"]

    def on_click_self(self):
            if self.event_handler.app.store.current_graph is not None:
                for edge in self.event_handler.app.store.current_subgraph_edges:
                    if edge.oriented:
                        ev1 = copy(edge.vertex_identifier_first)
                        ev2 = copy(edge.vertex_identifier_second)
                        edge.vertex_identifier_first = ev2
                        edge.vertex_identifier_second = ev1


class ButtonEdgeChangeStatusOriented(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': "toggle direction     [N]"}]
        self.info = ["Change all selected edges orientation state [N on keyboard]"]

    def on_click_self(self):
            if self.event_handler.app.store.current_graph is not None:
                for edge in self.event_handler.app.store.current_subgraph_edges:
                    edge.oriented = not edge.oriented


class ButtonEdgeDelete(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"edge delete"}]
        self.info = ["> No comments",
                     "> really, it just delete all selected edges, what i can say more?",
                     "> Use DEL on keyboard", "> Vertexes same"]

    def on_click_self(self):
        if self.event_handler.app.store.current_edge is not None:
            self.event_handler.app.store.current_graph.delete_edge(self.event_handler.app.store.current_edge.identifier)
        for edge in self.event_handler.app.store.current_subgraph_edges:
            self.event_handler.app.store.current_graph.delete_edge(edge.identifier)


class ButtonEdgeRename(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"edge rename"}]
        self.info = ["> Select one edge, click here, type a name and press Enter"]

    def update_self(self):
        if self.event_handler.app.store.edge_to_rename:
            self.content = [{'string': f"edge renaming: {self.event_handler.display_handler.renaming_edge_text}"}]
        else:
            self.content = [{'string': f"edge rename"}]

    def on_click_self(self):
        if not self.event_handler.display_handler.renaming_edge:
            if len(self.event_handler.app.store.current_subgraph_edges) == 1:
                self.event_handler.display_handler.renaming_edge = True
                if self.event_handler.app.store.edge_to_rename != self.event_handler.app.store.current_subgraph_edges[0]:
                    self.event_handler.display_handler.renaming_edge_text = ""
                self.event_handler.app.store.edge_to_rename = self.event_handler.app.store.current_subgraph_edges[0]
        else:
            self.event_handler.app.store.current_graph.rename_edge(identifier=self.event_handler.app.store.edge_to_rename.identifier,
                                                                     identifier_new=self.event_handler.display_handler.renaming_edge_text)
            self.event_handler.display_handler.renaming_edge = False
            self.event_handler.app.store.edge_to_rename = None


class ButtonEdgeResetColor(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"edge reset color"}]
        self.info = ["> edge reset color? hm... what can this button do?",
                     "> resets all selected edges color, if u really dont understand"]

    def on_click_self(self):
        if self.event_handler.app.store.current_graph is not None:
            for edge in self.event_handler.app.store.current_subgraph_edges:
                edge.color = None


class ButtonEdgeSetWeight(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"edge set weight"}]
        self.info = ["> Select an edge, type a non-negative integer and press Enter"]

    def update_self(self):
        if self.event_handler.display_handler.typing_edge_weight \
                and len(self.event_handler.app.store.current_subgraph_edges) >= 1:
            self.content = [
                {'string': f"set edge {self.event_handler.app.store.current_subgraph_edges[0].identifier} "
                           f"weight: {self.event_handler.display_handler.typing_edge_weight_text}"}]
        else:
            self.content = [{'string': f"edge set weight"}]

    def on_click_self(self):
        if not self.event_handler.display_handler.typing_edge_weight:
            self.event_handler.display_handler.typing_edge_weight = True
        else:
            if len(self.event_handler.app.store.current_subgraph_edges) == 1:
                self.event_handler.app.store.current_graph.set_edge_weight(identifier=self.event_handler.app.store.current_subgraph_edges[0].identifier,
                                                                           weight=self.event_handler.display_handler.typing_edge_weight_text)
            self.event_handler.display_handler.typing_edge_weight = False
            self.event_handler.display_handler.typing_edge_weight_text = ""
            self.content = [{'string': f"edge_weight"}]


########################
### VERTEXES BUTTONS ###
########################
class ButtonVertexCommands(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.info = ["> Click to show or hide vertex commands"]

    def update_self(self):
        self.current = self.event_handler.section == "vertex"
        prefix = "-" if self.current else "+"
        self.content = [{"string": f"{prefix} VERTEX COMMANDS"}]

    def on_click_self(self):
        self.event_handler.section = None if self.current else "vertex"


class ButtonVertexCreate(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"vertex create"}]
        self.info = ["> Vertex is created in center of window",
                     "> Better use double click [in such way u can choose position!]"]

    def on_click_self(self):
        if self.event_handler.app.store.current_graph is None:
            return
        graph = self.event_handler.app.store.current_graph
        new_vertex_name = graph.next_identifier("v", graph.vertexes)
        content = "content"
        position_on_screen = [0, 0]
        position_on_screen[0] = self.event_handler.app.display.get_width() / 2
        position_on_screen[1] = self.event_handler.app.display.get_height() / 2
        position = [0, 0]
        position[0] = position_on_screen[0] / self.event_handler.app.renderer.camera.scale - self.event_handler.app.renderer.camera.position[0]
        position[1] = position_on_screen[1] / self.event_handler.app.renderer.camera.scale - self.event_handler.app.renderer.camera.position[1]
        self.event_handler.app.store.current_graph.add_vertex(identifier=new_vertex_name, content=content, position=position)


class ButtonVertexDelete(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"vertex delete"}]
        self.info = ["> Read [edge delete] button info", "> Use DEL on keyboard."]

    def on_click_self(self):
        if self.event_handler.app.store.current_vertex is not None:
            self.event_handler.app.store.current_graph.delete_vertex(self.event_handler.app.store.current_vertex.identifier)
        for vertex in self.event_handler.app.store.current_subgraph_vertexes:
            self.event_handler.app.store.current_graph.delete_vertex(vertex.identifier)


class ButtonVertexContent(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"vertex content"}]
        self.info = ["> Select a vertex, type its content and press Enter"]

    def update_self(self):
        if self.event_handler.display_handler.typing_vertex_content \
                and len(self.event_handler.app.store.current_subgraph_vertexes) >= 1:
            self.content = [
                {'string': f"set vertex {self.event_handler.app.store.current_subgraph_vertexes[0].identifier} "
                           f"content: {self.event_handler.display_handler.typing_vertex_content_text}"}]
        else:
            self.content = [{'string': f"vertex content"}]

    def on_click_self(self):
        if not self.event_handler.display_handler.typing_vertex_content:
            self.event_handler.display_handler.typing_vertex_content = True
        else:
            if len(self.event_handler.app.store.current_subgraph_vertexes) == 1:
                self.event_handler.app.store.current_graph.set_vertex_content(identifier=self.event_handler.app.store.current_subgraph_vertexes[0].identifier,
                                                                              content=self.event_handler.display_handler.typing_vertex_content_text)
            self.event_handler.display_handler.typing_vertex_content = False
            self.event_handler.display_handler.typing_vertex_content_text = ""


class ButtonVertexFindByContent(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"vertex find by content"}]
        self.info = ["Its cool, u enter content and it finds vertex, color it and moves camera"]

    def update_self(self):
        if self.event_handler.display_handler.typing_vertex_content_find:
            self.content = [{'string': f"vertex find by content: {self.event_handler.display_handler.typing_vertex_content_find_text}"}]
        else:
            self.content = [{'string': f"vertex find by content"}]

    def on_click_self(self):
        if not self.event_handler.display_handler.typing_vertex_content_find:
            self.event_handler.display_handler.typing_vertex_content_find = True
        else:
            if self.event_handler.app.store.current_graph.vertexes is None:
                return
            for vertex in self.event_handler.app.store.current_graph.vertexes:
                if str(vertex.content) == str(self.event_handler.display_handler.typing_vertex_content_find_text):
                    vertex.color = (255, 0, 255)
                    self.event_handler.app.renderer.camera.position[0] = \
                        -(vertex.position[0]) + (self.event_handler.app.display.get_width() / 2) / self.event_handler.app.renderer.camera.scale
                    self.event_handler.app.renderer.camera.position[1] = \
                        -(vertex.position[1]) + (self.event_handler.app.display.get_height() / 2) / self.event_handler.app.renderer.camera.scale
                    break
            self.event_handler.display_handler.typing_vertex_content_find = False


class ButtonVertexRename(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"vertex rename"}]
        self.info = ["> Select one vertex, click here, type a name and press Enter"]

    def update_self(self):
        if self.event_handler.app.store.vertex_to_rename:
            self.content = [{'string': f"vertex renaming: {self.event_handler.display_handler.renaming_vertex_text}"}]
        else:
            self.content = [{'string': f"vertex rename"}]

    def on_click_self(self):
        if not self.event_handler.display_handler.renaming_vertex:
            if len(self.event_handler.app.store.current_subgraph_vertexes) == 1:
                self.event_handler.display_handler.renaming_vertex = True
                if self.event_handler.app.store.vertex_to_rename != self.event_handler.app.store.current_subgraph_vertexes[0]:
                    self.event_handler.display_handler.renaming_vertex_text = ""
                self.event_handler.app.store.vertex_to_rename = self.event_handler.app.store.current_subgraph_vertexes[0]
        else:
            self.event_handler.app.store.current_graph.rename_vertex(identifier=self.event_handler.app.store.vertex_to_rename.identifier,
                                                                     identifier_new=self.event_handler.display_handler.renaming_vertex_text)
            self.event_handler.display_handler.renaming_vertex = False
            self.event_handler.app.store.vertex_to_rename = None


class ButtonVertexResetColor(CustomButton):
    def __init__(self, event_handler):
        super().__init__(event_handler)
        self.content = [{'string': f"vertex reset color"}]
        self.info = ["> Just resets all selected vertexes color"]

    def on_click_self(self):
        if self.event_handler.app.store.current_graph is not None:
            for vertex in self.event_handler.app.store.current_subgraph_vertexes:
                vertex.color = None
