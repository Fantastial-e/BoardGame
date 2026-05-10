from dataclasses import dataclass, field
from threading import Lock
from uuid import uuid4

from app.games.xiangqi.ai import XiangqiAI, XiangqiAIResult
from app.games.xiangqi.constants import BLACK, GENERAL, RED, opponent, piece_kind, piece_side
from app.games.xiangqi.rules import Board, XiangqiMove, XiangqiRuleError, XiangqiRules, apply_move, create_board
from app.models.xiangqi import (
    ActorName,
    AILevel,
    GameMode,
    SideName,
    XiangqiAIMoveRequest,
    XiangqiGameStateResponse,
    XiangqiMoveModel,
    XiangqiMoveRecordModel,
    XiangqiMoveRequest,
    XiangqiMoveResponse,
    XiangqiNewGameRequest,
    XiangqiResetGameRequest,
)


@dataclass
class XiangqiMoveEntry:
    from_x: int
    from_y: int
    to_x: int
    to_y: int
    piece: str
    captured: str | None
    side: str
    by: ActorName
    move_number: int


@dataclass
class XiangqiSession:
    game_id: str
    mode: GameMode
    board: Board
    player_side: str
    ai_side: str | None
    ai_level: AILevel
    ai_depth: int
    current_turn: str | None
    status: str = "playing"
    winner: str | None = None
    moves: list[XiangqiMoveEntry] = field(default_factory=list)
    message: str | None = None
    ai_thinking_summary: str | None = None


class XiangqiGameNotFoundError(KeyError):
    pass


class XiangqiGameStateError(RuntimeError):
    pass


