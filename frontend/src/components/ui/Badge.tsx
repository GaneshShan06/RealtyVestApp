import { cn } from '../../utils/cn';

export type BadgeVariant = 'default' | 'success' | 'warning' | 'error' | 'info' | 'navy';

interface BadgeProps {
  children:   React.ReactNode;
  variant?:   BadgeVariant;
  className?: string;
}

const BADGE_STYLES: Record<BadgeVariant, { bg: string; color: string }> = {
  default:  { bg: '#F3F4F6', color: '#374151' },
  success:  { bg: '#DCFCE7', color: '#15803D' },
  warning:  { bg: '#FEF9C3', color: '#A16207' },
  error:    { bg: '#FEE2E2', color: '#B91C1C' },
  info:     { bg: '#DBEAFE', color: '#1D4ED8' },
  navy:     { bg: '#EEF2F9', color: '#1F4981' },
};

export function Badge({ children, variant = 'default', className }: BadgeProps) {
  const { bg, color } = BADGE_STYLES[variant];
  return (
    <span
      className={cn('inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium', className)}
      style={{ backgroundColor: bg, color }}
    >
      {children}
    </span>
  );
}
