import datetime
import pickle
import queue
import shlex
import threading
from pathlib import Path

from Handler.Commands import *
from Handler.CustomButtonClass import *


class EventsHandler:
    def __init__(self, app):
        self.app = app
        # console
        self.console_commands = queue.SimpleQueue()
        self.console_event_thread = threading.Thread(target=self.read_console, daemon=True)
        self.section = "graph"
        self.commands_list = list()
        self.__init_commands__()
        # display
        self.fps = 60
        self.display_handler = self.DisplayHandler(self.app)
        self.buttons = list()
        self.__init_buttons__()

    def __init_commands__(self):
        self.render_command = CommandRender(self).run
        self.commands_list = [
            # ## common
            {"identifier": "render", "action": self.render_command},
            # ## graph
            {"identifier": "graph create", "action": CommandGraphCreate(self).run},
            {"identifier": "graph choose", "action": CommandGraphChoose(self).run},
            {"identifier": "graph delete", "action": CommandGraphDelete(self).run},
            {"identifier": "graph print in store", "action": CommandGraphPrintInStore(self).run},
            {"identifier": "graph print current", "action": CommandGraphPrintCurrent(self).run},
            {"identifier": "graph export gepp", "action": CommandGraphExportGepp(self).run},
            {"identifier": "graph export", "action": CommandGraphExportJson(self).run},
            {"identifier": "graph export json", "action": CommandGraphExportJson(self).run},
            {"identifier": "graph import", "action": CommandGraphImport(self).run},
            {"identifier": "graph rename", "action": CommandGraphRename(self).run},
            {"identifier": "graph reset color", "action": CommandGraphResetColor(self).run},
            {"identifier": "graph create erdos renyi", "action": CommandGraphCreateErdosRenyiModel(self).run},
            {"identifier": "graph colorize subgraphs", "action": CommandGraphColorizeSubgraphs(self).run},
            # ## vertex
            {"identifier": "vertex create", "action": CommandVertexCreate(self).run},
            {"identifier": "vertex delete", "action": CommandVertexDelete(self).run},
            {"identifier": "vertex paint", "action": CommandVertexPaint(self).run},
            {"identifier": "vertex content", "action": CommandVertexContent(self).run},
            {"identifier": "vertex rename", "action": CommandVertexRename(self).run},
            # ## edge
            {"identifier": "edge create", "action": CommandEdgeCreate(self).run},
            {"identifier": "edge delete", "action": CommandEdgeDelete(self).run},
            {"identifier": "edge paint", "action": CommandEdgePaint(self).run},
            {"identifier": "edge rename", "action": CommandEdgeRename(self).run},
            {"identifier": "edge set weight", "action": CommandEdgeSetWeight(self).run},
            {"identifier": "edge change oriented state", "action": CommandEdgeChangeOrientedState(self).run},

            # ## additional (event for lab)
            {"identifier": "incidence matrix", "action": CommandIncidenceMatrix(self).run},
            {"identifier": "find min path", "action": CommandFindMinPath(self).run},
            {"identifier": "graph check complete", "action": CommandGraphCheckComplete(self).run},
            {"identifier": "graph make complete", "action": CommandGraphMakeComplete(self).run},
            {"identifier": "graph make circle", "action": CommandGraphMakeCircle(self).run},
            {"identifier": "graph rename all vertexes", "action": CommandVertexRenameAll(self).run},
            {"identifier": "graph rename all edges", "action": CommandEdgeRenameAll(self).run},
            {"identifier": "graph vertexes rename all", "action": CommandVertexRenameAll(self).run},
            {"identifier": "graph edges rename all", "action": CommandEdgeRenameAll(self).run},
            {"identifier": "vertex find by content", "action": CommandVertexFindByContent(self).run},
        ]

        self.commands_list.sort(key=lambda command: len(command["identifier"]), reverse=True)

    def read_console(self):
        # ## Graph changes and drawing always run in the same thread.
        while True:
            try:
                self.console_commands.put(input())
            except (EOFError, OSError, RuntimeError):
                return

    def __init_buttons__(self):
        self.buttons = [
            {"type": "main info", "button": ButtonGraphInfo(self)},

            {"type": "GRAPH COMMANDS", "button": ButtonGraphCommands(self)},
            {"type": "graph create", "button": ButtonGraphCreate(self)},
            {"type": "graph create erdos-renyi", "button": ButtonGraphCreateErdosRenyiModel(self)},
            {"type": "graph colorize subgraphs", "button": ButtonGraphColorizeSubgraphs(self)},
            {"type": "graph export gepp", "button": ButtonGraphExportGepp(self)},
            {"type": "graph export json", "button": ButtonGraphExportJson(self)},
            {"type": "graph import", "button": ButtonGraphImport(self)},
            {"type": "graph find min path", "button": ButtonGraphFindMinPath(self)},
            {"type": "graph make circle", "button": ButtonGraphMakeCircle(self)},
            {"type": "graph make complete", "button": ButtonGraphMakeComplete(self)},
            {"type": "graph rename", "button": ButtonGraphRename(self)},
            {"type": "graph rename all edges", "button": ButtonGraphRenameAllEdges(self)},
            {"type": "graph rename all vertexes", "button": ButtonGraphRenameAllVertexes(self)},
            {"type": "graph reset color", "button": ButtonGraphResetColor(self)},

            {"type": "EDGE COMMANDS", "button": ButtonEdgeCommands(self)},
            {"type": "edge create", "button": ButtonEdgeCreate(self)},
            {"type": "edge change orientation side", "button": ButtonEdgeChangeOrientationSide(self)},
            {"type": "edge change status oriented", "button": ButtonEdgeChangeStatusOriented(self)},
            {"type": "edge delete", "button": ButtonEdgeDelete(self)},
            {"type": "edge rename", "button": ButtonEdgeRename(self)},
            {"type": "edge reset color", "button": ButtonEdgeResetColor(self)},
            {"type": "edge set weight", "button": ButtonEdgeSetWeight(self)},

            {"type": "VERTEX COMMANDS", "button": ButtonVertexCommands(self)},
            {"type": "vertex create", "button": ButtonVertexCreate(self)},
            {"type": "vertex delete", "button": ButtonVertexDelete(self)},
            {"type": "vertex content", "button": ButtonVertexContent(self)},
            {"type": "vertex find by content", "button": ButtonVertexFindByContent(self)},
            {"type": "vertex rename", "button": ButtonVertexRename(self)},
            {"type": "vertex reset color", "button": ButtonVertexResetColor(self)},

            {"type": "graph delete", "button": ButtonGraphDelete(self)},
        ]

    def update_buttons(self):
        graphs = self.app.store.graphs
        self.buttons[:] = [b for b in self.buttons if b["type"] != "graph choose"
                           or b["button"].graph in graphs]
        listed = {b["button"].graph for b in self.buttons if b["type"] == "graph choose"}
        for graph in graphs:
            if graph not in listed:
                self.buttons.append({"type": "graph choose", "button": ButtonGraphChoose(self, graph)})

        # ## One open section. Order related actions together without
        # changing their command ids, including the original console aliases.
        sections = ["GRAPH COMMANDS", "VERTEX COMMANDS", "EDGE COMMANDS"]
        graph_rows = ["graph create", "graph import", "graph export json", "graph export gepp",
                      "graph find min path", "graph colorize subgraphs", "graph create erdos-renyi",
                      "graph make circle", "graph make complete", "graph rename", "graph rename all edges",
                      "graph rename all vertexes", "graph reset color"]
        height = self.app.display.get_height()
        step = max(31, min(38, (height - 238) // 13))
        row = graph_row = 0
        for entry in self.buttons:
            name = entry["type"]
            button = entry["button"]
            button.kind = name
            button.visible = True
            if name == "graph choose":
                button.update()
                button.position[1] = 15 + graph_row * 35 + button.height_shift
                graph_row += 1
                continue
            button.width, button.height = 220, step - 2
            if name == "graph delete":
                button.visible = self.app.store.current_graph is not None
                button.position = [14, height - 48]
                button.height = 34
            elif name == "main info":
                button.position = [14, 14]
                button.height = 42
            elif name in sections:
                button.position = [14 + 74 * sections.index(name), 82]
                button.width, button.height = 72, 32
            elif name.split()[0] == self.section:
                index = graph_rows.index(name) if self.section == "graph" else row
                button.position = [14, 137 + index * step + (index >= 4) * 10 + (index >= 9) * 10]
                row += 1
            else:
                button.visible = False
            if button.visible:
                button.update()

    def button(self, name):
        return next(entry["button"] for entry in self.buttons if entry["type"] == name)

    class DisplayHandler:
        def __init__(self, app):
            self.app = app
            self.selection_subgraph = False
            self.selection_area = False
            self.display_full_screen = False
            self.display_sizes = (self.app.display.get_width(), self.app.display.get_height())
            # input text
            self.inputs = {
                "renaming_vertex": "vertex rename",
                "renaming_edge": "edge rename",
                "renaming_graph": "graph rename",
                "typing_graph_to_import": "graph import",
                "typing_vertex_content": "vertex content",
                "typing_edge_weight": "edge set weight",
                "typing_vertex_content_find": "vertex find by content",
                "typing_erdos_renyi_model_args": "graph create erdos-renyi"
            }
            self.renaming_vertex = False
            self.renaming_vertex_text = ""
            self.renaming_edge = False
            self.renaming_edge_text = ""
            self.renaming_graph = False
            self.renaming_graph_text = ""
            self.typing_graph_to_import = False
            self.typing_graph_to_import_text = ""
            self.typing_vertex_content = False
            self.typing_vertex_content_text = ""
            self.typing_edge_weight = False
            self.typing_edge_weight_text = ""
            self.typing_vertex_content_find = False
            self.typing_vertex_content_find_text = ""
            self.typing_erdos_renyi_model_args = False
            self.typing_erdos_renyi_model_args_text = ""
            #
            self.double_click_timer = 0
            self.double_click_pos = [0, 0]

        def run(self):
            self.reset_event_bools()
            self.keyboard_pressed(pygame.key.get_pressed())

            events = pygame.event.get()
            for event in events:
                if event.type == pygame.QUIT:
                    self.app.stop()
                # ## ### DISPLAY SIZES
                if event.type == pygame.VIDEORESIZE and not self.display_full_screen:
                    self.display_full_screen = False
                    self.display_sizes = (max(800, event.w), max(660, event.h))
                    if self.app.display.get_size() != self.display_sizes:
                        self.app.display = pygame.display.set_mode(self.display_sizes, pygame.RESIZABLE)
                    self.app.renderer.fit_graph()
                if event.type == pygame.KEYDOWN:
                    self.keyboard_down(event)

                # ## ### PRIMARY BUTTON
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.double_click_timer == 0 or self.double_click_timer > 0.25:
                        # first click
                        self.double_click_timer = 0.001
                        self.double_click_pos = pygame.mouse.get_pos()
                        self.right_mouse_down()
                    else:
                        # second click
                        if self.double_click_timer > 0.25 or pygame.mouse.get_pos() != self.double_click_pos:
                            self.right_mouse_down()
                        else:
                            self.right_mouse_double_click()
                        self.double_click_timer = 0
                if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.right_mouse_up()
                # ## ### SECONDARY BUTTON
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
                    self.left_mouse_down()
                if event.type == pygame.MOUSEBUTTONUP and event.button == 3:
                    self.left_mouse_up()
                # ## ### MOUSE WHEEL
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 4:
                    self.wheel_mouse_forward()
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 5:
                    self.wheel_mouse_backward()

            if any(event.type in (pygame.WINDOWEXPOSED, pygame.WINDOWRESTORED, pygame.VIDEORESIZE)
                   for event in events):
                self.app.renderer.invalidate()
            self.mouse_movement()
            if self.double_click_timer != 0:
                self.double_click_timer += self.app.clock.get_time() / 1000
            return bool(events) or self.selection_area or self.app.renderer.camera.move_state

        def reset_event_bools(self):
            self.selection_subgraph = False
            self.selection_area = False

        def keyboard_pressed(self, keys_pressed):
            if keys_pressed[pygame.K_LCTRL] or keys_pressed[pygame.K_RCTRL]:
                self.selection_subgraph = True
            if keys_pressed[pygame.K_LSHIFT] and not self.active_input():
                self.selection_area = True
                if not self.app.store.subgraph_area["started"]:
                    mouse_position = pygame.mouse.get_pos()
                    self.app.store.subgraph_area["x1"] = mouse_position[0]
                    self.app.store.subgraph_area["y1"] = mouse_position[1]
                    self.app.store.subgraph_area["started"] = True
                    for vertex in self.app.store.current_subgraph_vertexes:
                        vertex.active = False
                    self.app.store.current_subgraph_vertexes.clear()
                    for edge in self.app.store.current_subgraph_edges:
                        edge.active = False
                    self.app.store.current_subgraph_edges.clear()

        def active_input(self):
            return next((name for name in self.inputs if getattr(self, name)), None)

        def cancel_input(self):
            for name in self.inputs:
                setattr(self, name, False)
                setattr(self, name + "_text", "")
            self.app.store.vertex_to_rename = self.app.store.edge_to_rename = None

        def keyboard_down(self, event):
            store = self.app.store
            name = self.active_input()
            if name:
                field = name + "_text"
                value = getattr(self, field)
                if event.key == pygame.K_ESCAPE:
                    self.cancel_input()
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.app.events_handler.button(self.inputs[name]).click()
                    self.cancel_input()
                elif event.key == pygame.K_BACKSPACE:
                    setattr(self, field, value[:-1])
                elif event.unicode.isprintable():
                    setattr(self, field, value + event.unicode)
                return

            if event.key == pygame.K_ESCAPE:
                self.app.clear_path()
                store.clear_selection()
                self.app.renderer.message = ""
            if event.key == pygame.K_f:
                self.app.renderer.fit_graph()
            if event.key == pygame.K_w:
                self.app.renderer.show_weights = not self.app.renderer.show_weights
            if event.key == pygame.K_l:
                self.app.renderer.show_labels = not self.app.renderer.show_labels
            if event.key == pygame.K_p:
                self.app.events_handler.button("graph find min path").click()
            if event.key == pygame.K_i and len(store.current_subgraph_vertexes) == 1:
                self.app.events_handler.section = "vertex"
                self.app.events_handler.button("vertex rename").click()

            # ## ### DISPLAY SIZE
            if event.key == pygame.K_F11 or (event.key == pygame.K_ESCAPE and self.display_full_screen):
                if not self.display_full_screen and event.key == pygame.K_F11:
                    self.app.display = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                    self.display_full_screen = True
                else:
                    self.app.display = pygame.display.set_mode(self.display_sizes, pygame.RESIZABLE)
                    self.display_full_screen = False
                self.app.renderer.invalidate()
                self.app.renderer.fit_graph()
            # ## ### OTHER KEYS
            if self.app.store.current_graph is None:
                return
            if event.key == pygame.K_DELETE:
                self.app.events_handler.button("vertex delete").click()
                self.app.events_handler.button("edge delete").click()
                store.clear_selection()
            if event.key == pygame.K_n:
                self.app.events_handler.button("edge change status oriented").click()
            if event.key == pygame.K_o:
                self.app.events_handler.button("edge change orientation side").click()
            if event.key == pygame.K_e:
                self.app.events_handler.button("edge create").click()
            if event.key == pygame.K_PRINTSCREEN:
                folder = Path("screenshots")
                folder.mkdir(exist_ok=True)
                path = folder / f"graph_{datetime.datetime.now():%Y%m%d_%H%M%S_%f}.png"
                pygame.image.save(self.app.display, str(path))
                self.app.renderer.notify(f"Saved {path}")

        def right_mouse_down(self):

            mouse_position = list(pygame.mouse.get_pos())
            # ## check button
            self.app.store.current_button = self.app.renderer.check_buttons_intersection(mouse_position)
            if self.app.store.current_button is not None:
                entry = self.app.store.current_button
                name = entry["type"]
                if self.active_input() and self.inputs[self.active_input()] != name:
                    self.cancel_input()
                if self.app.store.current_graph is None and name not in (
                        "main info", "graph create", "graph create erdos-renyi", "graph import"
                ) and not name.endswith("COMMANDS"):
                    self.app.renderer.notify("Create or import a graph first")
                    return
                if name in ("edge set weight", "edge rename") and len(self.app.store.current_subgraph_edges) != 1:
                    self.app.renderer.notify("Select one edge first")
                    return
                if name in ("vertex content", "vertex rename") and len(self.app.store.current_subgraph_vertexes) != 1:
                    self.app.renderer.notify("Select one vertex first")
                    return
                entry["button"].active = True
                entry["button"].click()
                if name in ("vertex delete", "edge delete"):
                    self.app.store.clear_selection()
                return
            self.cancel_input()
            for rect, key in self.app.renderer.shortcuts:
                if rect.collidepoint(mouse_position):
                    self.keyboard_down(pygame.event.Event(pygame.KEYDOWN, key=key, unicode=""))
                    return
            if self.app.renderer.is_panel(mouse_position):
                return
            vertex = self.app.renderer.get_vertex_by_position(mouse_position)
            edge = self.app.renderer.get_edge_by_position(mouse_position) if not vertex else None
            if not self.selection_subgraph:
                self.app.store.clear_selection()
            self.app.store.current_vertex = vertex
            self.app.store.current_edge = edge
            if self.app.store.current_vertex is not None:
                # append current vertex in subgraph
                if self.app.store.current_vertex not in self.app.store.current_subgraph_vertexes:
                    self.app.store.current_subgraph_vertexes.append(self.app.store.current_vertex)
                self.app.store.current_vertex.active = True
                # set start shift for all vertexes in subgraph
                for vertex in self.app.store.current_subgraph_vertexes:
                    vertex.move_shift_start = mouse_position
            # check edge
            elif self.app.store.current_edge is not None:
                self.app.store.current_edge.active = True
                # append current vertex in subgraph
                if self.app.store.current_edge not in self.app.store.current_subgraph_edges:
                    self.app.store.current_subgraph_edges.append(self.app.store.current_edge)
            # ## if no vertex and edge check camera movement
            else:
                self.app.renderer.camera.move_state = True
                self.app.renderer.camera.move_shift_start = mouse_position
                self.app.store.reset_subgraph_area()

        def right_mouse_double_click(self):
            mouse_position = list(pygame.mouse.get_pos())
            if self.app.renderer.is_panel(mouse_position) or self.app.renderer.check_buttons_intersection(mouse_position):
                self.right_mouse_down()
                return
            if self.app.renderer.get_vertex_by_position(mouse_position) or self.app.renderer.get_edge_by_position(mouse_position):
                self.right_mouse_down()
                return
            # ## if it's empty space => create vertex
            if self.app.store.current_graph is not None:
                graph = self.app.store.current_graph
                new_vertex_name = graph.next_identifier("v", graph.vertexes)
                content = "content"
                position = [0, 0]
                position[0] = mouse_position[0] / self.app.renderer.camera.scale - self.app.renderer.camera.position[0]
                position[1] = mouse_position[1] / self.app.renderer.camera.scale - self.app.renderer.camera.position[1]
                self.app.store.current_graph.add_vertex(identifier=new_vertex_name, content=content, position=position)

        def right_mouse_up(self):
            # ## camera disable movement
            self.app.renderer.camera.move_state = False
            self.app.renderer.camera.reset_shift()
            # ## Retain selection for keyboard and menu actions.
            for vertex in self.app.store.current_subgraph_vertexes:
                vertex.reset_shift()
            if self.app.store.current_graph is not None:
                self.app.store.current_graph.calculate_graph_borders()
            # if self.app.store.current_edge is not None:
            #     self.app.store.current_edge.active = False

            self.app.store.current_vertex = None
            self.app.store.current_edge = None
            if self.app.store.current_button:
                self.app.store.current_button["button"].active = False
                self.app.store.current_button = None

        def left_mouse_down(self):
            # ## check vertex
            mouse_position = list(pygame.mouse.get_pos())
            # button
            self.app.store.current_button_info = self.app.renderer.check_buttons_intersection(position=mouse_position)
            if self.app.store.current_button_info is not None:
                self.app.store.current_button_info["button"].show_info = True
                return
            if self.app.renderer.is_panel(mouse_position):
                return
            # vertex
            self.app.store.current_vertex_info = self.app.renderer.get_vertex_by_position(position=mouse_position)
            if self.app.store.current_vertex_info is not None:
                self.app.store.current_vertex_info.show_info = True
                return
            # edge
            self.app.store.current_edge_info = self.app.renderer.get_edge_by_position(position=mouse_position)
            if self.app.store.current_edge_info is not None:
                self.app.store.current_edge_info.show_info = True
                position = self.app.store.current_edge_info.show_info_position
                position[0] = mouse_position[0] / self.app.renderer.camera.scale - \
                              self.app.renderer.camera.position[0]
                position[1] = mouse_position[1] / self.app.renderer.camera.scale - \
                              self.app.renderer.camera.position[1]
                return

        def left_mouse_up(self):
            if self.app.store.current_vertex_info is not None:
                self.app.store.current_vertex_info.show_info = False
            if self.app.store.current_edge_info is not None:
                self.app.store.current_edge_info.show_info = False
            if self.app.store.current_button_info is not None:
                self.app.store.current_button_info["button"].show_info = False

        def zoom(self, percent):
            camera = self.app.renderer.camera
            mouse_x, mouse_y = pygame.mouse.get_pos()
            old_scale = camera.scale
            camera.change_scale(percent)
            camera.position[0] += mouse_x * (1 / camera.scale - 1 / old_scale)
            camera.position[1] += mouse_y * (1 / camera.scale - 1 / old_scale)

        def wheel_mouse_forward(self):
            button = self.app.renderer.check_buttons_intersection(pygame.mouse.get_pos())
            if button is not None and button["type"] == "graph choose":
                min_height_of_choose_graph_button = 10000000
                for button in self.app.events_handler.buttons:
                    if button["type"] == "graph choose":
                        min_height_of_choose_graph_button = min(button["button"].position[1],
                                                                min_height_of_choose_graph_button)
                if min_height_of_choose_graph_button < 0:
                    for button in self.app.events_handler.buttons:
                        if button["type"] == "graph choose":
                            button["button"].height_shift += 35
            else:
                self.zoom(0.1)

        def wheel_mouse_backward(self):
            button = self.app.renderer.check_buttons_intersection(pygame.mouse.get_pos())
            if button is not None and button["type"] == "graph choose":
                max_height_of_choose_graph_button = 0
                for button in self.app.events_handler.buttons:
                    if button["type"] == "graph choose":
                        max_height_of_choose_graph_button = max(button["button"].position[1] + button["button"].height,
                                                                max_height_of_choose_graph_button)
                if max_height_of_choose_graph_button > self.app.display.get_height():
                    for button in self.app.events_handler.buttons:
                        if button["type"] == "graph choose":
                            button["button"].height_shift -= 35
            else:
                self.zoom(1 / 1.1 - 1)

        def mouse_movement(self):
            # ## ### RIGHT MOUSE BUTTON PRESSED AND MOVED
            # ## Move vertex if mouse change pos
            if self.app.store.current_vertex is not None:
                mouse_position = pygame.mouse.get_pos()
                for vertex in self.app.store.current_subgraph_vertexes:
                    vertex.move_shift_finish = mouse_position
                    vertex.recalculate_position(1 / self.app.renderer.camera.scale)
                    vertex.move_shift_start = vertex.move_shift_finish

            # ## Move camera if mouse change pos
            if self.app.renderer.camera.move_state is True:
                mouse_position = pygame.mouse.get_pos()
                self.app.renderer.camera.move_shift_finish = mouse_position
                self.app.renderer.camera.recalculate_position()
                self.app.renderer.camera.move_shift_start = self.app.renderer.camera.move_shift_finish
                self.selection_area = False

            if self.selection_area:
                mouse_position = list(pygame.mouse.get_pos())
                self.app.store.subgraph_area["x2"] = mouse_position[0]
                self.app.store.subgraph_area["y2"] = mouse_position[1]
                # ## vertexes
                for vertex in self.app.store.current_subgraph_vertexes:
                    vertex.active = False
                self.app.store.current_subgraph_vertexes = self.app.renderer.get_vertexes_by_area(
                    self.app.store.subgraph_area)

                for vertex in self.app.store.current_subgraph_vertexes:
                    vertex.active = True
                # ## edges
                for edge in self.app.store.current_subgraph_edges:
                    edge.active = False
                self.app.store.current_subgraph_edges = self.app.renderer.get_edges_by_area(
                    self.app.store.subgraph_area)
                for edge in self.app.store.current_subgraph_edges:
                    edge.active = True
            else:
                self.app.store.reset_subgraph_area()

    def check_events(self):
        self.console_event_thread.start()
        delete_button = self.button("graph delete")
        while True:
            redraw = not self.console_commands.empty()
            try:
                if redraw:
                    self.command(self.console_commands.get())
                redraw = self.display_handler.run() or redraw
            except (ValueError, TypeError, KeyError, IndexError, OSError, pickle.UnpicklingError, EOFError) as ex:
                self.app.renderer.notify(str(ex))
                redraw = True
            # ## No raster work while idle. Expiring feedback still gets one frame.
            now = pygame.time.get_ticks()
            if self.app.renderer.message and now >= self.app.renderer.message_until:
                self.app.renderer.message = ""
                redraw = True
            if redraw or delete_button.pending and now >= delete_button.deadline:
                self.app.draw()
            self.app.clock.tick(self.fps)

    def command(self, command_get):
        try:
            words = shlex.split(command_get)
            if not words:
                return
            if words == ["quit"]:
                self.app.stop()
            for command in self.commands_list:
                prefix = command["identifier"].split()
                if words[:len(prefix)] == prefix:
                    args = words[len(prefix):]
                    if args and prefix == ["render"]:
                        raise ValueError("render takes no arguments")
                    if self.app.store.current_graph is None and prefix[0] in ("vertex", "edge"):
                        raise ValueError("No graph selected")
                    command["action"](args)
                    return
            raise ValueError("Unknown command")
        except IndexError:
            self.app.renderer.notify("Missing arguments, see README.md")
        except (ValueError, TypeError, KeyError, OSError, pickle.UnpicklingError, EOFError) as ex:
            self.app.renderer.notify(str(ex))
