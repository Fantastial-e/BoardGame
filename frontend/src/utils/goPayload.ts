import type { AILevel, GameMode, GoNewGameRequest, GoResetGameRequest } from '@/types/go'

interface GoPayloadOptions {
  mode: GameMode
  aiLevel: AILevel
  boardSize?: 9 | 13 | 19
}

export function buildGoNewGameRequest(options: GoPayloadOptions): GoNewGameRequest {
  const isHumanVsAi = options.mode === 'human_vs_ai'
  return {
    board_size: options.boardSize ?? 19,
    mode: options.mode,
    player_color: 'black',
    ai_level: isHumanVsAi ? options.aiLevel : null,
  }
}

export function buildGoResetGameRequest(gameId: string, options: GoPayloadOptions): GoResetGameRequest {
  return {
    game_id: gameId,
    ...buildGoNewGameRequest(options),
  }
}
