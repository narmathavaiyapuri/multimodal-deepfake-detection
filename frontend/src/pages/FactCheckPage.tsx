import { useState } from 'react';
import { ShieldCheck, ExternalLink } from 'lucide-react';
import clsx from 'clsx';
import api, { apiErrorMessage } from '../services/api';
import type { Analysis } from '../types';
import { PageHeader } from '../components/ui/states';
import { Card, CardHeader, CardBody } from '../components/ui/Card';
import { AnalysisResultCard, ResultBadge } from '../components/detection/shared';

export default function FactCheckPage() {
  const [claim, setClaim] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Analysis | null>(null);

  const run = async () => {
    if (!claim.trim()) return;
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const res = await api.post<Analysis>('/detect/fact-check', { claim });
      setResult(res.data);
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Misinformation &amp; Fact Verification"
        description="Submit a claim. The system retrieves public evidence via free search, ranks it by semantic similarity, and classifies each item's stance with an NLI model. Verdicts are SUPPORTED, CONTRADICTED, or UNVERIFIED — similarity never counts as proof of truth."
      />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader title="Submit Claim" description="A complete, self-contained statement works best" />
          <CardBody className="space-y-5">
            <div>
              <label className="label">Claim</label>
              <textarea
                className="input min-h-[140px]"
                placeholder="e.g. Drinking lemon juice cures COVID-19."
                value={claim}
                onChange={(e) => setClaim(e.target.value)}
              />
            </div>
            {error && <p className="text-xs font-medium text-red-600 dark:text-red-400">{error}</p>}
            <button onClick={run} disabled={busy || !claim.trim()} className="btn-primary w-full">
              <ShieldCheck className="h-4 w-4" />
              {busy ? 'Retrieving evidence…' : 'Verify Claim'}
            </button>
            {busy && (
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Live web retrieval and NLI inference can take up to a minute.
              </p>
            )}
          </CardBody>
        </Card>

        <div className="space-y-6">
          {result && (
            <AnalysisResultCard analysis={result}>
              {result.extra_data?.explanation && (
                <p className="text-sm text-slate-700 dark:text-slate-300 leading-relaxed">
                  {result.extra_data.explanation}
                </p>
              )}
              {result.evidence.length > 0 && (
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
                    Evidence ({result.evidence.length})
                  </p>
                  <ul className="space-y-3">
                    {result.evidence.map((ev, i) => (
                      <li
                        key={ev.id ?? i}
                        className="rounded-lg border border-slate-200 dark:border-navy-800 bg-slate-50 dark:bg-navy-900/60 p-3.5"
                      >
                        <div className="flex items-start justify-between gap-3">
                          <div className="min-w-0">
                            {ev.url ? (
                              <a
                                href={ev.url}
                                target="_blank"
                                rel="noreferrer noopener"
                                className="text-sm font-medium text-blue-600 dark:text-blue-400 hover:underline inline-flex items-center gap-1.5"
                              >
                                <span className="truncate">{ev.title || ev.url}</span>
                                <ExternalLink className="h-3.5 w-3.5 shrink-0" />
                              </a>
                            ) : (
                              <span className="text-sm font-medium">{ev.title}</span>
                            )}
                            <div className="mt-0.5 text-[11px] text-slate-500 dark:text-slate-400">
                              {ev.source}
                              {ev.similarity_score != null && ` · similarity ${(ev.similarity_score * 100).toFixed(0)}%`}
                            </div>
                          </div>
                          <span
                            className={clsx(
                              'shrink-0 rounded px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide',
                              ev.stance === 'supports'
                                ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300'
                                : ev.stance === 'contradicts'
                                ? 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300'
                                : 'bg-slate-200 text-slate-600 dark:bg-navy-800 dark:text-slate-300'
                            )}
                          >
                            {ev.stance || 'neutral'}
                          </span>
                        </div>
                        {ev.snippet && (
                          <p className="mt-2 text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                            {ev.snippet}
                          </p>
                        )}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Similarity scores measure textual relatedness between the claim and retrieved sources —
                they are not evidence of factual accuracy.
              </p>
            </AnalysisResultCard>
          )}
          {!result && !busy && (
            <Card>
              <CardBody>
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  If internet retrieval fails, the claim is marked UNVERIFIED rather than guessed.
                  No sources, links, or evidence are ever fabricated by the system.
                </p>
              </CardBody>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
