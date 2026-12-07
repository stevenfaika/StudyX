import {
  ArrowUp,
  Bot,
  Eraser,
  Lightbulb,
  Send,
  User,
} from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { MarkdownText } from '@/components/ui/MarkdownText';
import { PageHeader } from '@/components/ui/PageHeader';
import { AgentMeta } from '@/features/agent/AgentMeta';
import { agentService } from '@/services/agent.service';
import type { AgentChatResponse } from '@/types';
import { cn } from '@/utils/cn';
import { extractApiMessage } from '@/utils/errors';

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  text: string;
  meta?: AgentChatResponse;
  isError?: boolean;
}

const MAX_MESSAGE_LENGTH = 5000;

const SUGGESTIONS = [
  'Explain photosynthesis in simple terms with an example.',
  'Create a study plan for my biology final in 14 days, 2 hours per day.',
  'Generate flashcards about the water cycle.',
  'Create a 5-question practice test on linear equations.',
  'Analyze my progress and tell me which topics need review.',
];

function newId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  return `msg-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function newConversationId(): string {
  return newId();
}

export function AssistantPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [conversationId, setConversationId] = useState(newConversationId);
  const [bannerError, setBannerError] = useState<string | null>(null);
  const [lastFailed, setLastFailed] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLTextAreaElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, [messages, sending]);

  const send = async (raw?: string) => {
    const text = (raw ?? input).trim();
    if (!text || sending) return;
    if (text.length > MAX_MESSAGE_LENGTH) {
      setBannerError(`Messages must be ${MAX_MESSAGE_LENGTH} characters or fewer.`);
      return;
    }

    const userMessage: ChatMessage = { id: newId(), role: 'user', text };
    setMessages((current) => [...current, userMessage]);
    setInput('');
    setBannerError(null);
    setLastFailed(null);
    setSending(true);

    try {
      const response = await agentService.chat({
        message: text,
        conversation_id: conversationId,
        options: {},
      });
      setMessages((current) => [
        ...current,
        {
          id: newId(),
          role: 'assistant',
          text: response.response || '(The agent returned an empty response.)',
          meta: response,
        },
      ]);
    } catch (error) {
      const message = extractApiMessage(error, 'The AI assistant reported an error.');
      setMessages((current) => [
        ...current,
        { id: newId(), role: 'assistant', text: message, isError: true },
      ]);
      setLastFailed(text);
    } finally {
      setSending(false);
      window.setTimeout(() => inputRef.current?.focus(), 50);
    }
  };

  const clearConversation = () => {
    setMessages([]);
    setBannerError(null);
    setLastFailed(null);
    setInput('');
    setConversationId(newConversationId());
    inputRef.current?.focus();
  };

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Agent"
        title="AI Study Assistant"
        subtitle="Ask anything about your courses. Requests are routed through the StudyX agent with real skills and tools."
        actions={
          <Button
            variant="secondary"
            leftIcon={<Eraser className="h-4 w-4" />}
            onClick={clearConversation}
            disabled={!messages.length || sending}
          >
            Clear conversation
          </Button>
        }
      />

      <div className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-card">
        <div className="flex flex-col">
          <div
            role="log"
            aria-live="polite"
            aria-label="Conversation history"
            className="h-[calc(100vh-24rem)] min-h-[320px] space-y-5 overflow-y-auto px-4 py-5 sm:px-6"
          >
            {messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center px-2 text-center">
                <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-gradient text-white shadow-glow">
                  <Bot className="h-7 w-7" />
                </span>
                <h2 className="mt-4 text-base font-bold text-slate-900">How can StudyX help you study?</h2>
                <p className="mt-1 max-w-md text-xs leading-relaxed text-slate-500">
                  Homework explanations, study notes, flashcards, quizzes, study plans, and progress
                  analysis are all handled by the agent. Responses come from the configured LLM
                  provider on the backend.
                </p>
                <div className="mt-5 grid w-full max-w-2xl gap-2 sm:grid-cols-2">
                  {SUGGESTIONS.map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      onClick={() => void send(prompt)}
                      className="group flex items-start gap-2 rounded-xl border border-slate-200 bg-slate-50/60 px-3 py-2.5 text-left text-xs text-slate-600 transition hover:border-primary-200 hover:bg-white hover:text-slate-900"
                    >
                      <Lightbulb className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-500" />
                      <span>{prompt}</span>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((message) => <MessageBubble key={message.id} message={message} />)
            )}

            {sending ? (
              <div className="flex items-start gap-3">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-primary-50 text-primary-600 ring-1 ring-primary-100">
                  <Bot className="h-4 w-4" />
                </span>
                <div className="rounded-2xl rounded-tl-sm border border-slate-200 bg-slate-50 px-4 py-3">
                  <div className="flex items-center gap-1.5" aria-label="StudyX is thinking">
                    <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-primary-400" />
                    <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-primary-400 [animation-delay:120ms]" />
                    <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-primary-400 [animation-delay:240ms]" />
                    <span className="ml-2 text-[11px] text-slate-400">StudyX is thinking…</span>
                  </div>
                </div>
              </div>
            ) : null}
            <div ref={bottomRef} />
          </div>

          <div className="border-t border-slate-100 bg-slate-50/60 px-4 py-4 sm:px-6">
            {bannerError ? (
              <Alert tone="danger" className="mb-3" onDismiss={() => setBannerError(null)}>
                {bannerError}
              </Alert>
            ) : null}
            {lastFailed ? (
              <div className="mb-3 flex items-center justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                <span>The last message could not be delivered.</span>
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => void send(lastFailed)}
                  leftIcon={<ArrowUp className="h-3.5 w-3.5" />}
                >
                  Retry
                </Button>
              </div>
            ) : null}

            <form
              onSubmit={(event) => {
                event.preventDefault();
                void send();
              }}
              className="flex items-end gap-2"
            >
              <div className="flex-1">
                <label htmlFor="assistant-input" className="sr-only">
                  Message the AI study assistant
                </label>
                <textarea
                  id="assistant-input"
                  ref={inputRef}
                  value={input}
                  onChange={(event) => setInput(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter' && !event.shiftKey) {
                      event.preventDefault();
                      void send();
                    }
                  }}
                  rows={2}
                  maxLength={MAX_MESSAGE_LENGTH}
                  placeholder="Ask a question, generate notes, create flashcards, or request a study plan…"
                  className="w-full resize-none rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-primary-400 focus:ring-4 focus:ring-primary-100"
                />
                <div className="mt-1 flex items-center justify-between text-[10px] text-slate-400">
                  <span>Enter to send · Shift + Enter for a new line</span>
                  <span>
                    {input.length}/{MAX_MESSAGE_LENGTH}
                  </span>
                </div>
              </div>
              <Button type="submit" loading={sending} disabled={!input.trim()} rightIcon={<Send className="h-4 w-4" />}>
                Send
              </Button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}

function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === 'user';
  return (
    <div className={cn('flex items-start gap-3', isUser && 'flex-row-reverse')}>
      <span
        className={cn(
          'flex h-8 w-8 shrink-0 items-center justify-center rounded-xl ring-1',
          isUser
            ? 'bg-slate-100 text-slate-500 ring-slate-200'
            : message.isError
              ? 'bg-rose-50 text-rose-600 ring-rose-100'
              : 'bg-primary-50 text-primary-600 ring-primary-100',
        )}
      >
        {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </span>

      <div className={cn('min-w-0 max-w-[min(760px,88%)] space-y-2', isUser && 'items-end text-right')}>
        <div
          className={cn(
            'inline-block rounded-2xl px-4 py-3 text-left',
            isUser
              ? 'rounded-tr-sm bg-brand-gradient text-white'
              : message.isError
                ? 'rounded-tl-sm border border-rose-200 bg-rose-50 text-rose-700'
                : 'rounded-tl-sm border border-slate-200 bg-slate-50 text-slate-700',
          )}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap text-sm leading-relaxed">{message.text}</p>
          ) : (
            <MarkdownText content={message.text} />
          )}
        </div>

        {message.meta ? <AgentMeta meta={message.meta} /> : null}
      </div>
    </div>
  );
}
