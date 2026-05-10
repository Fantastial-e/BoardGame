from __future__ import annotations

from dataclasses import dataclass
import math

from app.games.go.analyzer import GoBoardAnalyzer
from app.games.go.constants import BLACK, EMPTY, WHITE, opponent
from app.games.go.rules import Board, GoRuleError, GoRules, Point
from app.games.go.tactics import GoTactics, MoveFeatures


@dataclass(frozen=True)
class MoveEvaluation:
    move: Point
    score: int
    reasons: tuple[str, ...]
    features: MoveFeatures


class GoEvaluator:
    def __init__(self, board_size: int) -> None:
        self.board_size = board_size
        self.rules = GoRules(board_size)
        self.tactics = GoTactics(board_size)

    def evaluate_move(
        self,
        board: Board,
        move: Point,
        color: int,
        ko_banned_hash: str | None = None,
        analyzer: GoBoardAnalyzer | None = None,
    ) -> MoveEvaluation:
        analyzer = analyzer or GoBoardAnalyzer(board)
        features = self.tactics.analyze_move(board, move, color, ko_banned_hash, analyzer)
        board_score = self.evaluate_board(features.result.board, color)
        score = features.score_hint + int(board_score * 0.32)
        if self._fills_false_eye_during_fight(analyzer, move, color):
            score -= 70
        return MoveEvaluation(move=move, score=score, reasons=features.reasons, features=features)

    def evaluate_board(self, board: Board, color: int) -> int:
        analyzer = GoBoardAnalyzer(board)
        enemy = opponent(color)
        score = 0
        for group in analyzer.groups:
            sign = 1 if group.color == color else -1
            liberty_value = min(group.liberty_count, 8) * 9
            size_value = group.size * 12
            weakness = 0
            if group.liberty_count == 1:
                weakness = 95 + group.size * 22
            elif group.liberty_count == 2:
                weakness = 28 + group.size * 8
            score += sign * (size_value + liberty_value - weakness)

        territory = self.rules.estimate_score(board, black_captures=0, white_captures=0)
        territory_diff = territory.black_score - territory.white_score
        score += (territory_diff if color == BLACK else -territory_diff) * 5
        score += self._influence_score(analyzer, color) - self._influence_score(analyzer, enemy)
        return score

    def reward_from_board(self, board: Board, color: int) -> float:
        score = self.evaluate_board(board, color)
        return 0.5 + math.tanh(score / 450.0) / 2

    def _influence_score(self, analyzer: GoBoardAnalyzer, color: int) -> int:
        score = 0
        for point in analyzer.empty_points:
            closest = 999
            for group in analyzer.groups_for_color(color):
                for stone in group.stones:
                    distance = abs(stone[0] - point[0]) + abs(stone[1] - point[1])
                    if distance < closest:
                        closest = distance
            if closest <= 3:
                score += 4 - closest
        return score

    def _fills_false_eye_during_fight(self, analyzer: GoBoardAnalyzer, move: Point, color: int) -> bool:
        if not analyzer.is_eyeish_point(move, color):
            return False
        return any(group.liberty_count <= 3 for group in analyzer.adjacent_groups(move, color))


def safe_evaluate_move(
    evaluator: GoEvaluator,
    board: Board,
    move: Point,
    color: int,
    ko_banned_hash: str | None,
    analyzer: GoBoardAnalyzer,
) -> MoveEvaluation | None:
    if board[move[1]][move[0]] != EMPTY:
        return None
    try:
        return evaluator.evaluate_move(board, move, color, ko_banned_hash, analyzer)
    except GoRuleError:
        return None
