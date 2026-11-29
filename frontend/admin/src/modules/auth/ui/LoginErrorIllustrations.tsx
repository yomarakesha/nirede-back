const codeDigits = ['4', '8', '1', '5']

export function WrongCodeIllustration() {
  return (
    <svg viewBox="0 0 240 150" className="w-full" aria-hidden="true">
      <path d="M38 122 L30 142 L58 124 Z" className="fill-surface" />
      <rect x="18" y="14" width="204" height="114" rx="24" className="fill-surface" />

      <circle cx="44" cy="40" r="11" className="fill-brand-600" />
      <path
        d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"
        transform="translate(37.4 32) scale(0.55)"
        className="fill-white"
      />
      <rect x="62" y="33" width="64" height="6" rx="3" className="fill-surface-strong" />
      <rect x="62" y="44" width="40" height="5" rx="2.5" className="fill-surface-strong" />

      <g className="[transform-box:fill-box] motion-safe:animate-shake">
        {codeDigits.map((digit, index) => (
          <g key={index}>
            <rect
              x={38 + index * 44}
              y="66"
              width="36"
              height="42"
              rx="10"
              strokeWidth="2"
              className="fill-card stroke-rose-300"
            />
            <text
              x={56 + index * 44}
              y="94"
              textAnchor="middle"
              fontSize="18"
              fontWeight="800"
              className="fill-neutral-800"
            >
              {digit}
            </text>
          </g>
        ))}
      </g>

      <g className="origin-center [transform-box:fill-box] motion-safe:animate-pop">
        <circle cx="210" cy="22" r="17" className="fill-rose-500" />
        <path d="M204 16L216 28M216 16L204 28" strokeWidth="3" strokeLinecap="round" className="stroke-white" />
      </g>
    </svg>
  )
}

export function NoAccessIllustration() {
  return (
    <svg viewBox="0 0 240 160" className="w-full" aria-hidden="true">
      <rect x="0" y="0" width="240" height="160" rx="24" className="fill-surface" />

      <g className="origin-top [transform-box:fill-box] motion-safe:animate-swing">
        <path d="M120 0V30" strokeWidth="4" className="stroke-brand-600" />
        <rect x="72" y="28" width="96" height="116" rx="16" strokeWidth="2" className="fill-card stroke-surface-strong" />
        <rect x="106" y="38" width="28" height="6" rx="3" className="fill-surface-strong" />
        <circle cx="120" cy="76" r="18" className="fill-brand-50" />
        <text x="120" y="83" textAnchor="middle" fontSize="20" fontWeight="800" className="fill-brand-600 dark:fill-brand-300">
          ?
        </text>
        <rect x="94" y="104" width="52" height="6" rx="3" className="fill-surface-strong" />
        <rect x="102" y="116" width="36" height="6" rx="3" className="fill-surface-strong" />
      </g>

      <g className="origin-center [transform-box:fill-box] motion-safe:animate-pop">
        <circle cx="172" cy="122" r="20" className="fill-gold-400" />
        <path d="M165 118v-4a7 7 0 0 1 14 0v4" fill="none" strokeWidth="2.5" className="stroke-gold-900" />
        <rect x="162" y="117" width="20" height="15" rx="3" className="fill-gold-900" />
      </g>
    </svg>
  )
}

export function OfflineIllustration() {
  return (
    <svg viewBox="0 0 240 150" className="w-full" aria-hidden="true">
      <rect x="0" y="0" width="240" height="150" rx="24" className="fill-surface" />
      <ellipse cx="96" cy="128" rx="30" ry="6" className="fill-surface-strong" />

      <path
        d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"
        transform="translate(60 26) scale(4)"
        className="fill-brand-600"
      />
      <circle cx="96" cy="66" r="11" className="fill-card" />

      <g fill="none" strokeWidth="5" strokeLinecap="round" className="stroke-neutral-300">
        <path d="M146 56a16 16 0 0 1 0 22" />
        <path d="M158 46a32 32 0 0 1 0 42" />
        <path d="M170 36a48 48 0 0 1 0 62" />
      </g>

      <g className="origin-center [transform-box:fill-box] motion-safe:animate-pop">
        <path d="M138 100L184 34" strokeWidth="5" strokeLinecap="round" className="stroke-rose-500" />
      </g>
    </svg>
  )
}
