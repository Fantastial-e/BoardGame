export type Cell = 0 | 1 | 2
export type Board = Cell[][]
export type ColorName = 'black' | 'white'
export type ActorName = 'human' | 'ai'
export type AILevel = 'expert'
export type GameStatus = 'playing' | 'finished'
export type GameMode = 'human_vs_ai' | 'human_vs_human'

export interface Point {
  x: number
  y: number
}

export interface MoveRecord extends Point {
  color: ColorName
  by: ActorName
  move_number: number
}

export interface NewGameRequest {
  board_size?: number
  mode: GameMode
  player_color: ColorName
  ai_level?: AILevel | null
  first_player: ActorName
  ai_time_limit_seconds?: number | null
}

export interface MoveRequest extends Point {
  game_id: string
}

export interface ResetGameRequest {
  game_id: string
  board_size?: number
  mode?: GameMode
  player_color?: ColorName
  ai_level?: AILevel | null
  first_player?: ActorName
  ai_time_limit_seconds?: number | null
}

export interface GameState {
  game_id: string
  board_size: number
  mode: GameMode
  board: Board
  player_color: ColorName
  ai_color: ColorName | null
  ai_level: AILevel | null
  first_player: ActorName
  current_turn: ColorName | null
  status: GameStatus
  winner: ColorName | 'draw' | null
  winning_line: Point[]
  last_move: MoveRecord | null
  moves: MoveRecord[]
  ai_time_limit_seconds: number | null
  ai_thinking_summary: string | null
}

export interface MoveResponse extends GameState {
  ai_move: MoveRecord | null
}
