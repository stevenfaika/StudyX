import { api } from '@/services/api';
import type { Note, NoteUpdateRequest, Paginated } from '@/types';

/**
 * Notes are generated through the agent (`/api/v1/agent/chat`, intent
 * `generate_notes`) because `POST /api/notes/generate` is still a deterministic
 * Step-3 stub. Everything else on this service is the real REST API.
 */
export const notesService = {
  async list(params: { page?: number; page_size?: number } = {}) {
    const { data } = await api.get<Paginated<Note>>('/api/notes', { params });
    return data;
  },

  async get(id: number): Promise<Note> {
    const { data } = await api.get<Note>(`/api/notes/${id}`);
    return data;
  },

  async update(id: number, payload: NoteUpdateRequest): Promise<Note> {
    const { data } = await api.put<Note>(`/api/notes/${id}`, payload);
    return data;
  },

  async remove(id: number): Promise<void> {
    await api.delete(`/api/notes/${id}`);
  },
};
