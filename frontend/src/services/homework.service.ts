import { api } from '@/services/api';
import type { HomeworkSession, Paginated } from '@/types';

/**
 * The homework REST endpoints (`POST /api/homework`) still return Step-3
 * placeholder answers, so the Homework Helper page uses the agent chat
 * endpoint for real explanations. This service only exposes the real listing
 * endpoint, used for the "recent homework" history panel.
 */
export const homeworkService = {
  async list(params: { page?: number; page_size?: number } = {}) {
    const { data } = await api.get<Paginated<HomeworkSession>>('/api/homework', { params });
    return data;
  },
};
