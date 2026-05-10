import os
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# 允许在 PyCharm 里直接运行 backend/app/main.py。
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.api.gomoku import router as gomoku_router
from app.api.go import router as go_router
from app.api.junqi import router as junqi_router
from app.api.xiangqi import router as xiangqi_router


app = FastAPI(
    title="AI 棋类竞技场 API",
    description="多棋类 AI 对抗游戏平台，支持五子棋、中国象棋、围棋和翻棋军棋。",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "board-game-ai"}


app.include_router(gomoku_router, prefix="/api/gomoku", tags=["gomoku"])
app.include_router(go_router, prefix="/api/go", tags=["go"])
app.include_router(xiangqi_router, prefix="/api/xiangqi", tags=["xiangqi"])
app.include_router(junqi_router, prefix="/api/junqi", tags=["junqi"])


if __name__ == "__main__":
    import uvicorn

    reload_enabled = os.getenv("RELOAD", "false").lower() == "true"
    uvicorn.run(
        "app.main:app" if reload_enabled else app,
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        reload=reload_enabled,
    )
