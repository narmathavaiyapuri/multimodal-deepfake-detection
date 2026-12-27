import { ReactNode } from 'react';
import { Loader2, Inbox, AlertTriangle } from 'lucide-react';

export function LoadingState({ label = 'Loading' }: { label?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 gap-3 text-slate-500 dark:text-slate-400">
      <Loader2 className="h-7 w-7 animate-spin text-blue-600" />
      <p className="text-sm">{label}…</p>
    </div>
  );
}

export function EmptyState({ title, hint, action }: { title: string; hint?: string; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 gap-3 text-center">
      <div className="rounded-full bg-slate-100 dark:bg-navy-800 p-3">
        <Inbox className="h-6 w-6 text-slate-400" />
      </div>
      <p className="text-sm font-medium text-slate-700 dark:text-slate-200">{title}</p>
      {hint && <p className="text-xs text-slate-500 dark:text-slate-400 max-w-sm">{hint}</p>}
      {action}
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="flex items-start gap-3 rounded-lg border border-red-200 dark:border-red-900/50 bg-red-50 dark:bg-red-900/20 p-4">
      <AlertTriangle className="h-5 w-5 text-red-600 shrink-0" />
      <div>
        <p className="text-sm font-medium text-red-700 dark:text-red-300">Operation failed</p>
        <p className="text-xs text-red-600/90 dark:text-red-400/90 mt-0.5">{message}</p>
      </div>
    </div>
  );
}

export function PageHeader({ title, description, actions }: { title: string; description?: string; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-col sm:flex-row sm:items-end justify-between gap-3">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-white">{title}</h1>
        {description && (
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1 max-w-2xl">{description}</p>
        )}
      </div>
      {actions}
    </div>
  );
}
