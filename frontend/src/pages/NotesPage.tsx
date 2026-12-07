import {
  ChevronRight,
  FileText,
  Loader2,
  NotebookPen,
  Pencil,
  Plus,
  Save,
  Search,
  Sparkles,
  StickyNote,
  Trash2,
  X,
} from 'lucide-react';
import { useMemo, useState } from 'react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardHeader } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { Field, Input, Select, Textarea } from '@/components/ui/Field';
import { MarkdownText } from '@/components/ui/MarkdownText';
import { Modal } from '@/components/ui/Modal';
import { PageHeader } from '@/components/ui/PageHeader';
import { Skeleton } from '@/components/ui/Spinner';
import { AgentResultCard } from '@/features/agent/AgentResultCard';
import { useToast } from '@/context/ToastContext';
import { useAsync } from '@/hooks/useAsync';
import { agentService } from '@/services/agent.service';
import { documentsService } from '@/services/documents.service';
import { notesService } from '@/services/notes.service';
import type { AgentChatResponse, Note } from '@/types';
import { extractApiMessage } from '@/utils/errors';
import { formatDate, formatRelative, humanize } from '@/utils/format';

function splitTerms(value: string | null | undefined): string[] {
  if (!value) return [];
  return value
    .split(/[,;|]/)
    .map((term) => term.trim())
    .filter(Boolean);
}

