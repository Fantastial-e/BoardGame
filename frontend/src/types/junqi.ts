export type SideName = 'red' | 'blue'
export type PlayerName = 'player1' | 'player2'
export type ActorName = 'human' | 'ai'
export type GameMode = 'human_ai' | 'local'
export type GameStatus = 'playing' | 'finished'
export type ActionKind = 'reveal' | 'move' | 'attack' | 'resign'
export type CellType = 'station' | 'camp' | 'headquarters'

export type PieceKind =
  | 'flag'
  | 'commander'
  | 'army_commander'
  | 'division_commander'
  | 'brigade_commander'
  | 'regiment_commander'
  | 'battalion_commander'
  | 'company_commander'
  | 'platoon_commander'
  | 'engineer'
  | 'bomb'
  | 'landmine'

export interface Point {
  x: number
  y: number
}

export interface JunqiPiece {
  revealed: boolean
  side: SideName | null
  kind: PieceKind | null
  label: string | null
}

export interface JunqiCell {
  x: number
  y: number
  cell_type: CellType
  piece: JunqiPiece | null
}

export type JunqiBoard = JunqiCell[][]

export interface JunqiAction {
  kind: ActionKind
  from_x?: number | null
  from_y?: number | null
  to_x?: number | null
  to_y?: number | null
}

export interface JunqiMoveRecord extends JunqiAction {
  player: PlayerName
  side: SideName | null
  by: ActorName
  move_number: number
  piece: JunqiPiece | null
  captured: JunqiPiece | null
  note: string | null
}

export interface JunqiNewGameRequest {
  mode: GameMode
  ai_time_limit_seconds?: number
  seed?: number | null
}

export interface JunqiActionRequest extends JunqiAction {
  game_id: string
}

export interface JunqiResetGameRequest {
  game_id: string
  mode?: GameMode
  ai_time_limit_seconds?: number
  seed?: number | null
}

export interface JunqiGameState {
  game_id: string
  mode: GameMode
  board: JunqiBoard
  current_player: PlayerName | null
  current_side: SideName | null
  player_side: SideName | null
  ai_side: SideName | null
  player_sides: Record<PlayerName, SideName | null>
  status: GameStatus
  winner_player: PlayerName | null
  winner_side: SideName | null
  last_move: JunqiMoveRecord | null
  moves: JunqiMoveRecord[]
  legal_actions: JunqiAction[]
  message: string | null
  ai_thinking_summary: string | null
}

export interface JunqiActionResponse extends JunqiGameState {
  ai_action: JunqiMoveRecord | null
}
