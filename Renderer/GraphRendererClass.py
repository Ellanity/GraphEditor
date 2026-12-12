import math
from math import sqrt
from functools import lru_cache
from pathlib import Path
from Renderer.ThemeClass import *
import pygame


@lru_cache(maxsize=16)
def get_font(name, size):
    return pygame.font.Font(name, size)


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
        left = min(290, width * 0.4)
        right = max(left + 30, width - 96)
        top, bottom = 94, max(130, height - 142)
        self.camera.scale = min(1.5, (right - left) / max(1, x2 - x1),
                                (bottom - top) / max(1, y2 - y1))
        self.camera.position = [(left + right) / (2 * self.camera.scale) - (x1 + x2) / 2,
                                (top + bottom) / (2 * self.camera.scale) - (y1 + y2) / 2]

    def screen_position(self, vertex):
        return (pygame.Vector2(vertex.position) + self.camera.position) * self.camera.scale

    def set_graph(self, graph):
        if self.graph is not graph:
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

        for button in self.buttons:
            button["button"].set_theme(self.theme)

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
        self.display.fill(self.theme.BG_COLOR)

        if self.graph is None:
            return

        if len(self.graph.borders) >= 4:
            x1 = (self.graph.borders[0] + self.camera.position[0]) * self.camera.scale
            x2 = (self.graph.borders[1] + self.camera.position[0]) * self.camera.scale
            y1 = (self.graph.borders[2] + self.camera.position[1]) * self.camera.scale
            y2 = (self.graph.borders[3] + self.camera.position[1]) * self.camera.scale
        else:
            x1 = x2 = self.camera.position[0] * self.camera.scale
            y1 = y2 = self.camera.position[1] * self.camera.scale

        uneven_border_width = 15
        cell_size = 20
        count_x = math.ceil((x2 - x1) / cell_size)
        count_y = math.ceil((y2 - y1) / cell_size)
        x2 = x1 + count_x * cell_size + uneven_border_width
        y2 = y1 + count_y * cell_size + uneven_border_width
        x1 -= uneven_border_width
        y1 -= uneven_border_width

        for i in range(max(0, int(-x1 / cell_size) - 1),
                       min(count_x + 1, int((self.display.get_width() - x1) / cell_size) + 1)):
            x = x1 + uneven_border_width + i * cell_size
            pygame.draw.line(self.display, self.theme.GRID_COLOR, (x, y1), (x, y2))
        for i in range(max(0, int(-y1 / cell_size) - 1),
                       min(count_y + 1, int((self.display.get_height() - y1) / cell_size) + 1)):
            y = y1 + uneven_border_width + i * cell_size
            pygame.draw.line(self.display, self.theme.GRID_COLOR, (x1, y), (x2, y))

    def render_edges(self):
        self.edge_show_info = None
        if self.graph is None:
            return
        positions = {v.identifier: self.screen_position(v) for v in self.graph.vertexes}
        weights = []
        # ## Draw the shortest path last so parallel edges cannot hide it.
        edges = self.graph.edges
        if self.route_edges:
            edges = sorted(edges, key=lambda edge: edge.identifier in self.route_edges)
        for edge in edges:
            if edge.show_info:
                self.edge_show_info = edge
            selected = edge.identifier in self.route_edges
            color = edge.color or self.theme.EDGE_COLOR
            if edge.active:
                color = self.theme.EDGE_COLOR_ACTIVE
            if selected:
                color = self.theme.ROUTE_COLOR
            first = positions[edge.vertex_identifier_first]
            second = positions[edge.vertex_identifier_second]
            line = second - first
            if edge.vertex_identifier_first == edge.vertex_identifier_second:
                radius = self.setting.loop_edge_radius * self.camera.scale
                pygame.draw.circle(self.display, color, first - (0, radius), radius, 2)
                middle = first - (0, radius * 2)
            elif line.length_squared():
                middle = first + line / 2
                if selected or edge.active:
                    pygame.draw.line(self.display, color, first, second, 4 if selected else 3)
                else:
                    pygame.draw.aaline(self.display, color, first, second)
                if edge.oriented:
                    direction = line.normalize()
                    tip = second - direction * self.setting.vertexes_radius
                    base = tip - direction * self.setting.arrow_size
                    side = direction.rotate(90) * self.setting.arrow_size / 2
                    pygame.draw.polygon(self.display, color, (tip, base + side, base - side))
            else:
                continue
            if self.show_weights or selected:
                weights.append((middle, edge.weight, selected))

        font = get_font(self.theme.FONT, 16)
        for center, weight, selected in weights:
            color = self.theme.ROUTE_COLOR if selected else self.theme.BUTTON_COLOR_TEXT
            label = font.render(str(weight), True, color)
            rect = label.get_rect(center=center)
            pygame.draw.rect(self.display, self.theme.BG_COLOR, rect.inflate(12, 6), border_radius=4)
            pygame.draw.rect(self.display, color, rect.inflate(12, 6), 1, border_radius=4)
            self.display.blit(label, rect)

    def render_vertexes(self):
        if self.graph is None:
            return

        self.vertex_show_info = None
        center_y = (self.display.get_height() - 48) / 2
        for vertex in self.graph.vertexes:
            # ## color
            if vertex.show_info:
                self.vertex_show_info = vertex
            AREA_COLOR_LOCAL = self.theme.AREA_COLOR_ACTIVE if vertex.active else self.theme.AREA_COLOR
            CIRCLE_COLOR_LOCAL = self.theme.CIRCLE_COLOR_ACTIVE if vertex.active else self.theme.CIRCLE_COLOR
            if vertex.color is not None:
                CIRCLE_COLOR_LOCAL = vertex.color

            if vertex.identifier in self.route_vertexes:
                CIRCLE_COLOR_LOCAL = self.theme.ROUTE_COLOR
            # ## circle
            vertex_position_to_draw = [0, 0]
            vertex_position_to_draw[0] = (vertex.position[0] + self.camera.position[0]) * self.camera.scale
            vertex_position_to_draw[1] = (vertex.position[1] + self.camera.position[1]) * self.camera.scale

            pygame.draw.circle(self.display, AREA_COLOR_LOCAL,
                               (vertex_position_to_draw[0], vertex_position_to_draw[1]),
                               self.setting.vertexes_radius)
            pygame.draw.circle(self.display, CIRCLE_COLOR_LOCAL,
                               (vertex_position_to_draw[0], vertex_position_to_draw[1]),
                               self.setting.vertexes_radius, 3 if vertex.identifier in self.route_vertexes or vertex.active else 1)
            # ## identifier
            font = get_font(self.theme.FONT, self.setting.vertexes_radius * 2)
            vertex_identifier = font.render(vertex.identifier, True, CIRCLE_COLOR_LOCAL, self.theme.BG_COLOR)

            x, y = vertex_position_to_draw
            gap = self.setting.vertexes_radius + 5
            vertex_identifier_x = x - vertex_identifier.get_width() / 2
            vertex_identifier_y = y + gap if y >= center_y else y - gap - vertex_identifier.get_height()
            if abs(y - center_y) < 12:
                vertex_identifier_x = x + gap
                vertex_identifier_y = y + gap
            if vertex_identifier_x + vertex_identifier.get_width() > self.display.get_width():
                vertex_identifier_x = x - gap - vertex_identifier.get_width()
            if vertex_identifier_y < 0 or vertex_identifier_y + vertex_identifier.get_height() > self.display.get_height():
                vertex_identifier_y = y - gap - vertex_identifier.get_height() if y > center_y else y + gap
            self.display.blit(vertex_identifier, (vertex_identifier_x, vertex_identifier_y))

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

    def render_result(self):
        width, height = self.display.get_size()
        if width < 450:
            return
        area = pygame.Rect(274, height - 82, width - 292, 66)
        pygame.draw.rect(self.display, self.theme.BUTTON_COLOR_AREA, area, border_radius=6)
        color = self.theme.BUTTON_COLOR_TEXT
        if self.message and pygame.time.get_ticks() < self.message_until:
            title = self.message
        elif self.route_text:
            title = self.route_text
            color = self.theme.ROUTE_COLOR
        else:
            title = "Ctrl + click two vertices, then press P"
        hint = "P  path    F  fit    W  weights    Esc  clear"
        for text, size, top, ink in ((title, 18, 10, color), (hint, 15, 39, self.theme.BUTTON_COLOR_TEXT)):
            font = get_font(self.theme.FONT, size)
            limit = max(1, (area.width - 24) // font.size("M")[0])
            if len(text) > limit:
                text = text[:limit - 3] + "..."
            self.display.blit(font.render(text, True, ink), (area.x + 12, area.y + top))

    def render(self):
        if self.display is None:
            raise Exception("No display in graph renderer")

        self.render_background()
        self.render_edges()
        self.render_vertexes()
        self.render_selected_area()
        self.render_result()
        self.render_info()
        self.render_buttons()

        pygame.display.flip()
