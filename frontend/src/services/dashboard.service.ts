import { documentsService } from '@/services/documents.service';
import { flashcardsService } from '@/services/flashcards.service';
import { notesService } from '@/services/notes.service';
import { plannerService } from '@/services/planner.service';
import { progressService } from '@/services/progress.service';
import { quizzesService } from '@/services/quizzes.service';
import { extractApiMessage } from '@/utils/errors';
import type {
  Flashcard,
  FlashcardSet,
  Note,
  Paginated,
  ProgressDashboard,
  Quiz,
  QuizAttempt,
  StudyDocument,
  WeekTasks,
} from '@/types';

export interface DashboardOverview {
  documents: Paginated<StudyDocument> | null;
  notes: Paginated<Note> | null;
  flashcardSets: Paginated<FlashcardSet> | null;
  dueCards: Flashcard[];
  quizzes: Paginated<Quiz> | null;
  attempts: Paginated<QuizAttempt> | null;
  week: WeekTasks | null;
  progress: ProgressDashboard | null;
  /** One message per failed source — surfaced as a non-blocking alert. */
  errors: string[];
}

const EMPTY = {
  documents: null,
  notes: null,
  flashcardSets: null,
  dueCards: [] as Flashcard[],
  quizzes: null,
  attempts: null,
  week: null,
  progress: null,
};

/**
 * The backend has no single dashboard endpoint; this service composes the six
 * real endpoints the dashboard needs and degrades gracefully when one fails.
 */
export const dashboardService = {
  async getOverview(): Promise<DashboardOverview> {
    const results = await Promise.allSettled([
      documentsService.list({ page: 1, page_size: 5 }),
      notesService.list({ page: 1, page_size: 5 }),
      flashcardsService.listSets({ page: 1, page_size: 100 }),
      flashcardsService.listDue(),
      quizzesService.list({ page: 1, page_size: 5 }),
      quizzesService.listAttempts({ page: 1, page_size: 20 }),
      plannerService.week(),
      progressService.dashboard(),
    ]);

    const overview: DashboardOverview = { ...EMPTY, errors: [] };
    const labels = [
      'documents',
      'notes',
      'flashcards',
      'due cards',
      'quizzes',
      'quiz attempts',
      'planner',
      'progress',
    ] as const;

    results.forEach((result, index) => {
      const label = labels[index];
      if (result.status === 'rejected') {
        overview.errors.push(`${label}: ${extractApiMessage(result.reason)}`);
        return;
      }
      switch (index) {
        case 0:
          overview.documents = result.value as Paginated<StudyDocument>;
          break;
        case 1:
          overview.notes = result.value as Paginated<Note>;
          break;
        case 2:
          overview.flashcardSets = result.value as Paginated<FlashcardSet>;
          break;
        case 3:
          overview.dueCards = result.value as Flashcard[];
          break;
        case 4:
          overview.quizzes = result.value as Paginated<Quiz>;
          break;
        case 5:
          overview.attempts = result.value as Paginated<QuizAttempt>;
          break;
        case 6:
          overview.week = result.value as WeekTasks;
          break;
        case 7:
          overview.progress = result.value as ProgressDashboard;
          break;
        default:
          break;
      }
    });

    return overview;
  },
};
