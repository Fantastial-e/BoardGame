from fastapi import APIRouter, HTTPException

from app.games.go.rules import GoRuleError
from app.models.go import (
    GoAIMoveRequest,
    GoGameStateResponse,
    GoMoveRequest,
    GoMoveResponse,
    GoNewGameRequest,
    GoPassRequest,
    GoResetGameRequest,
    GoResignRequest,
    GoScoreModel,
    GoScoreRequest,
)
from app.services.go_service import GoGameNotFoundError, GoGameStateError, go_service

router = APIRouter()


@router.post("/new", response_model=GoGameStateResponse)
def new_game(request: GoNewGameRequest) -> GoGameStateResponse:
    return go_service.create_game(request)


@router.get("/state/{game_id}", response_model=GoGameStateResponse)
def get_state(game_id: str) -> GoGameStateResponse:
    try:
        return go_service.get_state(game_id)
    except GoGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/move", response_model=GoMoveResponse)
def player_move(request: GoMoveRequest) -> GoMoveResponse:
    try:
        return go_service.player_move(request)
    except GoGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (GoRuleError, GoGameStateError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/pass", response_model=GoMoveResponse)
def pass_turn(request: GoPassRequest) -> GoMoveResponse:
    try:
        return go_service.pass_turn(request)
    except GoGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (GoRuleError, GoGameStateError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/resign", response_model=GoMoveResponse)
def resign(request: GoResignRequest) -> GoMoveResponse:
    try:
        return go_service.resign(request)
    except GoGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (GoRuleError, GoGameStateError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ai-move", response_model=GoMoveResponse)
def ai_move(request: GoAIMoveRequest) -> GoMoveResponse:
    try:
        return go_service.ai_move(request)
    except GoGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (GoRuleError, GoGameStateError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/reset", response_model=GoGameStateResponse)
def reset_game(request: GoResetGameRequest) -> GoGameStateResponse:
    try:
        return go_service.reset_game(request)
    except GoGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (GoRuleError, GoGameStateError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/score", response_model=GoScoreModel)
def score_game(request: GoScoreRequest) -> GoScoreModel:
    try:
        return go_service.score_game(request)
    except GoGameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
