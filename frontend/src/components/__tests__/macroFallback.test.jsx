import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { IndicatorRow } from '../MarketClimate'

const shiller = {
  name: 'shiller_pe', label: 'Shiller PE (CAPE)', value: 38.27, unit: '', status: 'red',
  status_label: 'Stark überbewertet', historical_avg: 17.3, as_of: '2026-12-29', is_fallback: false,
}

describe('IndicatorRow', () => {
  it('zeigt bei aktuellem Wert die Einstufung', () => {
    render(<IndicatorRow indicator={shiller} />)
    expect(screen.getByText('Stark überbewertet')).toBeTruthy()
    expect(screen.queryByText(/^Stand/)).toBeNull()
  })

  it('zeigt beim letzten gespeicherten Wert zusätzlich das Datum', () => {
    render(<IndicatorRow indicator={{ ...shiller, is_fallback: true }} />)
    expect(screen.getByText('38.27')).toBeTruthy()
    expect(screen.getByText('Stand 29.12.2026')).toBeTruthy()
    expect(screen.getByText('Stark überbewertet')).toBeTruthy()
  })
})
