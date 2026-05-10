from __future__ import annotations

from dataclasses import dataclass
import random

from app.games.go.analyzer import GoBoardAnalyzer
from app.games.go.candidates import GoCandidateGenerator
from app.games.go.constants import EMPTY
from app.games.go.evaluation import GoEvaluator, MoveEvaluation
from app.games.go.mcts import GoMCTS
from app.games.go.rules import Board, GoRules, Point


@dataclass(frozen=True)
class GoAIResult:
    move: Point | None
    summary: str
    score: int
    candidates: int


class GoAI:
    """Pure-Python traditional Go AI.

    The engine deliberately avoids neural networks and external Go engines. It
    combines tactical candidate generation, static evaluation, and a lightweight
    Monte-Carlo search for hard mode. The goal is solid amateur-style behavior,
    not KataGo/AlphaGo-level strength.
    """

    def __init__(self, board_size: int = 19, seed: int | None = None) -> None:
        self.board_size = board_size
        self.rules = GoRules(board_size)
        self.generator = GoCandidateGenerator(board_size)
        self.evaluator = GoEvaluator(board_size)
        self.rng = random.Random(seed)
        self.seed = seed

    def choose_move(
        self,
        board: Board,
        color: int,
        level: str = "normal",
        ko_banned_hash: str | None = None,
    ) -> GoAIResult:
        limit = self._candidate_limit(level)
        candidates = self.generator.generate(board, color, ko_banned_hash=ko_banned_hash, limit=limit)
        if not candidates:
            return GoAIResult(None, "AI 没有有价值的合法落点，选择 Pass。", 0, 0)

        if level == "easy":
            return self._choose_easy(board, color, candidates, ko_banned_hash)
        if level == "hard":
            return self._choose_hard(board, color, candidates, ko_banned_hash)
        return self._choose_normal(board, color, candidates, ko_banned_hash)

    def _choose_easy(
        self,
        board: Board,
        color: int,
        candidates: list[Point],
        ko_banned_hash: str | None,
    ) -> GoAIResult:
        evaluations = self._rank_moves(board, color, candidates[:18], ko_banned_hash)
        safe = [
            item for item in evaluations
            if not item.features.self_atari and not item.features.eye_fill
        ]
        pool = safe[:8] or evaluations[:8]
        choice = self.rng.choice(pool)
        summary = f"简单难度在 {len(pool)} 个较安全候选点中选择，{self._reason_text(choice)}。"
        return GoAIResult(choice.move, summary, choice.score, len(candidates))

    def _choose_normal(
        self,
        board: Board,
        color: int,
        candidates: list[Point],
        ko_banned_hash: str | None,
    ) -> GoAIResult:
        ranked = self._rank_moves(board, color, candidates, ko_banned_hash)
        if not ranked:
            return GoAIResult(None, "AI 没有合法候选点，选择 Pass。", 0, len(candidates))
        best = ranked[0]
        summary = f"普通难度评估 {len(ranked)} 个候选点，选择{self._point_text(best.move)}，{self._reason_text(best)}。"
        return GoAIResult(best.move, summary, best.score, len(candidates))

    def _choose_hard(
        self,
        board: Board,
        color: int,
        candidates: list[Point],
        ko_banned_hash: str | None,
    ) -> GoAIResult:
        ranked = self._rank_moves(board, color, candidates, ko_banned_hash)
        if not ranked:
            return GoAIResult(None, "AI 没有合法候选点，选择 Pass。", 0, len(candidates))

        urgent = self._urgent_tactical_move(ranked)
        if urgent is not None:
            summary = f"困难难度发现强制战术点{self._point_text(urgent.move)}，{self._reason_text(urgent)}。"
            return GoAIResult(urgent.move, summary, urgent.score, len(candidates))

        search_candidates = [item.move for item in ranked[: self._mcts_candidate_limit()]]
        mcts = GoMCTS(self.board_size, seed=self.seed)
        result = mcts.search(board, color, search_candidates, ko_banned_hash=ko_banned_hash)
        if result is None:
            best = ranked[0]
            summary = f"困难难度回退到静态评估，选择{self._point_text(best.move)}，{self._reason_text(best)}。"
            return GoAIResult(best.move, summary, best.score, len(candidates))

        chosen_eval = next((item for item in ranked if item.move == result.move), ranked[0])
        score = int(result.win_rate * 1000 + result.static_score * 0.2)
        summary = (
            f"困难难度评估 {len(candidates)} 个候选点，完成 {result.nodes} 次轻量 MCTS 模拟，"
            f"选择{self._point_text(result.move)}，胜率估计 {result.win_rate:.0%}，{self._reason_text(chosen_eval)}。"
        )
        return GoAIResult(result.move, summary, score, len(candidates))

    def _rank_moves(
        self,
        board: Board,
        color: int,
        candidates: list[Point],
        ko_banned_hash: str | None,
    ) -> list[MoveEvaluation]:
        analyzer = GoBoardAnalyzer(board)
        ranked: list[MoveEvaluation] = []
        seen: set[Point] = set()
        for move in candidates:
            if move in seen or board[move[1]][move[0]] != EMPTY:
                continue
            seen.add(move)
            try:
                ranked.append(self.evaluator.evaluate_move(board, move, color, ko_banned_hash, analyzer))
            except ValueError:
                continue
        ranked.sort(key=lambda item: item.score, reverse=True)
        return ranked

    def _urgent_tactical_move(self, ranked: list[MoveEvaluation]) -> MoveEvaluation | None:
        best = ranked[0]
        features = best.features
        if features.captured_count >= 2:
            return best
        if features.rescued_size >= 3 and not features.self_atari:
            return best
        if features.captured_count >= 1 and best.score - ranked[min(1, len(ranked) - 1)].score > 120:
            return best
        return None

    def _candidate_limit(self, level: str) -> int:
        if level == "easy":
            return 20 if self.board_size >= 19 else 14
        if level == "hard":
            if self.board_size >= 19:
                return 64
            if self.board_size == 13:
                return 48
            return 34
        if self.board_size >= 19:
            return 40
        if self.board_size == 13:
            return 32
        return 24

    def _mcts_candidate_limit(self) -> int:
        if self.board_size >= 19:
            return 18
        if self.board_size == 13:
            return 14
        return 10

    def _reason_text(self, evaluation: MoveEvaluation) -> str:
        return "；".join(evaluation.reasons[:3])

    def _point_text(self, point: Point) -> str:
        return f"({point[0] + 1}, {point[1] + 1})"
