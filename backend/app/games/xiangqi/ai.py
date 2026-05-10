from __future__ import annotations

from dataclasses import dataclass
import math
import random

from app.games.xiangqi.constants import (
    BLACK,
    GENERAL,
    PIECE_VALUES,
    RED,
    SOLDIER,
    opponent,
    piece_kind,
    piece_side,
)
from app.games.xiangqi.rules import Board, XiangqiMove, XiangqiRules, apply_move, undo_move

INF = 10**9


@dataclass(frozen=True)
class XiangqiAIResult:
    move: XiangqiMove
    summary: str
    score: int
    depth_reached: int
    nodes: int


class XiangqiAI:
    """可扩展的中国象棋 AI。

    easy/normal 保证响应速度，hard 使用小深度 alpha-beta，适合当前在线交互。
    """

    def __init__(self) -> None:
        self.rules = XiangqiRules()
        self.nodes = 0

    def choose_move(self, board: Board, side: str, level: str = "normal", depth: int = 2) -> XiangqiAIResult:
        self.nodes = 0
        moves = self.rules.generate_legal_moves(board, side, enforce_king_safety=False)
        if not moves:
            raise RuntimeError("AI 没有合法走法")

        if level == "easy":
            move = random.choice(moves)
            return XiangqiAIResult(move, "简单难度随机选择了一步合法走法。", 0, 1, len(moves))

        if level == "hard":
            return self._choose_hard(board, side, max(1, min(depth, 4)), moves)

        ordered = sorted(moves, key=lambda move: self._move_score(board, move, side), reverse=True)
        move = ordered[0]
        score = self._move_score(board, move, side)
        return XiangqiAIResult(move, self._explain_move(board, move, side, "普通难度优先选择吃子、材料和位置收益。"), score, 1, len(moves))

    def _choose_hard(self, board: Board, side: str, depth: int, moves: list[XiangqiMove]) -> XiangqiAIResult:
        best_move = moves[0]
        best_score = -INF
        alpha = -INF
        beta = INF

        for move in sorted(moves, key=lambda item: self._move_score(board, item, side), reverse=True):
            captured = apply_move(board, move)
            try:
                score = self._minimax(board, opponent(side), side, depth - 1, alpha, beta)
            finally:
                undo_move(board, move, captured)
            if score > best_score:
                best_score = score
                best_move = move
            alpha = max(alpha, best_score)

        summary = self._explain_move(board, best_move, side, f"困难难度完成 {depth} 层 alpha-beta 搜索，评估 {self.nodes} 个节点。")
        return XiangqiAIResult(best_move, summary, int(best_score), depth, self.nodes)

    def _minimax(
        self,
        board: Board,
        side_to_move: str,
        root_side: str,
        depth: int,
        alpha: int,
        beta: int,
    ) -> int:
        self.nodes += 1
        if self._general_missing(board, root_side):
            return -INF
        if self._general_missing(board, opponent(root_side)):
            return INF
        if depth <= 0:
            return self._evaluate(board, root_side)

        moves = self.rules.generate_legal_moves(board, side_to_move, enforce_king_safety=False)
        if not moves:
            return self._evaluate(board, root_side)

        ordered = sorted(moves, key=lambda move: self._move_score(board, move, side_to_move), reverse=True)
        if side_to_move == root_side:
            value = -INF
            for move in ordered:
                captured = apply_move(board, move)
                try:
                    value = max(value, self._minimax(board, opponent(side_to_move), root_side, depth - 1, alpha, beta))
                finally:
                    undo_move(board, move, captured)
                alpha = max(alpha, value)
                if alpha >= beta:
                    break
            return value

        value = INF
        for move in ordered:
            captured = apply_move(board, move)
            try:
                value = min(value, self._minimax(board, opponent(side_to_move), root_side, depth - 1, alpha, beta))
            finally:
                undo_move(board, move, captured)
            beta = min(beta, value)
            if alpha >= beta:
                break
        return value

    def _evaluate(self, board: Board, side: str) -> int:
        enemy = opponent(side)
        score = 0
        for y, row in enumerate(board):
            for piece in row:
                if piece is None:
                    continue
                kind = piece_kind(piece)
                value = PIECE_VALUES[kind]
                if kind == SOLDIER and self._soldier_crossed(piece_side(piece), y):
                    value += 60
                score += value if piece_side(piece) == side else -value

        score += 3 * (
            len(self.rules.generate_legal_moves(board, side, enforce_king_safety=False))
            - len(self.rules.generate_legal_moves(board, enemy, enforce_king_safety=False))
        )
        return score

    def _move_score(self, board: Board, move: XiangqiMove, side: str) -> int:
        piece = board[move.from_y][move.from_x]
        target = board[move.to_y][move.to_x]
        score = 0
        if target is not None:
            score += PIECE_VALUES[piece_kind(target)] * 10
            if piece is not None:
                score -= PIECE_VALUES[piece_kind(piece)]

        captured = apply_move(board, move)
        try:
            # 简单的送子约束：落点被攻击时降低高价值棋子的优先级。
            if piece is not None and self._square_attacked(board, move.to_x, move.to_y, opponent(side)):
                score -= PIECE_VALUES[piece_kind(piece)] // 2
        finally:
            undo_move(board, move, captured)
        return score

    def _square_attacked(self, board: Board, x: int, y: int, by_side: str) -> bool:
        for from_y, row in enumerate(board):
            for from_x, piece in enumerate(row):
                if piece is None or piece_side(piece) != by_side:
                    continue
                if self.rules.can_attack(board, XiangqiMove(from_x, from_y, x, y), by_side):
                    return True
        return False

    def _general_missing(self, board: Board, side: str) -> bool:
        target = f"{side}_{GENERAL}"
        return not any(piece == target for row in board for piece in row)

    def _soldier_crossed(self, side: str, y: int) -> bool:
        return y <= 4 if side == RED else y >= 5

    def _explain_move(self, board: Board, move: XiangqiMove, side: str, prefix: str) -> str:
        target = board[move.to_y][move.to_x]
        capture = ""
        if target is not None:
            capture = f" 该步可吃掉对方{piece_kind(target)}。"
        return f"{prefix}{capture}"
