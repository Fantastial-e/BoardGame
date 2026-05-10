import { describe, expect, it } from 'vitest'

import { buildGoNewGameRequest, buildGoResetGameRequest } from '@/utils/goPayload'

describe('go payload helpers', () => {
  it('creates default human vs AI payload with player as black', () => {
    const payload = buildGoNewGameRequest({
      mode: 'human_vs_ai',
      aiLevel: 'hard',
    })

    expect(payload).toMatchObject({
      board_size: 19,
      mode: 'human_vs_ai',
      player_color: 'black',
      ai_level: 'hard',
    })
  })

  it('removes AI level for local human games', () => {
    const payload = buildGoNewGameRequest({
      mode: 'human_vs_human',
      aiLevel: 'easy',
    })

    expect(payload).toMatchObject({
      board_size: 19,
      mode: 'human_vs_human',
      player_color: 'black',
      ai_level: null,
    })
  })

  it('adds game id for reset payloads', () => {
    const payload = buildGoResetGameRequest('go-1', {
      mode: 'human_vs_ai',
      aiLevel: 'normal',
    })

    expect(payload.game_id).toBe('go-1')
    expect(payload.mode).toBe('human_vs_ai')
    expect(payload.ai_level).toBe('normal')
  })
})
