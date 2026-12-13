import type { ContractResponse, ForecastResponse, MatchResponse } from './apiTypes';
import type { EvaluationResult } from './evaluateApi';

type Cell = string | number | boolean | null | undefined;

function csvCell(value: Cell): string {
  if (value === null || value === undefined) return '';
  let text = String(value);
  // Prevent spreadsheet formula injection while preserving signed numbers.
  if (typeof value === 'string' && /^[=+\-@]/.test(text)) {
    text = `'${text}`;
  }
  if (/[",\r\n]/.test(text)) {
    return `"${text.replace(/"/g, '""')}"`;
  }
  return text;
}

export function toCsv(headers: string[], rows: Cell[][]): string {
  const lines = [headers.map(csvCell).join(',')];
  for (const row of rows) {
    lines.push(row.map(csvCell).join(','));
  }
  return `${lines.join('\r\n')}\r\n`;
}

export function downloadFile(filename: string, content: string, mimeType: string): void {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

export function buildForecastCsv(
  res: ForecastResponse,
  scenarioRes?: ForecastResponse | null,
): string {
  const p80Map = new Map(res.intervals.p80.map((p) => [p.date, p]));
  const p95Map = new Map(res.intervals.p95.map((p) => [p.date, p]));
  const scenMap = new Map((scenarioRes?.forecast ?? []).map((p) => [p.date, p.value]));

  const headers = [
    'series_type',
    'date',
    'vessel_class',
    'unit',
    'value',
    'p80_lower',
    'p80_upper',
    'p95_lower',
    'p95_upper',
    'scenario_value',
    'model',
  ];

  const rows: Cell[][] = [
    ...res.history.map((pt) => [
      'observed',
      pt.date,
      res.vessel_class,
      res.unit,
      pt.value,
      '',
      '',
      '',
      '',
      '',
      res.model,
    ]),
    ...res.forecast.map((pt) => {
      const b80 = p80Map.get(pt.date);
      const b95 = p95Map.get(pt.date);
      return [
        'forecast',
        pt.date,
        res.vessel_class,
        res.unit,
        pt.value,
        b80?.lower ?? '',
        b80?.upper ?? '',
        b95?.lower ?? '',
        b95?.upper ?? '',
        scenMap.get(pt.date) ?? '',
        res.model,
      ];
    }),
  ];
  return toCsv(headers, rows);
}

export function exportForecastCsv(
  res: ForecastResponse,
  scenarioRes?: ForecastResponse | null,
): void {
  const slug = res.vessel_class.toLowerCase();
  downloadFile(
    `freightiq-forecast-${slug}.csv`,
    buildForecastCsv(res, scenarioRes),
    'text/csv;charset=utf-8',
  );
}

export function exportForecastJson(
  res: ForecastResponse,
  scenarioRes?: ForecastResponse | null,
): void {
  const slug = res.vessel_class.toLowerCase();
  downloadFile(
    `freightiq-forecast-${slug}.json`,
    JSON.stringify({ baseline: res, scenario: scenarioRes ?? null }, null, 2),
    'application/json;charset=utf-8',
  );
}

export function buildContractCsv(res: ContractResponse): string {
  const headers = ['section', 'label', 'spot_cr', 'cvc_cr', 'rate_usd_per_t', 'note'];
  const rows: Cell[][] = [
    [
      'summary',
      res.route,
      res.spot_total_cr,
      res.cvc_total_cr,
      res.forecast_avg_usd_per_t,
      `delta_cr=${res.delta_cr}; break_even=${res.break_even_usd_per_t}; cheapest=${res.cheapest_structure ?? 'cvc'}`,
    ],
    ...res.line_items.map((item) => [
      'line_item',
      item.label,
      item.spot_cr,
      item.cvc_cr,
      '',
      item.note ?? '',
    ]),
    ...res.voyages.map((v) => [
      'voyage',
      `Voyage ${v.index} (Day ${v.departure_day})`,
      v.spot_cr,
      v.cvc_cr,
      v.rate_usd_per_t,
      '',
    ]),
  ];
  return toCsv(headers, rows);
}

export function exportContractCsv(res: ContractResponse): void {
  downloadFile(
    'freightiq-contract-comparison.csv',
    buildContractCsv(res),
    'text/csv;charset=utf-8',
  );
}

export function exportContractJson(res: ContractResponse): void {
  downloadFile(
    'freightiq-contract-comparison.json',
    JSON.stringify(res, null, 2),
    'application/json;charset=utf-8',
  );
}

export function buildEvaluationCsv(res: EvaluationResult): string {
  const headers = [
    'voyage_number',
    'spot_rate_usd_t',
    'p10_rate_usd_t',
    'p90_rate_usd_t',
    'cvc_rate_usd_t',
    'spot_voyage_total_usd',
    'cvc_voyage_total_usd',
    'voyage_savings_usd',
  ];
  const rows: Cell[][] = res.voyages.map((v) => [
    v.voyage_number,
    v.spot_freight_rate,
    v.p10_spot_rate,
    v.p90_spot_rate,
    v.cvc_freight_rate,
    v.spot_voyage_total,
    v.cvc_voyage_total,
    v.voyage_savings,
  ]);
  return toCsv(headers, rows);
}

export function exportEvaluationCsv(res: EvaluationResult): void {
  downloadFile('freightiq-evaluation.csv', buildEvaluationCsv(res), 'text/csv;charset=utf-8');
}

export function exportEvaluationJson(res: EvaluationResult): void {
  downloadFile(
    'freightiq-evaluation.json',
    JSON.stringify(res, null, 2),
    'application/json;charset=utf-8',
  );
}

export function buildMatcherCsv(res: MatchResponse): string {
  const headers = [
    'port',
    'commodity',
    'cargo_tonnes',
    'vessel_class',
    'outcome',
    'laden_draft_m',
    'berth_id',
    'berth_name',
    'turnaround_days',
    'estimated_rate_usd_per_t',
    'lighterage_tonnes',
    'reason',
  ];
  const rows: Cell[][] = res.recommendations.map((r) => [
    res.discharge_port_name,
    res.commodity,
    res.cargo_tonnes,
    r.vessel_class,
    r.outcome,
    r.laden_draft_m,
    r.berth?.berth_id ?? '',
    r.berth?.berth_name ?? '',
    r.turnaround_days ?? '',
    r.estimated_rate_usd_per_t ?? '',
    r.lighterage?.tonnes_to_lighten ?? 0,
    r.reason,
  ]);
  return toCsv(headers, rows);
}

export function exportMatcherCsv(res: MatchResponse): void {
  downloadFile(
    `freightiq-matcher-${res.discharge_port_id}.csv`,
    buildMatcherCsv(res),
    'text/csv;charset=utf-8',
  );
}

export function exportMatcherJson(res: MatchResponse): void {
  downloadFile(
    `freightiq-matcher-${res.discharge_port_id}.json`,
    JSON.stringify(res, null, 2),
    'application/json;charset=utf-8',
  );
}

export function printDecisionBrief(): void {
  window.print();
}
