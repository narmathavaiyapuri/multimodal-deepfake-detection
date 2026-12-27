import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ScanSearch } from 'lucide-react';
import api, { apiErrorMessage } from '../services/api';
import type { Analysis } from '../types';
import { PageHeader } from '../components/ui/states';
import { Card, CardHeader, CardBody } from '../components/ui/Card';
import {
  FileDropzone, AnalysisResultCard, ConfidenceMeter,
} from '../components/detection/shared';

export default function ImageDetectionPage() {
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Analysis | null>(null);

  const pickFile = (f: File) => {
    setFile(f);
    setResult(null);
    setError(null);
    setPreviewUrl(URL.createObjectURL(f));
  };

  const clear = () => {
    setFile(null);
    setPreviewUrl(null);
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
      const res = await api.post<Analysis>('/detect/image', form);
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
        title="Image Deepfake Detection"
        description="Upload a JPG, JPEG, or PNG image. A ViT-based model trained on the CIFAKE dataset classifies the image as REAL or FAKE with a confidence score."
      />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader title="Upload Image" description="JPG, JPEG, PNG up to 50 MB" />
          <CardBody className="space-y-5">
            <FileDropzone
              accept=".jpg,.jpeg,.png,.webp"
              maxSizeMb={50}
              hint="Photographic images only. Screenshots of AI art are supported."
              file={file}
              onFile={pickFile}
              onClear={clear}
            />
            {previewUrl && (
              <div className="rounded-xl overflow-hidden border border-slate-200 dark:border-navy-800 bg-slate-100 dark:bg-navy-900">
                <img src={previewUrl} alt="Uploaded preview" className="w-full max-h-80 object-contain" />
              </div>
            )}
            {error && <p className="text-xs font-medium text-red-600 dark:text-red-400">{error}</p>}
            <button onClick={run} disabled={!file || busy} className="btn-primary w-full">
              <ScanSearch className="h-4 w-4" />
              {busy ? 'Analysing image…' : 'Analyse Image'}
            </button>
            {busy && (
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Model inference runs locally on CPU; first analysis may take longer while weights load.
              </p>
            )}
          </CardBody>
        </Card>

        <div className="space-y-6">
          {result && (
            <AnalysisResultCard analysis={result}>
              <ConfidenceMeter value={result.confidence} />
              {result.extra_data?.image_size && (
                <div className="text-xs text-slate-500 dark:text-slate-400">
                  Image dimensions: {result.extra_data.image_size}
                </div>
              )}
              {result.extra_data?.all_scores && (
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">Model Scores</p>
                  <div className="space-y-1.5">
                    {Object.entries(result.extra_data.all_scores as Record<string, number>).map(([label, score]) => (
                      <div key={label} className="flex justify-between text-xs">
                        <span className="text-slate-600 dark:text-slate-300">{label}</span>
                        <span className="font-medium tabular-nums">{score}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Explainability heatmaps are not generated because the selected model does not expose
                attention or gradient visualisations. No synthetic heatmap is shown.
              </p>
            </AnalysisResultCard>
          )}
          {!result && !busy && (
            <Card>
              <CardBody>
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  Results will appear here after analysis. Each analysis is stored in your{' '}
                  <Link to="/history" className="text-blue-600 dark:text-blue-400 font-medium hover:underline">
                    history
                  </Link>{' '}
                  and can be exported as a PDF report.
                </p>
              </CardBody>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
