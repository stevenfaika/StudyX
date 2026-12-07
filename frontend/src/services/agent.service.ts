import { api } from '@/services/api';
import type { AgentChatRequest, AgentChatResponse, AgentSkillInfo } from '@/types';

export const agentService = {
  /** Real AI endpoint (Step 4 orchestrator + Steps 5–6 skills/tools). */
  async chat(payload: AgentChatRequest): Promise<AgentChatResponse> {
    const { data } = await api.post<AgentChatResponse>('/api/v1/agent/chat', payload, {
      timeout: 120_000,
    });
    return data;
  },

  async listSkills(): Promise<AgentSkillInfo[]> {
    const { data } = await api.get<AgentSkillInfo[]>('/api/v1/agent/skills');
    return data;
  },
};
