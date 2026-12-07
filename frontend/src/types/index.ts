/**
 * TypeScript contracts mirroring the StudyX backend schemas.
 *
 * Every interface here maps to a response actually returned by the FastAPI
 * routers implemented in Steps 3–6. Nothing here is speculative.
 */

// ---------------------------------------------------------------------------
// Shared / pagination
// ---------------------------------------------------------------------------
export interface PaginatedMeta {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface Paginated<T> {
  items: T[];
  meta: PaginatedMeta;
}

export interface ApiErrorBody {
  detail: string | { msg?: string }[];
  error_code?: string;
}

// ---------------------------------------------------------------------------
// Auth & profile
// ---------------------------------------------------------------------------
export interface Token {
  access_token: string;
  token_type: string;
}

export interface UserAccount {
  id: number;
  email: string;
  display_name: string;
  is_active: boolean;
  created_at: string;
}

export interface UserProfile {
  id: number;
  user_id: number;
  daily_study_hours: number;
  academic_level: string;
  created_at: string;
  updated_at: string | null;
  user: UserAccount | null;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest extends LoginRequest {
  display_name?: string;
}

export interface ProfileUpdateRequest {
  display_name?: string;
  daily_study_hours?: number;
  academic_level?: string;
}

// ---------------------------------------------------------------------------
// Documents
// ---------------------------------------------------------------------------
export interface StudyDocument {
  id: number;
  user_id: number;
  filename: string;
  course_tag: string;
  topic_tags: string;
  file_size_bytes: number;
  mime_type: string;
  word_count: number;
  created_at: string;
}

export interface DocumentUpdateRequest {
  course_tag?: string;
  topic_tags?: string;
}

// ---------------------------------------------------------------------------
// Notes
// ---------------------------------------------------------------------------
export interface Note {
  id: number;
  title: string;
  style: string;
  content: string;
  key_terms: string;
  topic_tags: string;
  is_edited: boolean;
  source_document_id: number | null;
  created_at: string;
  updated_at: string | null;
}

export interface NoteUpdateRequest {
  title?: string;
  content?: string;
  key_terms?: string;
  topic_tags?: string;
}

// ---------------------------------------------------------------------------
// Flashcards
// ---------------------------------------------------------------------------
export interface Flashcard {
  id: number;
  card_type: string;
  front_text: string;
  back_text: string;
  box: number;
  next_review_date: string;
  last_reviewed: string | null;
}

export interface FlashcardSet {
  id: number;
  title: string;
  source_document_id: number | null;
  source_notes_id: number | null;
  created_at: string;
  card_count: number;
}

export interface FlashcardSetDetail extends FlashcardSet {
  flashcards: Flashcard[];
}

export interface FlashcardUpdateRequest {
  front_text?: string;
  back_text?: string;
  card_type?: 'QA' | 'cloze';
}

// ---------------------------------------------------------------------------
// Quizzes
// ---------------------------------------------------------------------------
export interface Quiz {
  id: number;
  title: string;
  difficulty: string;
  question_count: number;
  created_at: string;
}

export interface QuizQuestion {
  id: number;
  question_index: number;
  question_type: 'multiple_choice' | 'true_false' | 'short_answer';
  prompt: string;
  /** JSON-encoded array string for multiple-choice questions. */
  options: string | null;
  /** Answer key — never rendered before submission. */
  correct_answer: string;
  explainer: string;
  topic_tag: string | null;
}

export interface QuizDetail extends Quiz {
  questions: QuizQuestion[];
}

export type QuizAnswer = string | string[];

export interface QuizAttemptRequest {
  answers: Record<number, QuizAnswer>;
  duration_seconds?: number;
}

export interface PerQuestionResult {
  question_index: number;
  question_type: string;
  correct: boolean;
  student_answer: QuizAnswer;
  correct_answer: string;
  explainer: string;
}

export interface QuizAttempt {
  id: number;
  score_percentage: number;
  duration_seconds: number | null;
  answers_json: string;
  created_at: string;
  per_question_results: PerQuestionResult[];
}

// ---------------------------------------------------------------------------
// Study planner
// ---------------------------------------------------------------------------
export type TaskStatus = 'pending' | 'completed' | 'skipped';

export interface StudyTask {
  id: number;
  task_date: string;
  task_type: string;
  target_id: number | null;
  title: string;
  duration_minutes: number;
  status: TaskStatus;
  completed_at: string | null;
}

export type WeekTasks = Record<string, StudyTask[]>;

// ---------------------------------------------------------------------------
// Progress
// ---------------------------------------------------------------------------
export interface TopicProgress {
  id: number;
  topic: string;
  mastery_score: number;
  total_quizzes_taken: number;
  total_flashcard_reviews: number;
  last_signal_at: string | null;
}

export interface MasteryPoint {
  topic: string;
  mastery: number;
}

export interface ProgressDashboard {
  mastery_trend: MasteryPoint[];
  retention_rate: number;
  avg_quiz_score: number;
  /** Backend computes this from cards due today (see docs/frontend-design.md). */
  total_flashcards_studied: number;
}

// ---------------------------------------------------------------------------
// Agent (the real AI surface)
// ---------------------------------------------------------------------------
export interface AgentChatRequest {
  message: string;
  conversation_id?: string | null;
  options?: Record<string, unknown>;
}

export interface AgentChatResponse {
  success: boolean;
  request_id: string;
  intent: string;
  selected_skill: string | null;
  provider: string;
  response: string;
  tools_used: string[];
  execution_time_ms: number;
  status: string;
  warnings: string[];
  /** Step 9: count only — memory contents are never sent to the client. */
  memories_used?: number;
  personalization_enabled?: boolean;
}

export interface AgentSkillInfo {
  name: string;
  description: string;
  supported_intents: string[];
}

// ---------------------------------------------------------------------------
// Homework sessions (REST — read-only listing is real; answers use the agent)
// ---------------------------------------------------------------------------
export interface HomeworkSession {
  id: number;
  conversation_id: string;
  problem_text: string;
  subject: string | null;
  status: string;
  created_at: string;
  updated_at: string | null;
}
