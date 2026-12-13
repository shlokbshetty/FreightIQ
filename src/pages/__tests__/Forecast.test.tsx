import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import * as api from '../../lib/api';
import type { AccuracyTrackingResponse, ForecastResponse } from '../../lib/apiTypes';
import Forecast from '../Forecast';

const mockBaseForecast: ForecastResponse = {
  vessel_class: 'Supramax',
  unit: 'USD/t',
  model: 'sarimax_supramax',
  as_of: '2026-12-10T00:00:00Z',
  sources_stale: [],
  history: [
    { date: '2026-12-08', value: 18.1 },
    { date: '2026-12-09', value: 18.4 },
  ],
  forecast: [
    { date: '2026-12-10', value: 18.8 },
    { date: '2026-12-11', value: 19.2 },
  ],
  intervals: {
    p80: [
      { date: '2026-12-10', lower: 17.9, upper: 19.7 },
      { date: '2026-12-11', lower: 18.1, upper: 20.3 },
    ],
    p95: [
      { date: '2026-12-10', lower: 17.2, upper: 20.4 },
      { date: '2026-12-11', lower: 17.4, upper: 21.0 },
    ],
  },
  drivers: [{ key: 'bunker', feature: 'VLSFO Bunker', contribution: 0.42 }],
  accuracy: { horizon_days: 90, mape: 5.2, rmse: 1.05, backtest: 'expanding', folds: 6 },
  notes: ['Fitted with SARIMAX'],
  driver_baselines: { bunker: 580, bdi: 1650, coal: 112, iron_ore: 105, usdinr: 84.5, monsoon: 0 },
};

const mockAccuracy: AccuracyTrackingResponse = {
  vessel_class: 'Supramax',
  horizon_days: 30,
  model: 'sarimax_supramax',
  as_of: '2026-12-10T00:00:00Z',
  tracked_snapshots_count: 1,
  tracked_snapshots: [],
  metrics: {
    sample_count: 2,
    mae: 0.65,
    rmse: 0.72,
    mape: 3.4,
    baseline_mape: 4.9,
    beats_baseline: true,
    coverage_80_pct: 100,
  },
  points: [
    {
      origin_date: '2026-10-01',
      target_date: '2026-10-31',
      actual: 18.9,
      predicted: 18.4,
      baseline_predicted: 17.8,
      p80_lower: 17.5,
      p80_upper: 19.3,
      error: 0.5,
      abs_pct_error: 2.6,
      in_p80: true,
    },
  ],
};

describe('Forecast page', () => {
  it('renders live forecast data, accuracy tracking metrics, and What-If Scenario controls', async () => {
    const postSpy = vi.spyOn(api, 'apiPost').mockImplementation(async (_path, body) => {
      const req = body as { scenario?: Record<string, number> };
      if (req?.scenario) {
        return {
          ...mockBaseForecast,
          forecast: [
            { date: '2026-12-10', value: 20.5 },
            { date: '2026-12-11', value: 21.1 },
          ],
          notes: ['What-if applied: bunker=700.0'],
        };
      }
      return mockBaseForecast;
    });

    vi.spyOn(api, 'apiGet').mockImplementation(async (path) => {
      if (path.startsWith('/api/forecast/accuracy')) return mockAccuracy;
      return {
        series: {
          bdi: {
            source: 'cache',
            is_proxy: false,
            points: [{ date: '2026-12-09', value: 1650 }],
          },
        },
      };
    });

    render(<Forecast />);

    await waitFor(() => {
      expect(screen.getByText('Forecast vs Actual Tracking (90d Horizon)')).toBeInTheDocument();
    });

    expect(screen.getByText('3.40%')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /CSV/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /JSON/i })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /^What-If$/i }));
    fireEvent.click(screen.getByRole('button', { name: /Bunker \+25%/i }));

    await waitFor(() => {
      expect(
        postSpy.mock.calls.some((call) =>
          Boolean((call[1] as { scenario?: Record<string, number> })?.scenario),
        ),
      ).toBe(true);
    });
  });
});
