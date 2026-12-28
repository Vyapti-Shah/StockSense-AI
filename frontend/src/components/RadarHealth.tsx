import React from 'react'
import {
  RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer, Tooltip,
} from 'recharts'

interface Props {
  data: { subject: string; score: number }[]
  height?: number
}

export const RadarHealth: React.FC<Props> = ({ data, height = 220 }) => {
  if (!data?.length) {
    return <div style={{ height }} className="flex items-center justify-center text-xs text-slate-500">No factor profile</div>
  }
  return (
    <div style={{ width: '100%', height }}>
      <ResponsiveContainer>
        <RadarChart data={data} outerRadius="70%">
          <PolarGrid stroke="#1e293b" />
          <PolarAngleAxis dataKey="subject" tick={{ fill: '#94a3b8', fontSize: 10 }} />
          <Tooltip
            contentStyle={{ background: '#0f172a', border: '1px solid #334155', borderRadius: 8, fontSize: 12 }}
            formatter={(val: any) => [`${val}/100`, 'Score']}
          />
          <Radar
            name="Health"
            dataKey="score"
            stroke="#06b6d4"
            fill="#06b6d4"
            fillOpacity={0.28}
            strokeWidth={2}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  )
}
