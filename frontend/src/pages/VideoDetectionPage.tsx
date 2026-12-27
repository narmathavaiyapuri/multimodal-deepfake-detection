import { useState } from 'react';
import { Film } from 'lucide-react';
import api, { apiErrorMessage } from '../services/api';
import type { Analysis } from '../types';
import { PageHeader } from '../components/ui/states';
import { Card, CardHeader, CardBody } from '../components/ui/Card';
import { FileDropzone, AnalysisResultCard, ConfidenceMeter, ResultBadge } from '../components/detection/shared';

export default function VideoDetectionPage() {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Analysis | null>(null);

  const clear = () => {
    setFile(null);
    setResult(null);
  };

  const run = async () => {
    if (!file) return;
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const form = new FormData();
      form.append('file', file);
      const res = await api.post<Analysis>('/detect/video', form);
      setResult(res.data);
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const frames = (result?.extra_data?.frame_results as any[] | undefined) || [];
  const meta = result?.extra_data?.video_metadata as Record<string, any> | undefined;

  return (
    <div>
      <PageHeader
        title="Video Deepfake Detection"
        description="Upload a video (MP4, AVI, MOV, MKV, WEBM up to 200 MB). Frames are extracted with OpenCV, optionally face-detected, and each sampled frame is classified by the image deepfake model. The aggregate verdict is a majority vote across frames."
      />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader title="Upload Video" description="MP4 and other common formats" />
          <CardBody className="space-y-5">
            <FileDropzone
              accept=".mp4,.avi,.mov,.mkv,.webm,.flv"
              maxSizeMb={200}
              hint="Longer videos take proportionally more time — up to 16 frames are sampled."
              file={file}
              onFile={(f) => { setFile(f); setResult(null); setError(null); }}
              onClear={clear}
            />
            {error && <p className="text-xs font-medium text-red-600 dark:text-red-400">{error}</p>}
            <button onClick={run} disabled={!file || busy} className="btn-primary w-full">
              <Film className="h-4 w-4" />
              {busy ? 'Extracting frames and analysing…' : 'Analyse Video'}
            </button>
            {busy && (
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Frames are being extracted and classified on CPU. Keep this tab open.
              </p>
            )}
          </CardBody>
        </Card>

        <div className="space-y-6">
          {result && (
            <AnalysisResultCard analysis={result}>
              <ConfidenceMeter value={result.confidence} label="Average frame confidence" />
              {result.extra_data?.fake_frame_ratio != null && (
                <div className="grid grid-cols-2 gap-3 text-xs">
                  <div className="rounded-lg bg-slate-50 dark:bg-navy-900/60 border border-slate-200 dark:border-navy-800 p-3">
                    <div className="text-slate-500 dark:text-slate-400">Frames analysed</div>
                    <div className="text-lg font-semibold text-slate-900 dark:text-white">
                      {result.extra_data.frames_analysed}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 dark:bg-navy-900/60 border border-slate-200 dark:border-navy-800 p-3">
                    <div className="text-slate-500 dark:text-slate-400">Fake frame ratio</div>
                    <div className="text-lg font-semibold text-slate-900 dark:text-white">
                      {result.extra_data.fake_frame_ratio}%
                    </div>
                  </div>
                </div>
              )}
              {meta && (
                <div className="text-xs text-slate-500 dark:text-slate-400 space-y-0.5">
                  <p>Resolution: {meta.resolution} · {meta.fps} fps · {meta.duration_seconds}s · {meta.total_frames} frames</p>
                </div>
              )}
              {frames.length > 0 && (
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">Per-frame results</p>
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="text-left text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-navy-800">
                          <th className="py-2 pr-4 font-semibold">Frame</th>
                          <th className="py-2 pr-4 font-semibold">Verdict</th>
                          <th className="py-2 font-semibold">Confidence</th>
                        </tr>
                      </thead>
                      <tbody>
                        {frames.map((f, i) => (
                          <tr key={i} className="border-b last:border-0 border-slate-100 dark:border-navy-800/60">
                            <td className="py-2 pr-4 font-mono">{f.frame_index}</td>
                            <td className="py-2 pr-4"><ResultBadge result={f.result} /></td>
                            <td className="py-2 tabular-nums">
                              {f.confidence != null ? `${f.confidence.toFixed(1)}%` : '—'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </AnalysisResultCard>
          )}
          {!result && !busy && (
            <Card>
              <CardBody>
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  Video analysis reports per-frame verdicts, an aggregate REAL/FAKE decision, and face-detection
                  coverage. Limitations around frame sampling and missed localised manipulation are always shown.
                </p>
              </CardBody>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
