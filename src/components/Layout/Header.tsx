import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Bell, Clock, Command, Menu, Moon, Search, Sun } from 'lucide-react';
import { useTheme } from '../../store/themeContext';
import { useDataStatus } from '../../context/dataStatus';
import ConnectionBadge from './ConnectionBadge';
import QuickNavModal from './QuickNavModal';
import './Header.css';

const ROUTE_META: Record<string, { title: string; sub: string }> = {
  '/': { title: 'Command Center', sub: 'Operational overview & market status' },
  '/map': { title: 'Route Map', sub: 'East Coast India ports, berths & sea lanes' },
  '/evaluate': { title: 'Evaluate (CVC)', sub: 'Spot vs CVC with quantile rate bands' },
  '/forecast': { title: 'Freight Forecast', sub: 'Rate projection, scenarios & accuracy' },
  '/matcher': { title: 'Vessel Matcher', sub: 'Berth compatibility & lighterage engine' },
  '/contracts': { title: 'Contract Simulator', sub: 'Spot vs CVC vs Period Time Charter' },
  '/timing': { title: 'Market Entry Timing', sub: 'Fixture timing & demurrage exposure' },
  '/idle': { title: 'Idle & Repositioning', sub: 'Ballast legs & turnaround planning' },
  '/risk': { title: 'Risk & Data Health', sub: 'Anomaly alerts, CSV import & source freshness' },
  '/voyage-editor': { title: 'Voyage Editor', sub: 'Edit a matched voyage and lock charter' },
};

interface HeaderProps {
  onOpenMobileNav?: () => void;
}

export default function Header({ onOpenMobileNav }: HeaderProps) {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const meta = ROUTE_META[pathname] ?? ROUTE_META['/'];
  const [time, setTime] = useState(() => new Date());
  const [navOpen, setNavOpen] = useState(false);
  const { theme, toggle } = useTheme();
  const { online, sources } = useDataStatus();

  const hasWarning = !online || sources.some((s) => s.is_stale);

  useEffect(() => {
    const t = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setNavOpen((prev) => !prev);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  const timeStr = time.toLocaleTimeString('en-IN', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  });
  const dateStr = time.toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });

  return (
    <>
      <header className="app-header">
        <div className="app-header__left-wrap">
          {onOpenMobileNav && (
            <button
              type="button"
              className="app-header__menu-btn"
              onClick={onOpenMobileNav}
              aria-label="Open navigation menu"
            >
              <Menu size={17} />
            </button>
          )}
          <div className="app-header__left">
            <h1 className="app-header__title">{meta.title}</h1>
            <p className="app-header__sub">{meta.sub}</p>
          </div>
        </div>

        <div className="app-header__right">
          <button
            type="button"
            className="app-header__search"
            onClick={() => setNavOpen(true)}
            title="Quick Navigation (Ctrl/Cmd + K)"
            aria-label="Open quick navigation"
          >
            <Search size={14} aria-hidden="true" />
            <span className="app-header__search-text">Jump to module...</span>
            <kbd className="app-header__kbd">
              <Command size={10} />K
            </kbd>
          </button>

          <div className="app-header__clock" title="System Local Time (IST)">
            <Clock size={13} className="app-header__clock-icon" aria-hidden="true" />
            <span className="app-header__clock-time mono">{timeStr}</span>
            <span className="app-header__clock-date">{dateStr} IST</span>
          </div>

          <button
            type="button"
            className="app-header__theme-toggle"
            id="header-theme-toggle"
            title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
            onClick={toggle}
            aria-label="Toggle color theme"
          >
            {theme === 'dark' ? <Sun size={15} /> : <Moon size={15} />}
          </button>

          <button
            type="button"
            className="app-header__bell"
            id="header-alerts-btn"
            onClick={() => navigate('/risk')}
            title="Open Risk & Data Health"
            aria-label="Open Risk and Data Health alerts"
          >
            <Bell size={16} />
            {hasWarning && <span className="app-header__bell-dot" aria-hidden="true" />}
          </button>

          <ConnectionBadge />
        </div>
      </header>

      <QuickNavModal open={navOpen} onClose={() => setNavOpen(false)} />
    </>
  );
}
