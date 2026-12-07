import type { AxiosProgressEvent } from 'axios';
import { api } from '@/services/api';
import type { Paginated, StudyDocument } from '@/types';

export const documentsService = {
  async list(
    params: { course_tag?: string; q?: string; page?: number; page_size?: number } = {},
  ) {
    const { data } = await api.get<Paginated<StudyDocument>>('/api/documents', { params });
    return data;
  },

  async get(id: number): Promise<StudyDocument> {
    const { data } = await api.get<StudyDocument>(`/api/documents/${id}`);
    return data;
  },

  async upload(
    file: File,
    courseTag: string,
    onProgress?: (percent: number) => void,
  ): Promise<StudyDocument> {
    const form = new FormData();
    form.append('file', file);
    form.append('course_tag', courseTag);
    // Do not set Content-Type manually: the browser/axios must add the
    // multipart boundary, otherwise FastAPI cannot parse the upload.
    const { data } = await api.post<StudyDocument>('/api/documents', form, {
      onUploadProgress: (event: AxiosProgressEvent) => {
        if (!onProgress) return;
        const total = event.total ?? file.size;
        onProgress(total ? Math.round((event.loaded / total) * 100) : 0);
      },
    });
    return data;
  },

  async remove(id: number): Promise<void> {
    await api.delete(`/api/documents/${id}`);
  },

  /** Authenticated binary download — the endpoint requires a Bearer token. */
  async download(doc: StudyDocument): Promise<void> {
    const response = await api.get<Blob>(`/api/documents/${doc.id}/file`, {
      responseType: 'blob',
    });
    const url = URL.createObjectURL(response.data);
    const anchor = window.document.createElement('a');
    anchor.href = url;
    anchor.download = doc.filename;
    window.document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  },
};
