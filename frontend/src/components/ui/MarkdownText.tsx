import type { ReactNode } from 'react';
import { cn } from '@/utils/cn';

/**
 * Minimal, dependency-free renderer for the lightweight markdown the agent
 * returns (headings, bullets, bold, inline code). Text is always rendered as
 * React nodes, so it is escaped by default.
 */
function renderInline(text: string): ReactNode[] {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, index) => {
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
      return (
        <strong key={index} className="font-semibold text-slate-900">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith('`') && part.endsWith('`') && part.length > 2) {
      return (
        <code key={index} className="rounded bg-slate-100 px-1 py-0.5 font-mono text-[0.85em] text-primary-700">
          {part.slice(1, -1)}
        </code>
      );
    }
    return <span key={index}>{part}</span>;
  });
}

export function MarkdownText({ content, className }: { content: string; className?: string }) {
  const lines = (content || '').split(/\r?\n/);
  const blocks: ReactNode[] = [];
  let bullets: string[] = [];

  const flushBullets = () => {
    if (!bullets.length) return;
    blocks.push(
      <ul key={`ul-${blocks.length}`} className="list-disc space-y-1.5 pl-5 marker:text-primary-400">
        {bullets.map((item, index) => (
          <li key={index}>{renderInline(item)}</li>
        ))}
      </ul>,
    );
    bullets = [];
  };

  lines.forEach((raw, index) => {
    const line = raw.trimEnd();
    if (!line.trim()) {
      flushBullets();
      return;
    }
    if (/^[-*]\s+/.test(line)) {
      bullets.push(line.replace(/^[-*]\s+/, ''));
      return;
    }
    flushBullets();
    if (/^###\s+/.test(line)) {
      blocks.push(
        <h4 key={index} className="mt-4 text-sm font-bold text-slate-900">
          {renderInline(line.replace(/^###\s+/, ''))}
        </h4>,
      );
    } else if (/^##\s+/.test(line)) {
      blocks.push(
        <h3 key={index} className="mt-4 text-[15px] font-bold text-slate-900">
          {renderInline(line.replace(/^##\s+/, ''))}
        </h3>,
      );
    } else if (/^#\s+/.test(line)) {
      blocks.push(
        <h2 key={index} className="mt-3 text-base font-bold text-slate-900">
          {renderInline(line.replace(/^#\s+/, ''))}
        </h2>,
      );
    } else if (/^\d+[.)]\s+/.test(line)) {
      blocks.push(
        <p key={index} className="pl-1">
          {renderInline(line)}
        </p>,
      );
    } else {
      blocks.push(<p key={index}>{renderInline(line)}</p>);
    }
  });
  flushBullets();

  return <div className={cn('space-y-2.5 text-sm leading-relaxed text-slate-700', className)}>{blocks}</div>;
}
