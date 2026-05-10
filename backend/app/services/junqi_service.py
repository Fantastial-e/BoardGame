from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from threading import Lock
from uuid import uuid4

from app.games.junqi.ai import JunqiAI, JunqiAIResult
from app.games.junqi.constants import (
    BLUE,
    PIECE_LABELS,
    PLAYER_ONE,
    PLAYER_TWO,
    RED,
    Piece,
    opponent_player,
    opponent_side,
)
from app.games.junqi.rules import AppliedAction, Board, JunqiAction, JunqiRuleError, JunqiRules, cell_type, create_board
from app.models.junqi import (
    ActorName,
    GameMode,
    JunqiAIMoveRequest,
    JunqiActionModel,
    JunqiActionRequest,
    JunqiActionResponse,
    JunqiCellModel,
    JunqiGameStateResponse,
    JunqiMoveRecordModel,
    JunqiNewGameRequest,
    JunqiPieceModel,
    JunqiResetGameRequest,
    JunqiResignRequest,
    PlayerName,
    SideName,
)


@dataclass
class JunqiMoveEntry:
    action: JunqiAction
    player: str
    side: str | None
    by: ActorName
    move_number: int
    piece: Piece | None = None
    captured: Piece | None = None
    note: str | None = None


@dataclass
class JunqiSession:
    game_id: str
    mode: GameMode
    board: Board
    current_player: str | None
    ai_time_limit_seconds: float
    player_sides: dict[str, str | None] = field(default_factory=lambda: {PLAYER_ONE: None, PLAYER_TWO: None})
    status: str = "playing"
    winner_player: str | None = None
    winner_side: str | None = None
    moves: list[JunqiMoveEntry] = field(default_factory=list)
    dead_counts: Counter[tuple[str, str]] = field(default_factory=Counter)
    message: str | None = None
    ai_thinking_summary: str | None = None


class JunqiGameNotFoundError(KeyError):
    pass


class JunqiGameStateError(RuntimeError):
    pass


