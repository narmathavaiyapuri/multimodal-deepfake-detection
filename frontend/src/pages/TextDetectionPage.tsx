import { useState } from 'react';
import { ScanText } from 'lucide-react';
import api, { apiErrorMessage } from '../services/api';
import type { Analysis } from '../types';
import { PageHeader } from '../components/ui/states';
import { Card, CardHeader, CardBody } from '../components/ui/Card';
import { AnalysisResultCard, ConfidenceMeter, FileDropzone } from '../components/detection/shared';

export default function TextDetectionPage() {
  const [text, setText] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Analysis | null>(null);

  const run = async () => {
    if (!text.trim() && !file) return;
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      let res;
      if (file) {
        const form = new FormData();
        form.append('file', file);
        res = await api.post<Analysis>('/detect/text', form);
      } else {
        const form = new FormData();
        form.append('text', text);
        res = await api.post<Analysis>('/detect/text', form);
      }
      setResult(res.data);
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const words = text.trim() ? text.trim().split(/\s+/).length : 0;

  return (
    <div>
      <PageHeader
        title="AI-Generated Text Detection"
        description="Paste text or upload a TXT/MD file. A RoBERTa detector estimates the likelihood that the content is machine-generated. Short inputs are flagged as insufficient rather than given a misleading verdict."
      />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader title="Provide Text" description="Paste content or attach a text file" />
          <CardBody className="space-y-5">
            <div>
              <label className="label">Pasted text ({words} words)</label>
              <textarea
                className="input min-h-[180px] font-normal"
                placeholder="Paste the article, message, or document text here…"
                value={text}
                onChange={(e) => { setText(e.target.value); setFile(null); }}
                disabled={!!file}
              />
            </div>
            <div className="text-center text-xs text-slate-400">or</div>
            <FileDropzone
              accept=".txt,.md"
              maxSizeMb={5}
              hint="Plain-text files (.txt, .md) only"
              file={file}
              onFile={(f) => { setFile(f); setText(''); }}
              onClear={() => setFile(null)}
            />
            {error && <p className="text-xs font-medium text-red-600 dark:text-red-400">{error}</p>}
            <button onClick={run} disabled={busy || (!text.trim() && !file)} className="btn-primary w-full">
              <ScanText className="h-4 w-4" />
              {busy ? 'Analysing text…' : 'Analyse Text'}
            </button>
            {words > 0 && words < 20 && (
              <p className="text-xs text-amber-600 dark:text-amber-400">
                {words} words detected. At least 20 words are recommended for a meaningful result.
              </p>
            )}
          </CardBody>
        </Card>

        <div className="space-y-6">
          {result && (
            <AnalysisResultCard analysis={result}>
              {result.extra_data?.ai_probability != null ? (
                <div className="space-y-4">
                  <ConfidenceMeter value={result.extra_data.ai_probability} label="AI-generated likelihood" />
                  <ConfidenceMeter value={result.extra_data.human_probability} label="Human-written likelihood" />
                </div>
              ) : (
                <ConfidenceMeter value={result.confidence} />
              )}
              {result.extra_data?.word_count != null && (
                <div className="text-xs text-slate-500 dark:text-slate-400">
                  {result.extra_data.word_count} words · {result.extra_data.char_count} characters submitted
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
                  The detector is trained primarily on GPT-2 output, so results on text from newer
                  language models should be treated as indicative only. The limitations block under each
                  result states this explicitly.
                </p>
              </CardBody>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
