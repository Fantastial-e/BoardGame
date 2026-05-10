from fastapi import APIRouter, HTTPException

from app.games.gomoku.rules import GomokuRuleError
from app.models.gomoku import (
    AIMoveRequest,
    GameStateResponse,
    MoveRequest,
    MoveResponse,
    NewGameRequest,
    ResetGameRequest,
)
from app.services.game_service import GameNotFoundError, GameStateError, game_service

router = APIRouter()


@router.post("/new", response_model=GameStateResponse)
def new_game(request: NewGameRequest) -> GameStateResponse:
    return game_service.create_game(request)


@router.get("/state/{game_id}", response_model=GameStateResponse)
def get_state(game_id: str) -> GameStateResponse:
    try:
        return game_service.get_state(game_id)
    except GameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/move", response_model=MoveResponse)
def player_move(request: MoveRequest) -> MoveResponse:
    try:
        return game_service.player_move(request)
    except GameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (GomokuRuleError, GameStateError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ai-move", response_model=MoveResponse)
def ai_move(request: AIMoveRequest) -> MoveResponse:
    try:
        return game_service.ai_move(request)
    except GameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (GomokuRuleError, GameStateError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/reset", response_model=GameStateResponse)
def reset_game(request: ResetGameRequest) -> GameStateResponse:
    try:
        return game_service.reset_game(request)
    except GameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (GomokuRuleError, GameStateError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
