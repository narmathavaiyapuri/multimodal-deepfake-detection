import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard, Image, Video, FileText, AudioLines, ShieldCheck,
  History, FileDown, User, Settings, ShieldAlert, PanelLeftClose, ScanSearch,
} from 'lucide-react';
import { useAuth } from '../../store/auth';
import clsx from 'clsx';

interface NavItem {
  to: string;
  label: string;
  icon: typeof LayoutDashboard;
  adminOnly?: boolean;
}

const NAV_SECTIONS: { title: string; items: NavItem[] }[] = [
  {
    title: 'Overview',
    items: [{ to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard }],
  },
  {
    title: 'Detection Modules',
    items: [
      { to: '/detect/image', label: 'Image Detection', icon: Image },
      { to: '/detect/video', label: 'Video Detection', icon: Video },
      { to: '/detect/text', label: 'Text Detection', icon: FileText },
      { to: '/detect/audio', label: 'Audio Detection', icon: AudioLines },
      { to: '/verify', label: 'Fact Verification', icon: ShieldCheck },
    ],
  },
  {
    title: 'Records',
    items: [
      { to: '/history', label: 'Analysis History', icon: History },
      { to: '/reports', label: 'Reports', icon: FileDown },
    ],
  },
  {
    title: 'Account',
    items: [
      { to: '/profile', label: 'Profile', icon: User },
      { to: '/settings', label: 'Settings', icon: Settings },
      { to: '/admin', label: 'Admin Console', icon: ShieldAlert, adminOnly: true },
    ],
  },
];

export default function Sidebar({
  collapsed,
  mobileOpen,
  onCloseMobile,
}: {
  collapsed: boolean;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}) {
  const { user } = useAuth();

  const content = (
    <div className="flex h-full flex-col bg-navy-900 dark:bg-navy-950 text-slate-300">
      <div className={clsx('flex items-center gap-2.5 px-4 h-16 border-b border-navy-800', collapsed && 'justify-center px-0')}>
        <div className="h-9 w-9 rounded-lg bg-blue-600 flex items-center justify-center shrink-0">
          <ScanSearch className="h-5 w-5 text-white" />
        </div>
        {!collapsed && (
          <div className="leading-tight">
            <div className="text-white font-semibold tracking-tight">DeepTrace</div>
            <div className="text-[10px] text-slate-400 uppercase tracking-widest">Honeyshell</div>
          </div>
        )}
      </div>

      <nav className="flex-1 overflow-y-auto px-2.5 py-4 space-y-5">
        {NAV_SECTIONS.map((section) => {
          const items = section.items.filter((i) => !i.adminOnly || user?.is_admin);
          if (!items.length) return null;
          return (
            <div key={section.title}>
              {!collapsed && (
                <div className="px-2.5 mb-1.5 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
                  {section.title}
                </div>
              )}
              <ul className="space-y-0.5">
                {items.map((item) => (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      onClick={onCloseMobile}
                      className={({ isActive }) =>
                        clsx(
                          'flex items-center gap-3 rounded-lg px-2.5 py-2 text-sm font-medium transition',
                          collapsed && 'justify-center px-0',
                          isActive
                            ? 'bg-blue-600/15 text-blue-400'
                            : 'text-slate-400 hover:bg-navy-800 hover:text-slate-200'
                        )
                      }
                      title={collapsed ? item.label : undefined}
                    >
                      <item.icon className="h-4.5 w-4.5 shrink-0" width={18} height={18} />
                      {!collapsed && <span>{item.label}</span>}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </nav>

      <div className="border-t border-navy-800 p-3">
        <div className={clsx('flex items-center gap-2.5', collapsed && 'justify-center')}>
          <div className="h-8 w-8 rounded-full bg-navy-700 flex items-center justify-center text-xs font-bold text-blue-400 shrink-0">
            {(user?.full_name || 'U').slice(0, 1).toUpperCase()}
          </div>
          {!collapsed && (
            <div className="min-w-0">
              <div className="text-sm text-white truncate">{user?.full_name}</div>
              <div className="text-[11px] text-slate-500 truncate">{user?.email}</div>
            </div>
          )}
        </div>
        {!collapsed && (
          <div className="mt-3 hidden lg:flex items-center justify-between text-slate-600 text-xs">
            <span>v1.0.0</span>
            <PanelLeftClose className="h-3.5 w-3.5" />
          </div>
        )}
      </div>
    </div>
  );

  return (
    <>
      <aside
        className={clsx(
          'hidden lg:block shrink-0 border-r border-navy-800 transition-all duration-200',
          collapsed ? 'w-16' : 'w-64'
        )}
      >
        {content}
      </aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-black/50" onClick={onCloseMobile} />
          <div className="absolute inset-y-0 left-0 w-64 shadow-xl">{content}</div>
        </div>
      )}
    </>
  );
}
