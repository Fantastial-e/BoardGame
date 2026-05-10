from typing import Literal

from pydantic import BaseModel, Field

SideName = Literal["red", "blue"]
PlayerName = Literal["player1", "player2"]
ActorName = Literal["human", "ai"]
GameMode = Literal["human_ai", "local"]
GameStatus = Literal["playing", "finished"]
ActionKind = Literal["reveal", "move", "attack", "resign"]
CellType = Literal["station", "camp", "headquarters"]
PieceKind = Literal[
    "flag",
    "commander",
    "army_commander",
    "division_commander",
    "brigade_commander",
    "regiment_commander",
    "battalion_commander",
    "company_commander",
    "platoon_commander",
    "engineer",
    "bomb",
    "landmine",
]


class JunqiPieceModel(BaseModel):
    revealed: bool
    side: SideName | None = None
    kind: PieceKind | None = None
    label: str | None = None


class JunqiCellModel(BaseModel):
    x: int = Field(..., ge=0, le=4)
    y: int = Field(..., ge=0, le=11)
    cell_type: CellType
    piece: JunqiPieceModel | None = None


class JunqiActionModel(BaseModel):
    kind: ActionKind
    from_x: int | None = Field(default=None, ge=0, le=4)
    from_y: int | None = Field(default=None, ge=0, le=11)
    to_x: int | None = Field(default=None, ge=0, le=4)
    to_y: int | None = Field(default=None, ge=0, le=11)


class JunqiMoveRecordModel(JunqiActionModel):
    player: PlayerName
    side: SideName | None = None
    by: ActorName
    move_number: int
    piece: JunqiPieceModel | None = None
    captured: JunqiPieceModel | None = None
    note: str | None = None


class JunqiNewGameRequest(BaseModel):
    mode: GameMode = "human_ai"
    ai_time_limit_seconds: float = Field(default=2.0, ge=0.2, le=5.0)
    seed: int | None = None


class JunqiActionRequest(JunqiActionModel):
    game_id: str


class JunqiResignRequest(BaseModel):
    game_id: str


class JunqiAIMoveRequest(BaseModel):
    game_id: str


class JunqiResetGameRequest(BaseModel):
    game_id: str
    mode: GameMode | None = None
    ai_time_limit_seconds: float | None = Field(default=None, ge=0.2, le=5.0)
    seed: int | None = None


class JunqiGameStateResponse(BaseModel):
    game_id: str
    mode: GameMode
    board: list[list[JunqiCellModel]]
    current_player: PlayerName | None
    current_side: SideName | None
    player_side: SideName | None
    ai_side: SideName | None
    player_sides: dict[PlayerName, SideName | None]
    status: GameStatus
    winner_player: PlayerName | None
    winner_side: SideName | None
    last_move: JunqiMoveRecordModel | None
    moves: list[JunqiMoveRecordModel]
    legal_actions: list[JunqiActionModel]
    message: str | None = None
    ai_thinking_summary: str | None = None


class JunqiActionResponse(JunqiGameStateResponse):
    ai_action: JunqiMoveRecordModel | None = None
