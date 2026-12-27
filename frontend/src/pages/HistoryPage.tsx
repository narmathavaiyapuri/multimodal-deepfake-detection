import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import api from '../services/api';
import type { AnalysisListResponse, Analysis } from '../types';
import { PageHeader, LoadingState, EmptyState, ErrorState } from '../components/ui/states';
import { Card, CardBody } from '../components/ui/Card';
import { ResultBadge } from '../components/detection/shared';

const TYPE_LABELS: Record<string, string> = {
  image: 'Image', video: 'Video', text: 'Text', audio: 'Audio', fact_check: 'Fact Check',
};
const PAGE_SIZE = 15;

export default function HistoryPage() {
  const [data, setData] = useState<AnalysisListResponse | null>(null);
  const [page, setPage] = useState(1);
  const [typeFilter, setTypeFilter] = useState('');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setData(null);
    const params: Record<string, any> = { page, size: PAGE_SIZE };
    if (typeFilter) params.analysis_type = typeFilter;
    api
      .get<AnalysisListResponse>('/analyses', { params })
      .then((r) => setData(r.data))
      .catch(() => setError('Could not load analysis history.'));
  }, [page, typeFilter]);

  if (error) return <ErrorState message={error} />;
  if (!data) return <LoadingState label="Loading history" />;

  const rows: Analysis[] = data.items;

  return (
    <div>
      <PageHeader
        title="Analysis History"
        description="Every analysis you have run, across all modules, with verdicts and confidence."
        actions={
          <select
            className="input w-auto"
            value={typeFilter}
            onChange={(e) => { setTypeFilter(e.target.value); setPage(1); }}
          >
            <option value="">All modules</option>
            <option value="image">Image</option>
            <option value="video">Video</option>
            <option value="text">Text</option>
            <option value="audio">Audio</option>
            <option value="fact_check">Fact Check</option>
          </select>
        }
      />
      <Card>
        <CardBody className="p-0">
          {rows.length ? (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-navy-800">
                    <th className="px-5 py-3 font-semibold">ID</th>
                    <th className="px-5 py-3 font-semibold">Module</th>
                    <th className="px-5 py-3 font-semibold">Input</th>
                    <th className="px-5 py-3 font-semibold">Status</th>
                    <th className="px-5 py-3 font-semibold">Verdict</th>
                    <th className="px-5 py-3 font-semibold">Confidence</th>
                    <th className="px-5 py-3 font-semibold">Date</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((a) => (
                    <tr key={a.id} className="border-b last:border-0 border-slate-100 dark:border-navy-800/60 hover:bg-slate-50 dark:hover:bg-navy-900/50">
                      <td className="px-5 py-3">
                        <Link to={`/history/${a.id}`} className="text-blue-600 dark:text-blue-400 font-medium hover:underline">
                          #{a.id}
                        </Link>
                      </td>
                      <td className="px-5 py-3">{TYPE_LABELS[a.analysis_type] || a.analysis_type}</td>
                      <td className="px-5 py-3 max-w-[240px] truncate text-slate-500 dark:text-slate-400">
                        {a.file_name || a.input_text?.slice(0, 60) || '—'}
                      </td>
                      <td className="px-5 py-3 text-xs text-slate-500 dark:text-slate-400">{a.status}</td>
                      <td className="px-5 py-3"><ResultBadge result={a.result} /></td>
                      <td className="px-5 py-3 tabular-nums">
                        {a.confidence != null ? `${a.confidence.toFixed(1)}%` : '—'}
                      </td>
                      <td className="px-5 py-3 text-slate-500 dark:text-slate-400 whitespace-nowrap">
                        {new Date(a.created_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState
              title="No analyses found"
              hint="Run a detection module and results will be recorded here."
              action={<Link to="/detect/image" className="btn-primary mt-2">Start an analysis</Link>}
            />
          )}
        </CardBody>
        {data.total > PAGE_SIZE && (
          <div className="flex items-center justify-between px-5 py-3 border-t border-slate-200 dark:border-navy-800 text-xs text-slate-500">
            <span>
              Page {data.page} of {data.pages} · {data.total} total
            </span>
            <div className="flex gap-2">
              <button className="btn-secondary !py-1.5 !px-3" disabled={page <= 1} onClick={() => setPage(page - 1)}>
                <ChevronLeft className="h-4 w-4" />
              </button>
              <button className="btn-secondary !py-1.5 !px-3" disabled={page >= data.pages} onClick={() => setPage(page + 1)}>
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
