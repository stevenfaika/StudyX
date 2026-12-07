import { Compass } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/Button';

export function NotFoundPage() {
  const navigate = useNavigate();
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center gap-4 text-center">
      <span className="flex h-16 w-16 items-center justify-center rounded-2xl bg-white text-primary-600 shadow-card ring-1 ring-slate-200">
        <Compass className="h-8 w-8" />
      </span>
      <div>
        <p className="text-5xl font-extrabold tracking-tight text-slate-900">404</p>
        <p className="mt-2 text-sm font-semibold text-slate-700">This page does not exist</p>
        <p className="mt-1 text-xs text-slate-500">
          The page you requested may have moved. Head back to your dashboard to keep studying.
        </p>
      </div>
      <Button onClick={() => navigate('/dashboard')}>Back to dashboard</Button>
    </div>
  );
}
