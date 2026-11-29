import { useTranslation } from 'react-i18next'
const shops = [
  { x: 20, y: 20, width: 68, height: 46, number: '101', premium: false },
  { x: 96, y: 20, width: 68, height: 46, number: '102', premium: false },
  { x: 172, y: 20, width: 60, height: 46, number: '103', premium: true },
  { x: 240, y: 20, width: 60, height: 46, number: '104', premium: false },
  { x: 20, y: 124, width: 88, height: 52, number: '105', premium: false },
  { x: 116, y: 124, width: 68, height: 52, number: '106', premium: false },
]

const starPath =
  'M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01z'

export function MallMapIllustration() {
  const { t } = useTranslation()

  return (
    <div className="relative">
      <span className="absolute top-4 left-4 z-10 rounded-full bg-card px-3 py-1 text-xs font-semibold text-neutral-700 shadow-sm">
        {t('errors.mapLabel')}
      </span>

      <svg viewBox="0 0 320 220" className="w-full" aria-hidden="true">
        <defs>
          <pattern id="mall-map-grid" width="16" height="16" patternUnits="userSpaceOnUse">
            <path d="M16 0H0V16" fill="none" className="stroke-surface-strong" />
          </pattern>
        </defs>

        <rect width="320" height="220" rx="24" className="fill-surface" />
        <rect width="320" height="220" rx="24" fill="url(#mall-map-grid)" />

        {shops.map((shop) => (
          <g key={shop.number}>
            <rect
              x={shop.x}
              y={shop.y}
              width={shop.width}
              height={shop.height}
              rx="10"
              strokeWidth="1.5"
              className={shop.premium ? 'fill-gold-50 stroke-gold-300' : 'fill-card stroke-surface-strong'}
            />
            <text
              x={shop.x + 10}
              y={shop.y + shop.height - 12}
              fontSize="10"
              fontWeight="600"
              className={shop.premium ? 'fill-gold-800 dark:fill-gold-300' : 'fill-neutral-400'}
            >
              № {shop.number}
            </text>
            {shop.premium && (
              <path d={starPath} transform={`translate(${shop.x + shop.width - 20} ${shop.y + 8}) scale(0.5)`} className="fill-gold-400" />
            )}
          </g>
        ))}

        <rect
          x="192"
          y="124"
          width="108"
          height="52"
          rx="10"
          fill="none"
          strokeWidth="2"
          strokeDasharray="6 5"
          className="stroke-brand-600 dark:stroke-brand-500"
        />
        <text x="246" y="155" textAnchor="middle" fontSize="15" fontWeight="800" className="fill-brand-600 dark:fill-brand-300">
          № 404
        </text>

        <path
          d="M56 220 V98 H246 V118"
          fill="none"
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeDasharray="2 8"
          className="stroke-brand-600 motion-safe:animate-route dark:stroke-brand-500"
        />
        <text x="66" y="208" fontSize="10" fontWeight="600" className="fill-neutral-500">
          {t('errors.entrance')}
        </text>
      </svg>

      <div className="absolute top-[27%] left-[76.9%] -translate-x-1/2 motion-safe:animate-bounce">
        <div className="flex flex-col items-center">
          <span className="flex size-12 items-center justify-center rounded-full bg-brand-600 text-xl font-extrabold text-white shadow-lg ring-4 shadow-brand-900/30 ring-card">
            ?
          </span>
          <span className="-mt-2 size-3.5 rotate-45 rounded-[3px] bg-brand-600" />
        </div>
      </div>
    </div>
  )
}
