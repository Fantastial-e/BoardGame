import { describe, expect, it } from 'vitest'

import { actionKey, actionText, pointLabel, sideText } from '@/utils/junqiCoordinates'
import { buildJunqiNewGameRequest, buildJunqiResetGameRequest } from '@/utils/junqiPayload'

describe('junqi payload helpers', () => {
  it('creates default human vs AI payload with strongest AI time limit', () => {
    const payload = buildJunqiNewGameRequest({ mode: 'human_ai' })

    expect(payload).toMatchObject({
      mode: 'human_ai',
      ai_time_limit_seconds: 2,
    })
  })

  it('creates reset payload with game id and local mode', () => {
    const payload = buildJunqiResetGameRequest('junqi-1', { mode: 'local', aiTimeLimitSeconds: 1.5 })

    expect(payload).toMatchObject({
      game_id: 'junqi-1',
      mode: 'local',
      ai_time_limit_seconds: 1.5,
    })
  })
})

describe('junqi coordinate helpers', () => {
  it('formats side and coordinate labels', () => {
    expect(sideText('red')).toBe('红方')
    expect(sideText('blue')).toBe('蓝方')
    expect(pointLabel(0, 0)).toBe('A1')
    expect(pointLabel(4, 11)).toBe('L5')
  })

  it('formats action text and stable keys', () => {
    const action = { kind: 'attack' as const, from_x: 0, from_y: 1, to_x: 0, to_y: 2 }

    expect(actionText(action)).toBe('B1 攻击 C1')
    expect(actionKey(action)).toBe('attack:0,1->0,2')
  })
})
