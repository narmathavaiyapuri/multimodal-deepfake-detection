import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Menu, PanelLeftOpen, Moon, Sun, LogOut, Bell } from 'lucide-react';
import { useAuth } from '../../store/auth';

export default function Topbar({
  onToggleSidebar,
  onOpenMobile,
}: {
  onToggleSidebar: () => void;
  onOpenMobile: () => void;
}) {
  const { user, logout } = useAuth();
  const [dark, setDark] = useState(document.documentElement.classList.contains('dark'));

  useEffect(() => {
    localStorage.setItem('theme', dark ? 'dark' : 'light');
    document.documentElement.classList.toggle('dark', dark);
  }, [dark]);

  return (
    <header className="h-16 sticky top-0 z-30 border-b border-slate-200 dark:border-navy-800 bg-white/90 dark:bg-navy-900/90 backdrop-blur">
      <div className="h-full px-4 sm:px-6 lg:px-8 flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <button
            className="lg:hidden p-2 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-navy-800"
            onClick={onOpenMobile}
            aria-label="Open navigation"
          >
            <Menu className="h-5 w-5" />
          </button>
          <button
            className="hidden lg:flex p-2 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-navy-800"
            onClick={onToggleSidebar}
            aria-label="Toggle sidebar"
          >
            <PanelLeftOpen className="h-5 w-5" />
          </button>
          <span className="hidden sm:block text-sm font-medium text-slate-400 dark:text-slate-500">
            AI Deepfake &amp; Misinformation Detection Platform
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            onClick={() => setDark(!dark)}
            className="p-2 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-navy-800"
            aria-label="Toggle theme"
          >
            {dark ? <Sun className="h-4.5 w-4.5" width={18} height={18} /> : <Moon className="h-4.5 w-4.5" width={18} height={18} />}
          </button>
          <button className="p-2 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-navy-800 relative" aria-label="Notifications">
            <Bell className="h-4.5 w-4.5" width={18} height={18} />
          </button>
          <Link
            to="/profile"
            className="ml-1 flex items-center gap-2 rounded-lg pl-1 pr-2.5 py-1 hover:bg-slate-100 dark:hover:bg-navy-800"
          >
            <span className="h-8 w-8 rounded-full bg-navy-700 dark:bg-navy-700 flex items-center justify-center text-xs font-bold text-blue-400">
              {(user?.full_name || 'U').slice(0, 1).toUpperCase()}
            </span>
            <span className="hidden sm:block text-sm text-slate-700 dark:text-slate-200">{user?.full_name}</span>
          </Link>
          <button
            onClick={logout}
            className="p-2 rounded-lg text-slate-500 hover:bg-red-50 dark:hover:bg-red-900/30 hover:text-red-600"
            aria-label="Sign out"
            title="Sign out"
          >
            <LogOut className="h-4.5 w-4.5" width={18} height={18} />
          </button>
        </div>
      </div>
    </header>
  );
}
