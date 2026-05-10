<template>
  <div ref="wrapperRef" class="junqi-board-shell">
    <canvas
      ref="canvasRef"
      class="junqi-canvas"
      :class="{ 'is-disabled': disabled }"
      aria-label="翻棋军棋棋盘"
      @click="handleClick"
      @mousemove="handleMouseMove"
      @mouseleave="hoverPoint = null"
    />
  </div>
</template>

<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import type { JunqiAction, JunqiBoard, JunqiMoveRecord, Point } from '@/types/junqi'
import { boardHeight, boardWidth, cellTypeText, pieceShortText } from '@/utils/junqiCoordinates'

interface Props {
  board: JunqiBoard
  selected: Point | null
  legalActions: JunqiAction[]
  lastMove: JunqiMoveRecord | null
  disabled?: boolean
}

interface Geometry {
  width: number
  height: number
  originX: number
  originY: number
  cell: number
  boardPixelWidth: number
  boardPixelHeight: number
}

type Edge = [[number, number], [number, number]]

const props = withDefaults(defineProps<Props>(), {
  disabled: false,
})

const emit = defineEmits<{
  square: [point: Point]
}>()

const wrapperRef = ref<HTMLDivElement | null>(null)
const canvasRef = ref<HTMLCanvasElement | null>(null)
const hoverPoint = ref<Point | null>(null)
const size = ref({ width: 520, height: 820 })

let resizeObserver: ResizeObserver | null = null

const campSet = new Set(['1,2', '3,2', '2,3', '1,4', '3,4', '1,7', '3,7', '2,8', '1,9', '3,9'])
const hqSet = new Set(['1,0', '3,0', '1,11', '3,11'])
const roadEdges = buildRoadEdges()
const railEdges = buildRailEdges()

onMounted(() => {
  resizeObserver = new ResizeObserver((entries) => {
    const rect = entries[0]?.contentRect
    if (!rect) return
    const maxWidth = Math.max(320, rect.width)
    const maxHeight = Math.max(520, window.innerHeight - 44)
    let width = Math.min(560, maxWidth)
    let height = width * 1.62
    if (height > maxHeight) {
      height = maxHeight
      width = height / 1.62
    }
    size.value = { width, height }
  })
  if (wrapperRef.value) resizeObserver.observe(wrapperRef.value)
  void nextTick(render)
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
})

watch(
  () => [props.board, props.selected, props.legalActions, props.lastMove, props.disabled, hoverPoint.value, size.value],
  () => void nextTick(render),
  { deep: true },
)

function handleClick(event: MouseEvent): void {
  if (props.disabled) return
  const point = eventToPoint(event)
  if (point) emit('square', point)
}

function handleMouseMove(event: MouseEvent): void {
  if (props.disabled) {
    hoverPoint.value = null
    return
  }
  hoverPoint.value = eventToPoint(event)
}

function eventToPoint(event: MouseEvent): Point | null {
  const canvas = canvasRef.value
  if (!canvas) return null
  const rect = canvas.getBoundingClientRect()
  const x = (event.clientX - rect.left) * (size.value.width / rect.width)
  const y = (event.clientY - rect.top) * (size.value.height / rect.height)
  return snapToPoint(x, y, geometry())
}

function geometry(): Geometry {
  const paddingX = Math.max(46, size.value.width * 0.11)
  const paddingY = Math.max(34, size.value.height * 0.055)
  const usableWidth = size.value.width - paddingX * 2
  const usableHeight = size.value.height - paddingY * 2
  const cell = Math.max(1, Math.min(usableWidth / (boardWidth - 1), usableHeight / (boardHeight - 1)))
  const boardPixelWidth = cell * (boardWidth - 1)
  const boardPixelHeight = cell * (boardHeight - 1)
  return {
    width: size.value.width,
    height: size.value.height,
    originX: (size.value.width - boardPixelWidth) / 2,
    originY: (size.value.height - boardPixelHeight) / 2,
    cell,
    boardPixelWidth,
    boardPixelHeight,
  }
}

