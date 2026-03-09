import { cn } from '../../utils/cn';

interface SectionCardProps {
  title:       string;
  description?: string;
  children:    React.ReactNode;
  className?:  string;
  action?:     React.ReactNode;   // optional top-right action (e.g. Toggle to enable/disable)
}

export function SectionCard({ title, description, children, className, action }: SectionCardProps) {
  return (
    <div
      className={cn('rounded-lg border bg-white p-6', className)}
      style={{ borderColor: '#E5E7EB', boxShadow: '0 1px 3px 0 rgb(0 0 0 / 0.07)' }}
    >
      <div className="mb-4 flex items-start justify-between">
        <div>
          <h3 className="text-sm font-semibold" style={{ color: '#1A1A2E' }}>{title}</h3>
          {description && (
            <p className="mt-0.5 text-xs" style={{ color: '#9CA3AF' }}>{description}</p>
          )}
        </div>
        {action && <div className="ml-4 flex-shrink-0">{action}</div>}
      </div>
      {children}
    </div>
  );
}
