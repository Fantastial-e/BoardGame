from dataclasses import dataclass
import math
import time

from app.games.gomoku.ai_base import AIMoveResult
from app.games.gomoku.constants import EMPTY, opponent
from app.games.gomoku.evaluator import GomokuEvaluator
from app.games.gomoku.rules import Board, Point, board_has_stone, find_winning_line, would_win
from app.games.gomoku.zobrist import ZobristHasher

EXACT = "exact"
LOWER_BOUND = "lower"
UPPER_BOUND = "upper"

WIN_SCORE = 100_000_000
INF = 10**12


@dataclass
class TranspositionEntry:
    depth: int
    value: int
    flag: str
    best_move: Point | None


class SearchTimeout(RuntimeError):
    pass


class ExpertAI:
    """传统五子棋 AI：威胁识别 + 迭代加深 negamax + alpha-beta。"""

    name = "ExpertAI"

    def __init__(self) -> None:
        self.evaluator = GomokuEvaluator(candidate_radius=2)
        self.hasher = ZobristHasher()
        self.transposition_table: dict[tuple[int, int], TranspositionEntry] = {}
        self.deadline = 0.0
        self.nodes = 0

    def choose_move(
        self,
        board: Board,
        color: int,
        time_limit_seconds: float = 5.0,
        max_depth: int | None = None,
    ) -> AIMoveResult:
        started_at = time.perf_counter()
        self.deadline = started_at + max(0.2, time_limit_seconds)
        self.nodes = 0

        if not board_has_stone(board):
            center = len(board) // 2
            return AIMoveResult(
                move=(center, center),
                summary="空棋盘优先占据天元，获得最大方向延展空间。",
                score=0,
                depth_reached=0,
                nodes=0,
                principal_variation=[(center, center)],
            )

        immediate_win = self._find_immediate_win(board, color)
        if immediate_win is not None:
            x, y = immediate_win
            return AIMoveResult(
                move=immediate_win,
                summary=self.evaluator.explain_choice(board, x, y, color),
                score=WIN_SCORE,
                depth_reached=0,
                nodes=self.nodes,
                principal_variation=[immediate_win],
            )

        forced_block = self._find_immediate_win(board, opponent(color))
        if forced_block is not None:
            x, y = forced_block
            return AIMoveResult(
                move=forced_block,
                summary=self.evaluator.explain_choice(board, x, y, color),
                score=WIN_SCORE - 1,
                depth_reached=0,
                nodes=self.nodes,
                principal_variation=[forced_block],
            )

        forcing_move = self._find_forcing_threat(board, color)
        if forcing_move is not None:
            x, y = forcing_move
            return AIMoveResult(
                move=forcing_move,
                summary=self.evaluator.explain_choice(board, x, y, color),
                score=self.evaluator.evaluate_move_priority(board, x, y, color),
                depth_reached=1,
                nodes=self.nodes,
                principal_variation=[forcing_move],
            )

        target_depth = max_depth or self._depth_for_time(time_limit_seconds)
        root_hash = self.hasher.hash_board(board)
        best_move: Point | None = None
        best_score = -INF
        depth_reached = 0

        for depth in range(1, target_depth + 1):
            try:
                score, move = self._search_root(board, color, depth, root_hash)
            except SearchTimeout:
                break
            if move is not None:
                best_score = score
                best_move = move
                depth_reached = depth
            if abs(best_score) >= WIN_SCORE:
                break

        if best_move is None:
            candidates = self.evaluator.ordered_candidates(board, color, limit=1)
            best_move = candidates[0]
            best_score = self.evaluator.evaluate_move_priority(board, best_move[0], best_move[1], color)

        pv = self._principal_variation(board, color, self.hasher.hash_board(board), depth_reached)
        x, y = best_move
        elapsed = time.perf_counter() - started_at
        summary = (
            f"{self.evaluator.explain_choice(board, x, y, color)} "
            f"搜索完成深度 {depth_reached}，评估节点 {self.nodes}，耗时 {elapsed:.2f}s。"
        )
        return AIMoveResult(
            move=best_move,
            summary=summary,
            score=int(best_score),
            depth_reached=depth_reached,
            nodes=self.nodes,
            principal_variation=pv or [best_move],
        )

    def _search_root(self, board: Board, color: int, depth: int, board_hash: int) -> tuple[int, Point | None]:
        self._check_timeout()
        tt_entry = self.transposition_table.get((board_hash, color))
        tt_best = tt_entry.best_move if tt_entry else None
        limit = self._candidate_limit(depth, root=True)
        moves = self.evaluator.ordered_candidates(board, color, limit=limit, tt_best=tt_best)

        best_score = -INF
        best_move: Point | None = None
        alpha = -INF
        beta = INF

        for x, y in moves:
            self._check_timeout()
            board[y][x] = color
            child_hash = self.hasher.apply_move(board_hash, x, y, color)
            if find_winning_line(board, x, y):
                score = WIN_SCORE + depth
            else:
                score = -self._negamax(
                    board,
                    opponent(color),
                    depth - 1,
                    -beta,
                    -alpha,
                    child_hash,
                )
            board[y][x] = EMPTY

            if score > best_score:
                best_score = score
                best_move = (x, y)
            alpha = max(alpha, best_score)

        self.transposition_table[(board_hash, color)] = TranspositionEntry(
            depth=depth,
            value=int(best_score),
            flag=EXACT,
            best_move=best_move,
        )
        return int(best_score), best_move

    def _negamax(
        self,
        board: Board,
        color: int,
        depth: int,
        alpha: int,
        beta: int,
        board_hash: int,
    ) -> int:
        self._check_timeout()
        self.nodes += 1

        if depth <= 0:
            return self.evaluator.evaluate_board(board, color)

        alpha_original = alpha
        key = (board_hash, color)
        entry = self.transposition_table.get(key)
        if entry is not None and entry.depth >= depth:
            if entry.flag == EXACT:
                return entry.value
            if entry.flag == LOWER_BOUND:
                alpha = max(alpha, entry.value)
            elif entry.flag == UPPER_BOUND:
                beta = min(beta, entry.value)
            if alpha >= beta:
                return entry.value

        tt_best = entry.best_move if entry else None
        moves = self.evaluator.ordered_candidates(
            board,
            color,
            limit=self._candidate_limit(depth),
            tt_best=tt_best,
        )
        if not moves:
            return 0

        best_score = -INF
        best_move: Point | None = None

        for x, y in moves:
            self._check_timeout()
            board[y][x] = color
            child_hash = self.hasher.apply_move(board_hash, x, y, color)
            if find_winning_line(board, x, y):
                score = WIN_SCORE + depth
            else:
                score = -self._negamax(
                    board,
                    opponent(color),
                    depth - 1,
                    -beta,
                    -alpha,
                    child_hash,
                )
            board[y][x] = EMPTY

            if score > best_score:
                best_score = score
                best_move = (x, y)
            alpha = max(alpha, best_score)
            if alpha >= beta:
                break

        flag = EXACT
        if best_score <= alpha_original:
            flag = UPPER_BOUND
        elif best_score >= beta:
            flag = LOWER_BOUND

        self.transposition_table[key] = TranspositionEntry(
            depth=depth,
            value=int(best_score),
            flag=flag,
            best_move=best_move,
        )
        return int(best_score)

    def _find_immediate_win(self, board: Board, color: int) -> Point | None:
        candidates = self.evaluator.generate_candidates(board, radius=2)
        ordered = sorted(
            candidates,
            key=lambda point: self.evaluator.evaluate_move_priority(board, point[0], point[1], color),
            reverse=True,
        )
        for x, y in ordered:
            self.nodes += 1
            if would_win(board, x, y, color):
                return (x, y)
        return None

    def _find_forcing_threat(self, board: Board, color: int) -> Point | None:
        """VCF/VCT 雏形：优先选择能产生强制应手的战术点。"""
        enemy = opponent(color)
        best_move: Point | None = None
        best_score = -math.inf
        for x, y in self.evaluator.ordered_candidates(board, color, limit=12):
            self.nodes += 1
            own = self.evaluator.analyze_move(board, x, y, color)
            enemy_reply = self.evaluator.analyze_move(board, x, y, enemy)
            strong_attack = (
                own.counts.get("open_four", 0)
                + own.counts.get("four_three", 0)
                + own.counts.get("double_open_three", 0)
            )
            strong_defense = (
                enemy_reply.counts.get("open_four", 0)
                + enemy_reply.counts.get("four_three", 0)
                + enemy_reply.counts.get("double_open_three", 0)
            )
            if strong_attack or strong_defense:
                score = own.score + int(enemy_reply.score * 1.1)
                if score > best_score:
                    best_score = score
                    best_move = (x, y)
        return best_move

    def _principal_variation(self, board: Board, color: int, board_hash: int, depth: int) -> list[Point]:
        pv: list[Point] = []
        played: list[Point] = []
        current_color = color
        current_hash = board_hash
        try:
            for _ in range(max(depth, 0)):
                entry = self.transposition_table.get((current_hash, current_color))
                if entry is None or entry.best_move is None:
                    break
                x, y = entry.best_move
                if board[y][x] != EMPTY:
                    break
                pv.append((x, y))
                board[y][x] = current_color
                played.append((x, y))
                current_hash = self.hasher.apply_move(current_hash, x, y, current_color)
                current_color = opponent(current_color)
        finally:
            color_to_undo = color
            for x, y in played:
                board[y][x] = EMPTY
                color_to_undo = opponent(color_to_undo)
        return pv

    def _candidate_limit(self, depth: int, root: bool = False) -> int:
        if root:
            return 18 if depth <= 2 else 14
        if depth >= 4:
            return 9
        if depth == 3:
            return 10
        if depth == 2:
            return 12
        return 16

    def _depth_for_time(self, time_limit_seconds: float) -> int:
        if time_limit_seconds <= 2.5:
            return 3
        if time_limit_seconds <= 6:
            return 4
        return 5

    def _check_timeout(self) -> None:
        if time.perf_counter() >= self.deadline:
            raise SearchTimeout