function snapToPoint(px: number, py: number, geo: Geometry): Point | null {
  const x = Math.round((px - geo.originX) / geo.cell)
  const y = Math.round((py - geo.originY) / geo.cell)
  if (x < 0 || x >= boardWidth || y < 0 || y >= boardHeight) return null
  const ix = geo.originX + x * geo.cell
  const iy = geo.originY + y * geo.cell
  if (Math.abs(px - ix) > geo.cell * 0.42 || Math.abs(py - iy) > geo.cell * 0.42) return null
  return { x, y }
}

function render(): void {
  const canvas = canvasRef.value
  if (!canvas) return
  const dpr = window.devicePixelRatio || 1
  canvas.style.width = `${size.value.width}px`
  canvas.style.height = `${size.value.height}px`
  canvas.width = Math.floor(size.value.width * dpr)
  canvas.height = Math.floor(size.value.height * dpr)

  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  const geo = geometry()
  drawSurface(ctx, geo)
  drawRoutes(ctx, geo)
  drawSites(ctx, geo)
  drawHighlights(ctx, geo)
  drawPieces(ctx, geo)
  drawHover(ctx, geo)
}

function drawSurface(ctx: CanvasRenderingContext2D, geo: Geometry): void {
  const gradient = ctx.createLinearGradient(0, 0, 0, geo.height)
  gradient.addColorStop(0, '#efe6c8')
  gradient.addColorStop(0.52, '#d7dccb')
  gradient.addColorStop(1, '#efe6c8')
  ctx.fillStyle = gradient
  ctx.fillRect(0, 0, geo.width, geo.height)

  ctx.save()
  ctx.fillStyle = 'rgba(50, 80, 65, 0.08)'
  ctx.fillRect(0, geo.originY + geo.cell * 5.18, geo.width, geo.cell * 0.64)
  ctx.fillRect(0, geo.originY + geo.cell * 5.86, geo.width, geo.cell * 0.64)
  ctx.restore()
}

function drawRoutes(ctx: CanvasRenderingContext2D, geo: Geometry): void {
  ctx.save()
  ctx.lineCap = 'round'
  ctx.strokeStyle = 'rgba(64, 75, 58, 0.42)'
  ctx.lineWidth = 1.2
  drawEdges(ctx, geo, roadEdges)

  ctx.strokeStyle = 'rgba(42, 61, 50, 0.9)'
  ctx.lineWidth = Math.max(3, geo.cell * 0.06)
  drawEdges(ctx, geo, railEdges)
  ctx.restore()
}

function drawEdges(ctx: CanvasRenderingContext2D, geo: Geometry, edges: Edge[]): void {
  for (const [[x1, y1], [x2, y2]] of edges) {
    ctx.beginPath()
    ctx.moveTo(geo.originX + x1 * geo.cell, geo.originY + y1 * geo.cell)
    ctx.lineTo(geo.originX + x2 * geo.cell, geo.originY + y2 * geo.cell)
    ctx.stroke()
  }
}

function drawSites(ctx: CanvasRenderingContext2D, geo: Geometry): void {
  ctx.save()
  for (let y = 0; y < boardHeight; y += 1) {
    for (let x = 0; x < boardWidth; x += 1) {
      const px = geo.originX + x * geo.cell
      const py = geo.originY + y * geo.cell
      const key = `${x},${y}`
      const cell = props.board[y]?.[x]
      if (campSet.has(key)) {
        ctx.fillStyle = 'rgba(69, 130, 92, 0.18)'
        ctx.strokeStyle = 'rgba(47, 101, 71, 0.86)'
        ctx.lineWidth = 1.8
        ctx.beginPath()
        ctx.arc(px, py, geo.cell * 0.34, 0, Math.PI * 2)
        ctx.fill()
        ctx.stroke()
      } else if (hqSet.has(key)) {
        ctx.fillStyle = 'rgba(102, 83, 60, 0.18)'
        ctx.strokeStyle = 'rgba(87, 66, 42, 0.78)'
        ctx.lineWidth = 1.6
        roundRect(ctx, px - geo.cell * 0.31, py - geo.cell * 0.24, geo.cell * 0.62, geo.cell * 0.48, 5)
        ctx.fill()
        ctx.stroke()
      } else {
        ctx.fillStyle = '#f6f1df'
        ctx.strokeStyle = 'rgba(72, 78, 62, 0.42)'
        ctx.lineWidth = 1
        ctx.beginPath()
        ctx.arc(px, py, geo.cell * 0.12, 0, Math.PI * 2)
        ctx.fill()
        ctx.stroke()
      }
      if ((campSet.has(key) || hqSet.has(key)) && geo.cell > 42) {
        ctx.fillStyle = 'rgba(58, 67, 54, 0.68)'
        ctx.font = `700 ${Math.max(9, geo.cell * 0.16)}px "PingFang SC", sans-serif`
        ctx.textAlign = 'center'
        ctx.textBaseline = 'middle'
        ctx.fillText(cell ? cellTypeText(cell.cell_type) : '', px, py + geo.cell * 0.45)
      }
    }
  }
  ctx.restore()
}

