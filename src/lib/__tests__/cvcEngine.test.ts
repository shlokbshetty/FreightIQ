import { describe, expect, it } from 'vitest';
import { evaluate, normalCdf } from '../cvcEngine';

describe('cvcEngine', () => {
  it('computes valid normalCdf bounds and break-even symmetry', () => {
    expect(normalCdf(0)).toBeCloseTo(0.5, 5);
    expect(normalCdf(-4)).toBeLessThan(0.001);
    expect(normalCdf(4)).toBeGreaterThan(0.999);
  });

  it('favours CVC more as the CVC discount deepens', () => {
    const baseInputs = {
      loadPortId: 'newcastle',
      dischargePortId: 'paradip',
      vesselClass: 'Supramax' as const,
      cargoTonnes: 55_000,
      numVoyages: 4,
      bunkerPriceUsd: 600,
      demurrageUsdPerDay: 18_000,
      cvcDiscountPct: 2,
    };

    const lowDiscount = evaluate(baseInputs);
    const highDiscount = evaluate({ ...baseInputs, cvcDiscountPct: 12 });

    expect(highDiscount.lockedRateUsdPerMt).toBeLessThan(lowDiscount.lockedRateUsdPerMt);
    expect(highDiscount.cvc.totalCr).toBeLessThan(lowDiscount.cvc.totalCr);
    expect(highDiscount.deltaCr).toBeGreaterThan(lowDiscount.deltaCr);
    expect(highDiscount.probSpotWins).toBeGreaterThanOrEqual(0);
    expect(highDiscount.probSpotWins).toBeLessThanOrEqual(1);
  });

  it('flags Haldia Capesize programmes as physically blocked on vessel dimensions', () => {
    const res = evaluate({
      loadPortId: 'newcastle',
      dischargePortId: 'haldia',
      vesselClass: 'Capesize',
      cargoTonnes: 140_000,
      numVoyages: 2,
      bunkerPriceUsd: 600,
      demurrageUsdPerDay: 22_000,
      cvcDiscountPct: 5,
    });

    expect(res.feasibility.blocked).toBe(true);
    expect(res.feasibility.reason.toLowerCase()).toContain('capesize');
  });
});
