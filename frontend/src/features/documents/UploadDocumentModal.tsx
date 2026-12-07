import { FileUp, Info, UploadCloud } from 'lucide-react';
import { useRef, useState } from 'react';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Field, Input } from '@/components/ui/Field';
import { Modal } from '@/components/ui/Modal';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { documentsService } from '@/services/documents.service';
import type { StudyDocument } from '@/types';
import { extractApiMessage } from '@/utils/errors';
import { formatBytes } from '@/utils/format';

const ALLOWED_EXTENSIONS = ['pdf', 'txt', 'md'];
const MAX_BYTES = 20 * 1024 * 1024;

interface UploadDocumentModalProps {
  open: boolean;
  onClose: () => void;
  onUploaded: (doc: StudyDocument) => void;
}

export function UploadDocumentModal({ open, onClose, onUploaded }: UploadDocumentModalProps) {
  const [file, setFile] = useState<File | null>(null);
  const [courseTag, setCourseTag] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const reset = () => {
    setFile(null);
    setCourseTag('');
    setError(null);
    setProgress(0);
    setUploading(false);
    if (inputRef.current) inputRef.current.value = '';
  };

  const close = () => {
    if (uploading) return;
    reset();
    onClose();
  };

  const validate = (candidate: File): string | null => {
    const extension = candidate.name.split('.').pop()?.toLowerCase() ?? '';
    if (!ALLOWED_EXTENSIONS.includes(extension)) {
      return `Unsupported file type ".${extension}". Allowed: PDF, TXT, MD.`;
    }
    if (candidate.size === 0) return 'The selected file is empty.';
    if (candidate.size > MAX_BYTES) {
      return `File is ${formatBytes(candidate.size)} — the backend limit is 20 MB.`;
    }
    return null;
  };

  const pickFile = (candidate: File | null) => {
    setError(null);
    setProgress(0);
    if (!candidate) {
      setFile(null);
      return;
    }
    const message = validate(candidate);
    if (message) {
      setFile(null);
      setError(message);
      return;
    }
    setFile(candidate);
  };

  const upload = async () => {
    if (!file) {
      setError('Choose a file to upload first.');
      return;
    }
    setUploading(true);
    setError(null);
    try {
      const doc = await documentsService.upload(file, courseTag.trim(), setProgress);
      reset();
      onUploaded(doc);
    } catch (err) {
      setError(extractApiMessage(err, 'The document could not be uploaded.'));
      setUploading(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={close}
      title="Upload a study document"
      description="Only PDF, TXT, and Markdown files up to 20 MB are accepted by the backend."
      footer={
        <>
          <Button variant="secondary" onClick={close} disabled={uploading}>
            Cancel
          </Button>
          <Button
            loading={uploading}
            onClick={() => void upload()}
            disabled={!file}
            leftIcon={<UploadCloud className="h-4 w-4" />}
          >
            Upload document
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        {error ? (
          <Alert tone="danger" title="Upload problem" onDismiss={() => setError(null)}>
            {error}
          </Alert>
        ) : null}

        <div
          onDragOver={(event) => event.preventDefault()}
          onDrop={(event) => {
            event.preventDefault();
            pickFile(event.dataTransfer.files?.[0] ?? null);
          }}
          className="rounded-2xl border-2 border-dashed border-slate-200 bg-slate-50/70 px-5 py-8 text-center"
        >
          <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-white text-primary-600 shadow-sm ring-1 ring-slate-200">
            <FileUp className="h-6 w-6" />
          </span>
          <p className="mt-3 text-sm font-semibold text-slate-800">
            {file ? file.name : 'Drag and drop a file here'}
          </p>
          <p className="mt-1 text-[11px] text-slate-400">
            {file ? formatBytes(file.size) : 'or choose a file from your computer'}
          </p>
          <label className="mt-4 inline-flex h-9 cursor-pointer items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 text-xs font-semibold text-slate-700 transition hover:border-primary-200 hover:text-primary-700">
            <UploadCloud className="h-3.5 w-3.5" />
            {file ? 'Choose a different file' : 'Browse files'}
            <input
              ref={inputRef}
              type="file"
              accept=".pdf,.txt,.md,application/pdf,text/plain,text/markdown"
              className="sr-only"
              aria-label="Choose a document file"
              onChange={(event) => pickFile(event.target.files?.[0] ?? null)}
            />
          </label>
        </div>

        <Field
          label="Course tag"
          htmlFor="upload-course-tag"
          hint="Optional — helps you filter documents later (e.g. BIO-201)."
        >
          <Input
            id="upload-course-tag"
            value={courseTag}
            maxLength={100}
            placeholder="e.g. BIO-201"
            onChange={(event) => setCourseTag(event.target.value)}
          />
        </Field>

        {uploading ? (
          <div className="space-y-1.5">
            <ProgressBar value={progress} label="Uploading" showValue />
            <p className="text-[11px] text-slate-400">
              Large PDFs may take a moment while text is extracted.
            </p>
          </div>
        ) : null}

        <div className="flex items-start gap-2 rounded-xl bg-slate-50 px-3 py-2 text-[11px] leading-relaxed text-slate-500">
          <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
          <span>
            Supported: PDF (text-based), plain text (.txt), Markdown (.md). Scanned/image-only PDFs are
            accepted but may contain no extractable text — the document list will say so.
          </span>
        </div>
      </div>
    </Modal>
  );
}
