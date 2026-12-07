import { api } from '@/services/api';
import type { ProgressDashboard, TopicProgress } from '@/types';

export const progressService = {
  async dashboard(): Promise<ProgressDashboard> {
    const { data } = await api.get<ProgressDashboard>('/api/progress/dashboard');
    return data;
  },

  async topics(): Promise<TopicProgress[]> {
    const { data } = await api.get<TopicProgress[]>('/api/progress/topics');
    return data;
  },
};
