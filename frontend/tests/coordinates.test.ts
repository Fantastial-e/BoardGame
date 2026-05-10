import { describe, expect, it } from 'vitest'

import { createBoardGeometry, snapToIntersection } from '@/utils/boardGeometry'
import { labelToPoint, pointToLabel } from '@/utils/coordinates'

describe('coordinate helpers', () => {
  it('converts point to A1 style label', () => {
    expect(pointToLabel({ x: 0, y: 0 })).toBe('A1')
    expect(pointToLabel({ x: 18, y: 18 })).toBe('S19')
  })

  it('parses A1 style label', () => {
    expect(labelToPoint('A1')).toEqual({ x: 0, y: 0 })
    expect(labelToPoint('s19')).toEqual({ x: 18, y: 18 })
  })
})

describe('board geometry', () => {
  it('snaps clicks to the nearest intersection', () => {
    const geometry = createBoardGeometry(760, 760, 19)
    const point = snapToIntersection(geometry.originX + geometry.cell * 9 + 2, geometry.originY + geometry.cell * 9 - 2, geometry, 19)
    expect(point).toEqual({ x: 9, y: 9 })
  })

  it('rejects points too far away from intersections', () => {
    const geometry = createBoardGeometry(760, 760, 19)
    const point = snapToIntersection(geometry.originX - geometry.cell, geometry.originY, geometry, 19)
    expect(point).toBeNull()
  })
})
