import { LandLoanCard }         from './LandLoanCard';
import { ConstructionLoanCard } from './ConstructionLoanCard';
import { MezzCard }             from './MezzCard';
import { PermanentLoanCard }    from './PermanentLoanCard';
import { useProjectStore }      from '../../store/projectStore';
import { usePreviewStore, fmtK, fmtPct } from '../../store/previewStore';

export function Section5_Financing() {
  const assetType = useProjectStore((s) => s.config.asset_type);
  const metrics   = usePreviewStore((s) => s.metrics);

  return (
    <div className="flex flex-col gap-4">
      {/* Capital stack summary */}
      {metrics && (
        <div className="grid grid-cols-3 gap-3 rounded-xl border p-4" style={{ borderColor: '#E5E7EB', backgroundColor: '#F8F9FA' }}>
          <div className="text-center">
            <p className="text-xs uppercase tracking-wide" style={{ color: '#9CA3AF' }}>Equity Required</p>
            <p className="mt-0.5 text-lg font-bold font-mono" style={{ color: '#1F4981' }}>
              {fmtK(metrics.total_equity_required)}
            </p>
          </div>
          <div className="text-center">
            <p className="text-xs uppercase tracking-wide" style={{ color: '#9CA3AF' }}>Peak Debt</p>
            <p className="mt-0.5 text-lg font-bold font-mono" style={{ color: '#1A1A2E' }}>
              {fmtK(metrics.peak_debt)}
            </p>
          </div>
          <div className="text-center">
            <p className="text-xs uppercase tracking-wide" style={{ color: '#9CA3AF' }}>Levered IRR</p>
            <p className="mt-0.5 text-lg font-bold font-mono" style={{ color: '#16A34A' }}>
              {fmtPct(metrics.levered_irr, 1)}
            </p>
          </div>
        </div>
      )}

      <LandLoanCard />
      <ConstructionLoanCard />
      <MezzCard />
      {(assetType === 'btr') && <PermanentLoanCard />}
    </div>
  );
}
