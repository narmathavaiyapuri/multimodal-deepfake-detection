import { FormEvent, useEffect, useState } from 'react';
import { KeyRound, Moon, Sun } from 'lucide-react';
import api, { apiErrorMessage } from '../services/api';
import { useAuth } from '../store/auth';
import { PageHeader } from '../components/ui/states';
import { Card, CardHeader, CardBody } from '../components/ui/Card';

export default function SettingsPage() {
  const { logout } = useAuth();
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [confirm, setConfirm] = useState('');
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dark, setDark] = useState(document.documentElement.classList.contains('dark'));

  useEffect(() => {
    localStorage.setItem('theme', dark ? 'dark' : 'light');
    document.documentElement.classList.toggle('dark', dark);
  }, [dark]);

  const changePassword = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setMsg(null);
    if (next !== confirm) {
      setError('New passwords do not match.');
      return;
    }
    if (next.length < 8) {
      setError('New password must be at least 8 characters.');
      return;
    }
    try {
      await api.post('/auth/change-password', { current_password: current, new_password: next });
      setMsg('Password changed. Please sign in again with your new password.');
      setCurrent(''); setNext(''); setConfirm('');
      setTimeout(logout, 2000);
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  };

  return (
    <div>
      <PageHeader title="Settings" description="Appearance and account security preferences." />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader title="Appearance" description="Theme preference is stored per browser" />
          <CardBody>
            <button
              onClick={() => setDark(!dark)}
              className="btn-secondary w-full justify-start"
            >
              {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
              Switch to {dark ? 'light' : 'dark'} mode
            </button>
          </CardBody>
        </Card>

        <Card>
          <CardHeader title="Change Password" />
          <CardBody>
            <form onSubmit={changePassword} className="space-y-4">
              <div>
                <label className="label">Current password</label>
                <input type="password" className="input" value={current} onChange={(e) => setCurrent(e.target.value)} required />
              </div>
              <div>
                <label className="label">New password</label>
                <input type="password" className="input" value={next} onChange={(e) => setNext(e.target.value)} required />
              </div>
              <div>
                <label className="label">Confirm new password</label>
                <input type="password" className="input" value={confirm} onChange={(e) => setConfirm(e.target.value)} required />
              </div>
              {error && <p className="text-xs font-medium text-red-600 dark:text-red-400">{error}</p>}
              {msg && <p className="text-xs font-medium text-emerald-600 dark:text-emerald-400">{msg}</p>}
              <button className="btn-primary" type="submit">
                <KeyRound className="h-4 w-4" /> Update password
              </button>
            </form>
          </CardBody>
        </Card>
      </div>
    </div>
  );
}
