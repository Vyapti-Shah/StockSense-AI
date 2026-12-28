import React from 'react'

interface Props {
  value: number
  max?: number
  label: string
  sublabel?: string
  color?: string
  size?: number
  strokeWidth?: number
  displayValue?: string
}

export const GaugeRing: React.FC<Props> = ({
  value,
  max = 100,
  label,
  sublabel,
  color = '#10b981',
  size = 112,
  strokeWidth = 9,
  displayValue,
}) => {
  const radius = (size - strokeWidth) / 2
  const circumference = 2 * Math.PI * radius
  const pct = Math.max(0, Math.min(1, value / max))
  const dashOffset = circumference * (1 - pct)

  return (
    <div className="flex flex-col items-center justify-center">
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="transparent"
            stroke="#1e293b"
            strokeWidth={strokeWidth}
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="transparent"
            stroke={color}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={dashOffset}
            className="transition-all duration-700 ease-out"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-lg font-bold text-slate-100 font-mono">
            {displayValue ?? `${value.toFixed(1)}%`}
          </span>
          {sublabel && <span className="text-[10px] text-slate-400 uppercase tracking-wide">{sublabel}</span>}
        </div>
      </div>
      <span className="mt-1.5 text-xs font-medium text-slate-300">{label}</span>
    </div>
  )
}
