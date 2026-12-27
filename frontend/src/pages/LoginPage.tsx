import { FormEvent, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ScanSearch, LogIn } from 'lucide-react';
import { useAuth } from '../store/auth';
import { apiErrorMessage } from '../services/api';

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(email, password);
      navigate('/dashboard');
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen flex bg-navy-950">
      <div className="hidden lg:flex flex-1 flex-col justify-between p-12 bg-navy-900 border-r border-navy-800">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-lg bg-blue-600 flex items-center justify-center">
            <ScanSearch className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="text-white font-semibold">DeepTrace</div>
            <div className="text-[11px] text-slate-400 uppercase tracking-widest">Honeyshell Technology Solutions</div>
          </div>
        </div>
        <div className="max-w-md">
          <h2 className="text-2xl font-semibold text-white leading-snug">
            AI-Powered Deepfake &amp; Misinformation Detection
          </h2>
          <p className="mt-3 text-sm text-slate-400 leading-relaxed">
            Analyse images, video, audio, text, and factual claims with open-source machine learning
            models. Every verdict is probabilistic and documented with its limitations.
          </p>
        </div>
        <p className="text-xs text-slate-500">Confidential — authorised personnel only.</p>
      </div>

      <div className="flex-1 flex items-center justify-center p-6">
        <div className="w-full max-w-sm">
          <div className="lg:hidden flex items-center gap-2.5 mb-8">
            <div className="h-9 w-9 rounded-lg bg-blue-600 flex items-center justify-center">
              <ScanSearch className="h-5 w-5 text-white" />
            </div>
            <span className="text-white font-semibold">DeepTrace</span>
          </div>
          <h1 className="text-xl font-semibold text-white">Sign in</h1>
          <p className="text-sm text-slate-400 mt-1 mb-6">Access the detection platform.</p>
          <form onSubmit={submit} className="space-y-4">
            <div>
              <label className="label text-slate-400">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="input dark:bg-navy-900 dark:border-navy-700"
                placeholder="you@company.com"
              />
            </div>
            <div>
              <label className="label text-slate-400">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="input dark:bg-navy-900 dark:border-navy-700"
                placeholder="••••••••"
              />
            </div>
            {error && <p className="text-xs font-medium text-red-400">{error}</p>}
            <button type="submit" disabled={busy} className="btn-primary w-full">
              <LogIn className="h-4 w-4" />
              {busy ? 'Signing in…' : 'Sign in'}
            </button>
          </form>
          <p className="text-xs text-slate-500 mt-6 text-center">
            No account yet?{' '}
            <Link to="/register" className="font-medium text-blue-400 hover:text-blue-300">
              Create one
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