class XiangqiService:
    """中国象棋内存对局服务，支持人机与本地同屏双人模式。"""

    def __init__(self) -> None:
        self._games: dict[str, XiangqiSession] = {}
        self._lock = Lock()
        self._rules = XiangqiRules()

    def create_game(self, request: XiangqiNewGameRequest) -> XiangqiGameStateResponse:
        with self._lock:
            session = self._new_session(
                mode=request.mode,
                player_side=request.player_side,
                ai_level=request.ai_level,
                ai_depth=request.ai_depth,
            )
            self._games[session.game_id] = session
            if session.mode == "human_ai" and session.current_turn == session.ai_side:
                self._play_ai_turn(session)
            return self._state_response(session)

    def get_state(self, game_id: str) -> XiangqiGameStateResponse:
        with self._lock:
            return self._state_response(self._get_session(game_id))

    def player_move(self, request: XiangqiMoveRequest) -> XiangqiMoveResponse:
        with self._lock:
            session = self._get_session(request.game_id)
            if session.status != "playing":
                raise XiangqiGameStateError("游戏已经结束，不能继续走棋")
            if session.current_turn is None:
                raise XiangqiGameStateError("当前没有可行动阵营")

            if session.mode == "human_ai":
                if session.current_turn != session.player_side:
                    raise XiangqiGameStateError("当前不是玩家回合")
                side = session.player_side
            else:
                side = session.current_turn

            self._apply_move(
                session,
                XiangqiMove(request.from_x, request.from_y, request.to_x, request.to_y),
                side,
                "human",
            )
            ai_move: XiangqiMoveEntry | None = None
            if session.mode == "human_ai" and session.status == "playing" and session.current_turn == session.ai_side:
                ai_move = self._play_ai_turn(session)
            return self._state_response(session, ai_move=ai_move)

    def ai_move(self, request: XiangqiAIMoveRequest) -> XiangqiMoveResponse:
        with self._lock:
            session = self._get_session(request.game_id)
            if session.mode != "human_ai":
                raise XiangqiGameStateError("真人对抗模式没有 AI 回合")
            if session.status != "playing":
                raise XiangqiGameStateError("游戏已经结束，不能继续走棋")
            if session.current_turn != session.ai_side:
                raise XiangqiGameStateError("当前不是 AI 回合")
            ai_move = self._play_ai_turn(session)
            return self._state_response(session, ai_move=ai_move)

    def reset_game(self, request: XiangqiResetGameRequest) -> XiangqiGameStateResponse:
        with self._lock:
            previous = self._get_session(request.game_id)
            session = self._new_session(
                mode=request.mode or previous.mode,
                player_side=request.player_side or previous.player_side,
                ai_level=request.ai_level or previous.ai_level,
                ai_depth=request.ai_depth or previous.ai_depth,
                game_id=previous.game_id,
            )
            self._games[session.game_id] = session
            if session.mode == "human_ai" and session.current_turn == session.ai_side:
                self._play_ai_turn(session)
            return self._state_response(session)

    def _new_session(
        self,
        mode: GameMode,
        player_side: str,
        ai_level: AILevel,
        ai_depth: int,
        game_id: str | None = None,
    ) -> XiangqiSession:
        ai_side = opponent(player_side) if mode == "human_ai" else None
        return XiangqiSession(
            game_id=game_id or str(uuid4()),
            mode=mode,
            board=create_board(),
            player_side=player_side,
            ai_side=ai_side,
            ai_level=ai_level,
            ai_depth=ai_depth,
            current_turn=RED,
            message="红方先行",
        )

    def _get_session(self, game_id: str) -> XiangqiSession:
        try:
            return self._games[game_id]
        except KeyError as exc:
            raise XiangqiGameNotFoundError("未找到该中国象棋对局") from exc

    def _play_ai_turn(self, session: XiangqiSession) -> XiangqiMoveEntry:
        if session.ai_side is None:
            raise XiangqiGameStateError("当前模式没有 AI")
        result: XiangqiAIResult = XiangqiAI().choose_move(
            session.board,
            session.ai_side,
            level=session.ai_level,
            depth=session.ai_depth,
        )
        entry = self._apply_move(session, result.move, session.ai_side, "ai")
        session.ai_thinking_summary = result.summary
        return entry

    def _apply_move(self, session: XiangqiSession, move: XiangqiMove, side: str, by: ActorName) -> XiangqiMoveEntry:
        self._rules.validate_move(
            session.board,
            move,
            side,
            enforce_king_safety=False,
        )
        piece = session.board[move.from_y][move.from_x]
        if piece is None:
            raise XiangqiRuleError("起点没有棋子")
        captured = apply_move(session.board, move)
        entry = XiangqiMoveEntry(
            from_x=move.from_x,
            from_y=move.from_y,
            to_x=move.to_x,
            to_y=move.to_y,
            piece=piece,
            captured=captured,
            side=side,
            by=by,
            move_number=len(session.moves) + 1,
        )
        session.moves.append(entry)
        self._update_result(session, side, captured)
        return entry

    def _update_result(self, session: XiangqiSession, side: str, captured: str | None) -> None:
        enemy = opponent(side)
        if captured is not None and piece_kind(captured) == GENERAL:
            session.status = "finished"
            session.winner = side
            session.current_turn = None
            session.message = f"{self._side_text(side)}吃掉将帅，获得胜利"
            return

        session.current_turn = enemy
        session.message = f"轮到{self._side_text(enemy)}走棋"

    def _state_response(self, session: XiangqiSession, ai_move: XiangqiMoveEntry | None = None) -> XiangqiMoveResponse:
        legal_moves: list[XiangqiMoveModel] = []
        in_check: str | None = None
        if session.current_turn is not None and session.status == "playing":
            legal_moves = [
                self._move_option_model(move)
                for move in self._rules.generate_legal_moves(
                    session.board,
                    session.current_turn,
                    enforce_king_safety=False,
                )
            ]

        return XiangqiMoveResponse(
            game_id=session.game_id,
            mode=session.mode,
            board=[row[:] for row in session.board],
            player_side=session.player_side,  # type: ignore[arg-type]
            ai_side=session.ai_side,  # type: ignore[arg-type]
            ai_level=session.ai_level,
            ai_depth=session.ai_depth,
            current_turn=session.current_turn,  # type: ignore[arg-type]
            status=session.status,  # type: ignore[arg-type]
            winner=session.winner,  # type: ignore[arg-type]
            in_check=in_check,  # type: ignore[arg-type]
            last_move=self._move_record_model(session.moves[-1]) if session.moves else None,
            moves=[self._move_record_model(move) for move in session.moves],
            legal_moves=legal_moves,
            message=session.message,
            ai_thinking_summary=session.ai_thinking_summary,
            ai_move=self._move_record_model(ai_move) if ai_move else None,
        )

    def _move_option_model(self, move: XiangqiMove) -> XiangqiMoveModel:
        return XiangqiMoveModel(
            from_x=move.from_x,
            from_y=move.from_y,
            to_x=move.to_x,
            to_y=move.to_y,
        )

    def _move_record_model(self, move: XiangqiMoveEntry) -> XiangqiMoveRecordModel:
        return XiangqiMoveRecordModel(
            from_x=move.from_x,
            from_y=move.from_y,
            to_x=move.to_x,
            to_y=move.to_y,
            piece=move.piece,
            captured=move.captured,
            side=move.side,  # type: ignore[arg-type]
            by=move.by,
            move_number=move.move_number,
        )

    def _side_text(self, side: str) -> str:
        return "红方" if side == RED else "黑方"


xiangqi_service = XiangqiService()
