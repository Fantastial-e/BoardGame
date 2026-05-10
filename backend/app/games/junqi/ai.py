from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import random
import time

from app.games.junqi.constants import (
    BLUE,
    BOMB,
    CAMPS,
    COMMANDER,
    ENGINEER,
    FLAG,
    HEADQUARTERS,
    LANDMINE,
    PIECE_LABELS,
    PIECE_VALUES,
    PLAYER_ONE,
    RED,
    Piece,
    initial_piece_counter,
    is_movable_kind,
    opponent_side,
)
from app.games.junqi.rules import Board, JunqiAction, JunqiRuleError, JunqiRules, action_text, cell_type, copy_board


@dataclass(frozen=True)
class JunqiAIResult:
    action: JunqiAction
    summary: str
    score: float
    candidates: int
    simulations: int


class JunqiAI:
    """翻棋军棋“最强”模式。

    这是一个工程可控的不完全信息 AI：先用当前明棋局面生成合法候选，再根据
    已翻棋子和已阵亡棋子推断剩余隐藏棋池，对隐藏位置采样若干确定化局面。
    每个样本会执行候选动作，并用有限深度 Negamax + Alpha-Beta 搜索评估后续局面。
    超出时间限制时自动回退到启发式评分，确保每步都返回合法动作。
    """

    def __init__(self, seed: int | None = None) -> None:
        self.rules = JunqiRules()
        self.rng = random.Random(seed)

    def choose_action(
        self,
        board: Board,
        side: str,
        dead_counts: Counter[tuple[str, str]] | None = None,
        *,
        time_limit_seconds: float = 2.0,
    ) -> JunqiAIResult:
        deadline = time.monotonic() + max(0.2, time_limit_seconds)
        actions = self.rules.generate_legal_actions(board, side)
        if not actions:
            return JunqiAIResult(JunqiAction("resign"), "AI 没有合法动作，选择认输。", -999999, 0, 0)

        hidden_pool = self._hidden_pool(board, dead_counts or Counter())
        ranked = self._rank_actions(board, side, actions, hidden_pool)
        if self._is_forced_win(board, side, ranked[0]):
            return JunqiAIResult(
                ranked[0],
                f"AI 发现立即胜利动作：{action_text(ranked[0])}。",
                999999,
                len(actions),
                0,
            )

        candidate_limit = 18 if len(ranked) > 18 else len(ranked)
        candidates = ranked[:candidate_limit]
        scores = {action: self._heuristic_action_score(board, side, action, hidden_pool) for action in candidates}
        visits = {action: 0 for action in candidates}
        simulations = 0
        sample_count = 10

        for _ in range(sample_count):
            if time.monotonic() >= deadline:
                break
            sampled = self._sample_hidden_board(board, hidden_pool)
            for action in candidates:
                if time.monotonic() >= deadline:
                    break
                try:
                    next_board = copy_board(sampled)
                    applied = self.rules.apply_action(next_board, action, side)
                except JunqiRuleError:
                    continue
                if applied.winner_side == side:
                    value = 120000
                else:
                    value = -self._negamax(
                        next_board,
                        opponent_side(side),
                        side,
                        depth=2,
                        alpha=-150000,
                        beta=150000,
                        deadline=deadline,
                    )
                scores[action] += value
                visits[action] += 1
                simulations += 1

        best = max(candidates, key=lambda action: scores[action] / max(1, visits[action] + 1))
        score = scores[best] / max(1, visits[best] + 1)
        summary = self._summary(best, score, len(actions), simulations, hidden_pool)
        return JunqiAIResult(best, summary, score, len(actions), simulations)

    def _negamax(
        self,
        board: Board,
        side_to_move: str,
        root_side: str,
        *,
        depth: int,
        alpha: float,
        beta: float,
        deadline: float,
    ) -> float:
        if depth <= 0 or time.monotonic() >= deadline:
            return self._evaluate_board(board, side_to_move, root_side)

        actions = self.rules.generate_legal_actions(board, side_to_move)
        if not actions:
            return -60000
        hidden_pool = self._hidden_pool(board, Counter())
        ranked = self._rank_actions(board, side_to_move, actions, hidden_pool)[:10]

        value = -150000.0
        for action in ranked:
            if time.monotonic() >= deadline:
                break
            next_board = copy_board(board)
            try:
                applied = self.rules.apply_action(next_board, action, side_to_move)
            except JunqiRuleError:
                continue
            if applied.winner_side == side_to_move:
                child = 120000
            else:
                child = -self._negamax(
                    next_board,
                    opponent_side(side_to_move),
                    root_side,
                    depth=depth - 1,
                    alpha=-beta,
                    beta=-alpha,
                    deadline=deadline,
                )
            value = max(value, child)
            alpha = max(alpha, child)
            if alpha >= beta:
                break
        return value if value > -149999 else self._evaluate_board(board, side_to_move, root_side)

    def _rank_actions(
        self,
        board: Board,
        side: str,
        actions: list[JunqiAction],
        hidden_pool: Counter[tuple[str, str]],
    ) -> list[JunqiAction]:
        return sorted(actions, key=lambda action: self._heuristic_action_score(board, side, action, hidden_pool), reverse=True)

    def _heuristic_action_score(
        self,
        board: Board,
        side: str,
        action: JunqiAction,
        hidden_pool: Counter[tuple[str, str]],
    ) -> float:
        if action.kind == "attack":
            return self._attack_score(board, side, action)
        if action.kind == "move":
            return self._move_score(board, side, action)
        if action.kind == "reveal":
            return self._reveal_score(board, side, action, hidden_pool)
        return -100000

    def _attack_score(self, board: Board, side: str, action: JunqiAction) -> float:
        if action.from_x is None or action.from_y is None or action.to_x is None or action.to_y is None:
            return -100000
        attacker = board[action.from_y][action.from_x]
        defender = board[action.to_y][action.to_x]
        if attacker is None or defender is None:
            return -100000
        if defender.kind == FLAG:
            return 100000
        if defender.kind == LANDMINE:
            if attacker.kind == ENGINEER:
                return 2100 + self._position_score(action.to_x, action.to_y, side)
            if attacker.kind == BOMB:
                return 250
        if attacker.kind == BOMB or defender.kind == BOMB:
            if attacker.kind == BOMB and PIECE_VALUES.get(defender.kind, 0) < PIECE_VALUES[BOMB] * 0.85:
                return -900
            return PIECE_VALUES.get(defender.kind, 0) * 1.1 - PIECE_VALUES.get(attacker.kind, 0) * 0.95
        attacker_value = PIECE_VALUES.get(attacker.kind, 0)
        defender_value = PIECE_VALUES.get(defender.kind, 0)
        if attacker.kind == defender.kind:
            return defender_value - attacker_value * 0.95
        return defender_value + self._position_score(action.to_x, action.to_y, side) * 0.2

    def _move_score(self, board: Board, side: str, action: JunqiAction) -> float:
        if action.from_x is None or action.from_y is None or action.to_x is None or action.to_y is None:
            return -100000
        piece = board[action.from_y][action.from_x]
        if piece is None:
            return -100000
        start = self._position_score(action.from_x, action.from_y, side)
        end = self._position_score(action.to_x, action.to_y, side)
        protection = self._protect_flag_score(board, side, action.to_x, action.to_y)
        risk = self._adjacent_enemy_risk(board, side, action.to_x, action.to_y, piece.kind)
        return (end - start) * 1.4 + protection - risk

    def _reveal_score(
        self,
        board: Board,
        side: str,
        action: JunqiAction,
        hidden_pool: Counter[tuple[str, str]],
    ) -> float:
        if action.to_x is None or action.to_y is None:
            return -100000
        total = sum(hidden_pool.values())
        if total <= 0:
            return 0
        score = 0.0
        for (piece_side, kind), count in hidden_pool.items():
            probability = count / total
            value = PIECE_VALUES.get(kind, 0)
            if piece_side == side:
                if kind == FLAG:
                    score -= probability * 650
                elif kind == LANDMINE:
                    score += probability * 80
                elif is_movable_kind(kind):
                    score += probability * (value * 0.32)
            else:
                if kind == FLAG and self.rules.landmine_count(board, piece_side) == 0:
                    score += probability * 1800
                elif kind in {COMMANDER, BOMB}:
                    score -= probability * (value * 0.24)
                else:
                    score += probability * (value * 0.08)

        hidden_count = sum(1 for row in board for piece in row if piece is not None and not piece.revealed)
        mobile_count = sum(
            1
            for row in board
            for piece in row
            if piece is not None and piece.revealed and piece.side == side and is_movable_kind(piece.kind)
        )
        if mobile_count <= 1:
            score += 420
        if hidden_count > 20:
            score += 80
        score += self._position_score(action.to_x, action.to_y, side) * 0.35
        return score

    def _evaluate_board(self, board: Board, side_to_move: str, root_side: str) -> float:
        score = 0.0
        for y, row in enumerate(board):
            for x, piece in enumerate(row):
                if piece is None:
                    continue
                sign = 1 if piece.side == root_side else -1
                visibility = 1.0 if piece.revealed else 0.32
                score += sign * PIECE_VALUES.get(piece.kind, 0) * visibility
                if piece.revealed and is_movable_kind(piece.kind):
                    score += sign * self._position_score(x, y, piece.side) * 0.25
                if piece.kind == FLAG:
                    score += sign * self._flag_safety(board, piece.side, x, y)
        if side_to_move == root_side:
            score += 25
        return score

    def _position_score(self, x: int, y: int, side: str) -> float:
        score = 0.0
        if cell_type(x, y) == "camp":
            score += 90
        if (x, y) in HEADQUARTERS:
            score -= 35
        if x in {0, 4} or y in {1, 5, 6, 10}:
            score += 80
        advance = y if side == RED else (11 - y)
        score += advance * 18
        if x == 2:
            score += 24
        return score

    def _protect_flag_score(self, board: Board, side: str, x: int, y: int) -> float:
        flags = [
            (fx, fy)
            for fy, row in enumerate(board)
            for fx, piece in enumerate(row)
            if piece is not None and piece.side == side and piece.kind == FLAG and piece.revealed
        ]
        if not flags:
            return 0
        distance = min(abs(x - fx) + abs(y - fy) for fx, fy in flags)
        return max(0, 120 - distance * 30)

    def _adjacent_enemy_risk(self, board: Board, side: str, x: int, y: int, kind: str) -> float:
        risk = 0.0
        value = PIECE_VALUES.get(kind, 0)
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if not (0 <= nx < 5 and 0 <= ny < 12):
                continue
            piece = board[ny][nx]
            if piece is None or not piece.revealed or piece.side == side:
                continue
            enemy_value = PIECE_VALUES.get(piece.kind, 0)
            if piece.kind == BOMB:
                risk += value * 0.35
            elif enemy_value >= value:
                risk += enemy_value * 0.18
        return risk

    def _flag_safety(self, board: Board, side: str, x: int, y: int) -> float:
        mines = self.rules.landmine_count(board, side)
        nearby_defenders = 0
        for row in board:
            for piece in row:
                if piece is not None and piece.side == side and piece.kind in {LANDMINE, BOMB, ENGINEER}:
                    nearby_defenders += 1
        edge_bonus = 120 if (x, y) in HEADQUARTERS else 20
        return edge_bonus + mines * 180 + min(nearby_defenders, 5) * 20

    def _is_forced_win(self, board: Board, side: str, action: JunqiAction) -> bool:
        if action.kind != "attack" or action.to_x is None or action.to_y is None:
            return False
        target = board[action.to_y][action.to_x]
        return target is not None and target.revealed and target.side != side and target.kind == FLAG

    def _hidden_pool(self, board: Board, dead_counts: Counter[tuple[str, str]]) -> Counter[tuple[str, str]]:
        pool = initial_piece_counter()
        for row in board:
            for piece in row:
                if piece is not None and piece.revealed:
                    pool[(piece.side, piece.kind)] -= 1
        for key, count in dead_counts.items():
            pool[key] -= count
        return Counter({key: max(0, count) for key, count in pool.items() if count > 0})

    def _sample_hidden_board(self, board: Board, hidden_pool: Counter[tuple[str, str]]) -> Board:
        sampled = copy_board(board)
        hidden_points = [
            (x, y)
            for y, row in enumerate(sampled)
            for x, piece in enumerate(row)
            if piece is not None and not piece.revealed
        ]
        pool: list[tuple[str, str]] = []
        for key, count in hidden_pool.items():
            pool.extend([key] * count)
        self.rng.shuffle(pool)
        for (x, y), (side, kind) in zip(hidden_points, pool, strict=False):
            sampled[y][x] = Piece(side=side, kind=kind, revealed=False)
        return sampled

    def _summary(
        self,
        action: JunqiAction,
        score: float,
        candidate_count: int,
        simulations: int,
        hidden_pool: Counter[tuple[str, str]],
    ) -> str:
        unknown = sum(hidden_pool.values())
        if action.kind == "attack":
            intent = "优先选择高收益攻击或关键交换"
        elif action.kind == "move":
            intent = "占据线路、靠近敌旗或保护己方军旗"
        else:
            intent = "根据剩余隐藏棋池评估翻棋的信息收益和风险"
        return (
            f"最强 AI 评估 {candidate_count} 个合法候选，完成 {simulations} 次采样搜索；"
            f"当前推断隐藏棋池约 {unknown} 枚，选择{action_text(action)}，{intent}，评分 {score:.0f}。"
        )
