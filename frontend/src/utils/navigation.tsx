import {
  BarChart3,
  Bot,
  CalendarDays,
  ClipboardList,
  FlaskConical,
  FolderOpen,
  GraduationCap,
  Layers,
  LayoutDashboard,
  Settings,
  StickyNote,
} from 'lucide-react';
import type { LucideIcon } from 'lucide-react';

export interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  description: string;
}

export const NAV_ITEMS: NavItem[] = [
  {
    to: '/dashboard',
    label: 'Dashboard',
    icon: LayoutDashboard,
    description: 'Your daily study overview',
  },
  {
    to: '/assistant',
    label: 'AI Study Assistant',
    icon: Bot,
    description: 'Chat with the StudyX agent',
  },
  {
    to: '/homework',
    label: 'Homework Helper',
    icon: GraduationCap,
    description: 'Step-by-step homework coaching',
  },
  {
    to: '/notes',
    label: 'AI Notes',
    icon: StickyNote,
    description: 'Turn material into structured notes',
  },
  {
    to: '/flashcards',
    label: 'Flashcards',
    icon: Layers,
    description: 'Create and review flashcards',
  },
  {
    to: '/test-prep',
    label: 'Test Preparation',
    icon: ClipboardList,
    description: 'Practice quizzes and history',
  },
  {
    to: '/planner',
    label: 'Study Planner',
    icon: CalendarDays,
    description: 'Plan daily and weekly study tasks',
  },
  {
    to: '/progress',
    label: 'Progress Analysis',
    icon: BarChart3,
    description: 'Mastery, activity, and recommendations',
  },
  {
    to: '/documents',
    label: 'My Documents',
    icon: FolderOpen,
    description: 'Upload and manage study material',
  },
  {
    to: '/settings',
    label: 'Settings',
    icon: Settings,
    description: 'Profile and application information',
  },
  {
    to: '/harness',
    label: 'Harness',
    icon: FlaskConical,
    description: 'Automated AI agent evaluation',
  },
];

export function pageTitleFor(pathname: string): string {
  const match = [...NAV_ITEMS]
    .sort((a, b) => b.to.length - a.to.length)
    .find((item) => pathname === item.to || pathname.startsWith(`${item.to}/`));
  return match?.label ?? 'StudyX';
}
