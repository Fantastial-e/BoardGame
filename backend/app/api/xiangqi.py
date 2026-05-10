from fastapi import APIRouter, HTTPException

from app.games.xiangqi.rules import XiangqiRuleError
from app.models.xiangqi import (
    XiangqiAIMoveRequest,
    XiangqiGameStateResponse,
    XiangqiMoveRequest,
    XiangqiMoveResponse,
    XiangqiNewGameRequest,
    XiangqiResetGameRequest,
)
from app.services.xiangqi_service import XiangqiGameNotFoundError, XiangqiGameStateError, xiangqi_service

router = APIRouter()


@router.post("/new", response_model=XiangqiGameStateResponse)
def new_game(request: XiangqiNewGameRequest) -> XiangqiGameStateResponse:
    return xiangqi_service.create_game(request)


@router.get("/state/{game_id}", response_model=XiangqiGameStateResponse)
def get_state(game_id: str) -> XiangqiGameStateResponse:
    try:
        return xiangqi_service.get_state(game_id)
    except XiangqiGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/move", response_model=XiangqiMoveResponse)
def player_move(request: XiangqiMoveRequest) -> XiangqiMoveResponse:
    try:
        return xiangqi_service.player_move(request)
    except XiangqiGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (XiangqiRuleError, XiangqiGameStateError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ai-move", response_model=XiangqiMoveResponse)
def ai_move(request: XiangqiAIMoveRequest) -> XiangqiMoveResponse:
    try:
        return xiangqi_service.ai_move(request)
    except XiangqiGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (XiangqiRuleError, XiangqiGameStateError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/reset", response_model=XiangqiGameStateResponse)
def reset_game(request: XiangqiResetGameRequest) -> XiangqiGameStateResponse:
    try:
        return xiangqi_service.reset_game(request)
    except XiangqiGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (XiangqiRuleError, XiangqiGameStateError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
