import {
  ArrowLeft,
  ArrowRight,
  Check,
  Eye,
  Layers,
  Pencil,
  RotateCcw,
  Shuffle,
  Trash2,
  X,
} from 'lucide-react';
import { useEffect, useState } from 'react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Field, Textarea } from '@/components/ui/Field';
import { Modal } from '@/components/ui/Modal';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { useToast } from '@/context/ToastContext';
import { flashcardsService } from '@/services/flashcards.service';
import type { Flashcard, FlashcardSetDetail } from '@/types';
import { cn } from '@/utils/cn';
import { extractApiMessage } from '@/utils/errors';

interface FlashcardViewerProps {
  set: FlashcardSetDetail;
  onExit: () => void;
  /** Called after a card is edited or deleted so the parent can refresh counts. */
  onChanged?: () => void;
}

export function FlashcardViewer({ set, onExit, onChanged }: FlashcardViewerProps) {
  const { pushToast } = useToast();
  const [cards, setCards] = useState<Flashcard[]>(set.flashcards);
  const [order, setOrder] = useState<number[]>(() => set.flashcards.map((_, index) => index));
  const [position, setPosition] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [reviewing, setReviewing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reviewed, setReviewed] = useState(0);
  const [known, setKnown] = useState(0);
  const [editOpen, setEditOpen] = useState(false);
  const [editFront, setEditFront] = useState('');
  const [editBack, setEditBack] = useState('');
  const [savingEdit, setSavingEdit] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deletingCard, setDeletingCard] = useState(false);

  const card = cards[order[position]];
  const total = cards.length;

  useEffect(() => {
    setCards(set.flashcards);
    setOrder(set.flashcards.map((_, index) => index));
    setPosition(0);
    setFlipped(false);
    setReviewed(0);
    setKnown(0);
  }, [set]);

  const goTo = (next: number) => {
    if (!total) return;
    const clamped = Math.max(0, Math.min(total - 1, next));
    setPosition(clamped);
    setFlipped(false);
  };

  useEffect(() => {
    const handleKey = (event: KeyboardEvent) => {
      if (editOpen || deleteOpen) return;
      if (event.key === ' ') {
        event.preventDefault();
        setFlipped((value) => !value);
      } else if (event.key === 'ArrowRight') {
        goTo(position + 1);
      } else if (event.key === 'ArrowLeft') {
        goTo(position - 1);
      }
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [position, total, editOpen, deleteOpen]);

  const shuffle = () => {
    const next = [...order];
    for (let index = next.length - 1; index > 0; index -= 1) {
      const swap = Math.floor(Math.random() * (index + 1));
      [next[index], next[swap]] = [next[swap], next[index]];
    }
    setOrder(next);
    setPosition(0);
    setFlipped(false);
  };

  const review = async (remembered: boolean) => {
    if (!card || reviewing) return;
    setReviewing(true);
    setError(null);
    try {
      const updated = await flashcardsService.review(card.id, remembered);
      setCards((current) =>
        current.map((item) => (item.id === card.id ? { ...item, ...updated } : item)),
      );
      setReviewed((value) => value + 1);
      if (remembered) setKnown((value) => value + 1);
      if (position < total - 1) {
        setPosition(position + 1);
      }
      setFlipped(false);
      pushToast(remembered ? 'Marked as known — review scheduled.' : 'Marked for review — we will bring it back.', 'success');
    } catch (err) {
      setError(extractApiMessage(err, 'The review could not be saved.'));
    } finally {
      setReviewing(false);
    }
  };

  const openEdit = () => {
    if (!card) return;
    setEditFront(card.front_text);
    setEditBack(card.back_text);
    setEditOpen(true);
  };

  const saveEdit = async () => {
    if (!card) return;
    if (!editFront.trim() || !editBack.trim()) {
      setError('Both the front and back of the card are required.');
      return;
    }
    setSavingEdit(true);
    setError(null);
    try {
      const updated = await flashcardsService.updateCard(card.id, {
        front_text: editFront.trim(),
        back_text: editBack.trim(),
      });
      setCards((current) => current.map((item) => (item.id === card.id ? { ...item, ...updated } : item)));
      setEditOpen(false);
      pushToast('Flashcard updated.', 'success');
      onChanged?.();
    } catch (err) {
      setError(extractApiMessage(err, 'The flashcard could not be updated.'));
    } finally {
      setSavingEdit(false);
    }
  };

  const deleteCard = async () => {
    if (!card) return;
    setDeletingCard(true);
    setError(null);
    try {
      await flashcardsService.removeCard(card.id);
      const remaining = cards.filter((item) => item.id !== card.id);
      setDeleteOpen(false);
      onChanged?.();
      pushToast('Flashcard deleted.', 'success');
      if (!remaining.length) {
        onExit();
        return;
      }
      setCards(remaining);
      setOrder(remaining.map((_, index) => index));
      setPosition(Math.min(position, remaining.length - 1));
      setFlipped(false);
    } catch (err) {
      setError(extractApiMessage(err, 'The flashcard could not be deleted.'));
      setDeleteOpen(false);
    } finally {
      setDeletingCard(false);
    }
  };

  if (!total) {
    return (
      <div className="space-y-4">
        <Button variant="secondary" size="sm" leftIcon={<ArrowLeft className="h-3.5 w-3.5" />} onClick={onExit}>
          Back to sets
        </Button>
        <Alert tone="info" title="This set has no flashcards">
          The set exists, but it does not contain any cards yet. Generate a new set from your study
          material.
        </Alert>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <Button variant="ghost" size="sm" leftIcon={<ArrowLeft className="h-3.5 w-3.5" />} onClick={onExit}>
            Back to sets
          </Button>
          <h2 className="mt-1 truncate text-lg font-bold text-slate-900">{set.title}</h2>
          <p className="text-xs text-slate-400">
            Card {position + 1} of {total} · {reviewed} reviewed this session · {known} marked known
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="secondary" size="sm" leftIcon={<Shuffle className="h-3.5 w-3.5" />} onClick={shuffle}>
            Shuffle
          </Button>
          <Button
            variant="secondary"
            size="sm"
            leftIcon={<RotateCcw className="h-3.5 w-3.5" />}
            onClick={() => {
              setOrder(cards.map((_, index) => index));
              setPosition(0);
              setFlipped(false);
            }}
          >
            Reset order
          </Button>
        </div>
      </div>

      <ProgressBar value={position + 1} max={total} label="Deck progress" showValue />

      {error ? (
        <Alert tone="danger" onDismiss={() => setError(null)}>
          {error}
        </Alert>
      ) : null}

      <button
        type="button"
        onClick={() => setFlipped((value) => !value)}
        aria-label={flipped ? 'Show question side' : 'Reveal answer'}
        className="group relative block min-h-[300px] w-full rounded-3xl border border-slate-200 bg-white p-6 text-left shadow-card transition hover:border-primary-200 sm:min-h-[340px] sm:p-10"
      >
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-1.5">
            <Badge tone={card.card_type === 'cloze' ? 'info' : 'primary'}>
              {card.card_type === 'cloze' ? 'Cloze' : 'Question / Answer'}
            </Badge>
            <Badge tone="neutral">Box {card.box}/5</Badge>
          </div>
          <span className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-400">
            <Eye className="h-3.5 w-3.5" /> {flipped ? 'Click to hide' : 'Click to reveal'}
          </span>
        </div>

        <div className="mt-8 flex min-h-[140px] items-center justify-center px-2 text-center animate-fade-in" key={`${card.id}-${flipped}`}>
          <p
            className={cn(
              'text-lg font-semibold leading-relaxed sm:text-xl',
              flipped ? 'text-primary-800' : 'text-slate-800',
            )}
          >
            {flipped ? card.back_text : card.front_text}
          </p>
        </div>

        <p className="mt-6 text-center text-[11px] font-medium uppercase tracking-wide text-slate-300">
          {flipped ? 'Answer' : 'Card front'}
        </p>
      </button>

      <div className="flex items-center justify-end gap-2">
        <Button
          variant="ghost"
          size="sm"
          leftIcon={<Pencil className="h-3.5 w-3.5" />}
          onClick={openEdit}
        >
          Edit card
        </Button>
        <Button
          variant="ghost"
          size="sm"
          className="text-rose-600 hover:bg-rose-50"
          leftIcon={<Trash2 className="h-3.5 w-3.5" />}
          onClick={() => setDeleteOpen(true)}
        >
          Delete card
        </Button>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            disabled={position === 0}
            onClick={() => goTo(position - 1)}
            leftIcon={<ArrowLeft className="h-3.5 w-3.5" />}
          >
            Previous
          </Button>
          <Button
            variant="secondary"
            size="sm"
            disabled={position >= total - 1}
            onClick={() => goTo(position + 1)}
            rightIcon={<ArrowRight className="h-3.5 w-3.5" />}
          >
            Next
          </Button>
          <span className="hidden text-[11px] text-slate-400 sm:inline">Space to flip · ← → to navigate</span>
        </div>

        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            loading={reviewing}
            onClick={() => void review(false)}
            leftIcon={<X className="h-3.5 w-3.5 text-rose-500" />}
          >
            Needs review
          </Button>
          <Button
            size="sm"
            loading={reviewing}
            onClick={() => void review(true)}
            leftIcon={<Check className="h-3.5 w-3.5" />}
          >
            I knew this
          </Button>
        </div>
      </div>

      <div className="flex items-center justify-center gap-1.5 pt-1">
        {order.map((index, dot) => (
          <span
            key={index}
            className={cn(
              'h-1.5 rounded-full transition-all',
              dot === position ? 'w-6 bg-primary-500' : 'w-1.5 bg-slate-200',
            )}
          />
        ))}
      </div>

      <p className="flex items-center justify-center gap-1.5 text-[11px] text-slate-400">
        <Layers className="h-3.5 w-3.5" /> SRS intervals are updated by the backend after every review.
      </p>

      <Modal
        open={editOpen}
        onClose={() => {
          if (!savingEdit) setEditOpen(false);
        }}
        title="Edit flashcard"
        description="Changes are saved to the backend immediately."
        footer={
          <>
            <Button variant="secondary" onClick={() => setEditOpen(false)} disabled={savingEdit}>
              Cancel
            </Button>
            <Button loading={savingEdit} onClick={() => void saveEdit()}>
              Save card
            </Button>
          </>
        }
      >
        <div className="space-y-4">
          <Field label="Front (question)" htmlFor="edit-card-front" required>
            <Textarea
              id="edit-card-front"
              rows={3}
              maxLength={2000}
              value={editFront}
              onChange={(event) => setEditFront(event.target.value)}
            />
          </Field>
          <Field label="Back (answer)" htmlFor="edit-card-back" required>
            <Textarea
              id="edit-card-back"
              rows={4}
              maxLength={4000}
              value={editBack}
              onChange={(event) => setEditBack(event.target.value)}
            />
          </Field>
        </div>
      </Modal>

      <Modal
        open={deleteOpen}
        onClose={() => setDeleteOpen(false)}
        title="Delete this flashcard?"
        size="sm"
        footer={
          <>
            <Button variant="secondary" onClick={() => setDeleteOpen(false)} disabled={deletingCard}>
              Cancel
            </Button>
            <Button variant="danger" loading={deletingCard} onClick={() => void deleteCard()}>
              Delete card
            </Button>
          </>
        }
      >
        <p className="text-sm text-slate-600">
          The card will be removed from this set. Sets with no cards remain until you delete the set.
        </p>
      </Modal>
    </div>
  );
}
