import { describe, expect, it } from 'vitest'

import { buildGomokuNewGameRequest, buildGomokuResetGameRequest } from '@/utils/gomokuPayload'

describe('gomoku payload helpers', () => {
  it('sends no AI settings for local human vs human games', () => {
    const payload = buildGomokuNewGameRequest({
      mode: 'human_vs_human',
      playerColor: 'white',
      firstPlayer: 'ai',
      timeLimit: 10,
    })

    expect(payload).toMatchObject({
      board_size: 19,
      mode: 'human_vs_human',
      player_color: 'black',
      ai_level: null,
      first_player: 'human',
      ai_time_limit_seconds: null,
    })
  })

  it('keeps AI settings for human vs AI games', () => {
    const payload = buildGomokuNewGameRequest({
      mode: 'human_vs_ai',
      playerColor: 'white',
      firstPlayer: 'ai',
      timeLimit: 10,
    })

    expect(payload).toMatchObject({
      board_size: 19,
      mode: 'human_vs_ai',
      player_color: 'white',
      ai_level: 'expert',
      first_player: 'ai',
      ai_time_limit_seconds: 10,
    })
  })

  it('adds the game id for reset requests', () => {
    const payload = buildGomokuResetGameRequest('game-1', {
      mode: 'human_vs_human',
      playerColor: 'black',
      firstPlayer: 'human',
      timeLimit: 5,
    })

    expect(payload.game_id).toBe('game-1')
    expect(payload.mode).toBe('human_vs_human')
    expect(payload.ai_level).toBeNull()
  })
})
