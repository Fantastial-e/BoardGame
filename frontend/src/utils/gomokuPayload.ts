import type {
  ActorName,
  ColorName,
  GameMode,
  NewGameRequest,
  ResetGameRequest,
} from '@/types/gomoku'

interface GomokuPayloadOptions {
  mode: GameMode
  playerColor: ColorName
  firstPlayer: ActorName
  timeLimit: number
}

export function buildGomokuNewGameRequest(options: GomokuPayloadOptions): NewGameRequest {
  const isHumanVsAi = options.mode === 'human_vs_ai'
  return {
    board_size: 19,
    mode: options.mode,
    player_color: isHumanVsAi ? options.playerColor : 'black',
    ai_level: isHumanVsAi ? 'expert' : null,
    first_player: isHumanVsAi ? options.firstPlayer : 'human',
    ai_time_limit_seconds: isHumanVsAi ? options.timeLimit : null,
  }
}

export function buildGomokuResetGameRequest(
  gameId: string,
  options: GomokuPayloadOptions,
): ResetGameRequest {
  return {
    game_id: gameId,
    ...buildGomokuNewGameRequest(options),
  }
}
