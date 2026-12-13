#!/usr/bin/env node
/**
 * Unified FreightIQ dev launcher.
 *
 * Starts both the FastAPI backend and the Vite frontend, stops any previously
 * running instances on the configured ports, and guarantees every child process
 * tree is terminated on Ctrl-C, SIGTERM, unexpected child exit, or `npm run stop`.
 */

import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const BACKEND_DIR = path.join(ROOT, 'backend');
const LOGS_DIR = path.join(ROOT, '.run-logs');
const PID_FILE = path.join(LOGS_DIR, 'dev.pids.json');

const API_PORT = Number.parseInt(process.env.FREIGHTIQ_API_PORT ?? '8000', 10) || 8000;
const WEB_PORT = Number.parseInt(process.env.FREIGHTIQ_WEB_PORT ?? '5173', 10) || 5173;

const args = new Set(process.argv.slice(2));
if (args.has('-h') || args.has('--help')) {
  console.log(
    [
      'Usage: node scripts/dev.mjs [options]',
      '',
      'Options:',
      '  --backend-only    Start only the FastAPI backend',
      '  --frontend-only   Start only the Vite frontend',
      '  --offline         Set FREIGHTIQ_OFFLINE=1 for the backend',
      '  --stop            Stop all running FreightIQ dev instances and exit',
      '  -h, --help        Show this help message',
    ].join('\n'),
  );
  process.exit(0);
}

const STOP_ONLY = args.has('--stop');
const RUN_BACKEND = !args.has('--frontend-only');
const RUN_FRONTEND = !args.has('--backend-only');
const OFFLINE = args.has('--offline');
const IS_WIN = process.platform === 'win32';

function logInfo(tag, message) {
  console.log(`[${tag}] ${message}`);
}

function pipeStream(stream, tag, isErr = false) {
  if (!stream) return;
  const rl = readline.createInterface({ input: stream, crlfDelay: Infinity });
  rl.on('line', (line) => {
    const out = `[${tag}] ${line}`;
    if (isErr) {
      console.error(out);
    } else {
      console.log(out);
    }
  });
}

function isPidAlive(pid) {
  if (!Number.isInteger(pid) || pid <= 0) return false;
  try {
    process.kill(pid, 0);
    return true;
  } catch {
    return false;
  }
}

function killTree(pid) {
  if (!Number.isInteger(pid) || pid <= 0 || pid === process.pid) return;
  if (IS_WIN) {
    spawnSync('taskkill', ['/T', '/F', '/PID', String(pid)], { stdio: 'ignore' });
    return;
  }
  try {
    process.kill(-pid, 'SIGTERM');
  } catch {
    try {
      process.kill(pid, 'SIGTERM');
    } catch {
      return;
    }
  }
  const deadline = Date.now() + 1500;
  while (Date.now() < deadline && isPidAlive(pid)) {
    // brief wait before SIGKILL fallback
  }
  if (isPidAlive(pid)) {
    try {
      process.kill(-pid, 'SIGKILL');
    } catch {
      try {
        process.kill(pid, 'SIGKILL');
      } catch {
        // already exited
      }
    }
  }
}

function findListeningPids(port) {
  const pids = new Set();
  if (IS_WIN) {
    const res = spawnSync('netstat', ['-ano'], { encoding: 'utf8' });
    if (res.status !== 0 || !res.stdout) return [];
    const suffix = `:${port}`;
    for (const line of res.stdout.split(/\r?\n/)) {
      const parts = line.trim().split(/\s+/);
      if (parts.length < 5) continue;
      const [proto, localAddr, , state, pidStr] = parts;
      if ((proto !== 'TCP' && proto !== 'TCPv6') || !localAddr.endsWith(suffix)) continue;
      if (state.toUpperCase() !== 'LISTENING') continue;
      const pid = Number.parseInt(pidStr, 10);
      if (Number.isInteger(pid) && pid > 0 && pid !== process.pid) {
        pids.add(pid);
      }
    }
  } else {
    const res = spawnSync('lsof', ['-ti', `:${port}`, '-sTCP:LISTEN'], { encoding: 'utf8' });
    if (res.status === 0 && res.stdout) {
      for (const raw of res.stdout.split(/\r?\n/)) {
        const pid = Number.parseInt(raw.trim(), 10);
        if (Number.isInteger(pid) && pid > 0 && pid !== process.pid) {
          pids.add(pid);
        }
      }
    }
  }
  return [...pids];
}

