import type { ReactNode } from 'react'
import type { CategoryTreeRow } from '../categoryTree'

const STEP = 44
const ICON_CENTER = 20
const CELL_PADDING = 14

const ELBOW_WIDTH = 16
const ARROW_HALF_HEIGHT = 5

const lineStyles = 'pointer-events-none absolute w-0.5 bg-neutral-300'
const elbowStyles = 'pointer-events-none absolute w-4 rounded-bl-lg border-b-2 border-l-2 border-neutral-300'
const arrowStyles =
  'pointer-events-none absolute size-0 border-y-[5px] border-l-[7px] border-y-transparent border-l-neutral-400'

function lineLeft(level: number) {
  return (level - 1) * STEP + ICON_CENTER - 1
}

type CategoryTreeIndentProps = {
  row: CategoryTreeRow
  children: ReactNode
}

export function CategoryTreeIndent({ row, children }: CategoryTreeIndentProps) {
  const { depth, isLast, linesThrough, childCount } = row
  const fullHeight = { top: -CELL_PADDING, bottom: -CELL_PADDING }

  return (
    <div className="relative" style={{ paddingLeft: depth * STEP }}>
      {linesThrough.map(
        (passes, index) =>
          passes && <span key={index} className={lineStyles} style={{ left: lineLeft(index + 1), ...fullHeight }} />,
      )}

      {depth > 0 && !isLast && <span className={lineStyles} style={{ left: lineLeft(depth), ...fullHeight }} />}

      {depth > 0 && (
        <>
          <span className={elbowStyles} style={{ left: lineLeft(depth), top: -CELL_PADDING, bottom: 'calc(50% - 1px)' }} />
          <span
            className={arrowStyles}
            style={{ left: lineLeft(depth) + ELBOW_WIDTH - 2, top: `calc(50% - ${ARROW_HALF_HEIGHT}px)` }}
          />
        </>
      )}

      {childCount > 0 && (
        <span
          className={lineStyles}
          style={{ left: lineLeft(depth + 1), top: `calc(50% + ${ICON_CENTER}px)`, bottom: -CELL_PADDING }}
        />
      )}

      {children}
    </div>
  )
}