class JunqiService:
    """翻棋军棋内存对局服务，支持本地双人与人机对战。"""

    def __init__(self) -> None:
        self._games: dict[str, JunqiSession] = {}
        self._lock = Lock()
        self._rules = JunqiRules()

    def create_game(self, request: JunqiNewGameRequest) -> JunqiGameStateResponse:
        with self._lock:
            session = self._new_session(
                mode=request.mode,
                ai_time_limit_seconds=request.ai_time_limit_seconds,
                seed=request.seed,
            )
            self._games[session.game_id] = session
            return self._state_response(session)

    def get_state(self, game_id: str) -> JunqiGameStateResponse:
        with self._lock:
            return self._state_response(self._get_session(game_id))

    def player_action(self, request: JunqiActionRequest) -> JunqiActionResponse:
        with self._lock:
            session = self._get_session(request.game_id)
            action = self._request_action(request)
            if action.kind == "resign":
                player = self._controllable_player(session)
                entry = self._apply_resign(session, player, "human")
                return self._state_response(session, last_override=entry)
            player = self._controllable_player(session)
            entry = self._apply_action(session, action, player, "human")
            ai_entry = self._auto_ai_if_needed(session)
            return self._state_response(session, ai_action=ai_entry or None, last_override=entry if not ai_entry else None)

    def resign(self, request: JunqiResignRequest) -> JunqiActionResponse:
        with self._lock:
            session = self._get_session(request.game_id)
            player = self._controllable_player(session)
            entry = self._apply_resign(session, player, "human")
            return self._state_response(session, last_override=entry)

    def ai_move(self, request: JunqiAIMoveRequest) -> JunqiActionResponse:
        with self._lock:
            session = self._get_session(request.game_id)
            if session.mode != "human_ai":
                raise JunqiGameStateError("真人对抗模式没有 AI 回合")
            if session.status != "playing":
                raise JunqiGameStateError("游戏已经结束，不能继续行动")
            if session.current_player != PLAYER_TWO:
                raise JunqiGameStateError("当前不是 AI 回合")
            ai_entry = self._play_ai_turn(session)
            return self._state_response(session, ai_action=ai_entry)

    def reset_game(self, request: JunqiResetGameRequest) -> JunqiGameStateResponse:
        with self._lock:
            previous = self._get_session(request.game_id)
            session = self._new_session(
                mode=request.mode or previous.mode,
                ai_time_limit_seconds=request.ai_time_limit_seconds or previous.ai_time_limit_seconds,
                game_id=previous.game_id,
                seed=request.seed,
            )
            self._games[session.game_id] = session
            return self._state_response(session)

    def _new_session(
        self,
        mode: GameMode,
        ai_time_limit_seconds: float,
        game_id: str | None = None,
        seed: int | None = None,
    ) -> JunqiSession:
        return JunqiSession(
            game_id=game_id or str(uuid4()),
            mode=mode,
            board=create_board(seed=seed),
            current_player=PLAYER_ONE,
            ai_time_limit_seconds=ai_time_limit_seconds,
            message="先手玩家请翻开第一枚棋子确定阵营",
        )

    def _get_session(self, game_id: str) -> JunqiSession:
        try:
            return self._games[game_id]
        except KeyError as exc:
            raise JunqiGameNotFoundError("未找到该翻棋军棋对局") from exc

    def _request_action(self, request: JunqiActionRequest) -> JunqiAction:
        return JunqiAction(
            kind=request.kind,
            from_x=request.from_x,
            from_y=request.from_y,
            to_x=request.to_x,
            to_y=request.to_y,
        )

    def _controllable_player(self, session: JunqiSession) -> str:
        if session.status != "playing":
            raise JunqiGameStateError("游戏已经结束，不能继续行动")
        if session.current_player is None:
            raise JunqiGameStateError("当前没有可行动玩家")
        if session.mode == "human_ai" and session.current_player != PLAYER_ONE:
            raise JunqiGameStateError("当前不是玩家回合")
        return session.current_player

    def _apply_action(
        self,
        session: JunqiSession,
        action: JunqiAction,
        player: str,
        by: ActorName,
    ) -> JunqiMoveEntry:
        side = session.player_sides[player]
        if side is None and action.kind != "reveal":
            raise JunqiGameStateError("阵营尚未确定，只能先翻棋")

        applied = self._rules.apply_action(session.board, action, side)
        if action.kind == "reveal" and session.player_sides[player] is None:
            if applied.piece is None:
                raise JunqiGameStateError("翻棋结果缺少棋子")
            self._bind_sides(session, player, applied.piece.side)
            side = applied.piece.side

        if applied.captured is not None:
            self.dead_counts_add(session, applied.captured)
        if applied.extra_removed is not None:
            self.dead_counts_add(session, applied.extra_removed)

        entry = self._record_move(session, action, player, side, by, applied)
        self._update_result_after_action(session, side, applied)
        return entry

    def _apply_resign(self, session: JunqiSession, player: str, by: ActorName) -> JunqiMoveEntry:
        side = session.player_sides[player]
        winner_player = opponent_player(player)
        winner_side = session.player_sides[winner_player]
        action = JunqiAction("resign")
        entry = JunqiMoveEntry(
            action=action,
            player=player,
            side=side,
            by=by,
            move_number=len(session.moves) + 1,
            note=f"{self._player_text(player)}认输",
        )
        session.moves.append(entry)
        session.status = "finished"
        session.winner_player = winner_player
        session.winner_side = winner_side
        session.current_player = None
        session.message = f"{self._player_text(player)}认输，{self._player_text(winner_player)}获胜"
        return entry

    def _record_move(
        self,
        session: JunqiSession,
        action: JunqiAction,
        player: str,
        side: str | None,
        by: ActorName,
        applied: AppliedAction,
    ) -> JunqiMoveEntry:
        entry = JunqiMoveEntry(
            action=action,
            player=player,
            side=side,
            by=by,
            move_number=len(session.moves) + 1,
            piece=applied.piece,
            captured=applied.captured,
            note=applied.note,
        )
        session.moves.append(entry)
        return entry

    def _update_result_after_action(self, session: JunqiSession, side: str | None, applied: AppliedAction) -> None:
        if applied.winner_side is not None and side is not None:
            self._finish_by_side(session, side, "夺取军旗，获得胜利")
            return

        if side is not None:
            enemy_side = opponent_side(side)
            if not self._rules.has_mobile_piece(session.board, enemy_side):
                self._finish_by_side(session, side, "对方没有可移动棋子，获得胜利")
                return

        if session.status != "playing":
            return
        if session.current_player is None:
            return
        session.current_player = opponent_player(session.current_player)
        next_side = session.player_sides[session.current_player]
        if next_side is not None and not self._rules.has_mobile_piece(session.board, next_side):
            self._finish_by_side(session, opponent_side(next_side), "对方没有可移动棋子，获得胜利")
            return
        session.message = self._turn_message(session)

    def _bind_sides(self, session: JunqiSession, player: str, side: str) -> None:
        other = opponent_player(player)
        session.player_sides[player] = side
        session.player_sides[other] = opponent_side(side)
        session.message = (
            f"{self._player_text(player)}首次翻出{self._side_text(side)}棋子，"
            f"绑定为{self._side_text(side)}；{self._player_text(other)}为{self._side_text(opponent_side(side))}"
        )

    def _finish_by_side(self, session: JunqiSession, side: str, reason: str) -> None:
        winner_player = self._player_for_side(session, side)
        session.status = "finished"
        session.winner_side = side
        session.winner_player = winner_player
        session.current_player = None
        session.message = f"{self._side_text(side)}{reason}"

    def _player_for_side(self, session: JunqiSession, side: str) -> str | None:
        for player, player_side in session.player_sides.items():
            if player_side == side:
                return player
        return None

    def dead_counts_add(self, session: JunqiSession, piece: Piece) -> None:
        session.dead_counts[(piece.side, piece.kind)] += 1

    def _auto_ai_if_needed(self, session: JunqiSession) -> JunqiMoveEntry | None:
        if session.mode == "human_ai" and session.status == "playing" and session.current_player == PLAYER_TWO:
            return self._play_ai_turn(session)
        return None

    def _play_ai_turn(self, session: JunqiSession) -> JunqiMoveEntry:
        side = session.player_sides[PLAYER_TWO]
        if side is None:
            raise JunqiGameStateError("AI 阵营尚未确定")
        result: JunqiAIResult = JunqiAI().choose_action(
            session.board,
            side,
            session.dead_counts,
            time_limit_seconds=session.ai_time_limit_seconds,
        )
        session.ai_thinking_summary = result.summary
        if result.action.kind == "resign":
            return self._apply_resign(session, PLAYER_TWO, "ai")
        return self._apply_action(session, result.action, PLAYER_TWO, "ai")

    def _state_response(
        self,
        session: JunqiSession,
        ai_action: JunqiMoveEntry | None = None,
        last_override: JunqiMoveEntry | None = None,
    ) -> JunqiActionResponse:
        current_side = session.player_sides[session.current_player] if session.current_player else None
        legal_actions: list[JunqiActionModel] = []
        if session.status == "playing":
            legal_actions = [self._action_model(action) for action in self._rules.generate_legal_actions(session.board, current_side)]
        return JunqiActionResponse(
            game_id=session.game_id,
            mode=session.mode,
            board=self._public_board(session.board),
            current_player=session.current_player,  # type: ignore[arg-type]
            current_side=current_side,  # type: ignore[arg-type]
            player_side=session.player_sides[PLAYER_ONE],  # type: ignore[arg-type]
            ai_side=session.player_sides[PLAYER_TWO] if session.mode == "human_ai" else None,  # type: ignore[arg-type]
            player_sides={
                PLAYER_ONE: session.player_sides[PLAYER_ONE],  # type: ignore[dict-item]
                PLAYER_TWO: session.player_sides[PLAYER_TWO],  # type: ignore[dict-item]
            },
            status=session.status,  # type: ignore[arg-type]
            winner_player=session.winner_player,  # type: ignore[arg-type]
            winner_side=session.winner_side,  # type: ignore[arg-type]
            last_move=self._move_model(last_override or session.moves[-1]) if (last_override or session.moves) else None,
            moves=[self._move_model(move) for move in session.moves],
            legal_actions=legal_actions,
            message=session.message,
            ai_thinking_summary=session.ai_thinking_summary if session.mode == "human_ai" else None,
            ai_action=self._move_model(ai_action) if ai_action else None,
        )

    def _public_board(self, board: Board) -> list[list[JunqiCellModel]]:
        rows: list[list[JunqiCellModel]] = []
        for y, row in enumerate(board):
            cells: list[JunqiCellModel] = []
            for x, piece in enumerate(row):
                cells.append(
                    JunqiCellModel(
                        x=x,
                        y=y,
                        cell_type=cell_type(x, y),  # type: ignore[arg-type]
                        piece=self._piece_model(piece) if piece else None,
                    )
                )
            rows.append(cells)
        return rows

    def _piece_model(self, piece: Piece) -> JunqiPieceModel:
        if not piece.revealed:
            return JunqiPieceModel(revealed=False)
        return JunqiPieceModel(
            revealed=True,
            side=piece.side,  # type: ignore[arg-type]
            kind=piece.kind,  # type: ignore[arg-type]
            label=PIECE_LABELS[piece.kind],
        )

    def _move_model(self, move: JunqiMoveEntry) -> JunqiMoveRecordModel:
        return JunqiMoveRecordModel(
            kind=move.action.kind,  # type: ignore[arg-type]
            from_x=move.action.from_x,
            from_y=move.action.from_y,
            to_x=move.action.to_x,
            to_y=move.action.to_y,
            player=move.player,  # type: ignore[arg-type]
            side=move.side,  # type: ignore[arg-type]
            by=move.by,
            move_number=move.move_number,
            piece=self._piece_model_for_record(move.piece),
            captured=self._piece_model_for_record(move.captured),
            note=move.note,
        )

    def _piece_model_for_record(self, piece: Piece | None) -> JunqiPieceModel | None:
        if piece is None:
            return None
        return JunqiPieceModel(
            revealed=True,
            side=piece.side,  # type: ignore[arg-type]
            kind=piece.kind,  # type: ignore[arg-type]
            label=PIECE_LABELS[piece.kind],
        )

    def _action_model(self, action: JunqiAction) -> JunqiActionModel:
        return JunqiActionModel(
            kind=action.kind,  # type: ignore[arg-type]
            from_x=action.from_x,
            from_y=action.from_y,
            to_x=action.to_x,
            to_y=action.to_y,
        )

    def _turn_message(self, session: JunqiSession) -> str:
        if session.current_player is None:
            return "对局结束"
        side = session.player_sides[session.current_player]
        if side is None:
            return f"轮到{self._player_text(session.current_player)}翻棋确定阵营"
        actor = "AI" if session.mode == "human_ai" and session.current_player == PLAYER_TWO else self._player_text(session.current_player)
        return f"轮到{actor}（{self._side_text(side)}）行动"

    def _player_text(self, player: str | None) -> str:
        if player == PLAYER_ONE:
            return "玩家一"
        if player == PLAYER_TWO:
            return "玩家二"
        return "未知玩家"

    def _side_text(self, side: str | None) -> str:
        if side == RED:
            return "红方"
        if side == BLUE:
            return "蓝方"
        return "未定阵营"


junqi_service = JunqiService()
