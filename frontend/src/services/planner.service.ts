import { api } from '@/services/api';
import type { StudyTask, TaskStatus, WeekTasks } from '@/types';

/**
 * Plan generation runs through the agent (intent `create_study_plan`) so the
 * daily tasks are persisted by StudyPlannerSkill. Reading and status updates
 * use the real planner REST endpoints.
 *
 * Task titles cannot be edited (the backend exposes status + delete only).
 */
export const plannerService = {
  async today(): Promise<StudyTask[]> {
    const { data } = await api.get<StudyTask[]>('/api/planner/today');
    return data;
  },

  async week(): Promise<WeekTasks> {
    const { data } = await api.get<WeekTasks>('/api/planner/week');
    return data;
  },

  async updateTaskStatus(id: number, status: TaskStatus): Promise<StudyTask> {
    const { data } = await api.patch<StudyTask>(`/api/planner/tasks/${id}`, { status });
    return data;
  },

  async removeTask(id: number): Promise<void> {
    await api.delete(`/api/planner/tasks/${id}`);
  },
};
