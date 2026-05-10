import type { Point } from '@/types/gomoku'

export interface BoardGeometry {
  width: number
  height: number
  originX: number
  originY: number
  cell: number
  boardPixelSize: number
}

export function createBoardGeometry(width: number, height: number, boardSize: number): BoardGeometry {
  const padding = Math.max(38, Math.min(width, height) * 0.07)
  const boardPixelSize = Math.max(1, Math.min(width, height) - padding * 2)
  const cell = boardPixelSize / (boardSize - 1)
  return {
    width,
    height,
    originX: (width - boardPixelSize) / 2,
    originY: (height - boardPixelSize) / 2,
    cell,
    boardPixelSize,
  }
}

export function snapToIntersection(
  px: number,
  py: number,
  geometry: BoardGeometry,
  boardSize: number,
): Point | null {
  const x = Math.round((px - geometry.originX) / geometry.cell)
  const y = Math.round((py - geometry.originY) / geometry.cell)
  const ix = geometry.originX + x * geometry.cell
  const iy = geometry.originY + y * geometry.cell
  const maxDistance = geometry.cell * 0.45

  if (x < 0 || y < 0 || x >= boardSize || y >= boardSize) return null
  if (Math.abs(px - ix) > maxDistance || Math.abs(py - iy) > maxDistance) return null
  return { x, y }
}
