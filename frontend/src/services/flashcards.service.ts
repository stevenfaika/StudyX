import { api } from '@/services/api';
import type {
  Flashcard,
  FlashcardSet,
  FlashcardSetDetail,
  FlashcardUpdateRequest,
  Paginated,
} from '@/types';

export const flashcardsService = {
  async listSets(params: { page?: number; page_size?: number } = {}) {
    const { data } = await api.get<Paginated<FlashcardSet>>('/api/flashcards/sets', { params });
    return data;
  },

  async getSet(id: number): Promise<FlashcardSetDetail> {
    const { data } = await api.get<FlashcardSetDetail>(`/api/flashcards/sets/${id}`);
    return data;
  },

  async listDue(): Promise<Flashcard[]> {
    const { data } = await api.get<Flashcard[]>('/api/flashcards/due');
    return data;
  },

  async review(cardId: number, remembered: boolean): Promise<Flashcard> {
    const { data } = await api.post<Flashcard>(`/api/flashcards/${cardId}/review`, {
      remembered,
    });
    return data;
  },

  async updateCard(id: number, payload: FlashcardUpdateRequest): Promise<Flashcard> {
    const { data } = await api.patch<Flashcard>(`/api/flashcards/${id}`, payload);
    return data;
  },

  async removeCard(id: number): Promise<void> {
    await api.delete(`/api/flashcards/${id}`);
  },

  async removeSet(id: number): Promise<void> {
    await api.delete(`/api/flashcards/sets/${id}`);
  },
};
