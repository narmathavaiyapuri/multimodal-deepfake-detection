import { ReactNode } from 'react';
import clsx from 'clsx';

export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={clsx('card', className)}>{children}</div>;
}

export function CardHeader({
  title,
  description,
  actions,
}: {
  title: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
}) {
  return (
    <div className="px-5 py-4 border-b border-slate-200 dark:border-navy-800 flex items-start justify-between gap-3">
      <div>
        <h3 className="text-sm font-semibold text-slate-900 dark:text-white">{title}</h3>
        {description && <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{description}</p>}
      </div>
      {actions}
    </div>
  );
}

export function CardBody({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={clsx('p-5', className)}>{children}</div>;
}

export function StatCard({
  label,
  value,
  icon,
  tone = 'neutral',
}: {
  label: string;
  value: ReactNode;
  icon: ReactNode;
  tone?: 'neutral' | 'danger' | 'success' | 'warning' | 'info';
}) {
  const tones: Record<string, string> = {
    neutral: 'bg-slate-100 dark:bg-navy-800 text-slate-600 dark:text-slate-300',
    danger: 'bg-red-50 dark:bg-red-900/30 text-red-600 dark:text-red-400',
    success: 'bg-emerald-50 dark:bg-emerald-900/30 text-emerald-600 dark:text-emerald-400',
    warning: 'bg-amber-50 dark:bg-amber-900/30 text-amber-600 dark:text-amber-400',
    info: 'bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400',
  };
  return (
    <div className="card p-5 flex items-start justify-between gap-4">
      <div>
        <div className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">{label}</div>
        <div className="mt-2 text-2xl font-semibold text-slate-900 dark:text-white tabular-nums">{value}</div>
      </div>
      <div className={clsx('rounded-lg p-2.5', tones[tone])}>{icon}</div>
    </div>
  );
}
