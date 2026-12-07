import { cn } from '@/utils/cn';

interface ProgressBarProps {
  value: number;
  max?: number;
  label?: string;
  showValue?: boolean;
  tone?: 'primary' | 'emerald' | 'amber' | 'rose';
  size?: 'sm' | 'md';
}

const toneClasses = {
  primary: 'bg-brand-gradient',
  emerald: 'bg-emerald-500',
  amber: 'bg-amber-500',
  rose: 'bg-rose-500',
};

export function ProgressBar({
  value,
  max = 100,
  label,
  showValue = false,
  tone = 'primary',
  size = 'md',
}: ProgressBarProps) {
  const safeMax = max > 0 ? max : 100;
  const percent = Math.max(0, Math.min(100, (value / safeMax) * 100));
  return (
    <div className="space-y-1.5">
      {label || showValue ? (
        <div className="flex items-center justify-between text-xs text-slate-500">
          {label ? <span className="font-medium text-slate-600">{label}</span> : <span />}
          {showValue ? <span className="font-semibold text-slate-700">{Math.round(percent)}%</span> : null}
        </div>
      ) : null}
      <div
        className={cn('w-full overflow-hidden rounded-full bg-slate-100', size === 'sm' ? 'h-1.5' : 'h-2.5')}
        role="progressbar"
        aria-valuenow={Math.round(percent)}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={label || 'Progress'}
      >
        <div className={cn('h-full rounded-full transition-all duration-500', toneClasses[tone])} style={{ width: `${percent}%` }} />
      </div>
    </div>
  );
}
