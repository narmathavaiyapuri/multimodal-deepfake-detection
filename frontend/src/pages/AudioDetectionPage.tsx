import { useState } from 'react';
import { AudioLines } from 'lucide-react';
import api, { apiErrorMessage } from '../services/api';
import type { Analysis } from '../types';
import { PageHeader } from '../components/ui/states';
import { Card, CardHeader, CardBody } from '../components/ui/Card';
import { FileDropzone, AnalysisResultCard, ConfidenceMeter } from '../components/detection/shared';

export default function AudioDetectionPage() {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Analysis | null>(null);

  const run = async () => {
    if (!file) return;
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const form = new FormData();
      form.append('file', file);
      const res = await api.post<Analysis>('/detect/audio', form);
      setResult(res.data);
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const meta = result?.extra_data?.audio_metadata as Record<string, any> | undefined;
  const features = result?.extra_data?.audio_features as Record<string, any> | undefined;

  return (
    <div>
      <PageHeader
        title="Audio Deepfake Detection"
        description="Upload WAV, MP3, FLAC, OGG, or M4A audio. Librosa extracts signal metadata and a pretrained audio model classifies the clip as REAL or FAKE. If the neural model cannot load, the analysis reports UNAVAILABLE with extracted features only — never a fabricated verdict."
      />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader title="Upload Audio" description="Up to 50 MB per file" />
          <CardBody className="space-y-5">
            <FileDropzone
              accept=".wav,.mp3,.flac,.ogg,.m4a"
              maxSizeMb={50}
              hint="Speech clips give the most reliable results."
              file={file}
              onFile={(f) => { setFile(f); setResult(null); setError(null); }}
              onClear={() => { setFile(null); setResult(null); }}
            />
            {error && <p className="text-xs font-medium text-red-600 dark:text-red-400">{error}</p>}
            <button onClick={run} disabled={!file || busy} className="btn-primary w-full">
              <AudioLines className="h-4 w-4" />
              {busy ? 'Analysing audio…' : 'Analyse Audio'}
            </button>
          </CardBody>
        </Card>

        <div className="space-y-6">
          {result && (
            <AnalysisResultCard analysis={result}>
              <ConfidenceMeter value={result.confidence} />
              {meta && (
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">Audio Metadata</p>
                  <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs">
                    <span className="text-slate-500 dark:text-slate-400">Duration</span>
                    <span className="font-medium">{meta.duration_seconds ?? '—'} s</span>
                    <span className="text-slate-500 dark:text-slate-400">Sample rate</span>
                    <span className="font-medium">{meta.sample_rate ?? '—'} Hz</span>
                    <span className="text-slate-500 dark:text-slate-400">Channels</span>
                    <span className="font-medium">{meta.channels ?? '—'}</span>
                    <span className="text-slate-500 dark:text-slate-400">Format</span>
                    <span className="font-medium">{meta.format ?? meta.file_name?.split('.').pop() ?? '—'}</span>
                  </div>
                </div>
              )}
              {features && (
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">Extracted Features</p>
                  <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs">
                    {Object.entries(features).map(([k, v]) => (
                      <span key={k} className="col-span-2 flex justify-between gap-3">
                        <span className="text-slate-500 dark:text-slate-400">{k.replace(/_/g, ' ')}</span>
                        <span className="font-medium tabular-nums">{String(v)}</span>
                      </span>
                    ))}
                  </div>
                </div>
              )}
              {result.extra_data?.warning && (
                <div className="rounded-lg border border-amber-200 dark:border-amber-900/50 bg-amber-50 dark:bg-amber-900/20 p-3 text-xs text-amber-700 dark:text-amber-300">
                  {result.extra_data.warning}
                </div>
              )}
            </AnalysisResultCard>
          )}
          {!result && !busy && (
            <Card>
              <CardBody>
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  Results include classification, confidence, and full audio metadata. Compression
                  artefacts and background noise reduce reliability; see the limitations block on each result.
                </p>
              </CardBody>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
