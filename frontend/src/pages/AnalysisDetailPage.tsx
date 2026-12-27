import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { FileDown, Trash2, Loader2 } from 'lucide-react';
import api, { apiErrorMessage } from '../services/api';
import type { Analysis, ReportRecord } from '../types';
import { PageHeader, LoadingState, ErrorState } from '../components/ui/states';
import { Card, CardHeader, CardBody } from '../components/ui/Card';
import { ResultBadge, ConfidenceMeter } from '../components/detection/shared';

const TYPE_LABELS: Record<string, string> = {
  image: 'Image Deepfake Detection',
  video: 'Video Deepfake Detection',
  text: 'AI-Generated Text Detection',
  audio: 'Audio Deepfake Detection',
  fact_check: 'Misinformation / Fact Verification',
};

export default function AnalysisDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [reports, setReports] = useState<ReportRecord[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const load = () => {
    api
      .get<Analysis>(`/analyses/${id}`)
      .then((r) => {
        setAnalysis(r.data);
        return api.get<ReportRecord[]>(`/analyses/${id}/reports`);
      })
      .then((r) => setReports(r.data))
      .catch(() => setError('Could not load this analysis.'));
  };

  useEffect(load, [id]);

  const genReport = async () => {
    setGenerating(true);
    try {
      const res = await api.post<ReportRecord>(`/analyses/${id}/report`);
      setReports((prev) => [res.data, ...prev]);
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setGenerating(false);
    }
  };

  const download = (r: ReportRecord) => {
    window.open(`/api/analyses/${id}/report/${r.id}/download`, '_blank');
  };

  const remove = async () => {
    setDeleting(true);
    try {
      await api.delete(`/analyses/${id}`);
      window.location.href = '/history';
    } catch (err) {
      setError(apiErrorMessage(err));
      setDeleting(false);
    }
  };

  if (error && !analysis) return <ErrorState message={error} />;
  if (!analysis) return <LoadingState label="Loading analysis" />;

  const meta = analysis.extra_data || {};

  return (
    <div>
      <PageHeader
        title={`Analysis #${analysis.id}`}
        description={`${TYPE_LABELS[analysis.analysis_type] || analysis.analysis_type} · ${new Date(analysis.created_at).toLocaleString()}`}
        actions={
          <div className="flex gap-2">
            <button className="btn-primary" onClick={genReport} disabled={generating || analysis.status !== 'completed'}>
              {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileDown className="h-4 w-4" />}
              {generating ? 'Generating…' : 'Generate PDF Report'}
            </button>
            <button className="btn-secondary !text-red-600 hover:!bg-red-50 dark:!text-red-400" onClick={remove} disabled={deleting}>
              <Trash2 className="h-4 w-4" />
              Delete
            </button>
          </div>
        }
      />

      {error && <div className="mb-4"><ErrorState message={error} /></div>}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <CardHeader title="Result" description={`Status: ${analysis.status}`} actions={<ResultBadge result={analysis.result} />} />
          <CardBody className="space-y-5">
            <ConfidenceMeter value={analysis.confidence} />
            {analysis.input_text && (
              <div>
                <p className="label">Submitted {analysis.analysis_type === 'fact_check' ? 'Claim' : 'Text'}</p>
                <p className="text-sm rounded-lg border border-slate-200 dark:border-navy-800 bg-slate-50 dark:bg-navy-900/60 p-3 leading-relaxed">
                  {analysis.input_text}
                </p>
              </div>
            )}
            {analysis.file_name && (
              <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs">
                <span className="text-slate-500">File name</span><span className="font-medium">{analysis.file_name}</span>
                <span className="text-slate-500">File type</span><span className="font-medium">{analysis.file_type}</span>
                <span className="text-slate-500">File size</span>
                <span className="font-medium">{((analysis.file_size || 0) / 1024 / 1024).toFixed(2)} MB</span>
              </div>
            )}
            <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs">
              <span className="text-slate-500">Model</span>
              <span className="font-medium truncate">{analysis.model_used || '—'}</span>
              <span className="text-slate-500">Processing time</span>
              <span className="font-medium">{analysis.processing_time ?? '—'} s</span>
            </div>
            {meta.ai_probability != null && (
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-lg border border-slate-200 dark:border-navy-800 p-3">
                  <div className="text-slate-500">AI likelihood</div>
                  <div className="text-lg font-semibold">{meta.ai_probability}%</div>
                </div>
                <div className="rounded-lg border border-slate-200 dark:border-navy-800 p-3">
                  <div className="text-slate-500">Human likelihood</div>
                  <div className="text-lg font-semibold">{meta.human_probability}%</div>
                </div>
              </div>
            )}
            {meta.frames_analysed != null && (
              <div className="text-xs text-slate-500 dark:text-slate-400">
                {meta.frames_analysed} frames analysed · {meta.fake_frame_ratio}% fake · {meta.frames_real} REAL / {meta.frames_fake} FAKE
              </div>
            )}
            {meta.audio_metadata && (
              <div className="text-xs text-slate-500 dark:text-slate-400">
                Audio: {meta.audio_metadata.duration_seconds}s · {meta.audio_metadata.sample_rate} Hz · {meta.audio_metadata.channels} ch
              </div>
            )}
            {meta.explanation && (
              <p className="text-sm rounded-lg border border-slate-200 dark:border-navy-800 bg-slate-50 dark:bg-navy-900/60 p-3">
                {meta.explanation}
              </p>
            )}
          </CardBody>
        </Card>

        <div className="space-y-6">
          {analysis.evidence.length > 0 && (
            <Card>
              <CardHeader title="Evidence" description={`${analysis.evidence.length} retrieved sources`} />
              <CardBody className="space-y-3">
                {analysis.evidence.map((ev, i) => (
                  <div key={ev.id ?? i} className="text-xs">
                    <a href={ev.url || '#'} target="_blank" rel="noreferrer noopener"
                       className="font-medium text-blue-600 dark:text-blue-400 hover:underline">
                      {ev.title || ev.url}
                    </a>
                    <div className="text-slate-500">
                      {ev.source} · stance: {ev.stance} · similarity: {ev.similarity_score != null ? ev.similarity_score.toFixed(2) : '—'}
                    </div>
                  </div>
                ))}
              </CardBody>
            </Card>
          )}

          <Card>
            <CardHeader title="Reports" description="Generated PDF documents" />
            <CardBody className="space-y-2">
              {reports.length ? (
                reports.map((r) => (
                  <button
                    key={r.id}
                    onClick={() => download(r)}
                    className="w-full flex items-center justify-between gap-3 rounded-lg border border-slate-200 dark:border-navy-800 px-3.5 py-2.5 text-left hover:bg-slate-50 dark:hover:bg-navy-900/60"
                  >
                    <span className="text-xs font-medium truncate">{r.file_name}</span>
                    <FileDown className="h-4 w-4 text-blue-600 shrink-0" />
                  </button>
                ))
              ) : (
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  No reports generated yet for this analysis.
                </p>
              )}
              <Link to="/reports" className="block text-xs font-semibold text-blue-600 dark:text-blue-400 hover:text-blue-500 mt-1">
                View all reports
              </Link>
            </CardBody>
          </Card>
        </div>
      </div>
    </div>
  );
}
