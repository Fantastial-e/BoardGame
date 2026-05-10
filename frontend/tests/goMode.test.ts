import { describe, expect, it } from 'vitest'

import type { GoGameState, GoMoveRecord } from '@/types/go'
import { canPlaceGoStone, goMoveActorLabel, goResultText, goStatusText } from '@/utils/goMode'

function state(overrides: Partial<GoGameState> = {}): GoGameState {
  return {
    game_id: 'go-game',
    board_size: 19,
    mode: 'human_vs_ai',
    board: [],
    player_color: 'black',
    ai_color: 'white',
    ai_level: 'normal',
    current_turn: 'black',
    status: 'playing',
    winner: null,
    last_move: null,
    moves: [],
    black_captures: 0,
    white_captures: 0,
    pass_count: 0,
    needs_ai_move: false,
    score: null,
    message: null,
    ai_thinking_summary: null,
    ...overrides,
  }
}

describe('go mode helpers', () => {
  it('allows either local human player to place while playing', () => {
    const localState = state({
      mode: 'human_vs_human',
      ai_color: null,
      ai_level: null,
      current_turn: 'white',
    })

    expect(canPlaceGoStone(localState, false)).toBe(true)
    expect(goStatusText(localState, false, 'human_vs_human')).toBe('请白方落子')
  })

  it('restricts human vs AI to the player turn', () => {
    expect(canPlaceGoStone(state({ current_turn: 'black' }), false)).toBe(true)
    expect(canPlaceGoStone(state({ current_turn: 'white' }), false)).toBe(false)
  })

  it('labels local players by current stone color', () => {
    const move: GoMoveRecord = {
      x: 9,
      y: 9,
      color: 'white',
      by: 'human',
      kind: 'move',
      move_number: 2,
      captured_count: 0,
    }

    expect(goMoveActorLabel(move, 'human_vs_human')).toBe('白方玩家')
  })

  it('formats winner text', () => {
    expect(goResultText('black')).toBe('黑方获胜')
    expect(goResultText('draw')).toBe('平局')
  })
})
