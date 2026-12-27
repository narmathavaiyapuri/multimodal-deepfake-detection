import { FormEvent, useEffect, useState } from 'react';
import { Save } from 'lucide-react';
import api, { apiErrorMessage } from '../services/api';
import { useAuth } from '../store/auth';
import type { ModelStatusEntry } from '../types';
import { PageHeader } from '../components/ui/states';
import { Card, CardHeader, CardBody, StatCard } from '../components/ui/Card';
import { LoadingState } from '../components/ui/states';
import { Activity, ShieldCheck, Building2, CalendarDays } from 'lucide-react';

export default function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [organization, setOrganization] = useState(user?.organization || '');
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [stats, setStats] = useState<{ total: number } | null>(null);
  const [models, setModels] = useState<Record<string, ModelStatusEntry> | null>(null);

  useEffect(() => {
    api.get('/analyses/dashboard').then((r) => setStats({ total: r.data.total_analyses })).catch(() => {});
    api.get('/models/status').then((r) => setModels(r.data)).catch(() => {});
  }, []);

  if (!user) return <LoadingState />;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSaved(false);
    try {
      await api.put('/auth/me', { full_name: fullName, organization });
      await refreshUser();
      setSaved(true);
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  };

  return (
    <div>
      <PageHeader title="Profile" description="Your account details and platform activity." />
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <Card>
            <CardHeader title="Personal Information" />
            <CardBody>
              <form onSubmit={submit} className="space-y-4 max-w-md">
                <div>
                  <label className="label">Full name</label>
                  <input className="input" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
                </div>
                <div>
                  <label className="label">Organization</label>
                  <input className="input" value={organization} onChange={(e) => setOrganization(e.target.value)} />
                </div>
                {error && <p className="text-xs font-medium text-red-600 dark:text-red-400">{error}</p>}
                {saved && <p className="text-xs font-medium text-emerald-600 dark:text-emerald-400">Profile saved.</p>}
                <button className="btn-primary" type="submit">
                  <Save className="h-4 w-4" /> Save changes
                </button>
              </form>
            </CardBody>
          </Card>

          <Card>
            <CardHeader title="Model Availability" description="Runtime status of detection models on this server" />
            <CardBody className="space-y-2">
              {!models && <p className="text-xs text-slate-500">Loading…</p>}
              {models &&
                Object.entries(models).map(([key, m]) => (
                  <div key={key} className="flex items-center justify-between gap-4 rounded-lg border border-slate-200 dark:border-navy-800 px-3.5 py-2.5">
                    <div className="min-w-0">
                      <div className="text-xs font-semibold text-slate-800 dark:text-slate-200">{m.model_id}</div>
                      <div className="text-[11px] text-slate-500 dark:text-slate-400 truncate">{m.description}</div>
                      {m.error && <div className="text-[11px] text-red-500 truncate">Error: {m.error}</div>}
                    </div>
                    <span
                      className={
                        'shrink-0 rounded px-2 py-0.5 text-[10px] font-bold uppercase ' +
                        (m.loaded
                          ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300'
                          : 'bg-slate-200 text-slate-600 dark:bg-navy-800 dark:text-slate-300')
                      }
                    >
                      {m.loaded ? 'loaded' : 'not loaded'}
                    </span>
                  </div>
                ))}
            </CardBody>
          </Card>
        </div>

        <div className="space-y-4">
          <StatCard label="Total Analyses" value={stats?.total ?? '—'} icon={<Activity className="h-5 w-5" />} tone="info" />
          <StatCard label="Role" value={user.is_admin ? 'Administrator' : 'Analyst'} icon={<ShieldCheck className="h-5 w-5" />} tone="success" />
          <Card>
            <CardBody className="space-y-3 text-xs text-slate-500 dark:text-slate-400">
              <div className="flex items-center gap-2"><Building2 className="h-4 w-4" /> {user.email}</div>
              <div className="flex items-center gap-2">
                <CalendarDays className="h-4 w-4" /> Member since {new Date(user.created_at).toLocaleDateString()}
              </div>
            </CardBody>
          </Card>
        </div>
      </div>
    </div>
  );
}
