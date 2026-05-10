from dataclasses import dataclass, field
from typing import Protocol

from app.games.gomoku.rules import Board, Point


@dataclass(frozen=True)
class AIMoveResult:
    move: Point
    summary: str
    score: int
    depth_reached: int
    nodes: int
    principal_variation: list[Point] = field(default_factory=list)


class GomokuAI(Protocol):
    name: str

    def choose_move(
        self,
        board: Board,
        color: int,
        time_limit_seconds: float = 5.0,
        max_depth: int | None = None,
    ) -> AIMoveResult:
        ...


class BalancedAI:
    """后续 AI vs AI 预留：均衡风格。"""


class AggressiveAI:
    """后续 AI vs AI 预留：进攻风格。"""


class DefensiveAI:
    """后续 AI vs AI 预留：防守风格。"""
