<template>
  <div ref="wrapperRef" class="xiangqi-board-shell">
    <canvas
      ref="canvasRef"
      class="xiangqi-canvas"
      :class="{ 'is-disabled': disabled }"
      aria-label="中国象棋棋盘"
      @click="handleClick"
      @mousemove="handleMouseMove"
      @mouseleave="hoverPoint = null"
    />
  </div>
</template>

<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import type { Board, Point, XiangqiMove, XiangqiMoveRecord } from '@/types/xiangqi'
import { pieceSide, pieceText } from '@/utils/xiangqiCoordinates'

interface Props {
  board: Board
  selected: Point | null
  legalMoves: XiangqiMove[]
  lastMove: XiangqiMoveRecord | null
  disabled?: boolean
}

interface XiangqiGeometry {
  width: number
  height: number
  originX: number
  originY: number
  cell: number
  boardWidth: number
  boardHeight: number
}

const props = withDefaults(defineProps<Props>(), {
  disabled: false,
})

const emit = defineEmits<{
  square: [point: Point]
}>()

const wrapperRef = ref<HTMLDivElement | null>(null)
const canvasRef = ref<HTMLCanvasElement | null>(null)
const hoverPoint = ref<Point | null>(null)
const size = ref({ width: 720, height: 820 })

let resizeObserver: ResizeObserver | null = null

