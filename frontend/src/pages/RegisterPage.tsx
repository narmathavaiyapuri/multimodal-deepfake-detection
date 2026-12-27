import { FormEvent, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ScanSearch, UserPlus } from 'lucide-react';
import { useAuth } from '../store/auth';
import { apiErrorMessage } from '../services/api';

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [organization, setOrganization] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (password !== confirm) {
      setError('Passwords do not match.');
      return;
    }
    if (password.length < 8) {
      setError('Password must be at least 8 characters.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await register(email, fullName, password, organization || undefined);
      navigate('/dashboard');
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-navy-950 p-6">
      <div className="w-full max-w-md">
        <div className="flex items-center gap-2.5 mb-8 justify-center">
          <div className="h-9 w-9 rounded-lg bg-blue-600 flex items-center justify-center">
            <ScanSearch className="h-5 w-5 text-white" />
          </div>
          <span className="text-white font-semibold">DeepTrace</span>
        </div>
        <div className="card dark:bg-navy-900 p-6 sm:p-8">
          <h1 className="text-xl font-semibold text-slate-900 dark:text-white">Create your account</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1 mb-6">
            Register to access all five detection modules.
          </p>
          <form onSubmit={submit} className="space-y-4">
            <div>
              <label className="label">Full name</label>
              <input className="input" required value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Jane Analyst" />
            </div>
            <div>
              <label className="label">Email</label>
              <input className="input" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@company.com" />
            </div>
            <div>
              <label className="label">Organization (optional)</label>
              <input className="input" value={organization} onChange={(e) => setOrganization(e.target.value)} placeholder="Honeyshell Technology Solutions" />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="label">Password</label>
                <input className="input" type="password" required value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Min. 8 characters" />
              </div>
              <div>
                <label className="label">Confirm password</label>
                <input className="input" type="password" required value={confirm} onChange={(e) => setConfirm(e.target.value)} placeholder="Repeat password" />
              </div>
            </div>
            {error && <p className="text-xs font-medium text-red-600 dark:text-red-400">{error}</p>}
            <button type="submit" disabled={busy} className="btn-primary w-full">
              <UserPlus className="h-4 w-4" />
              {busy ? 'Creating account…' : 'Create account'}
            </button>
          </form>
        </div>
        <p className="text-xs text-slate-500 mt-6 text-center">
          Already registered?{' '}
          <Link to="/login" className="font-medium text-blue-600 dark:text-blue-400 hover:text-blue-500">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
