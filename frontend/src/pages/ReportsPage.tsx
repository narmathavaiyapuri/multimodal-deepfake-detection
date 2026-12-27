import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { FileDown } from 'lucide-react';
import api from '../services/api';
import type { AnalysisListResponse, ReportRecord } from '../types';
import { PageHeader, LoadingState, EmptyState, ErrorState } from '../components/ui/states';
import { Card, CardHeader, CardBody } from '../components/ui/Card';

interface ReportRow {
  analysisId: number;
  analysisType: string;
  report: ReportRecord;
}

const TYPE_LABELS: Record<string, string> = {
  image: 'Image', video: 'Video', text: 'Text', audio: 'Audio', fact_check: 'Fact Check',
};

export default function ReportsPage() {
  const [rows, setRows] = useState<ReportRow[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<AnalysisListResponse>('/analyses', { params: { page: 1, size: 100 } })
      .then(async (res) => {
        const out: ReportRow[] = [];
        await Promise.all(
          res.data.items.map(async (a) => {
            const rr = await api.get<ReportRecord[]>(`/analyses/${a.id}/reports`).catch(() => null);
            rr?.data.forEach((r) => out.push({ analysisId: a.id, analysisType: a.analysis_type, report: r }));
          })
        );
        out.sort((x, y) => +new Date(y.report.created_at) - +new Date(x.report.created_at));
        setRows(out);
      })
      .catch(() => setError('Could not load reports.'));
  }, []);

  const download = (row: ReportRow) => {
    window.open(`/api/analyses/${row.analysisId}/report/${row.report.id}/download`, '_blank');
  };

  if (error) return <ErrorState message={error} />;
  if (!rows) return <LoadingState label="Loading reports" />;

  return (
    <div>
      <PageHeader
        title="Reports"
        description="PDF reports generated for your completed analyses. Generate new reports from an analysis detail page."
      />
      <Card>
        <CardHeader title="Generated Reports" description={`${rows.length} report file(s)`} />
        <CardBody className="p-0">
          {rows.length ? (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-navy-800">
                    <th className="px-5 py-3 font-semibold">Report File</th>
                    <th className="px-5 py-3 font-semibold">Module</th>
                    <th className="px-5 py-3 font-semibold">Analysis</th>
                    <th className="px-5 py-3 font-semibold">Generated</th>
                    <th className="px-5 py-3 font-semibold"></th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row, i) => (
                    <tr key={row.report.id ?? i} className="border-b last:border-0 border-slate-100 dark:border-navy-800/60">
                      <td className="px-5 py-3 font-mono text-xs">{row.report.file_name}</td>
                      <td className="px-5 py-3">{TYPE_LABELS[row.analysisType] || row.analysisType}</td>
                      <td className="px-5 py-3">
                        <Link to={`/history/${row.analysisId}`} className="text-blue-600 dark:text-blue-400 hover:underline">
                          #{row.analysisId}
                        </Link>
                      </td>
                      <td className="px-5 py-3 text-slate-500 dark:text-slate-400 whitespace-nowrap">
                        {new Date(row.report.created_at).toLocaleString()}
                      </td>
                      <td className="px-5 py-3">
                        <button onClick={() => download(row)} className="btn-secondary !py-1.5 !px-3">
                          <FileDown className="h-4 w-4" />
                          Download
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState
              title="No reports generated yet"
              hint="Open any completed analysis and click Generate PDF Report."
              action={<Link to="/history" className="btn-primary mt-2">Go to history</Link>}
            />
          )}
        </CardBody>
      </Card>
    </div>
  );
}
