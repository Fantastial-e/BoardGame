export type Cell = 0 | 1 | 2
export type Board = Cell[][]
export type ColorName = 'black' | 'white'
export type ActorName = 'human' | 'ai'
export type AILevel = 'easy' | 'normal' | 'hard'
export type GameMode = 'human_vs_ai' | 'human_vs_human'
export type GameStatus = 'playing' | 'finished'
export type MoveKind = 'move' | 'pass' | 'resign'
export type WinnerName = ColorName | 'draw'

export interface Point {
  x: number
  y: number
}

export interface GoScore {
  black_stones: number
  white_stones: number
  black_captures: number
  white_captures: number
  black_territory: number
  white_territory: number
  neutral_points: number
  black_score: number
  white_score: number
  winner: WinnerName
  scoring_note: string
}

export interface GoMoveRecord {
  x: number | null
  y: number | null
  color: ColorName
  by: ActorName
  kind: MoveKind
  move_number: number
  captured_count: number
}

export interface GoNewGameRequest {
  board_size?: 9 | 13 | 19
  mode: GameMode
  player_color?: ColorName
  ai_level?: AILevel | null
}

export interface GoMoveRequest extends Point {
  game_id: string
}

export interface GoResetGameRequest {
  game_id: string
  board_size?: 9 | 13 | 19
  mode?: GameMode
  player_color?: ColorName
  ai_level?: AILevel | null
}

export interface GoGameState {
  game_id: string
  board_size: number
  mode: GameMode
  board: Board
  player_color: ColorName
  ai_color: ColorName | null
  ai_level: AILevel | null
  current_turn: ColorName | null
  status: GameStatus
  winner: WinnerName | null
  last_move: GoMoveRecord | null
  moves: GoMoveRecord[]
  black_captures: number
  white_captures: number
  pass_count: number
  needs_ai_move: boolean
  score: GoScore | null
  message: string | null
  ai_thinking_summary: string | null
}

export interface GoMoveResponse extends GoGameState {
  ai_move: GoMoveRecord | null
}
