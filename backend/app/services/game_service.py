from dataclasses import dataclass, field
from threading import Lock
from uuid import uuid4

from app.games.gomoku.ai_base import AIMoveResult
from app.games.gomoku.constants import BLACK, COLOR_TO_NAME, NAME_TO_COLOR, opponent
from app.games.gomoku.expert_ai import ExpertAI
from app.games.gomoku.rules import Board, GomokuRuleError, GomokuRules, Point, create_board
from app.models.gomoku import (
    AIMoveRequest,
    ActorName,
    AILevel,
    ColorName,
    GameMode,
    GameStateResponse,
    MoveRecordModel,
    MoveRequest,
    MoveResponse,
    NewGameRequest,
    PointModel,
    ResetGameRequest,
)


@dataclass
class MoveEntry:
    x: int
    y: int
    color: int
    by: ActorName
    move_number: int


@dataclass
class GameSession:
    game_id: str
    board_size: int
    mode: GameMode
    board: Board
    player_color: int
    ai_color: int | None
    ai_level: AILevel | None
    first_player: ActorName
    current_turn: int | None
    ai_time_limit_seconds: float | None
    status: str = "playing"
    winner: int | str | None = None
    winning_line: list[Point] = field(default_factory=list)
    moves: list[MoveEntry] = field(default_factory=list)
    last_ai_summary: str | None = None


class GameNotFoundError(KeyError):
    pass


class GameStateError(RuntimeError):
    pass


