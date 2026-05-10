import axios from 'axios'

import type {
  GameState as GomokuGameState,
  MoveResponse as GomokuMoveResponse,
  NewGameRequest as GomokuNewGameRequest,
  ResetGameRequest as GomokuResetGameRequest,
} from '@/types/gomoku'
import type {
  GoGameState,
  GoMoveResponse,
  GoNewGameRequest,
  GoResetGameRequest,
  GoScore,
} from '@/types/go'
import type {
  XiangqiGameState,
  XiangqiMoveResponse,
  XiangqiNewGameRequest,
  XiangqiResetGameRequest,
} from '@/types/xiangqi'
import type {
  JunqiAction,
  JunqiActionResponse,
  JunqiGameState,
  JunqiNewGameRequest,
  JunqiResetGameRequest,
} from '@/types/junqi'

const client = axios.create({
  baseURL: '/api',
  timeout: 15000,
})

export async function createGomokuGame(payload: GomokuNewGameRequest): Promise<GomokuGameState> {
  const { data } = await client.post<GomokuGameState>('/gomoku/new', payload)
  return data
}

export async function getGomokuState(gameId: string): Promise<GomokuGameState> {
  const { data } = await client.get<GomokuGameState>(`/gomoku/state/${gameId}`)
  return data
}

export async function playHumanMove(gameId: string, x: number, y: number): Promise<GomokuMoveResponse> {
  const { data } = await client.post<GomokuMoveResponse>('/gomoku/move', { game_id: gameId, x, y })
  return data
}

export async function resetGomokuGame(payload: GomokuResetGameRequest): Promise<GomokuGameState> {
  const { data } = await client.post<GomokuGameState>('/gomoku/reset', payload)
  return data
}

export async function createGoGame(payload: GoNewGameRequest): Promise<GoGameState> {
  const { data } = await client.post<GoGameState>('/go/new', payload)
  return data
}

export async function getGoState(gameId: string): Promise<GoGameState> {
  const { data } = await client.get<GoGameState>(`/go/state/${gameId}`)
  return data
}

export async function playGoMove(gameId: string, x: number, y: number): Promise<GoMoveResponse> {
  const { data } = await client.post<GoMoveResponse>('/go/move', { game_id: gameId, x, y })
  return data
}

export async function passGoTurn(gameId: string): Promise<GoMoveResponse> {
  const { data } = await client.post<GoMoveResponse>('/go/pass', { game_id: gameId })
  return data
}

export async function resignGoGame(gameId: string): Promise<GoMoveResponse> {
  const { data } = await client.post<GoMoveResponse>('/go/resign', { game_id: gameId })
  return data
}

export async function resetGoGame(payload: GoResetGameRequest): Promise<GoGameState> {
  const { data } = await client.post<GoGameState>('/go/reset', payload)
  return data
}

export async function scoreGoGame(gameId: string): Promise<GoScore> {
  const { data } = await client.post<GoScore>('/go/score', { game_id: gameId })
  return data
}

export async function createXiangqiGame(payload: XiangqiNewGameRequest): Promise<XiangqiGameState> {
  const { data } = await client.post<XiangqiGameState>('/xiangqi/new', payload)
  return data
}

export async function getXiangqiState(gameId: string): Promise<XiangqiGameState> {
  const { data } = await client.get<XiangqiGameState>(`/xiangqi/state/${gameId}`)
  return data
}

export async function playXiangqiMove(
  gameId: string,
  fromX: number,
  fromY: number,
  toX: number,
  toY: number,
): Promise<XiangqiMoveResponse> {
  const { data } = await client.post<XiangqiMoveResponse>('/xiangqi/move', {
    game_id: gameId,
    from_x: fromX,
    from_y: fromY,
    to_x: toX,
    to_y: toY,
  })
  return data
}

export async function resetXiangqiGame(payload: XiangqiResetGameRequest): Promise<XiangqiGameState> {
  const { data } = await client.post<XiangqiGameState>('/xiangqi/reset', payload)
  return data
}

export async function createJunqiGame(payload: JunqiNewGameRequest): Promise<JunqiGameState> {
  const { data } = await client.post<JunqiGameState>('/junqi/new', payload)
  return data
}

export async function getJunqiState(gameId: string): Promise<JunqiGameState> {
  const { data } = await client.get<JunqiGameState>(`/junqi/state/${gameId}`)
  return data
}

export async function playJunqiAction(gameId: string, action: JunqiAction): Promise<JunqiActionResponse> {
  const { data } = await client.post<JunqiActionResponse>('/junqi/action', {
    game_id: gameId,
    ...action,
  })
  return data
}

export async function resignJunqiGame(gameId: string): Promise<JunqiActionResponse> {
  const { data } = await client.post<JunqiActionResponse>('/junqi/resign', { game_id: gameId })
  return data
}

export async function resetJunqiGame(payload: JunqiResetGameRequest): Promise<JunqiGameState> {
  const { data } = await client.post<JunqiGameState>('/junqi/reset', payload)
  return data
}
