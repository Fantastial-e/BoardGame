import { describe, expect, it } from 'vitest'

import type { Board } from '@/types/gomoku'
import { checkWinner } from '@/utils/gomokuRules'

function emptyBoard(): Board {
  return Array.from({ length: 19 }, () => Array.from({ length: 19 }, () => 0 as const))
}

describe('frontend gomoku rules', () => {
  it('detects a horizontal five', () => {
    const board = emptyBoard()
    for (let x = 4; x <= 8; x += 1) board[9][x] = 1
    const result = checkWinner(board, { x: 8, y: 9 })
    expect(result.winner).toBe(1)
    expect(result.winningLine).toHaveLength(5)
  })

  it('detects an overline as a win', () => {
    const board = emptyBoard()
    for (let x = 4; x <= 9; x += 1) board[9][x] = 2
    const result = checkWinner(board, { x: 9, y: 9 })
    expect(result.winner).toBe(2)
    expect(result.winningLine).toHaveLength(6)
  })
})