onMounted(() => {
  resizeObserver = new ResizeObserver((entries) => {
    const rect = entries[0]?.contentRect
    if (!rect) return
    const maxWidth = Math.max(340, rect.width)
    const maxHeight = Math.max(420, window.innerHeight - 44)
    let width = Math.min(760, maxWidth)
    let height = width * (820 / 720)
    if (height > maxHeight) {
      height = maxHeight
      width = height * (720 / 820)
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
  () => [props.board, props.selected, props.legalMoves, props.lastMove, props.disabled, hoverPoint.value, size.value],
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

function geometry(): XiangqiGeometry {
  const padding = Math.max(34, Math.min(size.value.width, size.value.height) * 0.07)
  const usableWidth = size.value.width - padding * 2
  const usableHeight = size.value.height - padding * 2
  const cell = Math.max(1, Math.min(usableWidth / 8, usableHeight / 9))
  const boardWidth = cell * 8
  const boardHeight = cell * 9
  return {
    width: size.value.width,
    height: size.value.height,
    originX: (size.value.width - boardWidth) / 2,
    originY: (size.value.height - boardHeight) / 2,
    cell,
    boardWidth,
    boardHeight,
  }
}

function snapToPoint(px: number, py: number, geo: XiangqiGeometry): Point | null {
  const x = Math.round((px - geo.originX) / geo.cell)
  const y = Math.round((py - geo.originY) / geo.cell)
  if (x < 0 || x > 8 || y < 0 || y > 9) return null
  const ix = geo.originX + x * geo.cell
  const iy = geo.originY + y * geo.cell
  if (Math.abs(px - ix) > geo.cell * 0.46 || Math.abs(py - iy) > geo.cell * 0.46) return null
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
  drawGrid(ctx, geo)
  drawHighlights(ctx, geo)
  drawPieces(ctx, geo)
  drawHover(ctx, geo)
}

function drawSurface(ctx: CanvasRenderingContext2D, geo: XiangqiGeometry): void {
  const gradient = ctx.createLinearGradient(0, 0, geo.width, geo.height)
  gradient.addColorStop(0, '#f3d991')
  gradient.addColorStop(0.5, '#e3bb68')
  gradient.addColorStop(1, '#f0d08b')
  ctx.fillStyle = gradient
  ctx.fillRect(0, 0, geo.width, geo.height)

  ctx.save()
  ctx.globalAlpha = 0.16
  ctx.strokeStyle = '#9a632d'
  for (let i = 0; i < 46; i += 1) {
    const y = (i * 31) % geo.height
    ctx.beginPath()
    for (let x = -20; x <= geo.width + 20; x += 28) {
      const wave = Math.sin((x + i * 17) / 52) * 4
      if (x === -20) ctx.moveTo(x, y + wave)
      else ctx.lineTo(x, y + wave)
    }
    ctx.stroke()
  }
  ctx.restore()
}

function drawGrid(ctx: CanvasRenderingContext2D, geo: XiangqiGeometry): void {
  const x0 = geo.originX
  const y0 = geo.originY
  const x8 = geo.originX + geo.cell * 8
  const y9 = geo.originY + geo.cell * 9

  ctx.save()
  ctx.strokeStyle = 'rgba(67, 39, 18, 0.86)'
  ctx.lineWidth = 1.35

  for (let y = 0; y <= 9; y += 1) {
    const py = geo.originY + y * geo.cell
    ctx.beginPath()
    ctx.moveTo(x0, py)
    ctx.lineTo(x8, py)
    ctx.stroke()
  }

  for (let x = 0; x <= 8; x += 1) {
    const px = geo.originX + x * geo.cell
    ctx.beginPath()
    ctx.moveTo(px, y0)
    ctx.lineTo(px, geo.originY + geo.cell * 4)
    ctx.moveTo(px, geo.originY + geo.cell * 5)
    ctx.lineTo(px, y9)
    ctx.stroke()
  }

  ctx.lineWidth = 2.3
  ctx.strokeRect(x0, y0, geo.boardWidth, geo.boardHeight)
  drawPalace(ctx, geo, 0)
  drawPalace(ctx, geo, 7)
  drawRiver(ctx, geo)
  drawPlacementMarks(ctx, geo)
  ctx.restore()
}

function drawPalace(ctx: CanvasRenderingContext2D, geo: XiangqiGeometry, topY: number): void {
  const left = geo.originX + geo.cell * 3
  const right = geo.originX + geo.cell * 5
  const top = geo.originY + geo.cell * topY
  const bottom = geo.originY + geo.cell * (topY + 2)
  ctx.beginPath()
  ctx.moveTo(left, top)
  ctx.lineTo(right, bottom)
  ctx.moveTo(right, top)
  ctx.lineTo(left, bottom)
  ctx.stroke()
}

function drawRiver(ctx: CanvasRenderingContext2D, geo: XiangqiGeometry): void {
  ctx.save()
  ctx.fillStyle = 'rgba(76, 44, 18, 0.72)'
  ctx.font = `800 ${Math.max(24, geo.cell * 0.42)}px "KaiTi", "STKaiti", "PingFang SC", serif`
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  const y = geo.originY + geo.cell * 4.5
  ctx.fillText('楚河', geo.originX + geo.cell * 2.15, y)
  ctx.fillText('汉界', geo.originX + geo.cell * 5.85, y)
  ctx.restore()
}

function drawPlacementMarks(ctx: CanvasRenderingContext2D, geo: XiangqiGeometry): void {
  const points = [
    [1, 2],
    [7, 2],
    [0, 3],
    [2, 3],
    [4, 3],
    [6, 3],
    [8, 3],
    [1, 7],
    [7, 7],
    [0, 6],
    [2, 6],
    [4, 6],
    [6, 6],
    [8, 6],
  ]
  ctx.save()
  ctx.strokeStyle = 'rgba(67, 39, 18, 0.55)'
  ctx.lineWidth = 1.1
  for (const [x, y] of points) {
    const px = geo.originX + x * geo.cell
    const py = geo.originY + y * geo.cell
    const gap = geo.cell * 0.12
    const len = geo.cell * 0.22
    for (const sx of [-1, 1]) {
      for (const sy of [-1, 1]) {
        if ((x === 0 && sx < 0) || (x === 8 && sx > 0)) continue
        ctx.beginPath()
        ctx.moveTo(px + sx * gap, py + sy * gap)
        ctx.lineTo(px + sx * (gap + len), py + sy * gap)
        ctx.moveTo(px + sx * gap, py + sy * gap)
        ctx.lineTo(px + sx * gap, py + sy * (gap + len))
        ctx.stroke()
      }
    }
  }
  ctx.restore()
}

function drawHighlights(ctx: CanvasRenderingContext2D, geo: XiangqiGeometry): void {
  const legalTargets = new Set(props.legalMoves.map((move) => `${move.to_x},${move.to_y}`))
  ctx.save()
  for (const key of legalTargets) {
    const [x, y] = key.split(',').map(Number)
    drawTarget(ctx, geo, x, y, 'rgba(35, 105, 77, 0.26)', 'rgba(28, 111, 78, 0.82)')
  }
  if (props.lastMove) {
    drawTarget(ctx, geo, props.lastMove.from_x, props.lastMove.from_y, 'rgba(210, 105, 28, 0.16)', 'rgba(181, 82, 23, 0.65)')
    drawTarget(ctx, geo, props.lastMove.to_x, props.lastMove.to_y, 'rgba(210, 105, 28, 0.2)', 'rgba(181, 82, 23, 0.8)')
  }
  if (props.selected) {
    drawTarget(ctx, geo, props.selected.x, props.selected.y, 'rgba(19, 91, 140, 0.22)', 'rgba(19, 91, 140, 0.9)')
  }
  ctx.restore()
}

function drawTarget(
  ctx: CanvasRenderingContext2D,
  geo: XiangqiGeometry,
  x: number,
  y: number,
  fill: string,
  stroke: string,
): void {
  const px = geo.originX + x * geo.cell
  const py = geo.originY + y * geo.cell
  ctx.fillStyle = fill
  ctx.strokeStyle = stroke
  ctx.lineWidth = 2
  ctx.beginPath()
  ctx.arc(px, py, geo.cell * 0.28, 0, Math.PI * 2)
  ctx.fill()
  ctx.stroke()
}

function drawPieces(ctx: CanvasRenderingContext2D, geo: XiangqiGeometry): void {
  const radius = geo.cell * 0.38
  for (let y = 0; y < props.board.length; y += 1) {
    for (let x = 0; x < props.board[y].length; x += 1) {
      const piece = props.board[y][x]
      if (!piece) continue
      const px = geo.originX + x * geo.cell
      const py = geo.originY + y * geo.cell
      drawPiece(ctx, px, py, radius, piece)
    }
  }
}

function drawPiece(ctx: CanvasRenderingContext2D, x: number, y: number, radius: number, piece: NonNullable<Board[number][number]>): void {
  const side = pieceSide(piece)
  ctx.save()
  ctx.shadowColor = 'rgba(48, 28, 11, 0.28)'
  ctx.shadowBlur = 8
  ctx.shadowOffsetY = 4
  const gradient = ctx.createRadialGradient(x - radius * 0.3, y - radius * 0.36, radius * 0.2, x, y, radius)
  gradient.addColorStop(0, '#fff8df')
  gradient.addColorStop(0.72, '#ecd18f')
  gradient.addColorStop(1, '#b68037')
  ctx.fillStyle = gradient
  ctx.beginPath()
  ctx.arc(x, y, radius, 0, Math.PI * 2)
  ctx.fill()
  ctx.shadowColor = 'transparent'
  ctx.strokeStyle = side === 'red' ? '#bc2f26' : '#1f2624'
  ctx.lineWidth = Math.max(2.2, radius * 0.13)
  ctx.stroke()
  ctx.fillStyle = side === 'red' ? '#bc2f26' : '#1f2624'
  ctx.font = `900 ${radius * 1.1}px "KaiTi", "STKaiti", "PingFang SC", serif`
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText(pieceText(piece), x, y + radius * 0.04)
  ctx.restore()
}

function drawHover(ctx: CanvasRenderingContext2D, geo: XiangqiGeometry): void {
  if (!hoverPoint.value) return
  const piece = props.board[hoverPoint.value.y]?.[hoverPoint.value.x]
  const legal = props.legalMoves.some((move) => move.to_x === hoverPoint.value?.x && move.to_y === hoverPoint.value?.y)
  if (!piece && !legal) return
  ctx.save()
  drawTarget(ctx, geo, hoverPoint.value.x, hoverPoint.value.y, 'rgba(255, 255, 255, 0.16)', 'rgba(37, 51, 39, 0.55)')
  ctx.restore()
}
</script>

<style scoped>
.xiangqi-board-shell {
  align-items: center;
  display: flex;
  justify-content: center;
  min-height: 620px;
  width: 100%;
}

.xiangqi-canvas {
  border: 1px solid rgba(81, 48, 21, 0.42);
  box-shadow: 0 18px 42px rgba(44, 29, 13, 0.24);
  cursor: pointer;
  display: block;
  max-width: 100%;
}

.xiangqi-canvas.is-disabled {
  cursor: not-allowed;
}

@media (max-width: 900px) {
  .xiangqi-board-shell {
    min-height: 420px;
  }
}
</style>
