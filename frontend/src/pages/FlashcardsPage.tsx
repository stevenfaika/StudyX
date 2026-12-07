import {
  CalendarDays,
  Layers,
  Loader2,
  Plus,
  Sparkles,
  Trash2,
} from 'lucide-react';
import { useState } from 'react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardHeader } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { Field, Input, Select, Textarea } from '@/components/ui/Field';
import { Modal } from '@/components/ui/Modal';
import { PageHeader } from '@/components/ui/PageHeader';
import { Pagination } from '@/components/ui/Pagination';
import { Skeleton } from '@/components/ui/Spinner';
import { AgentMeta } from '@/features/agent/AgentMeta';
import { FlashcardViewer } from '@/features/flashcards/FlashcardViewer';
import { useToast } from '@/context/ToastContext';
import { useAsync } from '@/hooks/useAsync';
import { agentService } from '@/services/agent.service';
import { documentsService } from '@/services/documents.service';
import { flashcardsService } from '@/services/flashcards.service';
import type { AgentChatResponse, FlashcardSet, FlashcardSetDetail } from '@/types';
import { extractApiMessage } from '@/utils/errors';
import { formatDate } from '@/utils/format';

export function FlashcardsPage() {
  const { pushToast } = useToast();
  const [page, setPage] = useState(1);
  const sets = useAsync(() => flashcardsService.listSets({ page, page_size: 12 }), [page]);
  const documents = useAsync(() => documentsService.list({ page: 1, page_size: 100 }), []);

  const [activeSet, setActiveSet] = useState<FlashcardSetDetail | null>(null);
  const [loadingSetId, setLoadingSetId] = useState<number | null>(null);
  const [setError, setSetError] = useState<string | null>(null);

  const [createOpen, setCreateOpen] = useState(false);
  const [sourceMode, setSourceMode] = useState<'text' | 'document'>('text');
  const [sourceText, setSourceText] = useState('');
  const [documentId, setDocumentId] = useState('');
  const [topic, setTopic] = useState('');
  const [title, setTitle] = useState('');
  const [count, setCount] = useState('10');
  const [difficulty, setDifficulty] = useState('medium');
  const [generating, setGenerating] = useState(false);
  const [generated, setGenerated] = useState<AgentChatResponse | null>(null);
  const [generateError, setGenerateError] = useState<string | null>(null);

  const [deleteTarget, setDeleteTarget] = useState<FlashcardSet | null>(null);
  const [deleting, setDeleting] = useState(false);

  const openSet = async (set: FlashcardSet) => {
    setSetError(null);
    setLoadingSetId(set.id);
    try {
      const detail = await flashcardsService.getSet(set.id);
      setActiveSet(detail);
    } catch (error) {
      setSetError(extractApiMessage(error));
    } finally {
      setLoadingSetId(null);
    }
  };

  const resetCreateForm = () => {
    setSourceMode('text');
    setSourceText('');
    setDocumentId('');
    setTopic('');
    setTitle('');
    setCount('10');
    setDifficulty('medium');
    setGenerateError(null);
    setGenerated(null);
  };

  const handleGenerate = async () => {
    setGenerateError(null);
    const trimmed = sourceText.trim();
    const docId = documentId ? Number(documentId) : null;

    if (sourceMode === 'text' && trimmed.length < 20) {
      setGenerateError('Paste at least 20 characters of study material.');
      return;
    }
    if (sourceMode === 'document' && !docId) {
      setGenerateError('Select a document from your library.');
      return;
    }

    setGenerating(true);
    setGenerated(null);
    try {
      const result = await agentService.chat({
        message: `Create flashcards${topic.trim() ? ` about ${topic.trim()}` : ''}.`,
        options: {
          ...(sourceMode === 'text' ? { source_text: trimmed } : {}),
          ...(sourceMode === 'document' && docId ? { document_id: docId } : {}),
          ...(topic.trim() ? { topic: topic.trim() } : {}),
          ...(title.trim() ? { title: title.trim() } : {}),
          count: Number(count),
          difficulty,
        },
      });
      setGenerated(result);
      if (result.success) {
        pushToast('Flashcard set generated and saved.', 'success');
        sets.reload();
      }
    } catch (error) {
      setGenerateError(extractApiMessage(error, 'Flashcards could not be generated.'));
    } finally {
      setGenerating(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await flashcardsService.removeSet(deleteTarget.id);
      pushToast('Flashcard set deleted.', 'success');
      setDeleteTarget(null);
      sets.reload();
      if (activeSet?.id === deleteTarget.id) setActiveSet(null);
    } catch (error) {
      pushToast(extractApiMessage(error), 'error');
    } finally {
      setDeleting(false);
    }
  };

  if (activeSet) {
    return (
      <div className="space-y-5">
        <PageHeader
          eyebrow="Review"
          title="Flashcards"
          subtitle="Flip each card, then mark whether you remembered it. The backend reschedules it using spaced repetition."
        />
        <Card className="p-5 sm:p-7">
          <FlashcardViewer
            set={activeSet}
            onExit={() => setActiveSet(null)}
            onChanged={() => sets.reload()}
          />
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Active recall"
        title="Flashcards"
        subtitle="Generate flashcard sets from your study material, then review them with spaced repetition."
        actions={
          <Button
            leftIcon={<Plus className="h-4 w-4" />}
            onClick={() => {
              resetCreateForm();
              setCreateOpen(true);
            }}
          >
            New flashcard set
          </Button>
        }
      />

      {setError ? (
        <Alert tone="danger" title="Could not open that set" onDismiss={() => setSetError(null)}>
          {setError}
        </Alert>
      ) : null}

      {sets.loading ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {[0, 1, 2, 3, 4, 5].map((index) => (
            <Skeleton key={index} className="h-40" />
          ))}
        </div>
      ) : sets.error ? (
        <ErrorState message={sets.error} onRetry={sets.reload} />
      ) : sets.data && sets.data.items.length ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {sets.data.items.map((set) => (
              <Card key={set.id} className="flex flex-col p-5 transition hover:border-primary-200 hover:shadow-glow">
                <div className="flex items-start justify-between gap-3">
                  <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-50 text-sky-600 ring-1 ring-sky-100">
                    <Layers className="h-5 w-5" />
                  </span>
                  <button
                    type="button"
                    aria-label={`Delete ${set.title}`}
                    onClick={() => setDeleteTarget(set)}
                    className="rounded-lg p-1.5 text-slate-300 transition hover:bg-rose-50 hover:text-rose-600"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
                <h3 className="mt-3 line-clamp-2 text-sm font-bold text-slate-900">{set.title}</h3>
                <div className="mt-2 flex flex-wrap items-center gap-1.5">
                  <Badge tone="primary">{set.card_count} cards</Badge>
                  <Badge tone="neutral">
                    <CalendarDays className="h-3 w-3" /> {formatDate(set.created_at)}
                  </Badge>
                </div>
                <div className="mt-auto pt-4">
                  <Button
                    fullWidth
                    size="sm"
                    loading={loadingSetId === set.id}
                    onClick={() => void openSet(set)}
                  >
                    Study this set
                  </Button>
                </div>
              </Card>
            ))}
          </div>
          <Pagination
            page={sets.data.meta.page}
            totalPages={sets.data.meta.total_pages}
            onChange={(next) => setPage(next)}
          />
        </>
      ) : (
        <Card className="p-2">
          <EmptyState
            icon={Layers}
            title="No flashcard sets yet"
            description="Generate a set from pasted notes or one of your uploaded documents. Every card is stored in your account."
            action={
              <Button
                leftIcon={<Plus className="h-4 w-4" />}
                onClick={() => {
                  resetCreateForm();
                  setCreateOpen(true);
                }}
              >
                Create your first set
              </Button>
            }
          />
        </Card>
      )}

      <Modal
        open={createOpen}
        onClose={() => {
          if (!generating) setCreateOpen(false);
        }}
        title="Create a flashcard set"
        description="Generation is handled by the FlashcardSkill (agent), and cards are persisted in the backend."
        size="lg"
        footer={
          <>
            <Button variant="secondary" onClick={() => setCreateOpen(false)} disabled={generating}>
              {generated ? 'Done' : 'Cancel'}
            </Button>
            {!generated ? (
              <Button
                loading={generating}
                onClick={() => void handleGenerate()}
                leftIcon={<Sparkles className="h-4 w-4" />}
              >
                Generate flashcards
              </Button>
            ) : (
              <Button
                onClick={() => {
                  setCreateOpen(false);
                  sets.reload();
                }}
              >
                View my sets
              </Button>
            )}
          </>
        }
      >
        {generateError ? (
          <Alert tone="danger" className="mb-4" onDismiss={() => setGenerateError(null)}>
            {generateError}
          </Alert>
        ) : null}

        {generated ? (
          <div className="space-y-4">
            <AgentMeta meta={generated} />
            <div className="rounded-xl border border-slate-100 bg-slate-50/70 px-4 py-3">
              <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-700">{generated.response}</p>
            </div>
          </div>
        ) : generating ? (
          <div className="flex min-h-[220px] flex-col items-center justify-center gap-3 text-center">
            <Loader2 className="h-7 w-7 animate-spin text-primary-500" />
            <p className="text-sm font-semibold text-slate-800">Generating flashcards…</p>
            <p className="max-w-sm text-xs text-slate-500">
              The agent is extracting key terms and building question / answer pairs.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-1 text-xs">
              <button
                type="button"
                onClick={() => setSourceMode('text')}
                className={`rounded-lg px-3 py-1.5 font-semibold transition ${
                  sourceMode === 'text' ? 'bg-white text-primary-700 shadow-sm' : 'text-slate-500'
                }`}
              >
                Paste text
              </button>
              <button
                type="button"
                onClick={() => setSourceMode('document')}
                className={`rounded-lg px-3 py-1.5 font-semibold transition ${
                  sourceMode === 'document' ? 'bg-white text-primary-700 shadow-sm' : 'text-slate-500'
                }`}
              >
                My document
              </button>
            </div>

            {sourceMode === 'text' ? (
              <Field label="Study material" htmlFor="fc-source" hint={`${sourceText.length}/20000 characters`}>
                <Textarea
                  id="fc-source"
                  rows={7}
                  maxLength={20000}
                  placeholder="Paste the passage you want to turn into flashcards…"
                  value={sourceText}
                  onChange={(event) => setSourceText(event.target.value)}
                />
              </Field>
            ) : (
              <Field
                label="Document"
                htmlFor="fc-document"
                hint={
                  documents.data?.items.length
                    ? 'Only your own documents are listed.'
                    : 'Upload a document from My Documents first.'
                }
              >
                <Select
                  id="fc-document"
                  value={documentId}
                  onChange={(event) => setDocumentId(event.target.value)}
                >
                  <option value="">Select a document…</option>
                  {(documents.data?.items ?? []).map((doc) => (
                    <option key={doc.id} value={doc.id}>
                      {doc.filename}
                    </option>
                  ))}
                </Select>
              </Field>
            )}

            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Topic" htmlFor="fc-topic" hint="Optional — used for the title and focus.">
                <Input
                  id="fc-topic"
                  value={topic}
                  placeholder="e.g. Cell biology"
                  onChange={(event) => setTopic(event.target.value)}
                />
              </Field>
              <Field label="Set title" htmlFor="fc-title" hint="Optional.">
                <Input
                  id="fc-title"
                  value={title}
                  maxLength={200}
                  placeholder="e.g. Biology midterm deck"
                  onChange={(event) => setTitle(event.target.value)}
                />
              </Field>
              <Field label="Number of cards" htmlFor="fc-count">
                <Select id="fc-count" value={count} onChange={(event) => setCount(event.target.value)}>
                  {[5, 10, 15, 20].map((value) => (
                    <option key={value} value={value}>
                      {value} cards
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Difficulty" htmlFor="fc-difficulty">
                <Select
                  id="fc-difficulty"
                  value={difficulty}
                  onChange={(event) => setDifficulty(event.target.value)}
                >
                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                </Select>
              </Field>
            </div>
          </div>
        )}
      </Modal>

      <Modal
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title="Delete flashcard set"
        description={deleteTarget ? `"${deleteTarget.title}" will be removed with all of its cards.` : undefined}
        size="sm"
        footer={
          <>
            <Button variant="secondary" onClick={() => setDeleteTarget(null)} disabled={deleting}>
              Cancel
            </Button>
            <Button variant="danger" loading={deleting} onClick={() => void handleDelete()}>
              Delete set
            </Button>
          </>
        }
      >
        <p className="text-sm text-slate-600">
          Quiz scores and topic mastery are not affected. This action cannot be undone.
        </p>
      </Modal>
    </div>
  );
}
