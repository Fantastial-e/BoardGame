from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_new_move_state_and_reset_flow() -> None:
    created = client.post(
        "/api/gomoku/new",
        json={
            "board_size": 19,
            "player_color": "black",
            "ai_level": "expert",
            "first_player": "human",
            "ai_time_limit_seconds": 0.2,
        },
    )
    assert created.status_code == 200
    game_id = created.json()["game_id"]

    moved = client.post("/api/gomoku/move", json={"game_id": game_id, "x": 9, "y": 9})
    assert moved.status_code == 200
    body = moved.json()
    assert body["board"][9][9] == 1
    assert body["ai_move"] is not None
    assert body["moves"][0]["by"] == "human"
    assert body["moves"][1]["by"] == "ai"

    duplicated = client.post("/api/gomoku/move", json={"game_id": game_id, "x": 9, "y": 9})
    assert duplicated.status_code == 400

    state = client.get(f"/api/gomoku/state/{game_id}")
    assert state.status_code == 200
    assert state.json()["game_id"] == game_id

    reset = client.post(
        "/api/gomoku/reset",
        json={"game_id": game_id, "player_color": "white", "first_player": "ai", "ai_time_limit_seconds": 0.2},
    )
    assert reset.status_code == 200
    reset_body = reset.json()
    assert reset_body["game_id"] == game_id
    assert reset_body["moves"][0]["by"] == "ai"
    assert reset_body["player_color"] == "white"


def test_human_vs_human_alternates_black_then_white_without_ai() -> None:
    created = client.post(
        "/api/gomoku/new",
        json={
            "board_size": 19,
            "mode": "human_vs_human",
            "player_color": "white",
            "first_player": "ai",
        },
    )
    assert created.status_code == 200
    body = created.json()
    game_id = body["game_id"]
    assert body["mode"] == "human_vs_human"
    assert body["current_turn"] == "black"
    assert body["ai_color"] is None
    assert body["ai_level"] is None
    assert body["ai_time_limit_seconds"] is None

    first = client.post("/api/gomoku/move", json={"game_id": game_id, "x": 9, "y": 9})
    assert first.status_code == 200
    first_body = first.json()
    assert first_body["board"][9][9] == 1
    assert first_body["current_turn"] == "white"
    assert first_body["ai_move"] is None
    assert first_body["ai_thinking_summary"] is None

    second = client.post("/api/gomoku/move", json={"game_id": game_id, "x": 10, "y": 9})
    assert second.status_code == 200
    second_body = second.json()
    assert second_body["board"][9][10] == 2
    assert second_body["current_turn"] == "black"
    assert second_body["moves"][0]["color"] == "black"
    assert second_body["moves"][1]["color"] == "white"

    ai_move = client.post("/api/gomoku/ai-move", json={"game_id": game_id})
    assert ai_move.status_code == 400
    assert "真人对抗模式没有 AI 回合" in ai_move.json()["detail"]

    duplicated = client.post("/api/gomoku/move", json={"game_id": game_id, "x": 9, "y": 9})
    assert duplicated.status_code == 400


def test_human_vs_human_rejects_moves_after_win() -> None:
    created = client.post(
        "/api/gomoku/new",
        json={"board_size": 19, "mode": "human_vs_human"},
    )
    assert created.status_code == 200
    game_id = created.json()["game_id"]

    moves = [
        (4, 9),
        (4, 10),
        (5, 9),
        (5, 10),
        (6, 9),
        (6, 10),
        (7, 9),
        (7, 10),
        (8, 9),
    ]
    response = None
    for x, y in moves:
        response = client.post("/api/gomoku/move", json={"game_id": game_id, "x": x, "y": y})
        assert response.status_code == 200

    assert response is not None
    assert response.json()["winner"] == "black"
    assert response.json()["status"] == "finished"

    after_finished = client.post("/api/gomoku/move", json={"game_id": game_id, "x": 9, "y": 9})
    assert after_finished.status_code == 400
    assert "游戏已经结束" in after_finished.json()["detail"]


def test_game_not_found() -> None:
    response = client.get("/api/gomoku/state/not-exists")
    assert response.status_code == 404
