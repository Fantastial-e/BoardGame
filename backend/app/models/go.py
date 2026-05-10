from typing import Literal

from pydantic import BaseModel, Field

ColorName = Literal["black", "white"]
ActorName = Literal["human", "ai"]
AILevel = Literal["easy", "normal", "hard"]
GameMode = Literal["human_vs_ai", "human_vs_human"]
GameStatus = Literal["playing", "finished"]
MoveKind = Literal["move", "pass", "resign"]
WinnerName = ColorName | Literal["draw"]


class GoScoreModel(BaseModel):
    black_stones: int
    white_stones: int
    black_captures: int
    white_captures: int
    black_territory: int
    white_territory: int
    neutral_points: int
    black_score: int
    white_score: int
    winner: WinnerName
    scoring_note: str = "当前为简化计分：棋子数 + 提子数 + 简单空点归属估计。"


class GoMoveRecordModel(BaseModel):
    x: int | None = Field(default=None, ge=0)
    y: int | None = Field(default=None, ge=0)
    color: ColorName
    by: ActorName
    kind: MoveKind
    move_number: int
    captured_count: int = 0


class GoNewGameRequest(BaseModel):
    board_size: Literal[9, 13, 19] = 19
    mode: GameMode = "human_vs_ai"
    player_color: ColorName = "black"
    ai_level: AILevel | None = "normal"


class GoMoveRequest(BaseModel):
    game_id: str
    x: int = Field(..., ge=0)
    y: int = Field(..., ge=0)


class GoPassRequest(BaseModel):
    game_id: str


class GoResignRequest(BaseModel):
    game_id: str


class GoAIMoveRequest(BaseModel):
    game_id: str


class GoResetGameRequest(BaseModel):
    game_id: str
    board_size: Literal[9, 13, 19] | None = None
    mode: GameMode | None = None
    player_color: ColorName | None = None
    ai_level: AILevel | None = None


class GoScoreRequest(BaseModel):
    game_id: str


class GoGameStateResponse(BaseModel):
    game_id: str
    board_size: int
    mode: GameMode
    board: list[list[int]]
    player_color: ColorName
    ai_color: ColorName | None
    ai_level: AILevel | None
    current_turn: ColorName | None
    status: GameStatus
    winner: WinnerName | None
    last_move: GoMoveRecordModel | None
    moves: list[GoMoveRecordModel]
    black_captures: int
    white_captures: int
    pass_count: int
    needs_ai_move: bool
    score: GoScoreModel | None = None
    message: str | None = None
    ai_thinking_summary: str | None = None


class GoMoveResponse(GoGameStateResponse):
    ai_move: GoMoveRecordModel | None = None
