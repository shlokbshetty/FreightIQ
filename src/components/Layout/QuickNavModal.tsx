import { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Search, X } from 'lucide-react';
import './QuickNavModal.css';

interface QuickNavEntry {
  path: string;
  label: string;
  description: string;
  keywords: string;
}

const ENTRIES: QuickNavEntry[] = [
  {
    path: '/',
    label: 'Command Center',
    description: 'Operational overview and active charter summary',
    keywords: 'home dashboard overview kpi',
  },
  {
    path: '/map',
    label: 'Route Map',
    description: 'East Coast India ports, berths and sea lanes',
    keywords: 'gis map ports paradip vizag haldia',
  },
  {
    path: '/evaluate',
    label: 'Evaluate (CVC)',
    description: 'Quick Spot vs CVC fixture evaluator',
    keywords: 'cvc spot evaluator breakeven',
  },
  {
    path: '/forecast',
    label: 'Freight Forecast',
    description: 'SARIMAX curves, what-if scenarios and accuracy tracking',
    keywords: 'sarimax forecast what-if scenario accuracy',
  },
  {
    path: '/matcher',
    label: 'Vessel Matcher',
    description: 'Berth compatibility and lighterage resolution',
    keywords: 'berth draft loa lighterage vessel',
  },
  {
    path: '/contracts',
    label: 'Contract Simulator',
    description: 'Spot vs CVC vs Period Time Charter & multi-port split',
    keywords: 'contract ptc multiport split',
  },
  {
    path: '/timing',
    label: 'Market Timing',
    description: 'Entry window and waiting cost analysis',
    keywords: 'timing entry window demurrage',
  },
  {
    path: '/idle',
    label: 'Idle & Ballast',
    description: 'Ballast repositioning and turnaround planner',
    keywords: 'idle ballast repositioning',
  },
  {
    path: '/risk',
    label: 'Risk & Data Health',
    description: 'Anomaly alerts, CSV upload and source freshness',
    keywords: 'alerts csv upload status freshness',
  },
  {
    path: '/voyage-editor',
    label: 'Voyage Editor',
    description: 'Edit matched voyage parameters and lock charter',
    keywords: 'voyage editor lock',
  },
];

interface QuickNavModalProps {
  open: boolean;
  onClose: () => void;
}

export default function QuickNavModal({ open, onClose }: QuickNavModalProps) {
  const [query, setQuery] = useState('');
  const inputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  useEffect(() => {
    if (!open) return;
    const timer = setTimeout(() => inputRef.current?.focus(), 0);
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => {
      clearTimeout(timer);
      window.removeEventListener('keydown', onKeyDown);
    };
  }, [open, onClose]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return ENTRIES;
    return ENTRIES.filter(
      (item) =>
        item.label.toLowerCase().includes(q) ||
        item.description.toLowerCase().includes(q) ||
        item.keywords.includes(q),
    );
  }, [query]);

  if (!open) return null;

  const goTo = (path: string) => {
    setQuery('');
    onClose();
    navigate(path);
  };

  return (
    <div
      className="quick-nav-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Quick navigation"
      onClick={onClose}
    >
      <div className="quick-nav-dialog" onClick={(e) => e.stopPropagation()}>
        <div className="quick-nav-input-wrap">
          <Search size={15} aria-hidden="true" />
          <input
            ref={inputRef}
            type="search"
            className="quick-nav-input"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && filtered.length > 0) {
                goTo(filtered[0].path);
              }
            }}
            placeholder="Jump to module, forecast, port matcher, or alerts..."
            aria-label="Search modules"
          />
          <button
            type="button"
            className="quick-nav-close"
            onClick={onClose}
            aria-label="Close quick navigation"
          >
            <X size={14} />
          </button>
        </div>

        <ul className="quick-nav-list">
          {filtered.length === 0 ? (
            <li className="quick-nav-empty">No matching module found.</li>
          ) : (
            filtered.map((item) => (
              <li key={item.path}>
                <button type="button" className="quick-nav-item" onClick={() => goTo(item.path)}>
                  <div>
                    <span className="quick-nav-item__label">{item.label}</span>
                    <span className="quick-nav-item__desc">{item.description}</span>
                  </div>
                  <ArrowRight size={14} aria-hidden="true" />
                </button>
              </li>
            ))
          )}
        </ul>
      </div>
    </div>
  );
}
