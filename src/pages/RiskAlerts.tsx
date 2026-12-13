import { useMemo, useState, type ChangeEvent } from 'react';
import {
  AlertTriangle,
  Anchor,
  CloudRain,
  Database,
  DollarSign,
  FileSpreadsheet,
  RefreshCw,
  TrendingUp,
  Upload,
} from 'lucide-react';
import { apiGet, apiPost } from '../lib/api';
import { useApiResource } from '../hooks/useApiResource';
import { useDataStatus } from '../context/dataStatus';
import type { AlertItem, AlertsResponse, CsvUploadResponse } from '../lib/apiTypes';
import DataOriginNotice from '../components/common/DataOriginNotice';
import StatePanel from '../components/common/StatePanel';
import './RiskAlerts.css';

type Severity = 'high' | 'medium' | 'low';
type CategoryFilter = 'all' | 'market' | 'cost' | 'congestion' | 'weather';

const EMPTY_ALERTS: AlertsResponse = {
  as_of: '',
  z_threshold: 2.0,
  pct_threshold: 8.0,
  total: 0,
  high_count: 0,
  alerts: [],
  sources_stale: [],
};

const SEV_BADGE: Record<Severity, string> = {
  high: 'badge-red',
  medium: 'badge-amber',
  low: 'badge-green',
};

const CATEGORY_ICON: Record<AlertItem['category'], typeof AlertTriangle> = {
  market: TrendingUp,
  cost: DollarSign,
  congestion: Anchor,
  weather: CloudRain,
};

const SAMPLE_CSV = [
  'date,port,grade,price_usd_per_t',
  '2026-09-11,singapore,vlsfo,612.5',
  '2026-09-12,singapore,vlsfo,618.0',
].join('\n');

