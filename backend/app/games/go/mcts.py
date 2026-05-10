from __future__ import annotations

from dataclasses import dataclass
import math
import random
import time

from app.games.go.analyzer import GoBoardAnalyzer
from app.games.go.candidates import GoCandidateGenerator
from app.games.go.constants import EMPTY, opponent
from app.games.go.evaluation import GoEvaluator
from app.games.go.rules import Board, GoRuleError, GoRules, Point, board_hash


@dataclass
class RootMoveStats:
    move: Point
    visits: int = 0
    wins: float = 0.0
    static_score: int = 0

    @property
    def win_rate(self) -> float:
        return self.wins / self.visits if self.visits else 0.0


@dataclass(frozen=True)
class GoMCTSResult:
    move: Point
    visits: int
    win_rate: float
    nodes: int
    static_score: int


class GoMCTS:
    """Lightweight root-UCT search for traditional Go play.

    This intentionally avoids neural-network dependencies. It uses tactical candidates
    and semi-random playouts to check whether a good-looking move collapses quickly.
    """

    def __init__(self, board_size: int, seed: int | None = None) -> None:
        self.board_size = board_size
        self.rules = GoRules(board_size)
        self.generator = GoCandidateGenerator(board_size)
        self.evaluator = GoEvaluator(board_size)
        self.rng = random.Random(seed)

    def search(
        self,
        board: Board,
        color: int,
        candidates: list[Point],
        ko_banned_hash: str | None = None,
        time_limit_seconds: float | None = None,
        max_nodes: int | None = None,
    ) -> GoMCTSResult | None:
        if not candidates:
            return None
        time_limit_seconds = time_limit_seconds if time_limit_seconds is not None else self._default_time_limit()
        max_nodes = max_nodes if max_nodes is not None else self._default_max_nodes()
        deadline = time.monotonic() + time_limit_seconds

        stats = [RootMoveStats(move=move, static_score=self.evaluator.evaluate_move(board, move, color, ko_banned_hash).score) for move in candidates]
        nodes = 0
        while nodes < max_nodes and time.monotonic() < deadline:
            item = self._select(stats)
            reward = self._simulate_root_move(board, item.move, color, ko_banned_hash)
            item.visits += 1
            item.wins += reward
            nodes += 1

        best = max(stats, key=lambda item: (item.win_rate * 1000 + item.static_score * 0.12, item.visits))
        return GoMCTSResult(
            move=best.move,
            visits=best.visits,
            win_rate=best.win_rate,
            nodes=nodes,
            static_score=best.static_score,
        )

    def _select(self, stats: list[RootMoveStats]) -> RootMoveStats:
        unvisited = [item for item in stats if item.visits == 0]
        if unvisited:
            return max(unvisited, key=lambda item: item.static_score)
        total = sum(item.visits for item in stats)
        exploration = 1.15
        return max(
            stats,
            key=lambda item: item.win_rate + exploration * math.sqrt(math.log(total + 1) / item.visits),
        )

    def _simulate_root_move(self, board: Board, move: Point, color: int, ko_banned_hash: str | None) -> float:
        try:
            result = self.rules.play_move(board, move[0], move[1], color, ko_banned_hash)
        except GoRuleError:
            return 0.0
        return self._playout(result.board, opponent(color), root_color=color, ko_banned_hash=board_hash(board), pass_count=0)

    def _playout(
        self,
        board: Board,
        color_to_move: int,
        root_color: int,
        ko_banned_hash: str | None,
        pass_count: int,
    ) -> float:
        max_steps = 46 if self.board_size >= 19 else 34 if self.board_size == 13 else 26
        current = color_to_move
        current_board = [row[:] for row in board]
        current_ko = ko_banned_hash
        passes = pass_count

        for _ in range(max_steps):
            candidates = self._playout_candidates(current_board, current, current_ko, limit=10)
            if not candidates:
                passes += 1
                if passes >= 2:
                    break
                current = opponent(current)
                current_ko = None
                continue
            move = self._weighted_playout_choice(current_board, candidates, current)
            previous_hash = board_hash(current_board)
            try:
                result = self.rules.play_move(current_board, move[0], move[1], current, current_ko)
            except GoRuleError:
                passes += 1
                if passes >= 2:
                    break
                current = opponent(current)
                current_ko = None
                continue
            current_board = result.board
            current_ko = previous_hash
            passes = 0
            current = opponent(current)

        return self.evaluator.reward_from_board(current_board, root_color)

    def _weighted_playout_choice(
        self,
        board: Board,
        candidates: list[Point],
        color: int,
    ) -> Point:
        scored = []
        analyzer = GoBoardAnalyzer(board)
        enemy = opponent(color)
        for move in candidates:
            own_adjacent = analyzer.adjacent_groups(move, color)
            enemy_adjacent = analyzer.adjacent_groups(move, enemy)
            score = 120
            score += sum(group.size * 90 for group in enemy_adjacent if group.liberty_count == 1)
            score += sum(group.size * 70 for group in own_adjacent if group.liberty_count == 1)
            score += 35 * len(own_adjacent)
            score += 22 * len(enemy_adjacent)
            score -= 35 if analyzer.line_index(move) == 0 else 0
            scored.append((max(1, score), move))
        if not scored:
            return self.rng.choice(candidates)
        total = sum(weight for weight, _ in scored)
        pick = self.rng.uniform(0, total)
        upto = 0.0
        for weight, move in scored:
            upto += weight
            if upto >= pick:
                return move
        return scored[-1][1]

    def _playout_candidates(
        self,
        board: Board,
        color: int,
        ko_banned_hash: str | None,
        limit: int,
    ) -> list[Point]:
        analyzer = GoBoardAnalyzer(board)
        enemy = opponent(color)
        weighted: dict[Point, int] = {}

        for group in analyzer.groups:
            if group.liberty_count <= 2:
                base = 600 if group.color == enemy and group.liberty_count == 1 else 0
                base += 520 if group.color == color and group.liberty_count == 1 else 0
                base += 160 if group.liberty_count == 2 else 0
                for liberty in group.liberties:
                    weighted[liberty] = max(weighted.get(liberty, 0), base + group.size * 24)

        for point in analyzer.nearby_empty_points(radius=1):
            weighted[point] = weighted.get(point, 0) + 35

        if not weighted and analyzer.stone_count < max(8, self.board_size):
            for point in analyzer.opening_points():
                weighted[point] = weighted.get(point, 0) + 80

        legal: list[tuple[int, Point]] = []
        for point, score in weighted.items():
            if board[point[1]][point[0]] != EMPTY:
                continue
            if self.rules.is_legal_move(board, point[0], point[1], color, ko_banned_hash):
                legal.append((score, point))
        legal.sort(reverse=True)
        return [point for _, point in legal[:limit]]

    def _default_time_limit(self) -> float:
        if self.board_size >= 19:
            return 0.85
        if self.board_size == 13:
            return 0.55
        return 0.32

    def _default_max_nodes(self) -> int:
        if self.board_size >= 19:
            return 900
        if self.board_size == 13:
            return 520
        return 260
