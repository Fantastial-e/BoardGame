<template>
  <div ref="wrapperRef" class="board-shell">
    <canvas
      ref="canvasRef"
      class="gomoku-canvas"
      :class="{ 'is-disabled': disabled }"
      aria-label="五子棋棋盘"
      @click="handleClick"
      @mousemove="handleMouseMove"
      @mouseleave="hoverPoint = null"
    />
  </div>
</template>

<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import { createBoardGeometry, snapToIntersection, type BoardGeometry } from '@/utils/boardGeometry'
import type { Board, MoveRecord, Point } from '@/types/gomoku'

interface Props {
  board: Board
  boardSize: number
  lastMove: MoveRecord | null
  winningLine: Point[]
  disabled?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  disabled: false,
})

const emit = defineEmits<{
  place: [point: Point]
}>()

const wrapperRef = ref<HTMLDivElement | null>(null)
const canvasRef = ref<HTMLCanvasElement | null>(null)
const hoverPoint = ref<Point | null>(null)
const size = ref({ width: 760, height: 760 })

let resizeObserver: ResizeObserver | null = null

onMounted(() => {
  resizeObserver = new ResizeObserver((entries) => {
    const rect = entries[0]?.contentRect
    if (!rect) return
    const edge = Math.max(320, Math.min(rect.width, window.innerHeight - 44))
    size.value = { width: edge, height: edge }
  })
  if (wrapperRef.value) resizeObserver.observe(wrapperRef.value)
  void nextTick(render)
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
})

watch(
  () => [props.board, props.lastMove, props.winningLine, props.disabled, hoverPoint.value, size.value],
  () => void nextTick(render),
  { deep: true },
)

function handleClick(event: MouseEvent): void {
  if (props.disabled) return
  const point = eventToPoint(event)
  if (!point || props.board[point.y]?.[point.x] !== 0) return
  emit('place', point)
}

function handleMouseMove(event: MouseEvent): void {
  if (props.disabled) {
    hoverPoint.value = null
    return
  }
  const point = eventToPoint(event)
  hoverPoint.value = point && props.board[point.y]?.[point.x] === 0 ? point : null
}

function eventToPoint(event: MouseEvent): Point | null {
  const canvas = canvasRef.value
  if (!canvas) return null
  const rect = canvas.getBoundingClientRect()
  const x = (event.clientX - rect.left) * (size.value.width / rect.width)
  const y = (event.clientY - rect.top) * (size.value.height / rect.height)
  return snapToIntersection(x, y, geometry(), props.boardSize)
}

function geometry(): BoardGeometry {
  return createBoardGeometry(size.value.width, size.value.height, props.boardSize)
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
  drawWood(ctx, geo)
  drawCoordinates(ctx, geo)
  drawGrid(ctx, geo)
  drawWinningLine(ctx, geo)
  drawStones(ctx, geo)
  drawHover(ctx, geo)
}

function drawWood(ctx: CanvasRenderingContext2D, geo: BoardGeometry): void {
  const gradient = ctx.createLinearGradient(0, 0, geo.width, geo.height)
  gradient.addColorStop(0, '#f1d08b')
  gradient.addColorStop(0.5, '#d7a85c')
  gradient.addColorStop(1, '#efd094')
  ctx.fillStyle = gradient
  ctx.fillRect(0, 0, geo.width, geo.height)

  ctx.save()
  ctx.globalAlpha = 0.18
  for (let i = 0; i < 70; i += 1) {
    const y = (i * 37) % geo.height
    const tone = i % 2 === 0 ? '#8f5f2c' : '#fff2c7'
    ctx.strokeStyle = tone
    ctx.lineWidth = 0.8 + (i % 5) * 0.18
    ctx.beginPath()
    for (let x = -20; x <= geo.width + 20; x += 24) {
      const wave = Math.sin((x + i * 13) / 48) * 5
      if (x === -20) ctx.moveTo(x, y + wave)
      else ctx.lineTo(x, y + wave)
    }
    ctx.stroke()
  }
  ctx.restore()
}

function drawCoordinates(ctx: CanvasRenderingContext2D, geo: BoardGeometry): void {
  ctx.save()
  ctx.fillStyle = '#263224'
  ctx.font = `600 ${Math.max(12, geo.cell * 0.34)}px Inter, "PingFang SC", sans-serif`
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  for (let i = 0; i < props.boardSize; i += 1) {
    const px = geo.originX + i * geo.cell
    const py = geo.originY + i * geo.cell
    ctx.fillText(String.fromCharCode(65 + i), px, geo.originY - geo.cell * 0.62)
    ctx.fillText(`${i + 1}`, geo.originX - geo.cell * 0.68, py)
  }
  ctx.restore()
}

