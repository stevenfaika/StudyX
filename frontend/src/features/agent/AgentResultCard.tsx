import type { ReactNode } from 'react';
import { Card, CardHeader } from '@/components/ui/Card';
import { MarkdownText } from '@/components/ui/MarkdownText';
import { AgentMeta } from '@/features/agent/AgentMeta';
import type { AgentChatResponse } from '@/types';

export function AgentResultCard({
  response,
  title = 'AI answer',
  description,
  actions,
}: {
  response: AgentChatResponse;
  title?: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <Card>
      <CardHeader title={title} description={description} actions={actions} />
      <div className="space-y-4 px-5 pb-5 pt-3">
        <div className="rounded-xl border border-slate-100 bg-slate-50/70 px-4 py-3">
          <MarkdownText content={response.response} />
        </div>
        <AgentMeta meta={response} />
      </div>
    </Card>
  );
}
