import { ChevronLeft, ChevronRight, GraduationCap, LogOut } from 'lucide-react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { cn } from '@/utils/cn';
import { NAV_ITEMS } from '@/utils/navigation';
import { initialsOf } from '@/utils/format';

interface SidebarProps {
  collapsed: boolean;
  mobile?: boolean;
  onNavigate?: () => void;
  onToggleCollapse?: () => void;
}

export function Sidebar({ collapsed, mobile = false, onNavigate, onToggleCollapse }: SidebarProps) {
  const { user, logout } = useAuth();
  const displayName = user?.user?.display_name || user?.user?.email || 'Student';

  return (
    <div className="flex h-full flex-col bg-sidebar-gradient text-white">
      <div className={cn('flex h-16 items-center gap-3 px-4', collapsed && !mobile && 'justify-center px-2')}>
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-white/10 ring-1 ring-white/20">
          <GraduationCap className="h-5 w-5" aria-hidden="true" />
        </div>
        {!collapsed || mobile ? (
          <div className="min-w-0">
            <p className="truncate text-sm font-extrabold tracking-tight">StudyX</p>
            <p className="truncate text-[10px] font-medium uppercase tracking-[0.14em] text-indigo-200/80">
              AI Study Partner
            </p>
          </div>
        ) : null}
        {!mobile && onToggleCollapse && !collapsed ? (
          <button
            type="button"
            onClick={onToggleCollapse}
            aria-label="Collapse sidebar"
            title="Collapse sidebar"
            className="ml-auto rounded-lg p-1.5 text-indigo-200 transition hover:bg-white/10 hover:text-white"
          >
            <ChevronLeft className="h-4 w-4" />
          </button>
        ) : null}
      </div>

      {collapsed && !mobile ? (
        <button
          type="button"
          onClick={onToggleCollapse}
          aria-label="Expand sidebar"
          title="Expand sidebar"
          className="mx-auto mb-2 rounded-lg p-1.5 text-indigo-200 transition hover:bg-white/10 hover:text-white"
        >
          <ChevronRight className="h-4 w-4" />
        </button>
      ) : null}

      <nav aria-label="Main navigation" className="flex-1 space-y-1 overflow-y-auto px-2 py-3">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={onNavigate}
              title={collapsed && !mobile ? item.label : undefined}
              className={({ isActive }) =>
                cn(
                  'group flex items-center gap-3 rounded-xl px-3 py-2.5 text-[13px] font-medium transition',
                  collapsed && !mobile && 'justify-center px-2',
                  isActive
                    ? 'bg-white/10 text-white shadow-sm ring-1 ring-white/10'
                    : 'text-indigo-100/70 hover:bg-white/10 hover:text-white',
                )
              }
            >
              {({ isActive }) => (
                <>
                  <Icon
                    className={cn('h-[18px] w-[18px] shrink-0', isActive ? 'text-white' : 'text-indigo-200/80')}
                    aria-hidden="true"
                  />
                  {!collapsed || mobile ? <span className="truncate">{item.label}</span> : null}
                </>
              )}
            </NavLink>
          );
        })}
      </nav>

      <div className="border-t border-white/10 p-3">
        <div className={cn('mb-2 flex items-center gap-2.5 rounded-xl bg-white/5 px-2.5 py-2', collapsed && !mobile && 'justify-center')}>
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-brand-gradient text-[11px] font-bold">
            {initialsOf(displayName)}
          </span>
          {!collapsed || mobile ? (
            <div className="min-w-0">
              <p className="truncate text-xs font-semibold text-white">{displayName}</p>
              <p className="truncate text-[10px] text-indigo-200/70">{user?.user?.email ?? ''}</p>
            </div>
          ) : null}
        </div>
        <button
          type="button"
          onClick={logout}
          title={collapsed && !mobile ? 'Logout' : undefined}
          className={cn(
            'flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-[13px] font-medium text-indigo-100/70 transition hover:bg-white/10 hover:text-white',
            collapsed && !mobile && 'justify-center px-2',
          )}
        >
          <LogOut className="h-[18px] w-[18px] shrink-0" aria-hidden="true" />
          {!collapsed || mobile ? <span>Logout</span> : null}
        </button>
      </div>
    </div>
  );
}