class GameService:
    """内存对局服务，后续可替换为数据库或房间服务。"""

    def __init__(self) -> None:
        self._games: dict[str, GameSession] = {}
        self._lock = Lock()

    def create_game(self, request: NewGameRequest) -> GameStateResponse:
        with self._lock:
            session = self._new_session(
                board_size=request.board_size,
                mode=request.mode,
                player_color_name=request.player_color,
                ai_level=request.ai_level or "expert",
                first_player=request.first_player,
                ai_time_limit_seconds=request.ai_time_limit_seconds or 5.0,
            )
            self._games[session.game_id] = session
            if session.mode == "human_vs_ai" and session.first_player == "ai":
                self._play_ai_turn(session)
            return self._state_response(session)

    def get_state(self, game_id: str) -> GameStateResponse:
        with self._lock:
            session = self._get_session(game_id)
            return self._state_response(session)

    def player_move(self, request: MoveRequest) -> MoveResponse:
        with self._lock:
            session = self._get_session(request.game_id)
            if session.status != "playing":
                raise GameStateError("游戏已经结束，不能继续落子")

            if session.mode == "human_vs_human":
                if session.current_turn is None:
                    raise GameStateError("当前没有可落子的回合")
                self._apply_move(session, request.x, request.y, session.current_turn, "human")
                return self._state_response(session, ai_move=None)

            if session.current_turn != session.player_color:
                raise GameStateError("当前不是玩家回合")

            self._apply_move(session, request.x, request.y, session.player_color, "human")
            ai_move: MoveEntry | None = None
            if session.status == "playing":
                ai_move = self._play_ai_turn(session)
            return self._state_response(session, ai_move=ai_move)

    def ai_move(self, request: AIMoveRequest) -> MoveResponse:
        with self._lock:
            session = self._get_session(request.game_id)
            if session.mode == "human_vs_human":
                raise GameStateError("真人对抗模式没有 AI 回合")
            if session.status != "playing":
                raise GameStateError("游戏已经结束，不能继续落子")
            if session.current_turn != session.ai_color:
                raise GameStateError("当前不是 AI 回合")
            ai_move = self._play_ai_turn(session)
            return self._state_response(session, ai_move=ai_move)

    def reset_game(self, request: ResetGameRequest) -> GameStateResponse:
        with self._lock:
            previous = self._get_session(request.game_id)
            mode = request.mode or previous.mode
            session = self._new_session(
                board_size=request.board_size or previous.board_size,
                mode=mode,
                player_color_name=request.player_color or self._color_name(previous.player_color),
                ai_level=request.ai_level or previous.ai_level or "expert",
                first_player=request.first_player or previous.first_player,
                ai_time_limit_seconds=request.ai_time_limit_seconds or previous.ai_time_limit_seconds or 5.0,
                game_id=previous.game_id,
            )
            self._games[session.game_id] = session
            if session.mode == "human_vs_ai" and session.first_player == "ai":
                self._play_ai_turn(session)
            return self._state_response(session)

    def _new_session(
        self,
        board_size: int,
        mode: GameMode,
        player_color_name: ColorName,
        ai_level: AILevel,
        first_player: ActorName,
        ai_time_limit_seconds: float,
        game_id: str | None = None,
    ) -> GameSession:
        player_color = NAME_TO_COLOR[player_color_name]
        ai_color = opponent(player_color) if mode == "human_vs_ai" else None
        current_turn = BLACK if mode == "human_vs_human" else (
            player_color if first_player == "human" else ai_color
        )
        return GameSession(
            game_id=game_id or str(uuid4()),
            board_size=board_size,
            mode=mode,
            board=create_board(board_size),
            player_color=player_color,
            ai_color=ai_color,
            ai_level=ai_level if mode == "human_vs_ai" else None,
            first_player=first_player,
            current_turn=current_turn,
            ai_time_limit_seconds=ai_time_limit_seconds if mode == "human_vs_ai" else None,
        )

    def _get_session(self, game_id: str) -> GameSession:
        try:
            return self._games[game_id]
        except KeyError as exc:
            raise GameNotFoundError("未找到该对局") from exc

    def _play_ai_turn(self, session: GameSession) -> MoveEntry:
        if session.ai_color is None or session.ai_time_limit_seconds is None:
            raise GameStateError("当前对局没有可用 AI")
        ai = ExpertAI()
        result: AIMoveResult = ai.choose_move(
            session.board,
            session.ai_color,
            time_limit_seconds=session.ai_time_limit_seconds,
        )
        x, y = result.move
        entry = self._apply_move(session, x, y, session.ai_color, "ai")
        session.last_ai_summary = result.summary
        return entry

    def _apply_move(self, session: GameSession, x: int, y: int, color: int, by: ActorName) -> MoveEntry:
        rules = GomokuRules(session.board_size)
        rules.validate_move(session.board, x, y, color)
        session.board[y][x] = color
        entry = MoveEntry(
            x=x,
            y=y,
            color=color,
            by=by,
            move_number=len(session.moves) + 1,
        )
        session.moves.append(entry)

        result = rules.check_result(session.board, last_move=(x, y))
        if result.winner is not None:
            session.status = "finished"
            session.winner = result.winner
            session.winning_line = result.winning_line or []
            session.current_turn = None
        elif result.is_draw:
            session.status = "finished"
            session.winner = "draw"
            session.current_turn = None
        else:
            session.current_turn = opponent(color)
        return entry

    def _state_response(self, session: GameSession, ai_move: MoveEntry | None = None) -> MoveResponse:
        winner: ColorName | str | None
        if session.winner in (1, 2):
            winner = self._color_name(session.winner)
        else:
            winner = session.winner

        return MoveResponse(
            game_id=session.game_id,
            board_size=session.board_size,
            mode=session.mode,
            board=[row[:] for row in session.board],
            player_color=self._color_name(session.player_color),
            ai_color=self._color_name(session.ai_color) if session.ai_color else None,
            ai_level=session.ai_level,
            first_player=session.first_player,
            current_turn=self._color_name(session.current_turn) if session.current_turn else None,
            status=session.status,  # type: ignore[arg-type]
            winner=winner,  # type: ignore[arg-type]
            winning_line=[PointModel(x=x, y=y) for x, y in session.winning_line],
            last_move=self._move_model(session.moves[-1]) if session.moves else None,
            moves=[self._move_model(move) for move in session.moves],
            ai_time_limit_seconds=session.ai_time_limit_seconds,
            ai_thinking_summary=session.last_ai_summary if session.mode == "human_vs_ai" else None,
            ai_move=self._move_model(ai_move) if ai_move else None,
        )

    def _move_model(self, move: MoveEntry) -> MoveRecordModel:
        return MoveRecordModel(
            x=move.x,
            y=move.y,
            color=self._color_name(move.color),
            by=move.by,
            move_number=move.move_number,
        )

    def _color_name(self, color: int | None) -> ColorName:
        if color not in COLOR_TO_NAME:
            raise ValueError("未知棋子颜色")
        return COLOR_TO_NAME[color]  # type: ignore[return-value]


game_service = GameService()
