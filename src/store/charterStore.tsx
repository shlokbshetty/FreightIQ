import { useState, type ReactNode } from 'react';
import { CharterContext, type LockedCharter, type SelectedVessel } from './charterContext';

export function CharterProvider({ children }: { children: ReactNode }) {
  const [selectedVessel, setSelectedVessel] = useState<SelectedVessel | null>(null);
  const [lockedCharters, setLockedCharters] = useState<LockedCharter[]>([]);

  const lockCharter = (c: LockedCharter) => setLockedCharters((prev) => [c, ...prev]);

  return (
    <CharterContext.Provider
      value={{ selectedVessel, setSelectedVessel, lockedCharters, lockCharter }}
    >
      {children}
    </CharterContext.Provider>
  );
}