export default function RiskAlerts() {
  const { sources, online, refresh, status } = useDataStatus();
  const [zThreshold, setZThreshold] = useState(2.0);
  const [category, setCategory] = useState<CategoryFilter>('all');

  const [uploadFilename, setUploadFilename] = useState('bunker_quotes.csv');
  const [csvText, setCsvText] = useState('');
  const [uploadBusy, setUploadBusy] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadResult, setUploadResult] = useState<CsvUploadResponse | null>(null);

  const feed = useApiResource<AlertsResponse>(
    () => apiGet<AlertsResponse>(`/api/alerts?z_threshold=${zThreshold}&pct_threshold=8.0`),
    EMPTY_ALERTS,
    [zThreshold],
  );

  const visibleAlerts = useMemo(() => {
    const items = feed.data.alerts ?? [];
    if (category === 'all') return items;
    return items.filter((a) => a.category === category);
  }, [feed.data.alerts, category]);

  const staleCount = sources.filter((s) => s.is_stale).length;

  const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setUploadFilename(file.name);
    setUploadError(null);
    setUploadResult(null);
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        setCsvText(reader.result);
      }
    };
    reader.onerror = () => {
      setUploadError('Could not read the selected file.');
    };
    reader.readAsText(file);
  };

  const runUpload = async (dryRun: boolean) => {
    if (!csvText.trim()) {
      setUploadError('Paste CSV rows or select a .csv file first.');
      return;
    }
    setUploadBusy(true);
    setUploadError(null);
    try {
      const resp = await apiPost<CsvUploadResponse>('/api/data/upload', {
        filename: uploadFilename.trim() || 'upload.csv',
        csv_text: csvText,
        dry_run: dryRun,
      });
      setUploadResult(resp);
      if (!dryRun && resp.written > 0) {
        refresh();
        feed.refresh();
      }
    } catch (err: unknown) {
      setUploadError(err instanceof Error ? err.message : 'CSV upload failed');
    } finally {
      setUploadBusy(false);
    }
  };

  return (
    <div className="page-content risk-page">
      <div className="risk-head">
        <div>
          <h1>Risk &amp; Data Health</h1>
          <p>Statistical spike detection, port disruptions, CSV import, and source freshness.</p>
        </div>
        <div className="risk-head__actions no-print">
          <label className="risk-sensitivity">
            <span>Sensitivity</span>
            <select
              className="select"
              value={zThreshold}
              onChange={(e) => setZThreshold(Number(e.target.value))}
              aria-label="Alert z-score sensitivity"
            >
              <option value={1.5}>Strict (1.5σ)</option>
              <option value={2.0}>Standard (2.0σ)</option>
              <option value={2.5}>High Only (2.5σ)</option>
            </select>
          </label>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => {
              refresh();
              feed.refresh();
            }}
          >
            <RefreshCw size={13} aria-hidden="true" /> Refresh
          </button>
        </div>
      </div>

      <DataOriginNotice
        origin={feed.origin}
        error={feed.error}
        stale={
          feed.data.sources_stale.length
            ? feed.data.sources_stale
            : sources.filter((s) => s.is_stale).map((s) => s.source)
        }
        bundledLabel="Backend unreachable. Anomaly alerts and CSV imports require a live backend connection."
      />

      {/* ── Anomaly & Disruption Alerts ───────────────────────────────────── */}
      <section className="risk-section" aria-label="Active anomaly and disruption alerts">
        <div className="risk-section__head">
          <p className="card-title">
            Active alerts{' '}
            {visibleAlerts.length > 0 && <span className="risk-count">{visibleAlerts.length}</span>}
          </p>
          <div
            className="risk-filters no-print"
            role="tablist"
            aria-label="Filter alerts by category"
          >
            {(['all', 'market', 'cost', 'congestion', 'weather'] as CategoryFilter[]).map((cat) => (
              <button
                key={cat}
                type="button"
                role="tab"
                aria-selected={category === cat}
                className={`btn ${category === cat ? 'btn-active' : 'btn-ghost'}`}
                onClick={() => setCategory(cat)}
              >
                {cat === 'all'
                  ? 'All'
                  : cat === 'market'
                    ? 'Freight & Ore'
                    : cat === 'cost'
                      ? 'Bunker & FX'
                      : cat[0].toUpperCase() + cat.slice(1)}
              </button>
            ))}
          </div>
        </div>

        {feed.origin === 'loading' ? (
          <StatePanel
            variant="loading"
            title="Evaluating market, congestion, and weather thresholds..."
          />
        ) : feed.origin === 'bundled' ? (
          <StatePanel
            variant="error"
            title="Live alert feed unavailable"
            message={feed.error ?? 'Start the FastAPI backend to evaluate alerts.'}
            onRetry={feed.refresh}
          />
        ) : visibleAlerts.length === 0 ? (
          <StatePanel
            variant="empty"
            title="No anomalies above threshold"
            message={`No series exceeded ${zThreshold.toFixed(1)}σ or 8% 5-day movement, and no congestion/weather thresholds fired.`}
          />
        ) : (
          <div className="risk-list">
            {visibleAlerts.map((item) => {
              const Icon = CATEGORY_ICON[item.category] ?? AlertTriangle;
              return (
                <div
                  key={item.id}
                  id={item.id}
                  className={`card risk-item risk-item--${item.severity}`}
                >
                  <div className={`risk-item__icon risk-item__icon--${item.severity}`}>
                    <Icon size={16} aria-hidden="true" />
                  </div>
                  <div className="risk-item__body">
                    <div className="risk-item__head">
                      <span className="risk-item__title">{item.title}</span>
                      <span className={`badge ${SEV_BADGE[item.severity]}`}>
                        {item.severity.toUpperCase()}
                      </span>
                      {item.z_score !== null && item.z_score !== undefined && (
                        <span className="badge badge-muted mono">z={item.z_score.toFixed(2)}</span>
                      )}
                      {item.is_proxy && <span className="risk-proxy">proxy</span>}
                    </div>
                    <p className="risk-item__detail">{item.detail}</p>
                    <p className="risk-item__source mono">
                      {item.metric} · {item.source}
                      {item.observed_at ? ` · ${item.observed_at}` : ''}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* ── Validated CSV Upload ──────────────────────────────────────────── */}
      <section className="risk-section no-print" aria-label="Validated CSV Upload">
        <div className="risk-section__head">
          <p className="card-title">
            <FileSpreadsheet size={12} aria-hidden="true" /> Validated CSV Import
          </p>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => {
              setUploadFilename('bunker_quotes.csv');
              setCsvText(SAMPLE_CSV);
              setUploadError(null);
              setUploadResult(null);
            }}
          >
            Load Sample CSV
          </button>
        </div>

        <div className="card risk-upload-card">
          <div className="risk-upload-controls">
            <label className="risk-upload-field">
              <span className="label">Select CSV file</span>
              <input
                type="file"
                accept=".csv,text/csv"
                onChange={handleFileChange}
                className="input"
              />
            </label>
            <label className="risk-upload-field">
              <span className="label">Source Tag Filename</span>
              <input
                type="text"
                className="input"
                value={uploadFilename}
                onChange={(e) => setUploadFilename(e.target.value)}
                placeholder="bunker_quotes.csv"
              />
            </label>
          </div>

          <label className="risk-upload-field">
            <span className="label">
              CSV Content (<code>date,metric,value</code> or{' '}
              <code>date,port,grade,price_usd_per_t</code>)
            </span>
            <textarea
              className="input risk-upload-textarea mono"
              rows={5}
              value={csvText}
              onChange={(e) => setCsvText(e.target.value)}
              placeholder={SAMPLE_CSV}
            />
          </label>

          <div className="risk-upload-actions">
            <button
              type="button"
              className="btn btn-ghost"
              disabled={!online || uploadBusy}
              onClick={() => void runUpload(true)}
            >
              Validate (Dry Run)
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={!online || uploadBusy}
              onClick={() => void runUpload(false)}
            >
              <Upload size={13} aria-hidden="true" />
              <span>{uploadBusy ? 'Importing…' : 'Import Valid Rows'}</span>
            </button>
          </div>

          {uploadError && (
            <StatePanel variant="error" title="CSV upload failed" message={uploadError} />
          )}

          {uploadResult && (
            <div className="risk-upload-report" role="status" aria-live="polite">
              <div className="risk-upload-summary mono">
                <span>
                  Schema: <b>{uploadResult.schema_detected}</b>
                </span>
                <span>
                  Valid: <b>{uploadResult.valid_rows}</b>
                </span>
                <span>
                  Invalid: <b>{uploadResult.invalid_rows}</b>
                </span>
                <span>
                  Written: <b>{uploadResult.written}</b>
                </span>
                <span>
                  Mode: <b>{uploadResult.dry_run ? 'Dry Run' : 'Committed'}</b>
                </span>
              </div>
              {uploadResult.metrics_affected.length > 0 && (
                <p className="risk-table__note mono">
                  Metrics: {uploadResult.metrics_affected.join(', ')}
                  {uploadResult.derived_rates_updated > 0 &&
                    ` (${uploadResult.derived_rates_updated} derived freight rows updated)`}
                </p>
              )}
              {uploadResult.errors.length > 0 && (
                <ul className="risk-upload-errors">
                  {uploadResult.errors.map((err) => (
                    <li key={`${err.row}-${err.message}`} className="mono">
                      Row {err.row}: {err.message}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>
      </section>

      {/* ── Source health ─────────────────────────────────────────────────── */}
      <section className="risk-section" aria-label="Source health">
        <div className="risk-section__head">
          <p className="card-title">
            <Database size={12} aria-hidden="true" /> Source health
          </p>
          {status?.snapshot_provenance && (
            <span className="risk-provenance mono">snapshot: {status.snapshot_provenance}</span>
          )}
        </div>

        <div className="card risk-table-card">
          {!online ? (
            <div style={{ padding: '0.75rem' }}>
              <StatePanel
                variant="empty"
                title="Backend unreachable"
                message="Source freshness cannot be read while running on bundled fallback data."
              />
            </div>
          ) : (
            <div className="risk-table-scroll">
              <table className="risk-table">
                <thead>
                  <tr>
                    <th>Source</th>
                    <th>What it is</th>
                    <th className="risk-num">Rows</th>
                    <th className="risk-num">Age</th>
                    <th>State</th>
                  </tr>
                </thead>
                <tbody>
                  {sources.map((s) => (
                    <tr key={s.source}>
                      <td className="risk-table__name">
                        {s.source}
                        {s.is_proxy && (
                          <span className="risk-proxy" title="Stands in for something it is not">
                            proxy
                          </span>
                        )}
                      </td>
                      <td className="risk-table__label">
                        {s.source_label ?? '—'}
                        {s.notes.length > 0 && (
                          <span className="risk-table__note">{s.notes.join(' · ')}</span>
                        )}
                      </td>
                      <td className="risk-num mono">{s.row_count.toLocaleString('en-US')}</td>
                      <td className="risk-num mono">
                        {s.age_minutes === null
                          ? '—'
                          : s.age_minutes < 90
                            ? `${Math.round(s.age_minutes)}m`
                            : `${(s.age_minutes / 60).toFixed(1)}h`}
                      </td>
                      <td>
                        <span className={`badge ${s.is_stale ? 'badge-amber' : 'badge-green'}`}>
                          {s.is_stale ? 'stale' : 'fresh'}
                        </span>
                        {s.error && (
                          <span className="risk-table__error" title={s.error}>
                            {s.error}
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {online && staleCount > 0 && (
          <p className="risk-footnote">
            A stale source is serving its last known cached values rather than faking current market
            prints.
          </p>
        )}
      </section>
    </div>
  );
}
