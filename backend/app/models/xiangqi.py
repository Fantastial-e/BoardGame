from typing import Literal

from pydantic import BaseModel, Field

SideName = Literal["red", "black"]
ActorName = Literal["human", "ai"]
AILevel = Literal["easy", "normal", "hard"]
GameMode = Literal["human_ai", "local"]
GameStatus = Literal["playing", "finished"]


class XiangqiMoveModel(BaseModel):
    from_x: int = Field(..., ge=0, le=8)
    from_y: int = Field(..., ge=0, le=9)
    to_x: int = Field(..., ge=0, le=8)
    to_y: int = Field(..., ge=0, le=9)


class XiangqiMoveRecordModel(XiangqiMoveModel):
    piece: str
    captured: str | None = None
    side: SideName
    by: ActorName
    move_number: int


class XiangqiNewGameRequest(BaseModel):
    mode: GameMode = "human_ai"
    player_side: SideName = "red"
    ai_level: AILevel = "normal"
    ai_depth: int = Field(2, ge=1, le=4)


class XiangqiMoveRequest(XiangqiMoveModel):
    game_id: str


class XiangqiAIMoveRequest(BaseModel):
    game_id: str


class XiangqiResetGameRequest(BaseModel):
    game_id: str
    mode: GameMode | None = None
    player_side: SideName | None = None
    ai_level: AILevel | None = None
    ai_depth: int | None = Field(default=None, ge=1, le=4)


class XiangqiGameStateResponse(BaseModel):
    game_id: str
    mode: GameMode
    board: list[list[str | None]]
    player_side: SideName
    ai_side: SideName | None
    ai_level: AILevel
    ai_depth: int
    current_turn: SideName | None
    status: GameStatus
    winner: SideName | None
    in_check: SideName | None
    last_move: XiangqiMoveRecordModel | None
    moves: list[XiangqiMoveRecordModel]
    legal_moves: list[XiangqiMoveModel]
    message: str | None = None
    ai_thinking_summary: str | None = None


class XiangqiMoveResponse(XiangqiGameStateResponse):
    ai_move: XiangqiMoveRecordModel | None = None
