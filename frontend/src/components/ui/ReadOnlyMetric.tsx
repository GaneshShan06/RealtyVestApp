import { cn } from '../../utils/cn';

export type MetricVariant = 'default' | 'positive' | 'warning' | 'negative';

interface ReadOnlyMetricProps {
  label:      string;
  value:      string;
  subvalue?:  string;
  variant?:   MetricVariant;
  large?:     boolean;
  className?: string;
}

const VARIANT_COLORS: Record<MetricVariant, string> = {
  default:  '#1A1A2E',
  positive: '#16A34A',
  warning:  '#F59E0B',
  negative: '#DC2626',
};

export function ReadOnlyMetric({
  label, value, subvalue, variant = 'default', large, className,
}: ReadOnlyMetricProps) {
  return (
    <div className={cn('flex flex-col gap-0.5', className)}>
      <span className="text-xs font-medium uppercase tracking-wide" style={{ color: '#9CA3AF' }}>
        {label}
      </span>
      <span
        className={cn(large ? 'text-2xl font-bold' : 'text-lg font-semibold', 'font-mono')}
        style={{ color: VARIANT_COLORS[variant] }}
      >
        {value}
      </span>
      {subvalue && (
        <span className="text-xs" style={{ color: '#6B7280' }}>{subvalue}</span>
      )}
    </div>
  );
}
