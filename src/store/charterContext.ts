import { createContext, useContext } from 'react';
import type { VesselClass } from '../data/vessels';

export interface SelectedVessel {
  cls: VesselClass;
  originId: string;
  dischargeId: string;
  tonnage: number;
  commodity: string;
  targetMonth: string;
  estimatedCost: number;
}

export interface LockedCharter {
  id: string;
  vessel: string;
  cls: VesselClass;
  route: string;
  eta: string;
  badge: 'Locked' | 'En Route' | 'Berthed';
  cvcRate: number;
  cargoTonnes: number;
  lockedAt: string;
}

export interface CharterStore {
  selectedVessel: SelectedVessel | null;
  setSelectedVessel: (v: SelectedVessel | null) => void;
  lockedCharters: LockedCharter[];
  lockCharter: (c: LockedCharter) => void;
}

export const CharterContext = createContext<CharterStore | null>(null);

export function useCharter(): CharterStore {
  const ctx = useContext(CharterContext);
  if (!ctx) throw new Error('useCharter must be used inside CharterProvider');
  return ctx;
}