function drawHighlights(ctx: CanvasRenderingContext2D, geo: Geometry): void {
  const legalTargets = new Set(props.legalActions.map((action) => `${action.to_x},${action.to_y}`))
  ctx.save()
  for (const key of legalTargets) {
    const [x, y] = key.split(',').map(Number)
    if (Number.isNaN(x) || Number.isNaN(y)) continue
    drawTarget(ctx, geo, x, y, 'rgba(36, 107, 80, 0.22)', 'rgba(36, 107, 80, 0.88)')
  }
  if (props.lastMove) {
    if (props.lastMove.from_x != null && props.lastMove.from_y != null) {
      drawTarget(ctx, geo, props.lastMove.from_x, props.lastMove.from_y, 'rgba(195, 101, 28, 0.16)', 'rgba(181, 82, 23, 0.68)')
    }
    if (props.lastMove.to_x != null && props.lastMove.to_y != null) {
      drawTarget(ctx, geo, props.lastMove.to_x, props.lastMove.to_y, 'rgba(195, 101, 28, 0.24)', 'rgba(181, 82, 23, 0.82)')
    }
  }
  if (props.selected) {
    drawTarget(ctx, geo, props.selected.x, props.selected.y, 'rgba(28, 87, 134, 0.2)', 'rgba(28, 87, 134, 0.9)')
  }
  ctx.restore()
}

function drawTarget(ctx: CanvasRenderingContext2D, geo: Geometry, x: number, y: number, fill: string, stroke: string): void {
  const px = geo.originX + x * geo.cell
  const py = geo.originY + y * geo.cell
  ctx.fillStyle = fill
  ctx.strokeStyle = stroke
  ctx.lineWidth = 2
  ctx.beginPath()
  ctx.arc(px, py, geo.cell * 0.32, 0, Math.PI * 2)
  ctx.fill()
  ctx.stroke()
}

function drawPieces(ctx: CanvasRenderingContext2D, geo: Geometry): void {
  const radius = geo.cell * 0.32
  for (const row of props.board) {
    for (const cell of row) {
      if (!cell.piece) continue
      const px = geo.originX + cell.x * geo.cell
      const py = geo.originY + cell.y * geo.cell
      if (!cell.piece.revealed) {
        drawHiddenPiece(ctx, px, py, radius)
      } else {
        drawRevealedPiece(ctx, px, py, radius, cell.piece.side, pieceShortText(cell.piece.kind, cell.piece.label))
      }
    }
  }
}

function drawHiddenPiece(ctx: CanvasRenderingContext2D, x: number, y: number, radius: number): void {
  ctx.save()
  const gradient = ctx.createLinearGradient(x - radius, y - radius, x + radius, y + radius)
  gradient.addColorStop(0, '#586858')
  gradient.addColorStop(1, '#273629')
  ctx.fillStyle = gradient
  ctx.strokeStyle = 'rgba(255, 255, 255, 0.44)'
  ctx.lineWidth = 1.5
  roundRect(ctx, x - radius, y - radius * 0.78, radius * 2, radius * 1.56, 7)
  ctx.fill()
  ctx.stroke()
  ctx.fillStyle = 'rgba(255, 247, 221, 0.86)'
  ctx.font = `900 ${Math.max(13, radius * 0.78)}px "KaiTi", "STKaiti", "PingFang SC", serif`
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText('军', x, y + radius * 0.02)
  ctx.restore()
}

