import { AlertCircle, CheckCircle2, Info, TriangleAlert, X } from 'lucide-react';
import { useState } from 'react';
import type { ReactNode } from 'react';
import { cn } from '@/utils/cn';

type AlertTone = 'info' | 'success' | 'warning' | 'danger';

const toneMap: Record<
  AlertTone,
  { wrap: string; icon: typeof Info }
> = {
  info: { wrap: 'border-sky-200 bg-sky-50 text-sky-800', icon: Info },
  success: { wrap: 'border-emerald-200 bg-emerald-50 text-emerald-800', icon: CheckCircle2 },
  warning: { wrap: 'border-amber-200 bg-amber-50 text-amber-800', icon: TriangleAlert },
  danger: { wrap: 'border-rose-200 bg-rose-50 text-rose-800', icon: AlertCircle },
};

export function Alert({
  tone = 'info',
  title,
  children,
  onDismiss,
  className,
}: {
  tone?: AlertTone;
  title?: string;
  children: ReactNode;
  onDismiss?: () => void;
  className?: string;
}) {
  const [dismissed, setDismissed] = useState(false);
  if (dismissed) return null;
  const { wrap, icon: Icon } = toneMap[tone];
  return (
    <div className={cn('flex items-start gap-3 rounded-xl border px-4 py-3 text-xs leading-relaxed', wrap, className)}>
      <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
      <div className="min-w-0 flex-1 space-y-0.5">
        {title ? <p className="font-semibold">{title}</p> : null}
        <div>{children}</div>
      </div>
      {onDismiss ? (
        <button
          type="button"
          aria-label="Dismiss message"
          className="rounded-md p-1 hover:bg-black/5"
          onClick={() => {
            setDismissed(true);
            onDismiss();
          }}
        >
          <X className="h-3.5 w-3.5" />
        </button>
      ) : null}
    </div>
  );
}
