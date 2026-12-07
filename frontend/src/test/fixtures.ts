import type { DashboardOverview } from '@/services/dashboard.service';
import type {
  FlashcardSet,
  FlashcardSetDetail,
  Quiz,
  QuizAttempt,
  QuizDetail,
  StudyDocument,
  UserProfile,
} from '@/types';

export const TEST_USER: UserProfile = {
  id: 1,
  user_id: 1,
  daily_study_hours: 3,
  academic_level: 'undergraduate',
  created_at: '2026-01-05T09:00:00Z',
  updated_at: null,
  user: {
    id: 1,
    email: 'student@university.edu',
    display_name: 'Alex Student',
    is_active: true,
    created_at: '2026-01-05T09:00:00Z',
  },
};

export function emptyDashboard(): DashboardOverview {
  return {
    documents: null,
    notes: null,
    flashcardSets: null,
    dueCards: [],
    quizzes: null,
    attempts: null,
    week: null,
    progress: null,
    errors: [],
  };
}

export const sampleDocument: StudyDocument = {
  id: 7,
  user_id: 1,
  filename: 'biology-notes.pdf',
  course_tag: 'BIO-201',
  topic_tags: 'cells',
  file_size_bytes: 2048,
  mime_type: 'application/pdf',
  word_count: 120,
  created_at: '2026-02-01T10:00:00Z',
};

export const sampleSet: FlashcardSet = {
  id: 3,
  title: 'Biology deck',
  source_document_id: null,
  source_notes_id: null,
  created_at: '2026-02-02T10:00:00Z',
  card_count: 2,
};

export const sampleSetDetail: FlashcardSetDetail = {
  ...sampleSet,
  flashcards: [
    {
      id: 11,
      card_type: 'QA',
      front_text: 'What is 2 + 2?',
      back_text: '4',
      box: 1,
      next_review_date: '2026-02-03',
      last_reviewed: null,
    },
    {
      id: 12,
      card_type: 'QA',
      front_text: 'What is the capital of France?',
      back_text: 'Paris',
      box: 2,
      next_review_date: '2026-02-05',
      last_reviewed: null,
    },
  ],
};

export const sampleQuiz: Quiz = {
  id: 5,
  title: 'Algebra check-in',
  difficulty: 'easy',
  question_count: 2,
  created_at: '2026-02-03T10:00:00Z',
};

export const sampleQuizDetail: QuizDetail = {
  ...sampleQuiz,
  questions: [
    {
      id: 51,
      question_index: 0,
      question_type: 'multiple_choice',
      prompt: 'Which option equals x when x + 1 = 3?',
      options: JSON.stringify(['Alpha', 'Beta']),
      correct_answer: '0',
      explainer: 'x = 2, which is Alpha.',
      topic_tag: 'algebra',
    },
    {
      id: 52,
      question_index: 1,
      question_type: 'true_false',
      prompt: 'A triangle has three sides.',
      options: null,
      correct_answer: 'true',
      explainer: 'By definition, a triangle has three sides.',
      topic_tag: 'geometry',
    },
  ],
};

export const sampleAttempt: QuizAttempt = {
  id: 91,
  score_percentage: 100,
  duration_seconds: 45,
  answers_json: '{}',
  created_at: '2026-02-03T10:05:00Z',
  per_question_results: [
    {
      question_index: 0,
      question_type: 'multiple_choice',
      correct: true,
      student_answer: '0',
      correct_answer: '0',
      explainer: 'x = 2, which is Alpha.',
    },
    {
      question_index: 1,
      question_type: 'true_false',
      correct: true,
      student_answer: 'true',
      correct_answer: 'true',
      explainer: 'By definition, a triangle has three sides.',
    },
  ],
};