function drawRevealedPiece(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  radius: number,
  side: string | null,
  label: string,
): void {
  ctx.save()
  const red = side === 'red'
  ctx.fillStyle = red ? '#fff3ea' : '#edf5ff'
  ctx.strokeStyle = red ? '#b12f26' : '#236aa6'
  ctx.lineWidth = 2.2
  ctx.beginPath()
  ctx.arc(x, y, radius, 0, Math.PI * 2)
  ctx.fill()
  ctx.stroke()
  ctx.fillStyle = red ? '#b12f26' : '#1e629a'
  const fontSize = label.length >= 2 ? radius * 0.55 : radius * 0.82
  ctx.font = `900 ${Math.max(12, fontSize)}px "KaiTi", "STKaiti", "PingFang SC", serif`
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText(label, x, y + radius * 0.04)
  ctx.restore()
}

function drawHover(ctx: CanvasRenderingContext2D, geo: Geometry): void {
  if (!hoverPoint.value || props.disabled) return
  drawTarget(ctx, geo, hoverPoint.value.x, hoverPoint.value.y, 'rgba(255, 255, 255, 0.12)', 'rgba(26, 40, 31, 0.36)')
}

function roundRect(ctx: CanvasRenderingContext2D, x: number, y: number, width: number, height: number, radius: number): void {
  ctx.beginPath()
  ctx.moveTo(x + radius, y)
  ctx.lineTo(x + width - radius, y)
  ctx.quadraticCurveTo(x + width, y, x + width, y + radius)
  ctx.lineTo(x + width, y + height - radius)
  ctx.quadraticCurveTo(x + width, y + height, x + width - radius, y + height)
  ctx.lineTo(x + radius, y + height)
  ctx.quadraticCurveTo(x, y + height, x, y + height - radius)
  ctx.lineTo(x, y + radius)
  ctx.quadraticCurveTo(x, y, x + radius, y)
  ctx.closePath()
}

function buildRoadEdges(): Edge[] {
  const edges: Edge[] = []
  for (let y = 0; y < boardHeight; y += 1) {
    for (let x = 0; x < boardWidth - 1; x += 1) edges.push([[x, y], [x + 1, y]])
  }
  for (let x = 0; x < boardWidth; x += 1) {
    for (let y = 0; y < boardHeight - 1; y += 1) {
      if (y === 5 && ![0, 2, 4].includes(x)) continue
      edges.push([[x, y], [x, y + 1]])
    }
  }
  const segments: Edge[] = [
    [[0, 1], [4, 5]],
    [[0, 5], [4, 1]],
    [[0, 3], [2, 1]],
    [[0, 3], [2, 5]],
    [[2, 1], [4, 3]],
    [[2, 5], [4, 3]],
    [[0, 6], [4, 10]],
    [[0, 10], [4, 6]],
    [[0, 8], [2, 6]],
    [[0, 8], [2, 10]],
    [[2, 6], [4, 8]],
    [[2, 10], [4, 8]],
  ]
  for (const [start, end] of segments) addSegment(edges, start, end)
  return edges
}

function buildRailEdges(): Edge[] {
  const edges: Edge[] = []
  for (const y of [1, 5, 6, 10]) {
    for (let x = 0; x < boardWidth - 1; x += 1) edges.push([[x, y], [x + 1, y]])
  }
  for (const x of [0, 4]) {
    for (let y = 1; y < 10; y += 1) edges.push([[x, y], [x, y + 1]])
  }
  return edges
}

function addSegment(edges: Edge[], start: [number, number], end: [number, number]): void {
  const dx = Math.sign(end[0] - start[0])
  const dy = Math.sign(end[1] - start[1])
  let x = start[0]
  let y = start[1]
  while (x !== end[0] || y !== end[1]) {
    edges.push([[x, y], [x + dx, y + dy]])
    x += dx
    y += dy
  }
}
</script>

<style scoped>
.junqi-board-shell {
  align-items: center;
  display: flex;
  justify-content: center;
  min-width: 0;
  width: 100%;
}

.junqi-canvas {
  border: 1px solid #d0d8c9;
  border-radius: 8px;
  box-shadow: 0 18px 40px rgba(35, 48, 38, 0.16);
  display: block;
  max-width: 100%;
}

.junqi-canvas.is-disabled {
  cursor: wait;
  opacity: 0.82;
}
</style>
