import { describe, expect, it } from 'vitest';
import { buildForecastCsv, toCsv } from '../exportReport';
import type { ForecastResponse } from '../apiTypes';

describe('exportReport', () => {
  it('escapes commas, quotes, newlines, and neutralizes spreadsheet formulas', () => {
    const csv = toCsv(
      ['port', 'note', 'delta'],
      [
        ['Paradip, IN', '=cmd|" /C calc"!A0', -12.5],
        ['Vizag', '+SUM(1,2)', 'line "one"'],
        ['Haldia', '@HYPERLINK("x")', null],
      ],
    );

    const lines = csv.trim().split('\r\n');
    expect(lines).toHaveLength(4);
    expect(lines[0]).toBe('port,note,delta');
    expect(lines[1]).toBe('"Paradip, IN","\'=cmd|"" /C calc""!A0",-12.5');
    expect(lines[2]).toBe('Vizag,"\'+SUM(1,2)","line ""one"""');
    expect(lines[3]).toBe('Haldia,"\'@HYPERLINK(""x"")",');
  });

  it('builds forecast CSV rows with confidence intervals and scenario column', () => {
    const base: ForecastResponse = {
      vessel_class: 'Supramax',
      unit: 'USD/t',
      model: 'sarimax_supramax',
      as_of: '2026-12-01T00:00:00Z',
      sources_stale: [],
      history: [{ date: '2026-11-30', value: 18.2 }],
      forecast: [{ date: '2026-12-01', value: 18.9 }],
      intervals: {
        p80: [{ date: '2026-12-01', lower: 17.5, upper: 20.3 }],
        p95: [{ date: '2026-12-01', lower: 16.8, upper: 21.1 }],
      },
      drivers: [],
      accuracy: { horizon_days: 30, mape: 4.1, rmse: 0.9, backtest: 'expanding', folds: 6 },
      notes: [],
      driver_baselines: { bunker: 580 },
    };
    const scenario: ForecastResponse = {
      ...base,
      forecast: [{ date: '2026-12-01', value: 20.4 }],
    };

    const csv = buildForecastCsv(base, scenario);
    const lines = csv.trim().split('\r\n');
    expect(lines[0]).toContain('scenario_value');
    expect(lines[1]).toBe('observed,2026-11-30,Supramax,USD/t,18.2,,,,,,sarimax_supramax');
    expect(lines[2]).toBe(
      'forecast,2026-12-01,Supramax,USD/t,18.9,17.5,20.3,16.8,21.1,20.4,sarimax_supramax',
    );
  });
});
