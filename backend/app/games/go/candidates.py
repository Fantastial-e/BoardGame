from __future__ import annotations

from collections import defaultdict

from app.games.go.analyzer import GoBoardAnalyzer
from app.games.go.constants import EMPTY, opponent
from app.games.go.evaluation import GoEvaluator, safe_evaluate_move
from app.games.go.rules import Board, GoRules, Point


class GoCandidateGenerator:
    def __init__(self, board_size: int) -> None:
        self.board_size = board_size
        self.rules = GoRules(board_size)
        self.evaluator = GoEvaluator(board_size)

    def generate(
        self,
        board: Board,
        color: int,
        ko_banned_hash: str | None = None,
        limit: int = 48,
    ) -> list[Point]:
        analyzer = GoBoardAnalyzer(board)
        if not analyzer.empty_points:
            return []

        weighted: defaultdict[Point, int] = defaultdict(int)
        if analyzer.stone_count == 0:
            return self._legal_opening_points(board, color, ko_banned_hash, analyzer, limit)

        enemy = opponent(color)
        for group in analyzer.groups:
            if group.liberty_count <= 2:
                base = 900 if group.color == enemy and group.liberty_count == 1 else 0
                base += 820 if group.color == color and group.liberty_count == 1 else 0
                base += 420 if group.liberty_count == 2 else 0
                for liberty in group.liberties:
                    weighted[liberty] += base + group.size * 36
            for liberty in group.liberties:
                weighted[liberty] += 45 + group.size

        for point in analyzer.nearby_empty_points(radius=2):
            weighted[point] += 20
            own_adjacent = analyzer.adjacent_groups(point, color)
            enemy_adjacent = analyzer.adjacent_groups(point, enemy)
            if len(own_adjacent) >= 2:
                weighted[point] += 220 + sum(group.size for group in own_adjacent) * 10
            if len(enemy_adjacent) >= 2:
                weighted[point] += 180 + sum(group.size for group in enemy_adjacent) * 8

        if analyzer.stone_count < max(10, self.board_size):
            for point in analyzer.opening_points():
                weighted[point] += 260

        scored: list[tuple[int, Point]] = []
        for point, weight in weighted.items():
            if board[point[1]][point[0]] != EMPTY:
                continue
            evaluation = safe_evaluate_move(self.evaluator, board, point, color, ko_banned_hash, analyzer)
            if evaluation is None:
                continue
            scored.append((weight + evaluation.score, point))

        if not scored:
            for point in analyzer.empty_points:
                evaluation = safe_evaluate_move(self.evaluator, board, point, color, ko_banned_hash, analyzer)
                if evaluation is not None:
                    scored.append((evaluation.score, point))

        scored.sort(key=lambda item: (item[0], -analyzer.distance_to_center(item[1])), reverse=True)
        return [point for _, point in scored[:limit]]

    def _legal_opening_points(
        self,
        board: Board,
        color: int,
        ko_banned_hash: str | None,
        analyzer: GoBoardAnalyzer,
        limit: int,
    ) -> list[Point]:
        points = [
            point
            for point in analyzer.opening_points()
            if self.rules.is_legal_move(board, point[0], point[1], color, ko_banned_hash)
        ]
        return points[:limit]
