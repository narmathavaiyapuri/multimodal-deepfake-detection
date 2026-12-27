import { useEffect, useState } from 'react';
import { Users, BarChart3, ShieldAlert } from 'lucide-react';
import api from '../services/api';
import type { User } from '../types';
import { PageHeader, LoadingState, ErrorState } from '../components/ui/states';
import { Card, CardHeader, CardBody, StatCard } from '../components/ui/Card';
import { ResultBadge } from '../components/detection/shared';

export default function AdminPage() {
  const [users, setUsers] = useState<User[] | null>(null);
  const [stats, setStats] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    Promise.all([api.get<User[]>('/admin/users'), api.get('/admin/stats')])
      .then(([u, s]) => {
        setUsers(u.data);
        setStats(s.data);
      })
      .catch(() => setError('Could not load admin data.'));
  };

  useEffect(load, []);

  const toggleActive = async (u: User) => {
    await api.patch(`/admin/users/${u.id}/toggle-active`).catch(() => {});
    load();
  };
  const toggleAdmin = async (u: User) => {
    await api.patch(`/admin/users/${u.id}/toggle-admin`).catch(() => {});
    load();
  };

  if (error) return <ErrorState message={error} />;
  if (!users || !stats) return <LoadingState label="Loading admin console" />;

  return (
    <div>
      <PageHeader
        title="Admin Console"
        description="Platform-wide user management and aggregate detection statistics."
      />
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
        <StatCard label="Registered Users" value={stats.total_users} icon={<Users className="h-5 w-5" />} tone="info" />
        <StatCard label="Total Analyses" value={stats.total_analyses} icon={<BarChart3 className="h-5 w-5" />} />
        <StatCard
          label="Deepfake Verdicts"
          value={(stats.analyses_by_result?.FAKE || 0) + (stats.analyses_by_result?.AI_GENERATED || 0)}
          icon={<ShieldAlert className="h-5 w-5" />}
          tone="danger"
        />
      </div>

      <Card>
        <CardHeader title="Users" description="Activate, deactivate, and manage administrator privileges" />
        <CardBody className="p-0">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-navy-800">
                  <th className="px-5 py-3 font-semibold">User</th>
                  <th className="px-5 py-3 font-semibold">Email</th>
                  <th className="px-5 py-3 font-semibold">Status</th>
                  <th className="px-5 py-3 font-semibold">Role</th>
                  <th className="px-5 py-3 font-semibold">Registered</th>
                  <th className="px-5 py-3 font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id} className="border-b last:border-0 border-slate-100 dark:border-navy-800/60">
                    <td className="px-5 py-3 font-medium">{u.full_name}</td>
                    <td className="px-5 py-3 text-slate-500 dark:text-slate-400">{u.email}</td>
                    <td className="px-5 py-3">
                      <ResultBadge result={u.is_active ? 'SUPPORTED' : 'CONTRADICTED'} />
                    </td>
                    <td className="px-5 py-3 text-xs">{u.is_admin ? 'Administrator' : 'Analyst'}</td>
                    <td className="px-5 py-3 text-xs text-slate-500">{new Date(u.created_at).toLocaleDateString()}</td>
                    <td className="px-5 py-3">
                      <div className="flex gap-2">
                        <button className="btn-secondary !py-1 !px-2.5 !text-xs" onClick={() => toggleActive(u)}>
                          {u.is_active ? 'Deactivate' : 'Activate'}
                        </button>
                        <button className="btn-secondary !py-1 !px-2.5 !text-xs" onClick={() => toggleAdmin(u)}>
                          {u.is_admin ? 'Revoke admin' : 'Make admin'}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardBody>
      </Card>
    </div>
  );
}
