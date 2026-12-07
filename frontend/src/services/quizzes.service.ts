import { api } from '@/services/api';
import type {
  Paginated,
  Quiz,
  QuizAttempt,
  QuizAttemptRequest,
  QuizDetail,
} from '@/types';

/**
 * Quiz generation goes through the agent (intent `test_preparation`) because
 * `POST /api/quizzes/generate` is a Step-3 stub. Listing, fetching, answering
 * and history are the real REST endpoints.
 */
export const quizzesService = {
  async list(params: { page?: number; page_size?: number } = {}) {
    const { data } = await api.get<Paginated<Quiz>>('/api/quizzes', { params });
    return data;
  },

  async get(id: number): Promise<QuizDetail> {
    const { data } = await api.get<QuizDetail>(`/api/quizzes/${id}`);
    return data;
  },

  async submitAttempt(id: number, payload: QuizAttemptRequest): Promise<QuizAttempt> {
    const { data } = await api.post<QuizAttempt>(`/api/quizzes/${id}/attempt`, payload);
    return data;
  },

  async listAttempts(params: { quiz_id?: number; page?: number; page_size?: number } = {}) {
    const { data } = await api.get<Paginated<QuizAttempt>>('/api/quizzes/attempts', { params });
    return data;
  },
};
