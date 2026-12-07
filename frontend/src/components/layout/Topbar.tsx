import {
  Bell,
  CalendarDays,
  LogOut,
  Menu,
  Search,
  Settings,
  User,
} from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Avatar } from '@/components/layout/Avatar';
import { useAuth } from '@/context/AuthContext';
import { plannerService } from '@/services/planner.service';
import type { StudyTask } from '@/types';
import { cn } from '@/utils/cn';
import { extractApiMessage } from '@/utils/errors';
import { pageTitleFor } from '@/utils/navigation';

function useClickOutside<T extends HTMLElement>(onOutside: () => void) {
  const ref = useRef<T | null>(null);
  useEffect(() => {
    const handle = (event: MouseEvent) => {
      if (ref.current && !ref.current.contains(event.target as Node)) {
        onOutside();
      }
    };
    document.addEventListener('mousedown', handle);
    return () => document.removeEventListener('mousedown', handle);
  }, [onOutside]);
  return ref;
}

export function Topbar({ onOpenMobile }: { onOpenMobile: () => void }) {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const [query, setQuery] = useState('');
  const [profileOpen, setProfileOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [tasks, setTasks] = useState<StudyTask[] | null>(null);
  const [tasksError, setTasksError] = useState<string | null>(null);
  const [tasksLoading, setTasksLoading] = useState(false);

  const profileRef = useClickOutside<HTMLDivElement>(() => setProfileOpen(false));
  const bellRef = useClickOutside<HTMLDivElement>(() => setNotificationsOpen(false));

  const displayName = user?.user?.display_name || user?.user?.email || 'Student';
  const email = user?.user?.email ?? '';
  const pageTitle = pageTitleFor(location.pathname);

  // Toolbar search is routed to My Documents (the only searchable resource list).
  const handleSearch = (event: FormEvent) => {
    event.preventDefault();
    const trimmed = query.trim();
    navigate(trimmed ? `/documents?q=${encodeURIComponent(trimmed)}` : '/documents');
  };

  const toggleNotifications = async () => {
    const next = !notificationsOpen;
    setNotificationsOpen(next);
    if (!next || tasks !== null || tasksLoading) return;
    setTasksLoading(true);
    setTasksError(null);
    try {
      const today = await plannerService.today();
      setTasks(today);
    } catch (error) {
      setTasksError(extractApiMessage(error));
    } finally {
      setTasksLoading(false);
    }
  };

  const pendingCount = (tasks ?? []).filter((task) => task.status === 'pending').length;

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/85 backdrop-blur">
      <div className="flex h-16 items-center gap-3 px-4 sm:px-6 lg:px-8">
        <button
          type="button"
          onClick={onOpenMobile}
          aria-label="Open navigation"
          className="rounded-xl border border-slate-200 p-2 text-slate-600 transition hover:bg-slate-50 lg:hidden"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div className="min-w-0 flex-1">
          <h1 className="truncate text-sm font-bold text-slate-900 sm:text-base">{pageTitle}</h1>
          <p className="hidden text-[11px] text-slate-400 sm:block">StudyX · AI-powered study workspace</p>
        </div>

        <form onSubmit={handleSearch} className="relative hidden md:block" role="search">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search documents…"
            aria-label="Search documents"
            className="h-9 w-56 rounded-xl border border-slate-200 bg-slate-50/70 pl-9 pr-3 text-xs text-slate-700 outline-none transition focus:border-primary-300 focus:bg-white focus:ring-4 focus:ring-primary-50 lg:w-64"
          />
        </form>

        <div className="relative" ref={bellRef}>
          <button
            type="button"
            onClick={() => void toggleNotifications()}
            aria-label="Notifications"
            aria-expanded={notificationsOpen}
            className="relative rounded-xl border border-slate-200 p-2 text-slate-500 transition hover:bg-slate-50 hover:text-slate-800"
          >
            <Bell className="h-[18px] w-[18px]" />
            {pendingCount > 0 ? (
              <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-rose-500 px-1 text-[9px] font-bold text-white">
                {pendingCount > 9 ? '9+' : pendingCount}
              </span>
            ) : null}
          </button>
          {notificationsOpen ? (
            <div className="absolute right-0 mt-2 w-80 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xl animate-pop-in">
              <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
                <p className="text-xs font-bold text-slate-800">Today&apos;s study tasks</p>
                <Link
                  to="/planner"
                  onClick={() => setNotificationsOpen(false)}
                  className="text-[11px] font-semibold text-primary-600 hover:underline"
                >
                  Open planner
                </Link>
              </div>
              <div className="max-h-72 overflow-y-auto p-2">
                {tasksLoading ? (
                  <p className="px-2 py-4 text-center text-xs text-slate-400">Loading tasks…</p>
                ) : tasksError ? (
                  <p className="px-2 py-4 text-center text-xs text-rose-600">{tasksError}</p>
                ) : tasks && tasks.length ? (
                  <ul className="space-y-1">
                    {tasks.map((task) => (
                      <li
                        key={task.id}
                        className="flex items-start gap-2 rounded-lg px-2 py-2 hover:bg-slate-50"
                      >
                        <CalendarDays className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary-500" />
                        <div className="min-w-0">
                          <p className={cn('truncate text-xs font-medium text-slate-700', task.status === 'completed' && 'line-through text-slate-400')}>
                            {task.title}
                          </p>
                          <p className="text-[10px] text-slate-400">
                            {task.duration_minutes} min · {task.status}
                          </p>
                        </div>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="px-2 py-4 text-center text-xs text-slate-400">
                    No tasks scheduled for today.
                  </p>
                )}
              </div>
            </div>
          ) : null}
        </div>

        <div className="relative" ref={profileRef}>
          <button
            type="button"
            onClick={() => setProfileOpen((open) => !open)}
            aria-label="Open profile menu"
            aria-expanded={profileOpen}
            className="flex items-center gap-2 rounded-xl border border-slate-200 py-1 pl-1 pr-2 transition hover:bg-slate-50"
          >
            <Avatar name={displayName} size="sm" />
            <span className="hidden max-w-[120px] truncate text-xs font-semibold text-slate-700 sm:block">
              {displayName}
            </span>
          </button>
          {profileOpen ? (
            <div className="absolute right-0 mt-2 w-64 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xl animate-pop-in">
              <div className="border-b border-slate-100 px-4 py-3">
                <p className="truncate text-sm font-semibold text-slate-900">{displayName}</p>
                <p className="truncate text-[11px] text-slate-400">{email}</p>
              </div>
              <div className="p-1.5">
                <Link
                  to="/settings"
                  onClick={() => setProfileOpen(false)}
                  className="flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-slate-600 hover:bg-slate-50"
                >
                  <User className="h-4 w-4 text-slate-400" /> Profile
                </Link>
                <Link
                  to="/settings"
                  onClick={() => setProfileOpen(false)}
                  className="flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-slate-600 hover:bg-slate-50"
                >
                  <Settings className="h-4 w-4 text-slate-400" /> Settings
                </Link>
                <button
                  type="button"
                  onClick={logout}
                  className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-rose-600 hover:bg-rose-50"
                >
                  <LogOut className="h-4 w-4" /> Logout
                </button>
              </div>
            </div>
          ) : null}
        </div>
      </div>
    </header>
  );
}
