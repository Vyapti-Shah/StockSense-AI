import React, { useEffect, useRef } from 'react'
import { createChart, ColorType, CrosshairMode, IChartApi } from 'lightweight-charts'
import { Candle } from '../lib/types'

interface Props {
  candles: Candle[]
  height?: number
  mode?: 'candlestick' | 'area'
  showSMA?: boolean
  showVolume?: boolean
}

function calcSMA(candles: Candle[], period: number) {
  const res: { time: any; value: number }[] = []
  let sum = 0
  for (let i = 0; i < candles.length; i++) {
    sum += candles[i].close
    if (i >= period) sum -= candles[i - period].close
    if (i >= period - 1) res.push({ time: candles[i].time, value: Number((sum / period).toFixed(2)) })
  }
  return res
}

export const CandlestickChart: React.FC<Props> = ({
  candles,
  height = 380,
  mode = 'candlestick',
  showSMA = true,
  showVolume = true,
}) => {
  const containerRef = useRef<HTMLDivElement>(null)
  const chartRef = useRef<IChartApi | null>(null)

  useEffect(() => {
    if (!containerRef.current || !candles.length) return

    const chart = createChart(containerRef.current, {
      height,
      layout: {
        background: { type: ColorType.Solid, color: '#0d1321' },
        textColor: '#94a3b8',
        fontFamily: 'JetBrains Mono, Inter, monospace',
        fontSize: 11,
      },
      grid: {
        vertLines: { color: 'rgba(30,41,59,0.45)' },
        horzLines: { color: 'rgba(30,41,59,0.45)' },
      },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderColor: '#1e293b' },
      timeScale: { borderColor: '#1e293b', timeVisible: true, secondsVisible: false },
    })
    chartRef.current = chart

    // Deduplicate & sort strictly ascending by time
    const seen = new Set<string | number>()
    const sorted = [...candles]
      .sort((a, b) => (a.time > b.time ? 1 : a.time < b.time ? -1 : 0))
      .filter((c) => {
        if (seen.has(c.time)) return false
        seen.add(c.time)
        return true
      })

    if (mode === 'candlestick') {
      const series = chart.addCandlestickSeries({
        upColor: '#06b6d4',
        downColor: '#f97316',
        borderVisible: false,
        wickUpColor: '#22d3ee',
        wickDownColor: '#fb923c',
      })
      series.setData(
        sorted.map((c) => ({
          time: c.time as any,
          open: c.open,
          high: c.high,
          low: c.low,
          close: c.close,
        }))
      )
    } else {
      const series = chart.addAreaSeries({
        lineColor: '#10b981',
        topColor: 'rgba(16, 185, 129, 0.32)',
        bottomColor: 'rgba(16, 185, 129, 0.02)',
        lineWidth: 2,
      })
      series.setData(sorted.map((c) => ({ time: c.time as any, value: c.close })))
    }

    if (showSMA && sorted.length >= 25) {
      const sma20 = chart.addLineSeries({ color: '#3b82f6', lineWidth: 1, title: 'SMA20' })
      sma20.setData(calcSMA(sorted, 20))
    }
    if (showSMA && sorted.length >= 55) {
      const sma50 = chart.addLineSeries({ color: '#f59e0b', lineWidth: 1, title: 'SMA50' })
      sma50.setData(calcSMA(sorted, 50))
    }

    if (showVolume) {
      const vol = chart.addHistogramSeries({
        priceFormat: { type: 'volume' },
        priceScaleId: '',
      })
      vol.priceScale().applyOptions({ scaleMargins: { top: 0.8, bottom: 0 } })
      vol.setData(
        sorted.map((c) => ({
          time: c.time as any,
          value: c.volume,
          color: c.close >= c.open ? 'rgba(6, 182, 212, 0.32)' : 'rgba(249, 115, 22, 0.32)',
        }))
      )
    }

    chart.timeScale().fitContent()

    const handleResize = () => {
      if (containerRef.current && chartRef.current) {
        chartRef.current.applyOptions({ width: containerRef.current.clientWidth })
      }
    }
    window.addEventListener('resize', handleResize)
    return () => {
      window.removeEventListener('resize', handleResize)
      chart.remove()
      chartRef.current = null
    }
  }, [candles, height, mode, showSMA, showVolume])

  return (
    <div className="w-full relative rounded-lg overflow-hidden">
      {!candles.length ? (
        <div style={{ height }} className="flex items-center justify-center text-slate-500 text-sm">
          Loading market chart...
        </div>
      ) : (
        <div ref={containerRef} className="w-full" />
      )}
    </div>
  )
}
