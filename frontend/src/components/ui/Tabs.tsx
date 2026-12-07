import type { LucideIcon } from 'lucide-react';
import { cn } from '@/utils/cn';

export interface TabItem {
  key: string;
  label: string;
  icon?: LucideIcon;
}

export function Tabs({
  items,
  value,
  onChange,
  className,
}: {
  items: TabItem[];
  value: string;
  onChange: (key: string) => void;
  className?: string;
}) {
  return (
    <div className={cn('inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-sm', className)} role="tablist">
      {items.map((item) => {
        const Icon = item.icon;
        const active = item.key === value;
        return (
          <button
            key={item.key}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onChange(item.key)}
            className={cn(
              'inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition',
              active ? 'bg-primary-600 text-white shadow-sm' : 'text-slate-500 hover:bg-slate-50 hover:text-slate-800',
            )}
          >
            {Icon ? <Icon className="h-3.5 w-3.5" aria-hidden="true" /> : null}
            {item.label}
          </button>
        );
      })}
    </div>
  );
}