function killPortListeners(port) {
  const pids = findListeningPids(port);
  for (const pid of pids) {
    logInfo('dev', `Stopping existing process (PID ${pid}) on port ${port}`);
    killTree(pid);
  }
  return pids.length;
}

function cleanupRecordedInstances() {
  if (!fs.existsSync(PID_FILE)) return;
  try {
    const data = JSON.parse(fs.readFileSync(PID_FILE, 'utf8'));
    for (const pid of data.children ?? []) {
      killTree(pid);
    }
    if (data.launcherPid && data.launcherPid !== process.pid && isPidAlive(data.launcherPid)) {
      logInfo('dev', `Stopping previous dev launcher (PID ${data.launcherPid})`);
      killTree(data.launcherPid);
    }
  } catch {
    // ignore corrupt pidfile
  }
  try {
    fs.unlinkSync(PID_FILE);
  } catch {
    // ignore
  }
}

function stopExistingInstances({ api = true, web = true } = {}) {
  cleanupRecordedInstances();
  if (api) killPortListeners(API_PORT);
  if (web) killPortListeners(WEB_PORT);
}

if (STOP_ONLY) {
  stopExistingInstances({ api: true, web: true });
  logInfo('dev', `Stopped any running instances on ports ${API_PORT} and ${WEB_PORT}.`);
  process.exit(0);
}

function resolveBackendPython() {
  const venvPy = IS_WIN
    ? path.join(BACKEND_DIR, '.venv', 'Scripts', 'python.exe')
    : path.join(BACKEND_DIR, '.venv', 'bin', 'python');

  if (fs.existsSync(venvPy)) {
    return venvPy;
  }

  const hasUv = spawnSync('uv', ['--version'], { stdio: 'ignore' }).status === 0;
  if (hasUv) {
    logInfo('api', 'backend/.venv not found; running `uv sync`...');
    const sync = spawnSync('uv', ['sync'], { cwd: BACKEND_DIR, stdio: 'inherit' });
    if (sync.status === 0 && fs.existsSync(venvPy)) {
      return venvPy;
    }
  }

  for (const candidate of IS_WIN ? ['python', 'py'] : ['python3', 'python']) {
    const probe = spawnSync(candidate, ['--version'], { stdio: 'ignore' });
    if (probe.status === 0) return candidate;
  }

  throw new Error('No usable Python interpreter found. Install uv or create backend/.venv.');
}

function ensureModelsTrained(pythonExe) {
  if (process.env.FREIGHTIQ_SKIP_TRAIN === '1') return;
  const modelsDir = path.join(BACKEND_DIR, 'models');
  const existing = fs.existsSync(modelsDir)
    ? fs.readdirSync(modelsDir).filter((name) => /^sarimax_.*\.pkl$/.test(name))
    : [];
  if (existing.length > 0) return;

  logInfo('api', 'No trained SARIMAX models found in backend/models; training from snapshot...');
  const trainEnv = { ...process.env };
  const trackedMetrics = path.join(modelsDir, 'metrics.json');
  if (fs.existsSync(trackedMetrics) && !trainEnv.FREIGHTIQ_METRICS) {
    fs.mkdirSync(LOGS_DIR, { recursive: true });
    trainEnv.FREIGHTIQ_METRICS = path.join(LOGS_DIR, 'dev-metrics.json');
  }
  const train = spawnSync(pythonExe, ['train.py', '--no-backtest'], {
    cwd: BACKEND_DIR,
    env: trainEnv,
    stdio: 'inherit',
  });
  if (train.status !== 0) {
    logInfo('api', 'Initial training exited non-zero; API will start with fallback forecasts.');
  }
}

stopExistingInstances({ api: RUN_BACKEND, web: RUN_FRONTEND });

const children = new Set();
let shuttingDown = false;

