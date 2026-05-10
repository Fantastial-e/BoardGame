from __future__ import annotations

from dataclasses import dataclass, field
from threading import Lock
from uuid import uuid4

from app.games.go.ai import GoAI, GoAIResult
from app.games.go.constants import BLACK, COLOR_TO_NAME, NAME_TO_COLOR, WHITE, opponent
from app.games.go.rules import Board, GoRuleError, GoRules, GoScoreResult, board_hash, create_board
from app.models.go import (
    AILevel,
    ActorName,
    ColorName,
    GameMode,
    GoAIMoveRequest,
    GoGameStateResponse,
    GoMoveRecordModel,
    GoMoveRequest,
    GoMoveResponse,
    GoNewGameRequest,
    GoPassRequest,
    GoResetGameRequest,
    GoResignRequest,
    GoScoreModel,
    GoScoreRequest,
    MoveKind,
)


@dataclass
class GoMoveEntry:
    x: int | None
    y: int | None
    color: int
    by: ActorName
    kind: MoveKind
    move_number: int
    captured_count: int = 0


@dataclass
class GoSession:
    game_id: str
    board_size: int
    mode: GameMode
    board: Board
    player_color: int
    ai_color: int | None
    ai_level: AILevel | None
    current_turn: int | None
    black_captures: int = 0
    white_captures: int = 0
    pass_count: int = 0
    board_hash_history: list[str] = field(default_factory=list)
    ko_banned_hash: str | None = None
    status: str = "playing"
    winner: int | str | None = None
    last_score: GoScoreResult | None = None
    moves: list[GoMoveEntry] = field(default_factory=list)
    message: str | None = None
    ai_thinking_summary: str | None = None


class GoGameNotFoundError(KeyError):
    pass


class GoGameStateError(RuntimeError):
    pass


