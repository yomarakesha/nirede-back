import { useTranslation } from 'react-i18next'
const stripes = [0, 1, 2, 3, 4, 5]
const shutterLines = [0, 1, 2, 3, 4, 5, 6, 7]

export function ClosedShopIllustration() {
  const { t } = useTranslation()

  return (
    <svg viewBox="0 0 260 220" className="w-full" aria-hidden="true">
      <rect x="10" y="198" width="240" height="4" rx="2" className="fill-surface-strong" />

      <rect x="40" y="56" width="180" height="144" rx="14" strokeWidth="2" className="fill-card stroke-surface-strong" />

      <rect x="62" y="96" width="136" height="104" rx="4" className="fill-surface" />
      {shutterLines.map((line) => (
        <path key={line} d={`M62 ${106 + line * 11}H198`} strokeWidth="1.5" className="stroke-surface-strong" />
      ))}
      <rect x="114" y="188" width="32" height="6" rx="3" className="fill-neutral-300" />

      <rect x="28" y="30" width="204" height="12" rx="6" className="fill-brand-800" />
      {stripes.map((stripe) => {
        const x = 34 + stripe * 32
        const color = stripe % 2 === 0 ? 'fill-brand-600' : 'fill-white'
        return (
          <g key={stripe}>
            <rect x={x} y="42" width="32" height="30" className={color} />
            <circle cx={x + 16} cy="72" r="16" className={color} />
          </g>
        )
      })}
      <path d="M34 42H226" strokeWidth="2" className="stroke-brand-800" />

      <g className="origin-top [transform-box:fill-box] motion-safe:animate-swing">
        <circle cx="130" cy="102" r="3.5" className="fill-neutral-400" />
        <path d="M130 102L104 126M130 102L156 126" fill="none" strokeWidth="1.5" className="stroke-neutral-400" />
        <rect x="92" y="124" width="76" height="32" rx="8" className="fill-gold-400" />
        <text x="130" y="145" textAnchor="middle" fontSize="13" fontWeight="800" className="fill-gold-900">
          {t('errors.breakSign')}
        </text>
      </g>
    </svg>
  )
}
