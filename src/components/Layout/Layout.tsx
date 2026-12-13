import { useState } from 'react';
import { Outlet } from 'react-router-dom';
import Sidebar from './Sidebar';
import Header from './Header';
import DataStatusProvider from '../../context/DataStatusProvider';
import './Layout.css';

export default function Layout() {
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  return (
    <DataStatusProvider>
      <div className="app-shell">
        <a className="skip-link" href="#main-content">
          Skip to main content
        </a>
        <Sidebar mobileOpen={mobileNavOpen} onCloseMobile={() => setMobileNavOpen(false)} />
        {mobileNavOpen && (
          <div
            className="app-shell__backdrop"
            aria-hidden="true"
            onClick={() => setMobileNavOpen(false)}
          />
        )}
        <div className="app-shell__main">
          <Header onOpenMobileNav={() => setMobileNavOpen(true)} />
          <main id="main-content" className="app-shell__content" tabIndex={-1}>
            <Outlet />
          </main>
        </div>
      </div>
    </DataStatusProvider>
  );
}
