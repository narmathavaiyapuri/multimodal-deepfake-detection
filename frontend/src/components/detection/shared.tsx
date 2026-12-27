import { ReactNode, useRef, useState } from 'react';
import clsx from 'clsx';
import { UploadCloud, File as FileIcon, X } from 'lucide-react';
import type { Analysis } from '../../types';

/* ── Result badge ─────────────────────────────────────────────────────────── */
export function ResultBadge({ result }: { result?: string | null }) {
  if (!result) return <span className="text-xs text-slate-400">—</span>;
  const map: Record<string, string> = {
    FAKE: 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300',
    AI_GENERATED: 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300',
    CONTRADICTED: 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300',
    REAL: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300',
    HUMAN_WRITTEN: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300',
    SUPPORTED: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300',
    UNVERIFIED: 'bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300',
    INSUFFICIENT_TEXT: 'bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300',
    UNAVAILABLE: 'bg-slate-200 text-slate-600 dark:bg-navy-800 dark:text-slate-300',
  };
  return (
    <span className={clsx('inline-flex items-center rounded-md px-2.5 py-1 text-xs font-semibold tracking-wide', map[result] || map.UNAVAILABLE)}>
      {result.replace(/_/g, ' ')}
    </span>
  );
}

/* ── Confidence meter ─────────────────────────────────────────────────────── */
export function ConfidenceMeter({ value, label = 'Confidence' }: { value?: number | null; label?: string }) {
  if (value === null || value === undefined) {
    return <p className="text-xs text-slate-500 dark:text-slate-400">{label}: not available</p>;
  }
  const pct = Math.max(0, Math.min(100, value));
  const tone = pct >= 75 ? 'bg-emerald-500' : pct >= 50 ? 'bg-amber-500' : 'bg-red-500';
  return (
    <div>
      <div className="flex items-center justify-between text-xs mb-1.5">
        <span className="font-medium text-slate-500 dark:text-slate-400">{label}</span>
        <span className="font-semibold text-slate-900 dark:text-white tabular-nums">{pct.toFixed(1)}%</span>
      </div>
      <div className="h-2 rounded-full bg-slate-200 dark:bg-navy-800 overflow-hidden">
        <div className={clsx('h-full rounded-full transition-all', tone)} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

/* ── Limitations block ────────────────────────────────────────────────────── */
export function LimitationsBlock({ items }: { items?: string[] }) {
  if (!items || !items.length) return null;
  return (
    <div className="rounded-lg border border-slate-200 dark:border-navy-800 bg-slate-50 dark:bg-navy-900/60 p-4">
      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-2">
        Limitations &amp; Disclaimer
      </p>
      <ul className="space-y-1.5">
        {items.map((l, i) => (
          <li key={i} className="text-xs text-slate-600 dark:text-slate-400 flex gap-2">
            <span className="mt-1.5 h-1 w-1 rounded-full bg-slate-400 shrink-0" />
            <span>{l}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/* ── File upload zone ──────────────────────────────────────────────────────── */
export function FileDropzone({
  accept,
  maxSizeMb,
  hint,
  file,
  onFile,
  onClear,
}: {
  accept: string;
  maxSizeMb: number;
  hint: string;
  file: File | null;
  onFile: (f: File) => void;
  onClear: () => void;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);

  const validate = (f: File) => {
    const ext = '.' + (f.name.split('.').pop() || '').toLowerCase();
    const ok = accept.split(',').map((s) => s.trim().toLowerCase()).includes(ext);
    if (!ok) {
      setLocalError(`Unsupported file type "${ext}". Allowed: ${accept}`);
      return false;
    }
    if (f.size > maxSizeMb * 1024 * 1024) {
      setLocalError(`File is ${(f.size / 1024 / 1024).toFixed(1)} MB; maximum is ${maxSizeMb} MB.`);
      return false;
    }
    setLocalError(null);
    return true;
  };

  return (
    <div>
      {!file ? (
        <div
          onClick={() => inputRef.current?.click()}
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            const f = e.dataTransfer.files?.[0];
            if (f && validate(f)) onFile(f);
          }}
          className={clsx(
            'cursor-pointer rounded-xl border-2 border-dashed transition flex flex-col items-center justify-center py-12 px-6 text-center',
            dragging
              ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
              : 'border-slate-300 dark:border-navy-700 hover:border-blue-400 hover:bg-slate-50 dark:hover:bg-navy-900/60'
          )}
        >
          <UploadCloud className="h-9 w-9 text-slate-400 mb-3" />
          <p className="text-sm font-medium text-slate-700 dark:text-slate-200">
            Drop a file here or click to browse
          </p>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">{hint}</p>
          <input
            ref={inputRef}
            type="file"
            accept={accept}
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f && validate(f)) onFile(f);
              e.target.value = '';
            }}
          />
        </div>
      ) : (
        <div className="flex items-center gap-3 rounded-xl border border-slate-200 dark:border-navy-800 bg-slate-50 dark:bg-navy-900/60 px-4 py-3.5">
          <FileIcon className="h-5 w-5 text-blue-600 shrink-0" />
          <div className="min-w-0 flex-1">
            <p className="text-sm font-medium text-slate-800 dark:text-slate-100 truncate">{file.name}</p>
            <p className="text-xs text-slate-500 dark:text-slate-400">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
          </div>
          <button
            onClick={onClear}
            className="p-1.5 rounded-md text-slate-400 hover:bg-slate-200 dark:hover:bg-navy-800"
            aria-label="Remove file"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}
      {localError && (
        <p className="mt-2 text-xs font-medium text-red-600 dark:text-red-400">{localError}</p>
      )}
    </div>
  );
}

/* ── Analysis result shell (shared layout for every module page) ──────────── */
export function AnalysisResultCard({
  analysis,
  children,
}: {
  analysis: Analysis;
  children?: ReactNode;
}) {
  return (
    <div className="card overflow-hidden">
      <div className="px-5 py-4 border-b border-slate-200 dark:border-navy-800 flex items-center justify-between gap-3 flex-wrap">
        <div>
          <h3 className="text-sm font-semibold text-slate-900 dark:text-white">Analysis Result</h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Analysis #{analysis.id} · {new Date(analysis.created_at).toLocaleString()}
            {analysis.model_used ? ` · ${analysis.model_used}` : ''}
          </p>
        </div>
        <ResultBadge result={analysis.result} />
      </div>
      <div className="p-5 space-y-5">
        {analysis.status === 'failed' && (
          <div className="rounded-lg border border-red-200 dark:border-red-900/50 bg-red-50 dark:bg-red-900/20 p-4 text-sm text-red-700 dark:text-red-300">
            {analysis.error_message || 'The analysis failed unexpectedly.'}
          </div>
        )}
        {children}
        <LimitationsBlock items={analysis.extra_data?.limitations} />
      </div>
    </div>
  );
}