function drawGrid(ctx: CanvasRenderingContext2D, geo: BoardGeometry): void {
  ctx.save()
  ctx.strokeStyle = 'rgba(42, 34, 24, 0.82)'
  ctx.lineWidth = 1.2
  for (let i = 0; i < props.boardSize; i += 1) {
    const offset = i * geo.cell
    ctx.beginPath()
    ctx.moveTo(geo.originX, geo.originY + offset)
    ctx.lineTo(geo.originX + geo.boardPixelSize, geo.originY + offset)
    ctx.stroke()

    ctx.beginPath()
    ctx.moveTo(geo.originX + offset, geo.originY)
    ctx.lineTo(geo.originX + offset, geo.originY + geo.boardPixelSize)
    ctx.stroke()
  }

  const stars = [3, 9, 15]
  ctx.fillStyle = 'rgba(42, 34, 24, 0.78)'
  for (const x of stars) {
    for (const y of stars) {
      const px = geo.originX + x * geo.cell
      const py = geo.originY + y * geo.cell
      ctx.beginPath()
      ctx.arc(px, py, Math.max(3.5, geo.cell * 0.1), 0, Math.PI * 2)
      ctx.fill()
    }
  }
  ctx.restore()
}

function drawWinningLine(ctx: CanvasRenderingContext2D, geo: BoardGeometry): void {
  if (props.winningLine.length < 2) return
  ctx.save()
  ctx.strokeStyle = 'rgba(18, 126, 88, 0.92)'
  ctx.lineWidth = Math.max(7, geo.cell * 0.22)
  ctx.lineCap = 'round'
  ctx.beginPath()
  props.winningLine.forEach((point, index) => {
    const px = geo.originX + point.x * geo.cell
    const py = geo.originY + point.y * geo.cell
    if (index === 0) ctx.moveTo(px, py)
    else ctx.lineTo(px, py)
  })
  ctx.stroke()
  ctx.restore()
}

function drawStones(ctx: CanvasRenderingContext2D, geo: BoardGeometry): void {
  const radius = geo.cell * 0.42
  const winningKeys = new Set(props.winningLine.map((point) => `${point.x},${point.y}`))
  for (let y = 0; y < props.board.length; y += 1) {
    for (let x = 0; x < props.board[y].length; x += 1) {
      const cell = props.board[y][x]
      if (cell === 0) continue
      const px = geo.originX + x * geo.cell
      const py = geo.originY + y * geo.cell
      drawStone(ctx, px, py, radius, cell)
      if (winningKeys.has(`${x},${y}`)) {
        ctx.save()
        ctx.strokeStyle = '#12805c'
        ctx.lineWidth = 3
        ctx.beginPath()
        ctx.arc(px, py, radius + 4, 0, Math.PI * 2)
        ctx.stroke()
        ctx.restore()
      }
    }
  }

  if (props.lastMove) {
    const px = geo.originX + props.lastMove.x * geo.cell
    const py = geo.originY + props.lastMove.y * geo.cell
    ctx.save()
    ctx.strokeStyle = '#d94836'
    ctx.lineWidth = 2.4
    ctx.beginPath()
    ctx.arc(px, py, radius * 0.34, 0, Math.PI * 2)
    ctx.stroke()
    ctx.restore()
  }
}

function drawStone(ctx: CanvasRenderingContext2D, x: number, y: number, radius: number, cell: 1 | 2): void {
  ctx.save()
  ctx.shadowColor = 'rgba(0, 0, 0, 0.28)'
  ctx.shadowBlur = 8
  ctx.shadowOffsetY = 3
  const gradient = ctx.createRadialGradient(x - radius * 0.35, y - radius * 0.45, radius * 0.12, x, y, radius)
  if (cell === 1) {
    gradient.addColorStop(0, '#6f6f67')
    gradient.addColorStop(0.45, '#1d1c1a')
    gradient.addColorStop(1, '#050505')
  } else {
    gradient.addColorStop(0, '#ffffff')
    gradient.addColorStop(0.55, '#ece7dc')
    gradient.addColorStop(1, '#c7bfae')
  }
  ctx.fillStyle = gradient
  ctx.beginPath()
  ctx.arc(x, y, radius, 0, Math.PI * 2)
  ctx.fill()
  ctx.restore()
}

function drawHover(ctx: CanvasRenderingContext2D, geo: BoardGeometry): void {
  if (!hoverPoint.value) return
  const px = geo.originX + hoverPoint.value.x * geo.cell
  const py = geo.originY + hoverPoint.value.y * geo.cell
  ctx.save()
  ctx.fillStyle = 'rgba(19, 98, 72, 0.28)'
  ctx.beginPath()
  ctx.arc(px, py, geo.cell * 0.28, 0, Math.PI * 2)
  ctx.fill()
  ctx.restore()
}
</script>

<style scoped>
.board-shell {
  align-items: center;
  display: flex;
  justify-content: center;
  min-height: 620px;
  width: 100%;
}

.gomoku-canvas {
  border: 1px solid rgba(66, 47, 27, 0.35);
  box-shadow: 0 18px 42px rgba(34, 26, 15, 0.22);
  cursor: crosshair;
  display: block;
  max-width: min(100%, calc(100vh - 44px));
}

.gomoku-canvas.is-disabled {
  cursor: not-allowed;
}

@media (max-width: 900px) {
  .board-shell {
    min-height: 360px;
  }
}
</style>
