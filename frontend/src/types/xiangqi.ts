export type SideName = 'red' | 'black'
export type ActorName = 'human' | 'ai'
export type AILevel = 'easy' | 'normal' | 'hard'
export type GameMode = 'human_ai' | 'local'
export type GameStatus = 'playing' | 'finished'

export type PieceKind = 'general' | 'advisor' | 'elephant' | 'horse' | 'chariot' | 'cannon' | 'soldier'
export type PieceCode = `${SideName}_${PieceKind}`
export type Cell = PieceCode | null
export type Board = Cell[][]

export interface Point {
  x: number
  y: number
}

export interface XiangqiMove {
  from_x: number
  from_y: number
  to_x: number
  to_y: number
}

export interface XiangqiMoveRecord extends XiangqiMove {
  piece: PieceCode
  captured: PieceCode | null
  side: SideName
  by: ActorName
  move_number: number
}

export interface XiangqiNewGameRequest {
  mode: GameMode
  player_side?: SideName
  ai_level: AILevel
  ai_depth: number
}

export interface XiangqiMoveRequest extends XiangqiMove {
  game_id: string
}

export interface XiangqiResetGameRequest {
  game_id: string
  mode?: GameMode
  player_side?: SideName
  ai_level?: AILevel
  ai_depth?: number
}

export interface XiangqiGameState {
  game_id: string
  mode: GameMode
  board: Board
  player_side: SideName
  ai_side: SideName | null
  ai_level: AILevel
  ai_depth: number
  current_turn: SideName | null
  status: GameStatus
  winner: SideName | null
  in_check: SideName | null
  last_move: XiangqiMoveRecord | null
  moves: XiangqiMoveRecord[]
  legal_moves: XiangqiMove[]
  message: string | null
  ai_thinking_summary: string | null
}

export interface XiangqiMoveResponse extends XiangqiGameState {
  ai_move: XiangqiMoveRecord | null
}