function writePidFile() {
  fs.mkdirSync(LOGS_DIR, { recursive: true });
  const payload = {
    launcherPid: process.pid,
    children: [...children].map((c) => c.pid).filter(Boolean),
    apiPort: RUN_BACKEND ? API_PORT : null,
    webPort: RUN_FRONTEND ? WEB_PORT : null,
  };
  fs.writeFileSync(PID_FILE, JSON.stringify(payload, null, 2));
}

function removePidFile() {
  try {
    if (fs.existsSync(PID_FILE)) fs.unlinkSync(PID_FILE);
  } catch {
    // ignore
  }
}

function terminateAllChildren() {
  for (const child of children) {
    if (child.pid) killTree(child.pid);
  }
  if (RUN_BACKEND) killPortListeners(API_PORT);
  if (RUN_FRONTEND) killPortListeners(WEB_PORT);
  removePidFile();
}

function shutdown(exitCode = 0, reason = null) {
  if (shuttingDown) return;
  shuttingDown = true;
  if (reason) logInfo('dev', reason);
  terminateAllChildren();
  process.exit(exitCode);
}

for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP', 'SIGBREAK']) {
  try {
    process.on(signal, () => shutdown(0, `Received ${signal}; closing all services...`));
  } catch {
    // signal not supported on this platform
  }
}

process.on('exit', () => {
  if (!shuttingDown) {
    shuttingDown = true;
    terminateAllChildren();
  }
});

process.on('uncaughtException', (err) => {
  console.error('[dev] Uncaught error:', err);
  shutdown(1);
});

process.on('unhandledRejection', (err) => {
  console.error('[dev] Unhandled rejection:', err);
  shutdown(1);
});

function spawnManaged(name, command, cmdArgs, options) {
  const child = spawn(command, cmdArgs, {
    ...options,
    detached: !IS_WIN,
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  children.add(child);
  writePidFile();

  pipeStream(child.stdout, name, false);
  pipeStream(child.stderr, name, true);

  child.on('error', (err) => {
    if (!shuttingDown) {
      shutdown(1, `${name} failed to start: ${err.message}`);
    }
  });

  child.on('exit', (code, signal) => {
    children.delete(child);
    if (!shuttingDown) {
      const detail = signal ? `signal ${signal}` : `code ${code ?? 0}`;
      shutdown(
        code && code !== 0 ? code : 1,
        `${name} exited (${detail}); shutting down remaining services...`,
      );
    }
  });

  return child;
}

if (RUN_BACKEND) {
  const pythonExe = resolveBackendPython();
  ensureModelsTrained(pythonExe);

  const backendEnv = { ...process.env, PYTHONUNBUFFERED: '1' };
  if (OFFLINE) backendEnv.FREIGHTIQ_OFFLINE = '1';
  if (!backendEnv.FREIGHTIQ_CORS_ORIGINS) {
    backendEnv.FREIGHTIQ_CORS_ORIGINS = `http://localhost:${WEB_PORT},http://127.0.0.1:${WEB_PORT}`;
  }

  const uvicornArgs = [
    '-m',
    'uvicorn',
    'app.main:app',
    '--host',
    '127.0.0.1',
    '--port',
    String(API_PORT),
  ];
  if (process.env.FREIGHTIQ_NO_RELOAD !== '1') {
    uvicornArgs.push(
      '--reload',
      '--reload-dir',
      'app',
      '--reload-dir',
      'data',
      '--reload-dir',
      'models',
      '--reload-exclude',
      '*.db*',
      '--reload-exclude',
      '*.pkl',
    );
  }

  logInfo('api', `Starting FastAPI on http://127.0.0.1:${API_PORT}`);
  spawnManaged('api', pythonExe, uvicornArgs, { cwd: BACKEND_DIR, env: backendEnv });
}

if (RUN_FRONTEND) {
  const viteBin = path.join(ROOT, 'node_modules', 'vite', 'bin', 'vite.js');
  if (!fs.existsSync(viteBin)) {
    shutdown(1, 'Vite not found in node_modules. Run `npm install` first.');
  }
  logInfo('web', `Starting Vite on http://localhost:${WEB_PORT}`);
  spawnManaged('web', process.execPath, [viteBin, '--port', String(WEB_PORT), '--strictPort'], {
    cwd: ROOT,
    env: process.env,
  });
}
