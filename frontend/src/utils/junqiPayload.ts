import type { GameMode, JunqiNewGameRequest, JunqiResetGameRequest } from '@/types/junqi'

export interface JunqiPayloadOptions {
  mode: GameMode
  aiTimeLimitSeconds?: number
}

export function buildJunqiNewGameRequest(options: JunqiPayloadOptions): JunqiNewGameRequest {
  return {
    mode: options.mode,
    ai_time_limit_seconds: options.aiTimeLimitSeconds ?? 2,
  }
}

export function buildJunqiResetGameRequest(gameId: string, options: JunqiPayloadOptions): JunqiResetGameRequest {
  return {
    game_id: gameId,
    mode: options.mode,
    ai_time_limit_seconds: options.aiTimeLimitSeconds ?? 2,
  }
}
