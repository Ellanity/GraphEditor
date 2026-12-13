from pathlib import Path
from Renderer.ThemeClass import *
import pygame


@lru_cache(maxsize=512)
def node_icon(radius, fill, stroke, selected, active):
    size = 2 * radius + 14
    canvas = pygame.Surface((size, size), pygame.SRCALPHA)
    center = (size // 2, size // 2)
    if selected or active:
        pygame.draw.circle(canvas, (*stroke, 44), center, radius + 6)
    if selected and active:
        pygame.draw.circle(canvas, active, center, radius + 5, 2)
    pygame.draw.circle(canvas, fill, center, radius)
    pygame.draw.circle(canvas, stroke, center, radius, 2)
    if selected or active:
        pygame.draw.circle(canvas, stroke, center, max(2, radius - 4))
    return canvas


class GraphRenderer:
    def __init__(self, display=None, graph=None):
        self.display = display
        self.setting = self.Settings()
        self.camera = self.Camera()
        self.graph = graph
        self.vertex_show_info = None
        self.edge_show_info = None
        self.button_show_info = None
        self.selected_area = {"x1": 0, "y1": 0, "x2": 0, "y2": 0}
        # ## theme
        self.light_theme = BlueLightTheme()
        self.dark_theme = OrangeDarkTheme()
        self.theme = self.dark_theme
        # ## buttons
        self.buttons = list()
        self.route = None
        self.route_text = ""
        self.route_edges = set()
        self.route_vertexes = set()
        self.show_weights = False
        self.message = ""
        self.message_until = 0
        self.shortcuts = []
        self.show_labels = True
        self._frame = None
        self._paper = None
        self._paper_key = None
        self._links = None
        self._link_key = None
        self._previous_positions = {}
        self._moving = set()

    def invalidate(self):
        self._frame = self._link_key = None

    def is_panel(self, position):
        x, y = position
        return x < 248 or y < 58 or y > self.display.get_height() - 112

    def notify(self, text):
        self.message = text
        self.message_until = pygame.time.get_ticks() + 3200
        print(text)

    def set_route(self, route=None, text=""):
        self.route = route
        self.route_text = text
        self.route_edges = set(route.edges) if route else set()
        self.route_vertexes = set(route.vertexes) if route else set()

    def fit_graph(self):
        if not self.graph or not self.graph.vertexes:
            self.camera.position = [0, 0]
            self.camera.scale = 1
            return
        self.graph.calculate_graph_borders()
        x1, x2, y1, y2 = self.graph.borders
        width, height = self.display.get_size()
        left, right = 326, max(356, width - 77)
        top, bottom = 121, max(150, height - 178)
        self.camera.scale = min(1.5, (right - left) / max(1, x2 - x1),
                                (bottom - top) / max(1, y2 - y1))
        self.camera.position = [(left + right) / (2 * self.camera.scale) - (x1 + x2) / 2,
                                (top + bottom) / (2 * self.camera.scale) - (y1 + y2) / 2]

    def screen_position(self, vertex):
        return (pygame.Vector2(vertex.position) + self.camera.position) * self.camera.scale

    def set_graph(self, graph):
        if self.graph is not graph:
            self.invalidate()
            self._previous_positions = {}
            self.graph = graph
            self.vertex_show_info = self.edge_show_info = None
            self.selected_area = {}
            self.show_weights = bool(graph and len(graph.edges) <= 25)
            self.fit_graph()
        camera_borders = [0, 0, 0, 0]
        if graph is not None and len(graph.borders) >= 4:
            camera_borders[0] = graph.borders[0] - (self.display.get_width() / self.camera.scale)
            camera_borders[1] = graph.borders[1]
            camera_borders[2] = graph.borders[2] - (self.display.get_height() / self.camera.scale)
            camera_borders[3] = graph.borders[3]
        self.camera.set_borders([-border for border in camera_borders])

    def set_display(self, display):
        if self.display is not display:
            self.invalidate()
            self.display = display

    def set_buttons(self, buttons):
        self.buttons = buttons

    def set_selected_area(self, sizes):
        self.selected_area = sizes

    def change_theme(self):
        if type(self.theme) == OrangeDarkTheme:
            self.theme = self.light_theme
        else:
            self.theme = self.dark_theme

        self.invalidate()

    def get_vertexes_by_area(self, area):
        if self.graph is None:
            return []
        min_x = - self.camera.position[0] + (min(area["x1"], area["x2"]) / self.camera.scale)
        max_x = - self.camera.position[0] + (max(area["x1"], area["x2"]) / self.camera.scale)

        min_y = - self.camera.position[1] + (min(area["y1"], area["y2"]) / self.camera.scale)
        max_y = - self.camera.position[1] + (max(area["y1"], area["y2"]) / self.camera.scale)
        vertexes_to_return = []
        for vertex in self.graph.vertexes:
            if min_x < vertex.position[0] < max_x and min_y < vertex.position[1] < max_y:
                vertexes_to_return.append(vertex)

        return vertexes_to_return

    def get_vertex_by_position(self, position):
        if self.graph is None:
            return None
        for vertex in self.graph.vertexes:
            vertex_position_to_draw = [0, 0]
            vertex_position_to_draw[0] = (vertex.position[0] + self.camera.position[0]) * self.camera.scale
            vertex_position_to_draw[1] = (vertex.position[1] + self.camera.position[1]) * self.camera.scale

            # ## (x-a)^2 + (y-b)^2 <= R^2
            xa2 = ((position[0] - vertex_position_to_draw[0]) ** 2)
            yb2 = ((position[1] - vertex_position_to_draw[1]) ** 2)
            r2 = (self.setting.vertexes_radius ** 2)
            if xa2 + yb2 < r2:
                return vertex
        return None

    def get_edges_by_area(self, area):
        if self.graph is None:
            return []
        rectangle = pygame.Rect(area["x1"], area["y1"], area["x2"] - area["x1"], area["y2"] - area["y1"])
        rectangle.normalize()
        positions = {v.identifier: self.screen_position(v) for v in self.graph.vertexes}
        return [edge for edge in self.graph.edges if rectangle.clipline(
            positions[edge.vertex_identifier_first], positions[edge.vertex_identifier_second])]

    def get_edge_by_position(self, position):
        if self.graph is None:
            return None
        point = pygame.Vector2(position)
        positions = {v.identifier: self.screen_position(v) for v in self.graph.vertexes}
        for edge in self.graph.edges:
            first = positions[edge.vertex_identifier_first]
            second = positions[edge.vertex_identifier_second]
            if edge.vertex_identifier_first == edge.vertex_identifier_second:
                radius = self.setting.loop_edge_radius * self.camera.scale
                distance = abs(point.distance_to(first - (0, radius)) - radius)
            else:
                line = second - first
                if not line.length_squared():
                    continue
                fraction = max(0, min(1, (point - first).dot(line) / line.length_squared()))
                distance = point.distance_to(first + line * fraction)
            if distance <= 5:
                return edge
        return None

    def check_buttons_intersection(self, position):
        for button in self.buttons:
            if button["button"].visible and button["button"].check_intersection(position):
                return button
        return None

    # ## MAIN
    class Camera:
        def __init__(self):
            self.move_shift_start = [0, 0]
            self.move_shift_finish = [0, 0]

            self.position = [0, 0]
            self.move_state = False

            self.scale = 1
            self.borders = [0, 0, 0, 0]

        def set_borders(self, borders):
            self.borders = borders

        def change_scale(self, percent):
            self.scale = min(3, max(0.005, self.scale * (1 + percent)))

        def reset_shift(self):
            self.move_shift_start = [0, 0]
            self.move_shift_finish = [0, 0]

        def set_shift(self, shift_start, shift_finish):
            self.move_shift_start = shift_start
            self.move_shift_finish = shift_finish

        def recalculate_position(self):
            shift_x = (self.move_shift_finish[0] - self.move_shift_start[0]) / self.scale
            shift_y = (self.move_shift_finish[1] - self.move_shift_start[1]) / self.scale
            self.position[0] += shift_x
            self.position[1] += shift_y

            # ## graph borders with
            # X
            if self.position[0] > self.borders[0]:
                self.position[0] = self.borders[0]
            elif self.position[0] < self.borders[1]:
                self.position[0] = self.borders[1]
            # Y
            if self.position[1] > self.borders[2]:
                self.position[1] = self.borders[2]
            elif self.position[1] < self.borders[3]:
                self.position[1] = self.borders[3]

    # settings are not available yet
    class Settings:
        def __init__(self):
            self.background_start_pos_x = 0
            self.background_start_pos_y = 0
            self.background_width = 500
            self.background_height = 500
            #
            self.edges_width = 8
            self.loop_edge_radius = 25
            self.vertexes_radius = 8
            self.graph_scale = 1
            self.arrow_size = 13
            #
            self.info_padding = 5
            self.info_margin_vertical = 3
            self.info_margin_horizontal = 6
            self.info_main_size = 18
            self.info_additional_size = 18
            #
            self.text_size = 18

    def render_background(self):
        # ## The dot grid is stationary. Only rebuild on resize or theme change.
        key = (self.display.get_size(), self.theme)
        if self._paper_key != key:
            self._paper = pygame.Surface(self.display.get_size()).convert()
            self._paper.fill(self.theme.BG_COLOR)
            for x in range(264, self._paper.get_width(), 24):
                for y in range(72, self._paper.get_height(), 24):
                    pygame.draw.circle(self._paper, self.theme.GRID_COLOR, (x, y), 1)
            self._paper_key = key
        self.display.blit(self._paper, (0, 0))

    def draw_edge(self, canvas, edge, positions, color, selected=False):
        a = positions[edge.vertex_identifier_first]
        b = positions[edge.vertex_identifier_second]
        if edge.vertex_identifier_first == edge.vertex_identifier_second:
            radius = self.setting.loop_edge_radius * self.camera.scale
            pygame.draw.circle(canvas, color, a - (0, radius), radius, 2)
            return
        if a == b:
            return
        if selected:
            pygame.draw.line(canvas, color, a, b, 4)
        else:
            pygame.draw.aaline(canvas, color, a, b)
        if edge.oriented:
            direction = (b - a).normalize()
            tip = b - direction * self.setting.vertexes_radius
            base = tip - direction * self.setting.arrow_size
            side = direction.rotate(90) * self.setting.arrow_size / 2
            pygame.draw.polygon(canvas, color, (tip, base + side, base - side))

    def render_edges(self, positions, edge_data):
        self.edge_show_info = None
        if not self.graph:
            self.render_background()
            return

        # ## Keep one layer of ordinary lines. On a drag only the edges
        # touching moved vertices need new geometry. The route stays on top.
        moved = {name for name, pos in positions.items() if self._previous_positions.get(name) != pos}
        self._previous_positions = positions
        if moved:
            self._moving = moved if len(moved) <= min(16, len(positions) // 2) else set()
        moving = self._moving
        fixed = [(name, pos) for name, pos in positions.items() if name not in moving]
        key = (self.display.get_size(), self.theme, self.camera.scale, edge_data, fixed)
        if self._link_key != key:
            self.render_background()
            self._dynamic_edges = []
            for edge in self.graph.edges:
                if edge.vertex_identifier_first in moving or edge.vertex_identifier_second in moving:
                    self._dynamic_edges.append(edge)
                else:
                    self.draw_edge(self.display, edge, positions, edge.color or self.theme.EDGE_COLOR)
            self._links = self.display.copy()
            self._link_key = key
        else:
            self.display.blit(self._links, (0, 0))

        for edge in self._dynamic_edges:
            self.draw_edge(self.display, edge, positions, edge.color or self.theme.EDGE_COLOR)

        weights = []
        for edge in self.graph.edges:
            if edge.show_info:
                self.edge_show_info = edge
            selected = edge.identifier in self.route_edges
            if selected or edge.active:
                color = self.theme.ROUTE_COLOR if selected else self.theme.EDGE_COLOR_ACTIVE
                self.draw_edge(self.display, edge, positions, color, True)
            if self.show_weights or selected:
                a = positions[edge.vertex_identifier_first]
                b = positions[edge.vertex_identifier_second]
                middle = (a + b) / 2
                if edge.vertex_identifier_first == edge.vertex_identifier_second:
                    middle.y -= self.setting.loop_edge_radius * self.camera.scale * 2
                weights.append((middle, edge.weight, selected, edge.active))

        for center, weight, selected, active in sorted(weights, key=lambda item: item[2]):
            color = self.theme.ROUTE_COLOR if selected else self.theme.BUTTON_COLOR_TEXT
            label = caption(self.theme.FONT, 15, str(weight), color)
            rect = label.get_rect(center=center)
            box = rect.inflate(16, 8)
            pygame.draw.rect(self.display, self.theme.PANEL, box, border_radius=7)
            border = color if selected else self.theme.EDGE_COLOR
            if active:
                border = self.theme.EDGE_COLOR_ACTIVE
            pygame.draw.rect(self.display, border, box, 2 if active else 1, border_radius=7)
            self.display.blit(label, rect)

    def render_vertexes(self, positions):
        self.vertex_show_info = None
        if not self.graph:
            return
        width, height = self.display.get_size()
        center_y = (height - 57) / 2
        theme = self.theme
        blits = []
        radius = self.setting.vertexes_radius
        for v in self.graph.vertexes:
            if v.show_info:
                self.vertex_show_info = v
            x, y = positions[v.identifier]
            if x < -24 or x > width + 24 or y < -24 or y > height + 24:
                continue
            selected = v.identifier in self.route_vertexes
            stroke = v.color or theme.CIRCLE_COLOR
            if selected:
                stroke = theme.ROUTE_COLOR
            elif v.active:
                stroke = theme.CIRCLE_COLOR_ACTIVE
            icon = node_icon(radius, theme.AREA_COLOR, stroke, selected,
                             theme.CIRCLE_COLOR_ACTIVE if v.active else None)
            blits.append((icon, (x - radius - 7, y - radius - 7)))
            if not self.show_labels and not selected and not v.active:
                continue
            label = caption(theme.STRONG, 16, v.identifier, stroke)
            label_x = x - label.get_width() / 2
            label_y = y + 15 if y >= center_y else y - 15 - label.get_height()
            if abs(y - center_y) < 12:
                label_x = x + 19 if x > (width + 248) / 2 else x - label.get_width() - 19
                label_y = y - label.get_height() / 2
            if label_x + label.get_width() > width - 6 or label_x < 254:
                label_x = x - label.get_width() / 2
                label_y = y + 15
            if label_y < 58 or label_y + label.get_height() > height - 104:
                label_y = y - 15 - label.get_height() if y > center_y else y + 15
            blits.append((label, (label_x, label_y)))
        self.display.blits(blits, doreturn=False)

    def render_selected_area(self):
        if self.selected_area.get("started"):
            width = abs(self.selected_area["x1"] - self.selected_area["x2"])
            height = abs(self.selected_area["y1"] - self.selected_area["y2"])
            position_x = self.selected_area["x1"] if self.selected_area["x1"] < self.selected_area["x2"] else self.selected_area["x2"]
            position_y = self.selected_area["y1"] if self.selected_area["y1"] < self.selected_area["y2"] else self.selected_area["y2"]

            rect_surface = pygame.Surface((width, height), pygame.SRCALPHA)
            color = list(self.theme.GRID_COLOR)
            color.append(96)
            rect_surface.fill(tuple(color))
            pygame.draw.rect(self.display, self.theme.BUTTON_COLOR_TEXT, (position_x, position_y, width, height), 1)
            self.display.blit(rect_surface, (position_x, position_y))

    def render_info(self):
        # ## ### VERTEX INFO
        if self.vertex_show_info is not None:
            vertex = self.vertex_show_info
            vertex_position_to_draw = [0, 0]
            vertex_position_to_draw[0] = (vertex.position[0] + self.camera.position[0]) * self.camera.scale
            vertex_position_to_draw[1] = (vertex.position[1] + self.camera.position[1]) * self.camera.scale
            font = get_font(self.theme.FONT, int(self.setting.vertexes_radius * 1.5))
            texts_to_draw = list()
            vertex_degree = 0
            for edge in self.graph.edges:
                if edge.vertex_identifier_first == vertex.identifier or \
                        edge.vertex_identifier_second == vertex.identifier:
                    if edge.oriented:
                        text = f"({edge.vertex_identifier_first})-" \
                               f"-[{edge.identifier}]->({edge.vertex_identifier_second})"
                    else:
                        text = f"({edge.vertex_identifier_first})-" \
                               f"-[{edge.identifier}]--({edge.vertex_identifier_second})"

                    texts_to_draw.append(font.render(text, True, self.theme.BUTTON_COLOR_TEXT))
                    vertex_degree += 1 if edge.vertex_identifier_first != edge.vertex_identifier_second else 2
            # degree
            texts_to_draw.insert(0, font.render(f"degree: {vertex_degree}", True, self.theme.BUTTON_COLOR_TEXT))
            # content
            texts_to_draw.insert(0, font.render(f"content: {vertex.content}", True, self.theme.BUTTON_COLOR_TEXT))
            # vertex
            texts_to_draw.insert(0, font.render(f"y:{str(vertex.position[1])}", True, self.theme.BUTTON_COLOR_TEXT))
            texts_to_draw.insert(0, font.render(f"x:{str(vertex.position[0])}", True, self.theme.BUTTON_COLOR_TEXT))
            texts_to_draw.insert(0, font.render(f"vertex: {vertex.identifier}", True, self.theme.BUTTON_COLOR_TEXT))

            # ## draw bg
            # calculate sizes
            max_width_of_text = 0
            for text in texts_to_draw:
                if text.get_width() >= max_width_of_text:
                    max_width_of_text = text.get_width()
            sum_height_of_text = 0
            for text in texts_to_draw:
                sum_height_of_text += text.get_height()

            # ## VERTEX CONTENT AS IMG
            try:
                image = Path(vertex.content)
                if image.parts[:1] != ("img",) or image.resolve().parent != Path("img").resolve():
                    raise ValueError("Local image expected")
                img = pygame.image.load(str(image))
                img_width = img.get_width()
                img_height = img.get_height()
                img = pygame.transform.scale(img, (max_width_of_text, img_height * (max_width_of_text / img_width)))
                texts_to_draw.insert(1, img)
                sum_height_of_text += img.get_height()
            except Exception as _:
                pass

            bg_width = max_width_of_text + self.setting.info_margin_horizontal * 2
            bg_height = sum_height_of_text + self.setting.info_margin_vertical * 2 * (len(texts_to_draw) + 1)
            # calculate position
            position_x = vertex_position_to_draw[0] + self.setting.vertexes_radius
            position_y = vertex_position_to_draw[1] + self.setting.vertexes_radius
            if position_x + bg_width > self.display.get_width():
                position_x -= (self.setting.vertexes_radius * 2 + bg_width)
            if position_y + bg_height > self.display.get_height():
                position_y -= (self.setting.vertexes_radius * 2 + bg_height)
            # draw bg
            bg_rectangle = (position_x, position_y, bg_width, bg_height)
            pygame.draw.rect(self.display, self.theme.BUTTON_COLOR_AREA, bg_rectangle)
            pygame.draw.rect(self.display, self.theme.BUTTON_COLOR_TEXT, bg_rectangle, 1)

            # draw text
            for text in texts_to_draw:
                text_x = position_x + self.setting.info_margin_horizontal
                text_y = position_y + self.setting.info_margin_vertical
                for text_ in texts_to_draw:
                    text_y += self.setting.info_margin_vertical
                    if text_ != text:
                        text_y += text_.get_height() + self.setting.info_margin_vertical
                    else:
                        break
                self.display.blit(text, (text_x, text_y))

        # ## ### EDGE INFO
        if self.edge_show_info is not None:
            edge = self.edge_show_info

            vertex_first = self.graph.get_vertex_by_identifier(edge.vertex_identifier_first)
            vertex_second = self.graph.get_vertex_by_identifier(edge.vertex_identifier_second)
            font = get_font(self.theme.FONT, int(self.setting.vertexes_radius * 1.5))

            vertex_first_position_to_draw = [0, 0]
            vertex_first_position_to_draw[0] = (vertex_first.position[0] + self.camera.position[0]) * self.camera.scale
            vertex_first_position_to_draw[1] = (vertex_first.position[1] + self.camera.position[1]) * self.camera.scale
            vertex_second_position_to_draw = [0, 0]
            vertex_second_position_to_draw[0] = (vertex_second.position[0] + self.camera.position[0]) * self.camera.scale
            vertex_second_position_to_draw[1] = (vertex_second.position[1] + self.camera.position[1]) * self.camera.scale

            T1 = vertex_first_position_to_draw
            T2 = vertex_second_position_to_draw
            T3 = [0, 0]

            dist_x_between_T1_T2 = (abs(T1[0] - T2[0]))
            dist_y_between_T1_T2 = (abs(T1[1] - T2[1]))

            T3[0] = T1[0] - dist_x_between_T1_T2 / 2 \
                if vertex_first_position_to_draw[0] > vertex_second_position_to_draw[0] \
                else T1[0] + dist_x_between_T1_T2 / 2
            T3[1] = T1[1] + dist_y_between_T1_T2 / 2 \
                if vertex_first_position_to_draw[1] < vertex_second_position_to_draw[1] \
                else T1[1] - dist_y_between_T1_T2 / 2

            texts_to_draw = list()
            # vertex - edge - vertex
            if edge.oriented:
                text = f"({edge.vertex_identifier_first})-" \
                       f"-[{edge.identifier}]->({edge.vertex_identifier_second})"
            else:
                text = f"({edge.vertex_identifier_first})-" \
                       f"-[{edge.identifier}]--({edge.vertex_identifier_second})"

            texts_to_draw.append(font.render(text, True, self.theme.BUTTON_COLOR_TEXT))
            # edge
            texts_to_draw.insert(0, font.render(f"edge: {edge.identifier}", True, self.theme.BUTTON_COLOR_TEXT))
            texts_to_draw.append(font.render(f"weight: {edge.weight}", True, self.theme.BUTTON_COLOR_TEXT))
            texts_to_draw.append(font.render(f"oriented: {edge.oriented}", True, self.theme.BUTTON_COLOR_TEXT))

            # ## draw bg
            # calculate sizes
            max_width_of_text = 0
            for text in texts_to_draw:
                if text.get_width() >= max_width_of_text:
                    max_width_of_text = text.get_width()
            sum_height_of_text = 0
            for text in texts_to_draw:
                sum_height_of_text += text.get_height()

            bg_width = max_width_of_text + self.setting.info_margin_horizontal * 2
            bg_height = sum_height_of_text + self.setting.info_margin_vertical * 2 * (len(texts_to_draw) + 1)
            # calculate position
            position_x = (edge.show_info_position[0] + self.camera.position[0]) * self.camera.scale
            position_y = (edge.show_info_position[1] + self.camera.position[1]) * self.camera.scale
            if position_x + bg_width > self.display.get_width():
                position_x -= (self.setting.vertexes_radius * 2 + bg_width)
            if position_y + bg_height > self.display.get_height():
                position_y -= (self.setting.vertexes_radius * 2 + bg_height)
            # draw bg
            bg_rectangle = (position_x, position_y, bg_width, bg_height)
            pygame.draw.rect(self.display, self.theme.BUTTON_COLOR_AREA, bg_rectangle)
            pygame.draw.rect(self.display, self.theme.BUTTON_COLOR_TEXT, bg_rectangle, 1)
            # draw text
            for text in texts_to_draw:
                text_x = position_x + self.setting.info_margin_horizontal
                text_y = position_y + self.setting.info_margin_vertical
                for text_ in texts_to_draw:
                    text_y += self.setting.info_margin_vertical
                    if text_ != text:
                        text_y += text_.get_height() + self.setting.info_margin_vertical
                    else:
                        break
                self.display.blit(text, (text_x, text_y))

    def render_buttons(self):
        self.button_show_info = None
        for button in self.buttons:
            if not button["button"].visible:
                continue
            if button["button"].show_info:
                self.button_show_info = button
            button["button"].render()

        if self.button_show_info:
            font = get_font(self.theme.FONT, int(self.setting.vertexes_radius * 1.5))
            lines = self.button_show_info['button'].info
            if len(lines) <= 0:
                return

            texts_to_draw = []
            for line in lines:
                texts_to_draw.append(font.render(f"{line}", True, self.theme.BUTTON_COLOR_TEXT))

            max_width_of_text = 0
            for text in texts_to_draw:
                if text.get_width() >= max_width_of_text:
                    max_width_of_text = text.get_width()
            sum_height_of_text = 0
            for text in texts_to_draw:
                sum_height_of_text += text.get_height()

            bg_width = max_width_of_text + self.setting.info_margin_horizontal * 2
            bg_height = sum_height_of_text + self.setting.info_margin_vertical * 2 * (len(texts_to_draw) + 1)
            # calculate position
            position_x = self.button_show_info["button"].position[0] + self.button_show_info["button"].width - 20
            position_y = self.button_show_info["button"].position[1] + self.button_show_info["button"].height / 2
            if position_x + bg_width > self.display.get_width():
                position_x -= bg_width + self.button_show_info["button"].width
            if position_y + bg_height > self.display.get_height():
                position_y -= bg_height
            # draw bg
            bg_rectangle = (position_x, position_y, bg_width, bg_height)
            pygame.draw.rect(self.display, self.theme.BUTTON_COLOR_AREA, bg_rectangle)
            pygame.draw.rect(self.display, self.theme.BUTTON_COLOR_TEXT, bg_rectangle, 1)

            # draw text
            for text in texts_to_draw:
                text_x = position_x + self.setting.info_margin_horizontal
                text_y = position_y + self.setting.info_margin_vertical
                for text_ in texts_to_draw:
                    text_y += self.setting.info_margin_vertical
                    if text_ != text:
                        text_y += text_.get_height() + self.setting.info_margin_vertical
                    else:
                        break
                self.display.blit(text, (text_x, text_y))

    def render_workspace(self):
        width, height = self.display.get_size()
        theme = self.theme
        display = self.display
        pygame.draw.rect(display, theme.PANEL, (0, 0, 248, height))
        pygame.draw.line(display, theme.LINE, (247, 0), (247, height))
        pygame.draw.line(display, theme.LINE, (14, 68), (233, 68))
        pygame.draw.line(display, theme.LINE, (14, height - 60), (233, height - 60))
        pygame.draw.rect(display, theme.BG_COLOR, (13, 81, 222, 34), border_radius=8)
        pygame.draw.rect(display, theme.BG_COLOR, (248, 0, width - 248, 58))
        pygame.draw.line(display, theme.LINE, (248, 57), (width, 57))
        vertices = len(self.graph.vertexes) if self.graph else 0
        edges = len(self.graph.edges) if self.graph else 0
        x = 273
        for value, title in ((vertices, "vertices"), (edges, "edges"), (f"{self.camera.scale:.0%}", "zoom")):
            number = caption(theme.STRONG, 16, str(value), theme.BUTTON_COLOR_TEXT)
            label = caption(theme.UI, 15, title, theme.MUTED)
            if x + number.get_width() + label.get_width() > width - 170:
                break
            display.blit(number, number.get_rect(midleft=(x, 29)))
            x += number.get_width() + 6
            display.blit(label, label.get_rect(midleft=(x, 29)))
            x += label.get_width() + 26

    def render_result(self):
        width, height = self.display.get_size()
        theme = self.theme
        display = self.display
        area = pygame.Rect(266, height - 111, width - 284, 94)
        pygame.draw.rect(display, theme.SHADOW, area.move(0, 3), border_radius=15)
        pygame.draw.rect(display, theme.PANEL, area, border_radius=15)
        pygame.draw.rect(display, theme.LINE, area, 1, border_radius=15)
        left = area.x + 18
        center = area.y + 25
        color = theme.BUTTON_COLOR_TEXT
        if self.message and pygame.time.get_ticks() < self.message_until:
            title = self.message
        elif self.route:
            cost = caption(theme.STRONG, 18, f"Cost  {self.route.weight}", theme.ROUTE_COLOR)
            display.blit(cost, cost.get_rect(midleft=(left, center)))
            left += cost.get_width() + 19
            pygame.draw.line(display, theme.LINE, (left, center - 9), (left, center + 9))
            left += 19
            title = "  →  ".join(self.route.vertexes)
        elif self.route_text:
            title = self.route_text
        else:
            title = "Ctrl + click two vertices to compare a route"
        title = fitted_text(theme.STRONG, 17, title, area.right - 16 - left)
        label = caption(theme.STRONG, 17, title, color)
        display.blit(label, label.get_rect(midleft=(left, center)))
        self.shortcuts.clear()
        x = area.x + 13
        compact = width < 920
        for key, name, action, on in ((pygame.K_p, "P", "Path", bool(self.route)),
                                      (pygame.K_f, "F", "Fit", False),
                                      (pygame.K_w, "W", "Weights", self.show_weights),
                                      (pygame.K_l, "L", "Labels", self.show_labels),
                                      (pygame.K_ESCAPE, "Esc", "Clear", False)):
            name_image = caption(theme.FONT, 14, name, theme.ACCENT if on else theme.MUTED)
            action_image = caption(theme.UI, 14, action, theme.BUTTON_COLOR_TEXT)
            key_width = max(20, name_image.get_width() + 8)
            rect = pygame.Rect(x, area.y + 49, key_width + action_image.get_width() + 14, 32)
            self.shortcuts.append((rect, key))
            if rect.collidepoint(pygame.mouse.get_pos()):
                pygame.draw.rect(display, theme.BUTTON_COLOR_AREA, rect, border_radius=6)
            key_area = pygame.Rect(x + 4, rect.y + 6, key_width, 20)
            pygame.draw.rect(display, theme.TINT if on else theme.BUTTON_COLOR_AREA, key_area, border_radius=5)
            display.blit(name_image, name_image.get_rect(center=key_area.center))
            display.blit(action_image, action_image.get_rect(midleft=(key_area.right + 6, rect.centery)))
            x = rect.right + (3 if compact else 16)

    def render(self):
        if self.display is None:
            raise ValueError("No display in graph renderer")
        graph = self.graph
        vertices = graph.vertexes if graph else ()
        edges = graph.edges if graph else ()
        # ## Values rather than object ids: edits, theme changes, hover and
        # transient prompts must invalidate a frame, even without a resize.
        geometry = [(e, e.vertex_identifier_first, e.vertex_identifier_second, e.oriented, e.color)
                    for e in edges]
        pointer = pygame.mouse.get_pos()
        button = self.check_buttons_intersection(pointer)
        hover = button["button"] if button else next((key for rect, key in self.shortcuts
                                                      if rect.collidepoint(pointer)), None)
        frame = (graph, self.theme, self.display.get_size(), self.camera.scale, tuple(self.camera.position),
                 [(v.identifier, *v.position, v.color, v.active, v.show_info, v.content) for v in vertices],
                 geometry, [(e.identifier, e.weight, e.active, e.show_info, *e.show_info_position) for e in edges],
                 self.route_text, self.route, self.show_weights, self.show_labels, self.selected_area.copy(),
                 self.message if pygame.time.get_ticks() < self.message_until else "", hover,
                 [(b.kind, b.current, b.active, b.show_info, tuple(b.position), [c["string"] for c in b.content])
                  for b in (item["button"] for item in self.buttons) if b.visible])
        if self._frame == frame:
            return
        positions = {v.identifier: self.screen_position(v) for v in vertices}
        self.render_edges(positions, geometry)
        self.render_vertexes(positions)
        self.render_selected_area()
        self.render_workspace()
        self.render_result()
        self.render_info()
        self.render_buttons()
        self._frame = frame
        pygame.display.flip()
