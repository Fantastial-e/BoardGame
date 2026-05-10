from __future__ import annotations

from dataclasses import dataclass

from app.games.go.constants import BLACK, EMPTY, WHITE
from app.games.go.rules import Board, Point, collect_group, group_liberties, neighbors


@dataclass(frozen=True)
class GroupInfo:
    id: int
    color: int
    stones: frozenset[Point]
    liberties: frozenset[Point]

    @property
    def size(self) -> int:
        return len(self.stones)

    @property
    def liberty_count(self) -> int:
        return len(self.liberties)


class GoBoardAnalyzer:
    """Cached tactical facts for a Go position."""

    def __init__(self, board: Board) -> None:
        self.board = board
        self.board_size = len(board)
        self.groups: list[GroupInfo] = []
        self._point_to_group: dict[Point, GroupInfo] = {}
        self.empty_points: list[Point] = []
        self.stone_count = 0
        self._build()

    def group_at(self, x: int, y: int) -> GroupInfo | None:
        return self._point_to_group.get((x, y))

    def groups_for_color(self, color: int) -> list[GroupInfo]:
        return [group for group in self.groups if group.color == color]

    def adjacent_groups(self, point: Point, color: int | None = None) -> list[GroupInfo]:
        found: dict[int, GroupInfo] = {}
        for nx, ny in neighbors(self.board, point[0], point[1]):
            group = self.group_at(nx, ny)
            if group is None:
                continue
            if color is not None and group.color != color:
                continue
            found[group.id] = group
        return list(found.values())

    def nearby_empty_points(self, radius: int = 2) -> set[Point]:
        points: set[Point] = set()
        for y, row in enumerate(self.board):
            for x, cell in enumerate(row):
                if cell == EMPTY:
                    continue
                for ny in range(max(0, y - radius), min(self.board_size, y + radius + 1)):
                    for nx in range(max(0, x - radius), min(self.board_size, x + radius + 1)):
                        if self.board[ny][nx] == EMPTY:
                            points.add((nx, ny))
        return points

    def opening_points(self) -> list[Point]:
        if self.board_size == 19:
            points = [
                (3, 3),
                (15, 3),
                (3, 15),
                (15, 15),
                (3, 9),
                (15, 9),
                (9, 3),
                (9, 15),
                (9, 9),
                (4, 4),
                (14, 4),
                (4, 14),
                (14, 14),
            ]
        elif self.board_size == 13:
            points = [(3, 3), (9, 3), (3, 9), (9, 9), (6, 6), (3, 6), (9, 6), (6, 3), (6, 9)]
        else:
            points = [(2, 2), (6, 2), (2, 6), (6, 6), (4, 4), (2, 4), (6, 4), (4, 2), (4, 6)]
        return [point for point in points if self._is_empty(point)]

    def distance_to_center(self, point: Point) -> float:
        center = (self.board_size - 1) / 2
        return abs(point[0] - center) + abs(point[1] - center)

    def line_index(self, point: Point) -> int:
        x, y = point
        return min(x, y, self.board_size - 1 - x, self.board_size - 1 - y)

    def is_eyeish_point(self, point: Point, color: int) -> bool:
        if not self._is_empty(point):
            return False
        enemy_neighbors = 0
        own_or_edge = 0
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx = point[0] + dx
            ny = point[1] + dy
            if nx < 0 or ny < 0 or nx >= self.board_size or ny >= self.board_size:
                own_or_edge += 1
                continue
            cell = self.board[ny][nx]
            if cell == color:
                own_or_edge += 1
            elif cell in (BLACK, WHITE):
                enemy_neighbors += 1
        return own_or_edge >= 3 and enemy_neighbors == 0

    def _build(self) -> None:
        visited: set[Point] = set()
        next_group_id = 1
        for y, row in enumerate(self.board):
            for x, cell in enumerate(row):
                point = (x, y)
                if cell == EMPTY:
                    self.empty_points.append(point)
                    continue
                self.stone_count += 1
                if point in visited:
                    continue
                stones = frozenset(collect_group(self.board, x, y))
                liberties = frozenset(group_liberties(self.board, set(stones)))
                group = GroupInfo(next_group_id, cell, stones, liberties)
                next_group_id += 1
                self.groups.append(group)
                for stone in stones:
                    visited.add(stone)
                    self._point_to_group[stone] = group

    def _is_empty(self, point: Point) -> bool:
        return self.board[point[1]][point[0]] == EMPTY
