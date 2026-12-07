/** Student memory + personalization API (Step 9). */
import type { Paginated } from '@/types';
import { api } from './api';

export type MemoryType =
  | "profile"
  | "learning_preference"
  | "academic_context"
  | "interaction"
  | "progress";

export interface MemoryItem {
  id: number;
  memory_type: MemoryType;
  content: string;
  subject: string;
  topic_tags: string;
  importance: number;
  source: string;
  enabled: boolean;
  created_at: string;
  updated_at: string | null;
  last_used_at: string | null;
}

export interface MemorySettings {
  personalization_enabled: boolean;
  stored_memories: number;
  max_memories: number;
}

export type MemoryListResponse = Paginated<MemoryItem>;

export interface MemoryCreatePayload {
  memory_type: MemoryType;
  content: string;
  subject?: string;
  topic_tags?: string;
  importance?: number;
}

export interface MemoryUpdatePayload {
  content?: string;
  subject?: string;
  topic_tags?: string;
  importance?: number;
  enabled?: boolean;
}

export async function getMemorySettings(): Promise<MemorySettings> {
  const { data } = await api.get<MemorySettings>("/api/v1/memory/settings");
  return data;
}

export async function updateMemorySettings(
  personalization_enabled: boolean,
): Promise<MemorySettings> {
  const { data } = await api.patch<MemorySettings>("/api/v1/memory/settings", {
    personalization_enabled,
  });
  return data;
}

export async function listMemories(params?: {
  memory_type?: MemoryType;
  q?: string;
  page?: number;
  page_size?: number;
}): Promise<MemoryListResponse> {
  const { data } = await api.get<MemoryListResponse>("/api/v1/memory", {
    params,
  });
  return data;
}

export async function createMemory(
  payload: MemoryCreatePayload,
): Promise<MemoryItem> {
  const { data } = await api.post<MemoryItem>("/api/v1/memory", payload);
  return data;
}

export async function updateMemory(
  memoryId: number,
  payload: MemoryUpdatePayload,
): Promise<MemoryItem> {
  const { data } = await api.patch<MemoryItem>(`/api/v1/memory/${memoryId}`, payload);
  return data;
}

export async function deleteMemory(memoryId: number): Promise<void> {
  await api.delete(`/api/v1/memory/${memoryId}`);
}

export async function clearMemories(): Promise<{ deleted: number }> {
  const { data } = await api.delete<{ deleted: number }>("/api/v1/memory", {
    params: { confirm: true },
  });
  return data;
}
