from __future__ import annotations

from dataclasses import dataclass

from app.games.go.analyzer import GoBoardAnalyzer, GroupInfo
from app.games.go.constants import EMPTY, opponent
from app.games.go.rules import Board, GoMoveResult, GoRuleError, GoRules, Point


@dataclass(frozen=True)
class MoveFeatures:
    move: Point
    score_hint: int
    captured_count: int
    own_group_size: int
    own_liberties: int
    rescued_size: int
    attacked_size: int
    connection_size: int
    cut_size: int
    self_atari: bool
    capture_risk: bool
    eye_fill: bool
    opening_bonus: int
    edge_penalty: int
    reasons: tuple[str, ...]
    result: GoMoveResult


class GoTactics:
    def __init__(self, board_size: int) -> None:
        self.board_size = board_size
        self.rules = GoRules(board_size)

    def analyze_move(
        self,
        board: Board,
        move: Point,
        color: int,
        ko_banned_hash: str | None = None,
        analyzer: GoBoardAnalyzer | None = None,
    ) -> MoveFeatures:
        analyzer = analyzer or GoBoardAnalyzer(board)
        try:
            result = self.rules.play_move(board, move[0], move[1], color, ko_banned_hash=ko_banned_hash)
        except GoRuleError:
            raise

        enemy = opponent(color)
        post = GoBoardAnalyzer(result.board)
        own_group = post.group_at(move[0], move[1])
        own_group_size = own_group.size if own_group else 0
        own_liberties = own_group.liberty_count if own_group else 0
        own_adjacent = analyzer.adjacent_groups(move, color)
        enemy_adjacent = analyzer.adjacent_groups(move, enemy)

        rescued_size = self._rescued_size(move, own_adjacent)
        attacked_size = self._attacked_size(move, enemy_adjacent)
        connection_size = sum(group.size for group in own_adjacent) if len(own_adjacent) >= 2 else 0
        cut_size = sum(group.size for group in enemy_adjacent) if len(enemy_adjacent) >= 2 else 0
        self_atari = own_liberties <= 1 and not result.captured
        capture_risk = own_liberties == 1
        eye_fill = analyzer.is_eyeish_point(move, color) and not result.captured
        opening_bonus = self._opening_bonus(analyzer, move)
        edge_penalty = self._edge_penalty(analyzer, move)

        reasons = self._reasons(
            captured_count=len(result.captured),
            rescued_size=rescued_size,
            attacked_size=attacked_size,
            connection_size=connection_size,
            cut_size=cut_size,
            self_atari=self_atari,
            capture_risk=capture_risk,
            eye_fill=eye_fill,
            opening_bonus=opening_bonus,
        )
        score_hint = (
            len(result.captured) * 240
            + rescued_size * 150
            + attacked_size * 70
            + connection_size * 28
            + cut_size * 24
            + own_liberties * 12
            + own_group_size * 4
            + opening_bonus
            - edge_penalty
        )
        if self_atari:
            score_hint -= 360
        if capture_risk:
            score_hint -= 120
        if eye_fill:
            score_hint -= 220

        return MoveFeatures(
            move=move,
            score_hint=score_hint,
            captured_count=len(result.captured),
            own_group_size=own_group_size,
            own_liberties=own_liberties,
            rescued_size=rescued_size,
            attacked_size=attacked_size,
            connection_size=connection_size,
            cut_size=cut_size,
            self_atari=self_atari,
            capture_risk=capture_risk,
            eye_fill=eye_fill,
            opening_bonus=opening_bonus,
            edge_penalty=edge_penalty,
            reasons=tuple(reasons),
            result=result,
        )

    def _rescued_size(self, move: Point, groups: list[GroupInfo]) -> int:
        return sum(group.size for group in groups if move in group.liberties and group.liberty_count <= 2)

    def _attacked_size(self, move: Point, groups: list[GroupInfo]) -> int:
        return sum(group.size for group in groups if move in group.liberties and group.liberty_count <= 2)

    def _opening_bonus(self, analyzer: GoBoardAnalyzer, move: Point) -> int:
        if analyzer.stone_count > max(6, analyzer.board_size // 2):
            return 0
        if move in analyzer.opening_points():
            return 120
        line = analyzer.line_index(move)
        if analyzer.board_size >= 13 and line in (3, 4):
            return 55
        if analyzer.board_size == 9 and line in (2, 3):
            return 45
        return 0

    def _edge_penalty(self, analyzer: GoBoardAnalyzer, move: Point) -> int:
        line = analyzer.line_index(move)
        if line == 0:
            return 90
        if line == 1 and analyzer.stone_count < analyzer.board_size * analyzer.board_size * 0.55:
            return 42
        return 0

    def _reasons(
        self,
        captured_count: int,
        rescued_size: int,
        attacked_size: int,
        connection_size: int,
        cut_size: int,
        self_atari: bool,
        capture_risk: bool,
        eye_fill: bool,
        opening_bonus: int,
    ) -> list[str]:
        reasons: list[str] = []
        if captured_count:
            reasons.append(f"可提掉 {captured_count} 子")
        if rescued_size:
            reasons.append(f"可救出约 {rescued_size} 子")
        if attacked_size:
            reasons.append(f"可压缩对方 {attacked_size} 子气数")
        if connection_size:
            reasons.append("连接己方棋块")
        if cut_size:
            reasons.append("切断对方棋形")
        if opening_bonus:
            reasons.append("布局位置较合理")
        if self_atari:
            reasons.append("该点存在自打吃风险")
        elif capture_risk:
            reasons.append("落后仍需注意气紧")
        if eye_fill:
            reasons.append("避免无意义填眼")
        return reasons or ["综合气数和位置较好"]


def is_empty_point(board: Board, point: Point) -> bool:
    return board[point[1]][point[0]] == EMPTY