export function NotesPage() {
  const { pushToast } = useToast();
  const [sourceMode, setSourceMode] = useState<'text' | 'document'>('text');
  const [sourceText, setSourceText] = useState('');
  const [documentId, setDocumentId] = useState<string>('');
  const [topic, setTopic] = useState('');
  const [title, setTitle] = useState('');
  const [generating, setGenerating] = useState(false);
  const [generated, setGenerated] = useState<AgentChatResponse | null>(null);
  const [generateError, setGenerateError] = useState<string | null>(null);

  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<Note | null>(null);
  const [editing, setEditing] = useState(false);
  const [editTitle, setEditTitle] = useState('');
  const [editContent, setEditContent] = useState('');
  const [savingNote, setSavingNote] = useState(false);
  const [deletingNote, setDeletingNote] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [noteError, setNoteError] = useState<string | null>(null);

  const documents = useAsync(() => documentsService.list({ page: 1, page_size: 100 }), []);
  const notes = useAsync(() => notesService.list({ page: 1, page_size: 100 }), []);

  const filteredNotes = useMemo(() => {
    const items = notes.data?.items ?? [];
    const query = search.trim().toLowerCase();
    if (!query) return items;
    return items.filter((note) =>
      [note.title, note.content, note.topic_tags, note.key_terms]
        .filter(Boolean)
        .some((field) => field.toLowerCase().includes(query)),
    );
  }, [notes.data, search]);

  const resetForm = () => {
    setSourceText('');
    setDocumentId('');
    setTopic('');
    setTitle('');
    setSourceMode('text');
    setGenerateError(null);
  };

  const handleGenerate = async () => {
    setGenerateError(null);
    const trimmedText = sourceText.trim();
    const docId = documentId ? Number(documentId) : null;

    if (sourceMode === 'text' && trimmedText.length < 20) {
      setGenerateError('Paste at least 20 characters of source material so the agent has something to work with.');
      return;
    }
    if (sourceMode === 'document' && !docId) {
      setGenerateError('Select one of your uploaded documents first.');
      return;
    }

    setGenerating(true);
    setGenerated(null);
    try {
      const result = await agentService.chat({
        message: `Generate study notes${topic.trim() ? ` about ${topic.trim()}` : ''}.`,
        options: {
          ...(sourceMode === 'text' ? { source_text: trimmedText } : {}),
          ...(sourceMode === 'document' && docId ? { document_id: docId } : {}),
          ...(topic.trim() ? { topic: topic.trim() } : {}),
          ...(title.trim() ? { title: title.trim() } : {}),
        },
      });
      setGenerated(result);
      if (result.success) {
        pushToast('Notes generated and saved to your library.', 'success');
        notes.reload();
      }
    } catch (error) {
      setGenerateError(extractApiMessage(error, 'Notes could not be generated.'));
    } finally {
      setGenerating(false);
    }
  };

  const openNote = async (note: Note) => {
    setNoteError(null);
    setConfirmDelete(false);
    setEditing(false);
    setSelected(note);
    setEditTitle(note.title);
    setEditContent(note.content);
    try {
      const fresh = await notesService.get(note.id);
      setSelected(fresh);
      setEditTitle(fresh.title);
      setEditContent(fresh.content);
    } catch (error) {
      setNoteError(extractApiMessage(error));
    }
  };

  const saveNote = async () => {
    if (!selected) return;
    if (!editTitle.trim()) {
      setNoteError('A note title is required.');
      return;
    }
    setSavingNote(true);
    setNoteError(null);
    try {
      const updated = await notesService.update(selected.id, {
        title: editTitle.trim(),
        content: editContent,
      });
      setSelected(updated);
      setEditing(false);
      notes.reload();
      pushToast('Note updated.', 'success');
    } catch (error) {
      setNoteError(extractApiMessage(error));
    } finally {
      setSavingNote(false);
    }
  };

  const deleteNote = async () => {
    if (!selected) return;
    setDeletingNote(true);
    setNoteError(null);
    try {
      await notesService.remove(selected.id);
      setSelected(null);
      setConfirmDelete(false);
      notes.reload();
      pushToast('Note deleted.', 'success');
    } catch (error) {
      setNoteError(extractApiMessage(error));
    } finally {
      setDeletingNote(false);
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Generate"
        title="AI Notes"
        subtitle="Turn pasted material or one of your uploaded documents into structured study notes, then edit and revisit them anytime."
      />

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
        <div className="space-y-5">
          <Card>
            <CardHeader
              title="Create notes"
              description="Generation runs through the AINotesSkill, which saves the note automatically."
              actions={<Badge tone="primary">Agent</Badge>}
            />
            <div className="space-y-4 p-5 pt-4">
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
                <Field
                  label="Source material"
                  htmlFor="sourceText"
                  hint={`${sourceText.length}/20000 characters`}
                >
                  <Textarea
                    id="sourceText"
                    rows={8}
                    maxLength={20000}
                    placeholder="Paste lecture notes, a textbook passage, or an article you want converted into study notes…"
                    value={sourceText}
                    onChange={(event) => setSourceText(event.target.value)}
                  />
                </Field>
              ) : (
                <Field
                  label="Document"
                  htmlFor="documentId"
                  hint={
                    documents.loading
                      ? 'Loading your documents…'
                      : documents.data?.items.length
                        ? 'Only documents owned by your account are available.'
                        : 'Upload a document first from My Documents.'
                  }
                >
                  <Select
                    id="documentId"
                    value={documentId}
                    onChange={(event) => setDocumentId(event.target.value)}
                  >
                    <option value="">Select a document…</option>
                    {(documents.data?.items ?? []).map((doc) => (
                      <option key={doc.id} value={doc.id}>
                        {doc.filename}
                        {doc.course_tag ? ` · ${doc.course_tag}` : ''}
                      </option>
                    ))}
                  </Select>
                </Field>
              )}

              <div className="grid gap-4 sm:grid-cols-2">
                <Field label="Topic" htmlFor="topic" hint="Optional — guides the note title and focus.">
                  <Input
                    id="topic"
                    placeholder="e.g. Photosynthesis"
                    value={topic}
                    onChange={(event) => setTopic(event.target.value)}
                  />
                </Field>
                <Field label="Title" htmlFor="noteTitle" hint="Optional — defaults to the topic.">
                  <Input
                    id="noteTitle"
                    placeholder="e.g. Biology Week 4"
                    maxLength={200}
                    value={title}
                    onChange={(event) => setTitle(event.target.value)}
                  />
                </Field>
              </div>

              {generateError ? (
                <Alert tone="danger" title="Generation failed" onDismiss={() => setGenerateError(null)}>
                  {generateError}
                </Alert>
              ) : null}

              <div className="flex flex-wrap items-center gap-2">
                <Button
                  onClick={() => void handleGenerate()}
                  loading={generating}
                  leftIcon={<Sparkles className="h-4 w-4" />}
                >
                  Generate notes
                </Button>
                <Button variant="ghost" onClick={resetForm} disabled={generating} leftIcon={<X className="h-4 w-4" />}>
                  Clear form
                </Button>
              </div>
              <p className="text-[11px] leading-relaxed text-slate-400">
                Style presets are not exposed by the notes skill, so no style selector is shown. The
                legacy <code className="rounded bg-slate-100 px-1">POST /api/notes/generate</code> endpoint is
                still a Step-3 placeholder and is intentionally not used.
              </p>
            </div>
          </Card>

          {generating ? (
            <Card className="flex min-h-[220px] flex-col items-center justify-center gap-3 p-8 text-center">
              <Loader2 className="h-7 w-7 animate-spin text-primary-500" />
              <p className="text-sm font-semibold text-slate-800">Building structured notes…</p>
              <p className="max-w-sm text-xs text-slate-500">
                The agent is reading your source material and outlining headings and key concepts.
              </p>
            </Card>
          ) : generated ? (
            <AgentResultCard
              response={generated}
              title="Generated notes"
              description="This note was also saved to your library on the right."
            />
          ) : null}
        </div>

        <Card className="flex max-h-[calc(100vh-11rem)] flex-col">
          <CardHeader
            title="Saved notes"
            description={`${notes.data?.meta.total ?? 0} note${(notes.data?.meta.total ?? 0) === 1 ? '' : 's'} in your library`}
            actions={
              <div className="relative">
                <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                <input
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="Search notes…"
                  aria-label="Search notes"
                  className="h-8 w-40 rounded-lg border border-slate-200 bg-slate-50 pl-8 pr-2 text-xs outline-none focus:border-primary-300 focus:bg-white sm:w-52"
                />
              </div>
            }
          />
          <div className="min-h-0 flex-1 overflow-y-auto p-5 pt-3">
            {notes.loading ? (
              <div className="space-y-2">
                {[0, 1, 2, 3].map((index) => (
                  <Skeleton key={index} className="h-20" />
                ))}
              </div>
            ) : notes.error ? (
              <ErrorState message={notes.error} onRetry={notes.reload} />
            ) : filteredNotes.length ? (
              <ul className="space-y-2">
                {filteredNotes.map((note) => {
                  const terms = splitTerms(note.key_terms);
                  return (
                    <li key={note.id}>
                      <button
                        type="button"
                        onClick={() => void openNote(note)}
                        className="group w-full rounded-xl border border-slate-100 bg-white px-4 py-3 text-left transition hover:border-primary-200 hover:bg-primary-50/30"
                      >
                        <div className="flex items-start justify-between gap-3">
                          <div className="min-w-0">
                            <p className="truncate text-sm font-semibold text-slate-800">{note.title}</p>
                            <p className="mt-0.5 line-clamp-2 text-[11px] leading-relaxed text-slate-400">
                              {note.content.replace(/[#*`]/g, '').slice(0, 140)}
                            </p>
                          </div>
                          <ChevronRight className="mt-1 h-4 w-4 shrink-0 text-slate-300 group-hover:text-primary-500" />
                        </div>
                        <div className="mt-2 flex flex-wrap items-center gap-1.5">
                          <Badge tone="primary">{humanize(note.style)}</Badge>
                          {terms.slice(0, 3).map((term) => (
                            <Badge key={term} tone="neutral">
                              {term}
                            </Badge>
                          ))}
                          <span className="ml-auto text-[10px] text-slate-400">
                            {formatRelative(note.created_at)}
                          </span>
                        </div>
                      </button>
                    </li>
                  );
                })}
              </ul>
            ) : search ? (
              <EmptyState
                icon={Search}
                title="No notes match your search"
                description="Try a different keyword or clear the search field."
                className="border-0 bg-transparent"
              />
            ) : (
              <EmptyState
                icon={StickyNote}
                title="No saved notes yet"
                description="Generate notes from pasted text or an uploaded document and they will appear here."
                className="border-0 bg-transparent"
              />
            )}
          </div>
        </Card>
      </div>

      <Modal
        open={Boolean(selected)}
        onClose={() => setSelected(null)}
        title={editing ? 'Edit note' : selected?.title ?? 'Note'}
        description={
          selected
            ? `${humanize(selected.style)} · created ${formatDate(selected.created_at)}${
                selected.is_edited ? ' · edited' : ''
              }`
            : undefined
        }
        size="lg"
        footer={
          selected ? (
            editing ? (
              <>
                <Button variant="secondary" onClick={() => setEditing(false)} disabled={savingNote}>
                  Cancel
                </Button>
                <Button onClick={() => void saveNote()} loading={savingNote} leftIcon={<Save className="h-4 w-4" />}>
                  Save changes
                </Button>
              </>
            ) : (
              <>
                <Button
                  variant="secondary"
                  leftIcon={<Pencil className="h-4 w-4" />}
                  onClick={() => setEditing(true)}
                >
                  Edit
                </Button>
                <Button
                  variant="secondary"
                  className="text-rose-600"
                  leftIcon={<Trash2 className="h-4 w-4" />}
                  onClick={() => setConfirmDelete(true)}
                >
                  Delete
                </Button>
              </>
            )
          ) : null
        }
      >
        {noteError ? (
          <Alert tone="danger" className="mb-3" onDismiss={() => setNoteError(null)}>
            {noteError}
          </Alert>
        ) : null}

        {confirmDelete ? (
          <Alert tone="warning" title="Delete this note?" className="mb-4">
            <p>This permanently removes the note from your account.</p>
            <div className="mt-2 flex gap-2">
              <Button size="sm" variant="danger" loading={deletingNote} onClick={() => void deleteNote()}>
                Yes, delete
              </Button>
              <Button size="sm" variant="secondary" onClick={() => setConfirmDelete(false)}>
                Cancel
              </Button>
            </div>
          </Alert>
        ) : null}

        {selected ? (
          editing ? (
            <div className="space-y-4">
              <Field label="Title" htmlFor="edit-note-title" required>
                <Input
                  id="edit-note-title"
                  value={editTitle}
                  maxLength={255}
                  onChange={(event) => setEditTitle(event.target.value)}
                />
              </Field>
              <Field label="Content" htmlFor="edit-note-content" hint="Markdown headings and bullet lists are supported.">
                <Textarea
                  id="edit-note-content"
                  rows={14}
                  className="font-mono text-xs"
                  value={editContent}
                  onChange={(event) => setEditContent(event.target.value)}
                />
              </Field>
            </div>
          ) : (
            <div className="space-y-4">
              <MarkdownText content={selected.content} />
              {splitTerms(selected.key_terms).length ? (
                <div>
                  <p className="mb-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-400">
                    Key concepts
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {splitTerms(selected.key_terms).map((term) => (
                      <Badge key={term} tone="info">
                        {term}
                      </Badge>
                    ))}
                  </div>
                </div>
              ) : null}
              {splitTerms(selected.topic_tags).length ? (
                <div>
                  <p className="mb-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-400">Topics</p>
                  <div className="flex flex-wrap gap-1.5">
                    {splitTerms(selected.topic_tags).map((tag) => (
                      <Badge key={tag} tone="neutral">
                        {tag}
                      </Badge>
                    ))}
                  </div>
                </div>
              ) : null}
              {selected.source_document_id ? (
                <p className="flex items-center gap-1.5 text-[11px] text-slate-400">
                  <FileText className="h-3.5 w-3.5" /> Source document #{selected.source_document_id}
                </p>
              ) : null}
            </div>
          )
        ) : null}
      </Modal>
    </div>
  );
}
