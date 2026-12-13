import { useEffect, useState, type ComponentType } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  AlertTriangle,
  Anchor,
  Calculator,
  CalendarClock,
  ChevronLeft,
  ChevronRight,
  FileText,
  LayoutDashboard,
  Map,
  Route,
  TrendingUp,
  X,
} from 'lucide-react';
import './Sidebar.css';

interface NavItem {
  path: string;
  label: string;
  icon: ComponentType<{ size?: number }>;
}

const NAV_ITEMS: NavItem[] = [
  { path: '/', label: 'Command Center', icon: LayoutDashboard },
  { path: '/map', label: 'Route Map', icon: Map },
  { path: '/evaluate', label: 'Evaluate (CVC)', icon: Calculator },
  { path: '/forecast', label: 'Forecast', icon: TrendingUp },
  { path: '/matcher', label: 'Vessel Matcher', icon: Anchor },
  { path: '/contracts', label: 'Contract Simulator', icon: FileText },
  { path: '/timing', label: 'Market Timing', icon: CalendarClock },
  { path: '/idle', label: 'Idle & Ballast', icon: Route },
  { path: '/risk', label: 'Risk & Data Health', icon: AlertTriangle },
];

interface SidebarProps {
  mobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export default function Sidebar({ mobileOpen = false, onCloseMobile }: SidebarProps) {
  const [collapsed, setCollapsed] = useState(
    () => typeof window !== 'undefined' && window.matchMedia('(max-width: 1024px)').matches,
  );
  const location = useLocation();

  useEffect(() => {
    const mq = window.matchMedia('(max-width: 1024px)');
    const handler = (e: MediaQueryListEvent) => setCollapsed(e.matches);
    mq.addEventListener('change', handler);
    return () => mq.removeEventListener('change', handler);
  }, []);

  return (
    <aside
      className={`sidebar ${collapsed ? 'sidebar--collapsed' : ''} ${mobileOpen ? 'sidebar--mobile-open' : ''}`}
      aria-label="Main sidebar navigation"
    >
      <div className="sidebar__logo">
        <div className="sidebar__logo-mark">
          <Anchor size={20} color="var(--copper)" strokeWidth={1.6} aria-hidden="true" />
        </div>
        {!collapsed && (
          <div className="sidebar__logo-text">
            <span className="sidebar__logo-name">FreightIQ</span>
            <span className="sidebar__logo-sub">Bulk Freight Ops</span>
          </div>
        )}
        {mobileOpen && onCloseMobile && (
          <button
            type="button"
            className="sidebar__mobile-close"
            onClick={onCloseMobile}
            aria-label="Close navigation menu"
          >
            <X size={16} />
          </button>
        )}
      </div>

      <nav className="sidebar__nav">
        {!collapsed && <span className="sidebar__nav-label">Operations</span>}
        {NAV_ITEMS.map(({ path, label, icon: Icon }) => {
          const isActive =
            path === '/' ? location.pathname === '/' : location.pathname.startsWith(path);
          return (
            <NavLink
              key={path}
              to={path}
              onClick={onCloseMobile}
              className={`sidebar__item ${isActive ? 'sidebar__item--active' : ''}`}
              title={collapsed ? label : undefined}
              aria-current={isActive ? 'page' : undefined}
            >
              <span className="sidebar__item-icon">
                <Icon size={17} />
              </span>
              {!collapsed && <span className="sidebar__item-label">{label}</span>}
            </NavLink>
          );
        })}
      </nav>

      <button
        type="button"
        className="sidebar__collapse-btn"
        onClick={() => setCollapsed((c) => !c)}
        title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
      >
        {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
      </button>
    </aside>
  );
}
