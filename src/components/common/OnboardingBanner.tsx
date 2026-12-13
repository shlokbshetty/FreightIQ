import React, { useState } from 'react';
import { Anchor, ArrowRight, Compass, Info, ShieldCheck, TrendingUp, X } from 'lucide-react';
import './OnboardingBanner.css';

interface OnboardingBannerProps {
  storageKey?: string;
}

export const OnboardingBanner: React.FC<OnboardingBannerProps> = ({
  storageKey = 'freightiq_onboarding_dismissed',
}) => {
  const [dismissed, setDismissed] = useState<boolean>(() => {
    return localStorage.getItem(storageKey) === 'true';
  });

  const handleDismiss = () => {
    localStorage.setItem(storageKey, 'true');
    setDismissed(true);
  };

  if (dismissed) return null;

  return (
    <div className="onboarding-banner panel" role="region" aria-label="Workspace Guide">
      <div className="onboarding-banner__header">
        <div className="onboarding-banner__title-wrap">
          <div className="onboarding-banner__icon">
            <Anchor size={18} aria-hidden="true" />
          </div>
          <div>
            <span className="onboarding-banner__tag">CHARTERING WORKSPACE</span>
            <h2 className="onboarding-banner__heading">
              FreightIQ Dry-Bulk Forecasting &amp; Berth Feasibility
            </h2>
          </div>
        </div>

        <button
          type="button"
          className="onboarding-banner__close"
          onClick={handleDismiss}
          title="Dismiss workspace guide"
          aria-label="Dismiss workspace guide"
        >
          <X size={16} />
        </button>
      </div>

      <div className="onboarding-banner__grid">
        <div className="onboarding-banner__card">
          <div className="onboarding-banner__card-icon green">
            <TrendingUp size={16} aria-hidden="true" />
          </div>
          <div>
            <h4>Spot vs CVC Evaluation</h4>
            <p>
              Price multi-voyage fixtures with SARIMAX rate trajectories and break-even
              probabilities.
            </p>
          </div>
        </div>

        <div className="onboarding-banner__card">
          <div className="onboarding-banner__card-icon blue">
            <Compass size={16} aria-hidden="true" />
          </div>
          <div>
            <h4>Berth &amp; Lighterage Resolution</h4>
            <p>
              Check East Coast India berth drafts, tidal windows, and offshore lighterage options.
            </p>
          </div>
        </div>

        <div className="onboarding-banner__card">
          <div className="onboarding-banner__card-icon amber">
            <ShieldCheck size={16} aria-hidden="true" />
          </div>
          <div>
            <h4>Source Provenance &amp; Alerts</h4>
            <p>
              Track feed freshness, import validated market CSVs, and monitor statistical rate
              spikes.
            </p>
          </div>
        </div>
      </div>

      <div className="onboarding-banner__footer">
        <span className="onboarding-banner__tip">
          <Info size={13} aria-hidden="true" />
          <span>
            Use <strong>Evaluate (CVC)</strong> or <strong>Contract Simulator</strong> to price
            voyage schedules and export briefs.
          </span>
        </span>
        <button type="button" className="btn btn-primary btn-sm" onClick={handleDismiss}>
          <span>Dismiss Guide</span>
          <ArrowRight size={14} aria-hidden="true" />
        </button>
      </div>
    </div>
  );
};

export default OnboardingBanner;
