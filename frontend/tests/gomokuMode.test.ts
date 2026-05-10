import { describe, expect, it } from 'vitest'

import type { GameState } from '@/types/gomoku'
import { canPlaceStone, moveActorLabel, statusText } from '@/utils/gomokuMode'

function state(overrides: Partial<GameState> = {}): GameState {
  return {
    game_id: 'game',
    board_size: 19,
    mode: 'human_vs_ai',
    board: [],
    player_color: 'black',
    ai_color: 'white',
    ai_level: 'expert',
    first_player: 'human',
    current_turn: 'black',
    status: 'playing',
    winner: null,
    winning_line: [],
    last_move: null,
    moves: [],
    ai_time_limit_seconds: 5,
    ai_thinking_summary: null,
    ...overrides,
  }
}

describe('gomoku mode helpers', () => {
  it('allows either side to click in human vs human while playing', () => {
    const humanState = state({
      mode: 'human_vs_human',
      player_color: 'black',
      ai_color: null,
      ai_level: null,
      current_turn: 'white',
      ai_time_limit_seconds: null,
    })

    expect(canPlaceStone(humanState, false)).toBe(true)
    expect(statusText(humanState, false, 'human_vs_human')).toBe('轮到白棋落子')
  })

  it('keeps human vs AI restricted to the player turn', () => {
    expect(canPlaceStone(state({ current_turn: 'black' }), false)).toBe(true)
    expect(canPlaceStone(state({ current_turn: 'white' }), false)).toBe(false)
  })

  it('labels local human players by stone color', () => {
    expect(moveActorLabel({ x: 9, y: 9, color: 'black', by: 'human', move_number: 1 }, 'human_vs_human')).toBe('黑棋玩家')
    expect(moveActorLabel({ x: 10, y: 9, color: 'white', by: 'human', move_number: 2 }, 'human_vs_human')).toBe('白棋玩家')
  })
})
