from typing import Literal

from pydantic import BaseModel, Field

ColorName = Literal["black", "white"]
ActorName = Literal["human", "ai"]
AILevel = Literal["expert"]
GameStatus = Literal["playing", "finished"]
GameMode = Literal["human_vs_ai", "human_vs_human"]


class PointModel(BaseModel):
    x: int = Field(..., ge=0)
    y: int = Field(..., ge=0)


class MoveRecordModel(PointModel):
    color: ColorName
    by: ActorName
    move_number: int


class NewGameRequest(BaseModel):
    board_size: int = Field(19, ge=5, le=25)
    mode: GameMode = "human_vs_ai"
    player_color: ColorName = "black"
    ai_level: AILevel | None = "expert"
    first_player: ActorName = "human"
    ai_time_limit_seconds: float | None = Field(5, ge=0.2, le=10)


class MoveRequest(BaseModel):
    game_id: str
    x: int = Field(..., ge=0)
    y: int = Field(..., ge=0)


class AIMoveRequest(BaseModel):
    game_id: str


class ResetGameRequest(BaseModel):
    game_id: str
    board_size: int | None = Field(default=None, ge=5, le=25)
    mode: GameMode | None = None
    player_color: ColorName | None = None
    ai_level: AILevel | None = None
    first_player: ActorName | None = None
    ai_time_limit_seconds: float | None = Field(default=None, ge=0.2, le=10)


class GameStateResponse(BaseModel):
    game_id: str
    board_size: int
    mode: GameMode
    board: list[list[int]]
    player_color: ColorName
    ai_color: ColorName | None
    ai_level: AILevel | None
    first_player: ActorName
    current_turn: ColorName | None
    status: GameStatus
    winner: ColorName | Literal["draw"] | None
    winning_line: list[PointModel]
    last_move: MoveRecordModel | None
    moves: list[MoveRecordModel]
    ai_time_limit_seconds: float | None
    ai_thinking_summary: str | None = None


class MoveResponse(GameStateResponse):
    ai_move: MoveRecordModel | None = None
