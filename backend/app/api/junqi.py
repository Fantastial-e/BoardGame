from fastapi import APIRouter, HTTPException

from app.games.junqi.rules import JunqiRuleError
from app.models.junqi import (
    JunqiAIMoveRequest,
    JunqiActionRequest,
    JunqiActionResponse,
    JunqiGameStateResponse,
    JunqiNewGameRequest,
    JunqiResetGameRequest,
    JunqiResignRequest,
)
from app.services.junqi_service import JunqiGameNotFoundError, JunqiGameStateError, junqi_service

router = APIRouter()


@router.post("/new", response_model=JunqiGameStateResponse)
def new_game(request: JunqiNewGameRequest) -> JunqiGameStateResponse:
    return junqi_service.create_game(request)


@router.get("/state/{game_id}", response_model=JunqiGameStateResponse)
def get_state(game_id: str) -> JunqiGameStateResponse:
    try:
        return junqi_service.get_state(game_id)
    except JunqiGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/action", response_model=JunqiActionResponse)
def player_action(request: JunqiActionRequest) -> JunqiActionResponse:
    try:
        return junqi_service.player_action(request)
    except JunqiGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (JunqiRuleError, JunqiGameStateError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/resign", response_model=JunqiActionResponse)
def resign(request: JunqiResignRequest) -> JunqiActionResponse:
    try:
        return junqi_service.resign(request)
    except JunqiGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (JunqiRuleError, JunqiGameStateError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ai-move", response_model=JunqiActionResponse)
def ai_move(request: JunqiAIMoveRequest) -> JunqiActionResponse:
    try:
        return junqi_service.ai_move(request)
    except JunqiGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (JunqiRuleError, JunqiGameStateError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/reset", response_model=JunqiGameStateResponse)
def reset_game(request: JunqiResetGameRequest) -> JunqiGameStateResponse:
    try:
        return junqi_service.reset_game(request)
    except JunqiGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (JunqiRuleError, JunqiGameStateError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