class GoService:
    """围棋内存对局服务，支持本地真人对抗和人机对战。"""

    def __init__(self) -> None:
        self._games: dict[str, GoSession] = {}
        self._lock = Lock()

    def create_game(self, request: GoNewGameRequest) -> GoGameStateResponse:
        with self._lock:
            session = self._new_session(
                board_size=request.board_size,
                mode=request.mode,
                player_color_name=request.player_color,
                ai_level=request.ai_level or "normal",
            )
            self._games[session.game_id] = session
            if session.mode == "human_vs_ai" and session.current_turn == session.ai_color:
                self._play_ai_turn(session)
            return self._state_response(session)

    def get_state(self, game_id: str) -> GoGameStateResponse:
        with self._lock:
            return self._state_response(self._get_session(game_id))

    def player_move(self, request: GoMoveRequest) -> GoMoveResponse:
        with self._lock:
            session = self._get_session(request.game_id)
            color = self._controllable_color(session)
            self._apply_move(session, request.x, request.y, color, "human")
            ai_move = self._auto_ai_if_needed(session)
            return self._state_response(session, ai_move=ai_move)

    def pass_turn(self, request: GoPassRequest) -> GoMoveResponse:
        with self._lock:
            session = self._get_session(request.game_id)
            color = self._controllable_color(session)
            self._apply_pass(session, color, "human")
            ai_move = self._auto_ai_if_needed(session)
            return self._state_response(session, ai_move=ai_move)

    def resign(self, request: GoResignRequest) -> GoMoveResponse:
        with self._lock:
            session = self._get_session(request.game_id)
            color = self._controllable_color(session)
            self._apply_resign(session, color, "human")
            return self._state_response(session)

    def ai_move(self, request: GoAIMoveRequest) -> GoMoveResponse:
        with self._lock:
            session = self._get_session(request.game_id)
            if session.mode != "human_vs_ai":
                raise GoGameStateError("真人对抗模式没有 AI 回合")
            if session.status != "playing":
                raise GoGameStateError("游戏已经结束，不能继续落子")
            if session.current_turn != session.ai_color:
                raise GoGameStateError("当前不是 AI 回合")
            ai_move = self._play_ai_turn(session)
            return self._state_response(session, ai_move=ai_move)

    def reset_game(self, request: GoResetGameRequest) -> GoGameStateResponse:
        with self._lock:
            previous = self._get_session(request.game_id)
            session = self._new_session(
                board_size=request.board_size or previous.board_size,
                mode=request.mode or previous.mode,
                player_color_name=request.player_color or self._color_name(previous.player_color),
                ai_level=request.ai_level or previous.ai_level or "normal",
                game_id=previous.game_id,
            )
            self._games[session.game_id] = session
            if session.mode == "human_vs_ai" and session.current_turn == session.ai_color:
                self._play_ai_turn(session)
            return self._state_response(session)

    def score_game(self, request: GoScoreRequest) -> GoScoreModel:
        with self._lock:
            session = self._get_session(request.game_id)
            score = self._score(session)
            session.last_score = score
            return self._score_model(score)

    def _new_session(
        self,
        board_size: int,
        mode: GameMode,
        player_color_name: ColorName,
        ai_level: AILevel,
        game_id: str | None = None,
    ) -> GoSession:
        player_color = NAME_TO_COLOR[player_color_name]
        ai_color = opponent(player_color) if mode == "human_vs_ai" else None
        board = create_board(board_size)
        return GoSession(
            game_id=game_id or str(uuid4()),
            board_size=board_size,
            mode=mode,
            board=board,
            player_color=player_color,
            ai_color=ai_color,
            ai_level=ai_level if mode == "human_vs_ai" else None,
            current_turn=BLACK,
            board_hash_history=[board_hash(board)],
            message="黑方先行",
        )

    def _get_session(self, game_id: str) -> GoSession:
        try:
            return self._games[game_id]
        except KeyError as exc:
            raise GoGameNotFoundError("未找到该围棋对局") from exc

    def _controllable_color(self, session: GoSession) -> int:
        if session.status != "playing":
            raise GoGameStateError("游戏已经结束，不能继续落子")
        if session.current_turn is None:
            raise GoGameStateError("当前没有可行动方")
        if session.mode == "human_vs_ai" and session.current_turn != session.player_color:
            raise GoGameStateError("当前不是玩家回合")
        return session.current_turn if session.mode == "human_vs_human" else session.player_color

    def _apply_move(self, session: GoSession, x: int, y: int, color: int, by: ActorName) -> GoMoveEntry:
        rules = GoRules(session.board_size)
        previous_hash = board_hash(session.board)
        result = rules.play_move(session.board, x, y, color, ko_banned_hash=session.ko_banned_hash)
        session.board = result.board
        session.board_hash_history.append(result.board_hash)
        session.ko_banned_hash = previous_hash
        captured_count = len(result.captured)
        if color == BLACK:
            session.black_captures += captured_count
        else:
            session.white_captures += captured_count
        session.pass_count = 0
        entry = self._record_move(session, x, y, color, by, "move", captured_count)
        session.current_turn = opponent(color)
        session.message = f"轮到{self._color_text(session.current_turn)}落子"
        return entry

    def _apply_pass(self, session: GoSession, color: int, by: ActorName) -> GoMoveEntry:
        session.ko_banned_hash = None
        session.pass_count += 1
        entry = self._record_move(session, None, None, color, by, "pass", 0)
        if session.pass_count >= 2:
            score = self._score(session)
            session.last_score = score
            session.status = "finished"
            session.winner = score.winner
            session.current_turn = None
            session.message = "双方连续 Pass，对局结束，已生成简化计分结果"
            return entry
        session.current_turn = opponent(color)
        session.message = f"{self._color_text(color)}选择 Pass，轮到{self._color_text(session.current_turn)}"
        return entry

    def _apply_resign(self, session: GoSession, color: int, by: ActorName) -> GoMoveEntry:
        entry = self._record_move(session, None, None, color, by, "resign", 0)
        winner = opponent(color)
        session.status = "finished"
        session.winner = winner
        session.current_turn = None
        session.message = f"{self._color_text(color)}认输，{self._color_text(winner)}获胜"
        return entry

    def _record_move(
        self,
        session: GoSession,
        x: int | None,
        y: int | None,
        color: int,
        by: ActorName,
        kind: MoveKind,
        captured_count: int,
    ) -> GoMoveEntry:
        entry = GoMoveEntry(
            x=x,
            y=y,
            color=color,
            by=by,
            kind=kind,
            move_number=len(session.moves) + 1,
            captured_count=captured_count,
        )
        session.moves.append(entry)
        return entry

    def _auto_ai_if_needed(self, session: GoSession) -> GoMoveEntry | None:
        if session.mode == "human_vs_ai" and session.status == "playing" and session.current_turn == session.ai_color:
            return self._play_ai_turn(session)
        return None

    def _play_ai_turn(self, session: GoSession) -> GoMoveEntry:
        if session.ai_color is None:
            raise GoGameStateError("当前对局没有可用 AI")
        result: GoAIResult = GoAI(session.board_size).choose_move(
            session.board,
            session.ai_color,
            level=session.ai_level or "normal",
            ko_banned_hash=session.ko_banned_hash,
        )
        session.ai_thinking_summary = result.summary
        if result.move is None:
            return self._apply_pass(session, session.ai_color, "ai")
        return self._apply_move(session, result.move[0], result.move[1], session.ai_color, "ai")

    def _score(self, session: GoSession) -> GoScoreResult:
        return GoRules(session.board_size).estimate_score(
            session.board,
            black_captures=session.black_captures,
            white_captures=session.white_captures,
        )

    def _state_response(self, session: GoSession, ai_move: GoMoveEntry | None = None) -> GoMoveResponse:
        needs_ai_move = (
            session.mode == "human_vs_ai"
            and session.status == "playing"
            and session.ai_color is not None
            and session.current_turn == session.ai_color
        )
        return GoMoveResponse(
            game_id=session.game_id,
            board_size=session.board_size,
            mode=session.mode,
            board=[row[:] for row in session.board],
            player_color=self._color_name(session.player_color),
            ai_color=self._color_name(session.ai_color) if session.ai_color else None,
            ai_level=session.ai_level,
            current_turn=self._color_name(session.current_turn) if session.current_turn else None,
            status=session.status,  # type: ignore[arg-type]
            winner=self._winner_name(session.winner),  # type: ignore[arg-type]
            last_move=self._move_model(session.moves[-1]) if session.moves else None,
            moves=[self._move_model(move) for move in session.moves],
            black_captures=session.black_captures,
            white_captures=session.white_captures,
            pass_count=session.pass_count,
            needs_ai_move=needs_ai_move,
            score=self._score_model(session.last_score) if session.last_score else None,
            message=session.message,
            ai_thinking_summary=session.ai_thinking_summary if session.mode == "human_vs_ai" else None,
            ai_move=self._move_model(ai_move) if ai_move else None,
        )

    def _move_model(self, move: GoMoveEntry) -> GoMoveRecordModel:
        return GoMoveRecordModel(
            x=move.x,
            y=move.y,
            color=self._color_name(move.color),
            by=move.by,
            kind=move.kind,
            move_number=move.move_number,
            captured_count=move.captured_count,
        )

    def _score_model(self, score: GoScoreResult) -> GoScoreModel:
        return GoScoreModel(
            black_stones=score.black_stones,
            white_stones=score.white_stones,
            black_captures=score.black_captures,
            white_captures=score.white_captures,
            black_territory=score.black_territory,
            white_territory=score.white_territory,
            neutral_points=score.neutral_points,
            black_score=score.black_score,
            white_score=score.white_score,
            winner=self._winner_name(score.winner),  # type: ignore[arg-type]
        )

    def _color_name(self, color: int) -> ColorName:
        if color not in COLOR_TO_NAME:
            raise ValueError("未知棋子颜色")
        return COLOR_TO_NAME[color]  # type: ignore[return-value]

    def _winner_name(self, winner: int | str | None) -> str | None:
        if winner is None:
            return None
        if winner == "draw":
            return "draw"
        return self._color_name(winner)

    def _color_text(self, color: int | None) -> str:
        if color == BLACK:
            return "黑方"
        if color == WHITE:
            return "白方"
        return "无"


go_service = GoService()
