#!/usr/bin/env node
/**
 * End-to-end smoke check across the FreightIQ FastAPI backend and Vite frontend.
 *
 * Usage:
 *   node scripts/e2e-smoke.mjs            # Spawns backend+frontend via scripts/dev.mjs --offline, then tears down
 *   node scripts/e2e-smoke.mjs --external # Probes already-running services (used by CI)
 */

import { spawn, spawnSync } from 'node:child_process';
import assert from 'node:assert/strict';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');

const EXTERNAL = process.argv.includes('--external');
const API_URL = (process.env.FREIGHTIQ_API_URL ?? 'http://127.0.0.1:8000').replace(/\/$/, '');
const WEB_URL = (
  process.env.FREIGHTIQ_WEB_URL ?? (EXTERNAL ? 'http://127.0.0.1:5173' : 'http://localhost:5173')
).replace(/\/$/, '');

async function waitForUrl(url, label, timeoutMs = 45_000) {
  const deadline = Date.now() + timeoutMs;
  let lastErr = '';
  while (Date.now() < deadline) {
    try {
      const res = await fetch(url);
      if (res.ok) return;
      lastErr = `HTTP ${res.status}`;
    } catch (err) {
      lastErr = err instanceof Error ? err.message : String(err);
    }
    await new Promise((r) => setTimeout(r, 500));
  }
  throw new Error(`Timed out waiting for ${label} at ${url}: ${lastErr}`);
}

async function fetchJson(url, init) {
  const res = await fetch(url, init);
  const text = await res.text();
  if (!res.ok) {
    throw new Error(
      `${init?.method ?? 'GET'} ${url} failed (${res.status}): ${text.slice(0, 300)}`,
    );
  }
  return JSON.parse(text);
}

async function runChecks() {
  console.log(`[e2e] Probing API (${API_URL}) and Web (${WEB_URL})...`);

  await waitForUrl(`${API_URL}/api/health`, 'backend health');
  await waitForUrl(`${WEB_URL}/`, 'frontend root');

  // 1. Health
  const health = await fetchJson(`${API_URL}/api/health`);
  assert.equal(health.status, 'ok');
  console.log('[e2e] OK GET /api/health');

  // 2. Ports catalog
  const ports = await fetchJson(`${API_URL}/api/ports`);
  assert.ok(Array.isArray(ports.discharge_ports) && ports.discharge_ports.length > 0);
  console.log(`[e2e] OK GET /api/ports (${ports.discharge_ports.length} discharge ports)`);

  // 3. Forecast + driver baselines
  const forecast = await fetchJson(`${API_URL}/api/forecast`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ vessel_class: 'Supramax', horizon_days: 30, history_days: 60 }),
  });
  assert.equal(forecast.forecast.length, 30);
  assert.ok(forecast.driver_baselines && typeof forecast.driver_baselines.bunker === 'number');
  console.log('[e2e] OK POST /api/forecast');

  // 4. Accuracy tracking
  const accuracy = await fetchJson(
    `${API_URL}/api/forecast/accuracy?vessel_class=Supramax&horizon_days=30`,
  );
  assert.equal(accuracy.horizon_days, 30);
  assert.ok(accuracy.metrics && accuracy.metrics.sample_count >= 1);
  console.log('[e2e] OK GET /api/forecast/accuracy');

  // 5. Alerts
  const alerts = await fetchJson(`${API_URL}/api/alerts`);
  assert.ok(Array.isArray(alerts.alerts));
  console.log(`[e2e] OK GET /api/alerts (${alerts.total} active)`);

  // 6. Contract evaluation
  const contract = await fetchJson(`${API_URL}/api/contract`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      load_port_id: 'newcastle',
      discharge_port_id: 'paradip',
      commodity: 'thermal_coal',
      vessel_class: 'Supramax',
      cargo_tonnes: 55000,
      num_voyages: 4,
      demurrage_usd_per_day: 22000,
      cvc_discount_pct: 5,
    }),
  });
  assert.ok(
    typeof contract.spot_total_cr === 'number' && typeof contract.cvc_total_cr === 'number',
  );
  console.log('[e2e] OK POST /api/contract');

  // 7. Vessel-berth matcher
  const match = await fetchJson(`${API_URL}/api/match`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      discharge_port_id: 'paradip',
      cargo_tonnes: 55000,
      commodity: 'thermal_coal',
    }),
  });
  assert.ok(Array.isArray(match.recommendations) && match.recommendations.length > 0);
  console.log('[e2e] OK POST /api/match');

  // 8. Validated CSV upload (dry-run only so no state is mutated)
  const upload = await fetchJson(`${API_URL}/api/data/upload`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      filename: 'smoke_bunker.csv',
      csv_text: 'date,port,grade,price_usd_per_t\n2026-09-11,singapore,vlsfo,612.5\n',
      dry_run: true,
    }),
  });
  assert.equal(upload.valid_rows, 1);
  assert.equal(upload.written, 0);
  console.log('[e2e] OK POST /api/data/upload (dry_run)');

  // 9. Frontend HTML shell
  const webRes = await fetch(`${WEB_URL}/`);
  assert.equal(webRes.status, 200);
  const html = await webRes.text();
  assert.ok(html.includes('<div id="root">'), 'Frontend HTML missing <div id="root">');
  console.log('[e2e] OK GET frontend HTML shell');

  console.log('[e2e] All 9 end-to-end smoke checks passed.');
}

async function main() {
  if (EXTERNAL) {
    await runChecks();
    return;
  }

  const devChild = spawn(process.execPath, [path.join(ROOT, 'scripts', 'dev.mjs'), '--offline'], {
    cwd: ROOT,
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  devChild.stdout.on('data', (chunk) => process.stdout.write(chunk));
  devChild.stderr.on('data', (chunk) => process.stderr.write(chunk));

  try {
    await runChecks();
  } finally {
    spawnSync(process.execPath, [path.join(ROOT, 'scripts', 'dev.mjs'), '--stop'], {
      cwd: ROOT,
      stdio: 'inherit',
    });
    if (!devChild.killed) {
      devChild.kill();
    }
  }
}

main().catch((err) => {
  console.error('[e2e] FAILED:', err);
  process.exit(1);
});
