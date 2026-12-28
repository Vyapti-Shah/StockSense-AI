import React from 'react'
import { AreaChart, Area, ResponsiveContainer } from 'recharts'

interface Props {
  data: number[]
  positive?: boolean
  height?: number
  color?: string
}

export const Sparkline: React.FC<Props> = ({ data, positive = true, height = 38, color }) => {
  if (!data?.length) return <div style={{ height }} />
  const stroke = color || (positive ? '#10b981' : '#f43f5e')
  const gradId = `sp-${stroke.replace('#', '')}-${Math.round(data[0] * 100)}`
  const chartData = data.map((v, i) => ({ i, v }))
  return (
    <div style={{ width: '100%', height }}>
      <ResponsiveContainer>
        <AreaChart data={chartData} margin={{ top: 2, right: 0, bottom: 2, left: 0 }}>
          <defs>
            <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={stroke} stopOpacity={0.35} />
              <stop offset="100%" stopColor={stroke} stopOpacity={0.0} />
            </linearGradient>
          </defs>
          <Area type="monotone" dataKey="v" stroke={stroke} strokeWidth={1.6} fill={`url(#${gradId})`} isAnimationActive={false} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}
