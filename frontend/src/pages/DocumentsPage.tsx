import {
  Download,
  FileText,
  FileWarning,
  FolderOpen,
  Info,
  Search,
  Trash2,
  Upload,
} from 'lucide-react';
import { useDeferredValue, useEffect, useMemo, useState } from 'react';
import type { FormEvent } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { Input } from '@/components/ui/Field';
import { Modal } from '@/components/ui/Modal';
import { PageHeader } from '@/components/ui/PageHeader';
import { Pagination } from '@/components/ui/Pagination';
import { Skeleton } from '@/components/ui/Spinner';
import { UploadDocumentModal } from '@/features/documents/UploadDocumentModal';
import { useToast } from '@/context/ToastContext';
import { useAsync } from '@/hooks/useAsync';
import { documentsService } from '@/services/documents.service';
import type { StudyDocument } from '@/types';
import { extractApiMessage } from '@/utils/errors';
import { formatBytes, formatDateTime } from '@/utils/format';

export function DocumentsPage() {
  const { pushToast } = useToast();
  const [params, setParams] = useSearchParams();
  const [search, setSearch] = useState(() => params.get('q') ?? '');
  const [courseDraft, setCourseDraft] = useState('');
  const [courseTag, setCourseTag] = useState('');
  const [page, setPage] = useState(1);

  const [uploadOpen, setUploadOpen] = useState(false);
  const [selected, setSelected] = useState<StudyDocument | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<StudyDocument | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [downloading, setDownloading] = useState<number | null>(null);

  const deferredSearch = useDeferredValue(search.trim());

  const documents = useAsync(
    () =>
      documentsService.list({
        page,
        page_size: 20,
        ...(courseTag ? { course_tag: courseTag } : {}),
        ...(deferredSearch ? { q: deferredSearch } : {}),
      }),
    [page, courseTag, deferredSearch],
  );

  useEffect(() => {
    setSearch(params.get('q') ?? '');
    setPage(1);
  }, [params]);

  const filtered = useMemo(() => {
    const items = documents.data?.items ?? [];
    const query = search.trim().toLowerCase();
    if (!query) return items;
    return items.filter((doc) =>
      [doc.filename, doc.course_tag, doc.topic_tags]
        .filter(Boolean)
        .some((value) => value.toLowerCase().includes(query)),
    );
  }, [documents.data, search]);

  const handleDownload = async (doc: StudyDocument) => {
    setDownloading(doc.id);
    try {
      await documentsService.download(doc);
    } catch (error) {
      pushToast(extractApiMessage(error, 'The file could not be downloaded.'), 'error');
    } finally {
      setDownloading(null);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await documentsService.remove(deleteTarget.id);
      pushToast('Document deleted.', 'success');
      setDeleteTarget(null);
      if (selected?.id === deleteTarget.id) setSelected(null);
      documents.reload();
    } catch (error) {
      pushToast(extractApiMessage(error), 'error');
    } finally {
      setDeleting(false);
    }
  };

  const applyCourseTag = (event: FormEvent) => {
    event.preventDefault();
    setCourseTag(courseDraft.trim());
    setPage(1);
  };

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Library"
        title="My Documents"
        subtitle="Upload lecture material, search your library, and manage the files the AI agent can read."
        actions={
          <Button leftIcon={<Upload className="h-4 w-4" />} onClick={() => setUploadOpen(true)}>
            Upload document
          </Button>
        }
      />

      <Card className="p-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="relative w-full lg:max-w-sm">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <Input
              value={search}
              onChange={(event) => {
                setSearch(event.target.value);
                setPage(1);
                const next = new URLSearchParams(params);
                if (event.target.value) next.set('q', event.target.value);
                else next.delete('q');
                setParams(next, { replace: true });
              }}
              placeholder="Search by file name, course, or topic tag…"
              aria-label="Search my documents"
              className="pl-9"
            />
          </div>
          <form onSubmit={applyCourseTag} className="flex flex-wrap items-center gap-2">
            <Input
              value={courseDraft}
              onChange={(event) => setCourseDraft(event.target.value)}
              placeholder="Filter by course tag"
              aria-label="Filter by course tag"
              maxLength={100}
              className="h-10 w-44"
            />
            <Button type="submit" variant="secondary" size="md">
              Apply filter
            </Button>
            {courseTag ? (
              <Button
                type="button"
                variant="ghost"
                size="md"
                onClick={() => {
                  setCourseTag('');
                  setCourseDraft('');
                  setPage(1);
                }}
              >
                Clear
              </Button>
            ) : null}
          </form>
        </div>
        <p className="mt-2 flex items-center gap-1 text-[11px] text-slate-400">
          <Info className="h-3 w-3" /> Keyword search and course-tag filtering both run on the server
          across all of your documents.
        </p>
      </Card>

      {documents.loading ? (
        <div className="space-y-2">
          {[0, 1, 2, 3].map((index) => (
            <Skeleton key={index} className="h-16" />
          ))}
        </div>
      ) : documents.error ? (
        <ErrorState message={documents.error} onRetry={documents.reload} />
      ) : documents.data && documents.data.items.length ? (
        <>
          <Card className="overflow-hidden">
            <div className="hidden grid-cols-[minmax(0,2.2fr)_1fr_1fr_1fr_auto] gap-3 border-b border-slate-100 px-5 py-3 text-[10px] font-bold uppercase tracking-wide text-slate-400 md:grid">
              <span>Document</span>
              <span>Course</span>
              <span>Size / words</span>
              <span>Uploaded</span>
              <span className="text-right">Actions</span>
            </div>
            <ul className="divide-y divide-slate-100">
              {filtered.map((doc) => (
                <li
                  key={doc.id}
                  className="grid gap-2 px-5 py-4 md:grid-cols-[minmax(0,2.2fr)_1fr_1fr_1fr_auto] md:items-center md:gap-3"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary-50 text-primary-600 ring-1 ring-primary-100">
                      <FileText className="h-4 w-4" />
                    </span>
                    <div className="min-w-0">
                      <p className="truncate text-xs font-semibold text-slate-800">{doc.filename}</p>
                      <p className="text-[10px] uppercase tracking-wide text-slate-400">
                        {doc.mime_type || 'unknown type'}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5 md:block">
                    {doc.course_tag ? <Badge tone="primary">{doc.course_tag}</Badge> : <span className="text-[11px] text-slate-400">—</span>}
                  </div>
                  <p className="text-[11px] text-slate-500">
                    {formatBytes(doc.file_size_bytes)} · {doc.word_count.toLocaleString()} words
                  </p>
                  <p className="text-[11px] text-slate-500">{formatDateTime(doc.created_at)}</p>
                  <div className="flex items-center gap-1 md:justify-end">
                    <Badge tone={doc.word_count > 0 ? 'success' : 'warning'}>
                      {doc.word_count > 0 ? 'Text extracted' : 'No text extracted'}
                    </Badge>
                    <Button size="sm" variant="ghost" onClick={() => setSelected(doc)}>
                      Open
                    </Button>
                    <button
                      type="button"
                      aria-label={`Delete ${doc.filename}`}
                      onClick={() => setDeleteTarget(doc)}
                      className="rounded-lg p-1.5 text-slate-300 transition hover:bg-rose-50 hover:text-rose-600"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          </Card>
          {filtered.length === 0 ? (
            <p className="text-center text-xs text-slate-400">No documents on this page match “{search}”.</p>
          ) : null}
          <Pagination
            page={documents.data.meta.page}
            totalPages={documents.data.meta.total_pages}
            onChange={(next) => setPage(next)}
          />
        </>
      ) : (
        <Card className="p-2">
          <EmptyState
            icon={FolderOpen}
            title={courseTag ? `No documents tagged “${courseTag}”` : 'No documents uploaded yet'}
            description={
              courseTag
                ? 'Try clearing the course filter or upload a document with this course tag.'
                : 'Upload a PDF, TXT, or Markdown file. StudyX extracts the text so the agent can use it for notes, flashcards, and quizzes.'
            }
            action={
              <Button leftIcon={<Upload className="h-4 w-4" />} onClick={() => setUploadOpen(true)}>
                Upload a document
              </Button>
            }
          />
        </Card>
      )}

      <UploadDocumentModal
        open={uploadOpen}
        onClose={() => setUploadOpen(false)}
        onUploaded={(doc) => {
          setUploadOpen(false);
          documents.reload();
          pushToast(`“${doc.filename}” uploaded successfully.`, 'success');
        }}
      />

      <Modal
        open={Boolean(selected)}
        onClose={() => setSelected(null)}
        title={selected?.filename ?? 'Document'}
        description="Document metadata returned by the StudyX backend."
        footer={
          selected ? (
            <>
              <Button
                variant="secondary"
                leftIcon={<Download className="h-4 w-4" />}
                loading={downloading === selected.id}
                onClick={() => void handleDownload(selected)}
              >
                Download file
              </Button>
              <Button
                variant="danger"
                leftIcon={<Trash2 className="h-4 w-4" />}
                onClick={() => setDeleteTarget(selected)}
              >
                Delete
              </Button>
            </>
          ) : null
        }
      >
        {selected ? (
          <dl className="grid gap-3 text-xs sm:grid-cols-2">
            <Meta label="Document ID" value={`#${selected.id}`} />
            <Meta label="File name" value={selected.filename} />
            <Meta label="Course tag" value={selected.course_tag || '—'} />
            <Meta label="Topic tags" value={selected.topic_tags || '—'} />
            <Meta label="MIME type" value={selected.mime_type || '—'} />
            <Meta label="File size" value={formatBytes(selected.file_size_bytes)} />
            <Meta label="Extracted words" value={selected.word_count.toLocaleString()} />
            <Meta label="Uploaded" value={formatDateTime(selected.created_at)} />
            <div className="sm:col-span-2">
              <dt className="text-[10px] font-bold uppercase tracking-wide text-slate-400">Processing status</dt>
              <dd className="mt-1">
                {selected.word_count > 0 ? (
                  <Badge tone="success">Text extraction completed</Badge>
                ) : (
                  <span className="inline-flex items-center gap-1.5">
                    <Badge tone="warning">No extractable text</Badge>
                    <span className="text-[11px] text-slate-400">
                      Possibly a scanned PDF; OCR is not implemented.
                    </span>
                  </span>
                )}
              </dd>
            </div>
          </dl>
        ) : null}
      </Modal>

      <Modal
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title="Delete document"
        description={deleteTarget ? `“${deleteTarget.filename}” will be permanently removed.` : undefined}
        size="sm"
        footer={
          <>
            <Button variant="secondary" onClick={() => setDeleteTarget(null)} disabled={deleting}>
              Cancel
            </Button>
            <Button variant="danger" loading={deleting} onClick={() => void handleDelete()}>
              Delete
            </Button>
          </>
        }
      >
        <Alert tone="warning">
          <span className="inline-flex items-start gap-1.5">
            <FileWarning className="mt-0.5 h-3.5 w-3.5" />
            Notes, flashcards, and quizzes already generated from this document are not deleted.
          </span>
        </Alert>
      </Modal>
    </div>
  );
}

function Meta({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-slate-100 bg-slate-50/60 px-3 py-2">
      <dt className="text-[10px] font-bold uppercase tracking-wide text-slate-400">{label}</dt>
      <dd className="mt-0.5 break-words text-xs font-medium text-slate-700">{value}</dd>
    </div>
  );
}
