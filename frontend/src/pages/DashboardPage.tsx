import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  LayoutList, ShieldAlert, FileText, ShieldCheck, ShieldX, HelpCircle, CheckCircle2,
} from 'lucide-react';
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid,
  PieChart, Pie, Cell, Legend,
} from 'recharts';
import api from '../services/api';
import type { DashboardStats } from '../types';
import { StatCard, Card, CardHeader, CardBody } from '../components/ui/Card';
import { LoadingState, ErrorState, PageHeader, EmptyState } from '../components/ui/states';
import { ResultBadge } from '../components/detection/shared';

const TYPE_LABELS: Record<string, string> = {
  image: 'Image',
  video: 'Video',
  text: 'Text',
  audio: 'Audio',
  fact_check: 'Fact Check',
};

const PIE_COLORS = ['#3b82f6', '#22c55e', '#ef4444', '#f59e0b', '#8b5cf6', '#64748b'];

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get('/analyses/dashboard')
      .then((r) => setStats(r.data))
      .catch(() => setError('Could not load dashboard statistics.'));
  }, []);

  if (error) return <ErrorState message={error} />;
  if (!stats) return <LoadingState label="Loading dashboard" />;

  const typeData = Object.entries(stats.type_breakdown).map(([k, v]) => ({
    name: TYPE_LABELS[k] || k,
    count: v,
  }));
  const resultData = Object.entries(stats.result_breakdown).map(([k, v]) => ({
    name: k.replace(/_/g, ' '),
    value: v,
  }));

  return (
    <div>
      <PageHeader
        title="Dashboard"
        description="Live summary of your detection activity across all five modules. All figures come directly from the analysis database."
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard label="Total Analyses" value={stats.total_analyses} icon={<LayoutList className="h-5 w-5" />} tone="info" />
        <StatCard label="Deepfake Detections" value={stats.deepfake_detections} icon={<ShieldAlert className="h-5 w-5" />} tone="danger" />
        <StatCard label="AI-Text Detections" value={stats.ai_text_detections} icon={<FileText className="h-5 w-5" />} tone="danger" />
        <StatCard label="Verified Claims" value={stats.supported_claims} icon={<CheckCircle2 className="h-5 w-5" />} tone="success" />
        <StatCard label="Contradicted Claims" value={stats.contradicted_claims} icon={<ShieldX className="h-5 w-5" />} tone="danger" />
        <StatCard label="Unverified Claims" value={stats.unverified_claims} icon={<HelpCircle className="h-5 w-5" />} tone="warning" />
        <StatCard label="Authentic Content" value={stats.real_detections} icon={<ShieldCheck className="h-5 w-5" />} tone="success" />
        <StatCard
          label="Video Analyses"
          value={typeData.find((t) => t.name === 'Video')?.count ?? 0}
          icon={<FileText className="h-5 w-5" />}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-6">
        <Card>
          <CardHeader title="Analyses by Module" description="Distribution across the five detection modules" />
          <CardBody>
            {typeData.length ? (
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={typeData} margin={{ top: 8, right: 8, bottom: 0, left: -20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#94a3b833" />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} stroke="#94a3b8" />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} stroke="#94a3b8" />
                  <Tooltip />
                  <Bar dataKey="count" fill="#3b82f6" radius={[4, 4, 0, 0]} maxBarSize={44} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <EmptyState title="No analyses yet" hint="Run your first detection to populate this chart." />
            )}
          </CardBody>
        </Card>

        <Card>
          <CardHeader title="Verdict Distribution" description="Aggregate outcome of completed analyses" />
          <CardBody>
            {resultData.length ? (
              <ResponsiveContainer width="100%" height={260}>
                <PieChart>
                  <Pie data={resultData} dataKey="value" nameKey="name" innerRadius={55} outerRadius={90} paddingAngle={3}>
                    {resultData.map((_, i) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <EmptyState title="No completed analyses yet" hint="Verdict distribution appears once analyses finish." />
            )}
          </CardBody>
        </Card>
      </div>

      <Card className="mt-6">
        <CardHeader
          title="Recent Activity"
          description="Your ten most recent analyses"
          actions={
            <Link to="/history" className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:text-blue-500">
              View all
            </Link>
          }
        />
        <CardBody className="p-0">
          {stats.recent_analyses.length ? (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-navy-800">
                    <th className="px-5 py-3 font-semibold">ID</th>
                    <th className="px-5 py-3 font-semibold">Module</th>
                    <th className="px-5 py-3 font-semibold">Input</th>
                    <th className="px-5 py-3 font-semibold">Verdict</th>
                    <th className="px-5 py-3 font-semibold">Confidence</th>
                    <th className="px-5 py-3 font-semibold">Date</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.recent_analyses.map((a) => (
                    <tr key={a.id} className="border-b last:border-0 border-slate-100 dark:border-navy-800/60 hover:bg-slate-50 dark:hover:bg-navy-900/50">
                      <td className="px-5 py-3">
                        <Link to={`/history/${a.id}`} className="text-blue-600 dark:text-blue-400 font-medium hover:underline">
                          #{a.id}
                        </Link>
                      </td>
                      <td className="px-5 py-3">{TYPE_LABELS[a.analysis_type] || a.analysis_type}</td>
                      <td className="px-5 py-3 max-w-[220px] truncate text-slate-500 dark:text-slate-400">
                        {a.file_name || a.input_text?.slice(0, 60) || '—'}
                      </td>
                      <td className="px-5 py-3"><ResultBadge result={a.result} /></td>
                      <td className="px-5 py-3 tabular-nums">
                        {a.confidence != null ? `${a.confidence.toFixed(1)}%` : '—'}
                      </td>
                      <td className="px-5 py-3 text-slate-500 dark:text-slate-400 whitespace-nowrap">
                        {new Date(a.created_at).toLocaleDateString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState
              title="No recent activity"
              hint="Analyses you run will appear here with verdicts and confidence."
              action={
                <Link to="/detect/image" className="btn-primary mt-2">
                  Start an analysis
                </Link>
              }
            />
          )}
        </CardBody>
      </Card>
    </div>
  );
}
