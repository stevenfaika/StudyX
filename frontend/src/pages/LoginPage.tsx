import { ArrowRight, GraduationCap } from 'lucide-react';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Field, Input } from '@/components/ui/Field';
import { useAuth } from '@/context/AuthContext';
import { extractApiMessage } from '@/utils/errors';

interface FormValues {
  email: string;
  password: string;
  displayName: string;
  confirmPassword: string;
}

interface LoginPageProps {
  mode: 'login' | 'register';
}

const FEATURES = [
  'Step-by-step homework coaching with tool-verified calculations',
  'AI notes, flashcards and practice quizzes from your own documents',
  'A study planner and progress analysis based on your real activity',
];

export function LoginPage({ mode }: LoginPageProps) {
  const { user, loading, login, register } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [serverError, setServerError] = useState<string | null>(null);

  const isRegister = mode === 'register';
  const {
    register: field,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    defaultValues: { email: '', password: '', displayName: '', confirmPassword: '' },
    mode: 'onBlur',
  });

  const password = watch('password');
  const redirectTo = (location.state as { from?: string } | null)?.from || '/dashboard';

  if (!loading && user) {
    return <Navigate to={redirectTo} replace />;
  }

  const onSubmit = handleSubmit(async (values) => {
    setServerError(null);
    try {
      if (isRegister) {
        await register(values.email.trim(), values.password, values.displayName.trim());
      } else {
        await login(values.email.trim(), values.password);
      }
      navigate(redirectTo, { replace: true });
    } catch (error) {
      setServerError(extractApiMessage(error));
    }
  });

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="grid min-h-screen lg:grid-cols-[1.05fr_1fr]">
        <aside className="relative hidden overflow-hidden bg-sidebar-gradient p-10 text-white lg:flex lg:flex-col lg:justify-between xl:p-14">
          <div className="pointer-events-none absolute -left-24 top-24 h-72 w-72 rounded-full bg-primary-400/20 blur-3xl" />
          <div className="pointer-events-none absolute -right-16 bottom-0 h-72 w-72 rounded-full bg-fuchsia-500/20 blur-3xl" />

          <div className="relative">
            <div className="flex items-center gap-3">
              <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-white/10 ring-1 ring-white/20">
                <GraduationCap className="h-6 w-6" />
              </span>
              <div>
                <p className="text-lg font-extrabold tracking-tight">StudyX</p>
                <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-indigo-200/80">
                  AI Study Partner
                </p>
              </div>
            </div>

            <h1 className="mt-16 max-w-md text-[34px] font-extrabold leading-tight tracking-tight xl:text-[40px]">
              Study smarter with an AI partner that knows your material.
            </h1>
            <p className="mt-4 max-w-md text-sm leading-relaxed text-indigo-100/80">
              Homework help, structured notes, flashcards, practice tests, and a personalised study
              plan — all in one academic workspace.
            </p>

            <ul className="mt-10 space-y-4">
              {FEATURES.map((feature) => (
                <li key={feature} className="flex items-start gap-3 text-sm text-indigo-100/90">
                  <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-white/15 text-[10px] font-bold">
                    ✓
                  </span>
                  {feature}
                </li>
              ))}
            </ul>
          </div>

          <div className="relative mt-12 flex flex-wrap gap-2 text-[11px] font-medium text-indigo-100/70">
            <span className="rounded-full border border-white/15 bg-white/5 px-3 py-1">6 study skills</span>
            <span className="rounded-full border border-white/15 bg-white/5 px-3 py-1">9 agent tools</span>
            <span className="rounded-full border border-white/15 bg-white/5 px-3 py-1">JWT-secured API</span>
          </div>
        </aside>

        <main className="flex items-center justify-center px-5 py-10 sm:px-10">
          <div className="w-full max-w-md">
            <div className="mb-8 flex items-center gap-2.5 lg:hidden">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-gradient text-white shadow-glow">
                <GraduationCap className="h-5 w-5" />
              </span>
              <div>
                <p className="text-base font-extrabold text-slate-900">StudyX</p>
                <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-primary-600">
                  AI Study Partner
                </p>
              </div>
            </div>

            <h2 className="text-2xl font-bold tracking-tight text-slate-900">
              {isRegister ? 'Create your StudyX account' : 'Welcome back'}
            </h2>
            <p className="mt-1.5 text-sm text-slate-500">
              {isRegister
                ? 'Start building your study workspace in under a minute.'
                : 'Sign in to continue with your notes, flashcards, and study plans.'}
            </p>

            <form onSubmit={onSubmit} className="mt-7 space-y-4" noValidate>
              {serverError ? (
                <Alert tone="danger" title="Authentication failed" onDismiss={() => setServerError(null)}>
                  {serverError}
                </Alert>
              ) : null}

              {isRegister ? (
                <Field label="Display name" htmlFor="displayName" error={errors.displayName?.message} hint="Optional — shown in the sidebar.">
                  <Input
                    id="displayName"
                    autoComplete="name"
                    placeholder="Alex Chen"
                    invalid={Boolean(errors.displayName)}
                    {...field('displayName', {
                      maxLength: { value: 100, message: 'Display name must be 100 characters or fewer.' },
                    })}
                  />
                </Field>
              ) : null}

              <Field label="Email" htmlFor="email" error={errors.email?.message} required>
                <Input
                  id="email"
                  type="email"
                  autoComplete="email"
                  placeholder="you@university.edu"
                  invalid={Boolean(errors.email)}
                  {...field('email', {
                    required: 'Email is required.',
                    pattern: {
                      value: /^[^\s@]+@[^\s@]+\.[^\s@]+$/,
                      message: 'Enter a valid email address.',
                    },
                  })}
                />
              </Field>

              <Field
                label="Password"
                htmlFor="password"
                error={errors.password?.message}
                hint={isRegister ? 'At least 6 characters.' : undefined}
                required
              >
                <Input
                  id="password"
                  type="password"
                  autoComplete={isRegister ? 'new-password' : 'current-password'}
                  placeholder="••••••••"
                  invalid={Boolean(errors.password)}
                  {...field('password', {
                    required: 'Password is required.',
                    minLength: { value: 6, message: 'Password must be at least 6 characters.' },
                  })}
                />
              </Field>

              {isRegister ? (
                <Field label="Confirm password" htmlFor="confirmPassword" error={errors.confirmPassword?.message} required>
                  <Input
                    id="confirmPassword"
                    type="password"
                    autoComplete="new-password"
                    placeholder="••••••••"
                    invalid={Boolean(errors.confirmPassword)}
                    {...field('confirmPassword', {
                      required: 'Please confirm your password.',
                      validate: (value) => value === password || 'Passwords do not match.',
                    })}
                  />
                </Field>
              ) : null}

              <Button type="submit" size="lg" fullWidth loading={isSubmitting}>
                {isRegister ? 'Create account' : 'Sign in'}
                {!isSubmitting ? <ArrowRight className="h-4 w-4" /> : null}
              </Button>
            </form>

            <p className="mt-6 text-center text-xs text-slate-500">
              {isRegister ? 'Already have an account?' : 'New to StudyX?'}{' '}
              <Link
                to={isRegister ? '/login' : '/register'}
                className="font-semibold text-primary-600 hover:text-primary-700 hover:underline"
              >
                {isRegister ? 'Sign in instead' : 'Create an account'}
              </Link>
            </p>

            <p className="mt-8 rounded-xl bg-slate-100/70 px-3 py-2 text-center text-[11px] leading-relaxed text-slate-400">
              Accounts are stored in the StudyX backend. Register here — no default account is
              pre-created.
            </p>
          </div>
        </main>
      </div>
    </div>
  );
}
