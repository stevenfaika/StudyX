import {
  BadgeCheck,
  Brain,
  GraduationCap,
  Info,
  LogOut,
  Mail,
  Moon,
  Pencil,
  Plus,
  Save,
  ShieldCheck,
  Sparkles,
  Sun,
  Trash2,
  User,
} from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardHeader } from '@/components/ui/Card';
import { Field, Input, Select, Textarea } from '@/components/ui/Field';
import { Modal } from '@/components/ui/Modal';
import { PageHeader } from '@/components/ui/PageHeader';
import { EmptyState } from '@/components/ui/EmptyState';
import { Avatar } from '@/components/layout/Avatar';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { useAsync } from '@/hooks/useAsync';
import { agentService } from '@/services/agent.service';
import { API_BASE_URL } from '@/services/api';
import { authService } from '@/services/auth.service';
import {
  clearMemories,
  createMemory,
  deleteMemory,
  getMemorySettings,
  listMemories,
  updateMemory,
  updateMemorySettings,
} from '@/services/memory.service';
import type { MemoryItem, MemorySettings, MemoryType } from '@/services/memory.service';
import { extractApiMessage } from '@/utils/errors';
import { formatDate, humanize } from '@/utils/format';

const APP_VERSION = '1.0.0';

interface ProfileForm {
  displayName: string;
  dailyStudyHours: string;
  academicLevel: string;
}

export function SettingsPage() {
  const { user, refresh, logout } = useAuth();
  const { pushToast } = useToast();
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [logoutOpen, setLogoutOpen] = useState(false);
  const skills = useAsync(() => agentService.listSkills(), []);

  // ---- Step 9: Personalization & Memory ----
  const [memorySettings, setMemorySettings] = useState<MemorySettings | null>(null);
  const [memories, setMemories] = useState<MemoryItem[]>([]);
  const [memoryLoading, setMemoryLoading] = useState(true);
  const [memoryError, setMemoryError] = useState<string | null>(null);
  const [memoryBusy, setMemoryBusy] = useState(false);
  const [settingsBusy, setSettingsBusy] = useState(false);
  const [editorOpen, setEditorOpen] = useState(false);
  const [editing, setEditing] = useState<MemoryItem | null>(null);
  const [clearOpen, setClearOpen] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<MemoryItem | null>(null);

  const loadMemories = useCallback(async () => {
    setMemoryLoading(true);
    setMemoryError(null);
    try {
      const [settings, list] = await Promise.all([
        getMemorySettings(),
        listMemories({ page_size: 100 }),
      ]);
      setMemorySettings(settings);
      setMemories(list.items);
    } catch (err) {
      setMemoryError(extractApiMessage(err, 'Your saved memories could not be loaded.'));
    } finally {
      setMemoryLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadMemories();
  }, [loadMemories]);

  const togglePersonalization = async () => {
    if (!memorySettings) return;
    const next = !memorySettings.personalization_enabled;
    setSettingsBusy(true);
    try {
      const updated = await updateMemorySettings(next);
      setMemorySettings(updated);
      pushToast(
        next ? 'Personalization enabled.' : 'Personalization disabled. Memories are no longer used.',
        'success',
      );
    } catch (err) {
      pushToast(extractApiMessage(err, 'The personalization setting could not be saved.'), 'error');
    } finally {
      setSettingsBusy(false);
    }
  };

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isDirty },
  } = useForm<ProfileForm>({
    defaultValues: {
      displayName: '',
      dailyStudyHours: '3',
      academicLevel: 'undergraduate',
    },
  });

  useEffect(() => {
    if (!user) return;
    reset({
      displayName: user.user?.display_name ?? '',
      dailyStudyHours: String(user.daily_study_hours ?? 3),
      academicLevel: user.academic_level || 'undergraduate',
    });
  }, [user, reset]);

  const onSubmit = handleSubmit(async (values) => {
    setSaving(true);
    setError(null);
    try {
      await authService.updateProfile({
        display_name: values.displayName.trim() || undefined,
        daily_study_hours: Number(values.dailyStudyHours),
        academic_level: values.academicLevel,
      });
      await refresh();
      pushToast('Profile updated.', 'success');
    } catch (err) {
      setError(extractApiMessage(err, 'Your profile could not be updated.'));
    } finally {
      setSaving(false);
    }
  });

  const displayName = user?.user?.display_name || user?.user?.email || 'Student';

  const openAddMemory = () => {
    setEditing(null);
    setEditorOpen(true);
  };

  const openEditMemory = (memory: MemoryItem) => {
    setEditing(memory);
    setEditorOpen(true);
  };

  const submitMemory = async (values: MemoryForm) => {
    setMemoryBusy(true);
    try {
      if (editing) {
        await updateMemory(editing.id, {
          content: values.content.trim(),
          subject: values.subject.trim(),
          topic_tags: values.topicTags.trim(),
        });
        pushToast('Memory updated.', 'success');
      } else {
        await createMemory({
          memory_type: values.memoryType,
          content: values.content.trim(),
          subject: values.subject.trim(),
          topic_tags: values.topicTags.trim(),
        });
        pushToast('Memory added.', 'success');
      }
      setEditorOpen(false);
      setEditing(null);
      await loadMemories();
    } catch (err) {
      pushToast(extractApiMessage(err, 'The memory could not be saved.'), 'error');
    } finally {
      setMemoryBusy(false);
    }
  };

  const confirmDeleteMemory = async () => {
    if (!deleteTarget) return;
    setMemoryBusy(true);
    try {
      await deleteMemory(deleteTarget.id);
      pushToast('Memory deleted.', 'success');
      setDeleteTarget(null);
      await loadMemories();
    } catch (err) {
      pushToast(extractApiMessage(err, 'The memory could not be deleted.'), 'error');
    } finally {
      setMemoryBusy(false);
    }
  };

  const confirmClearMemories = async () => {
    setMemoryBusy(true);
    try {
      const result = await clearMemories();
      pushToast(`Cleared ${result.deleted} memory item(s).`, 'success');
      setClearOpen(false);
      await loadMemories();
    } catch (err) {
      pushToast(extractApiMessage(err, 'Your memories could not be cleared.'), 'error');
    } finally {
      setMemoryBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Account"
        title="Settings"
        subtitle="Manage your student profile and review account and application details."
      />

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
        <div className="space-y-5">
          <Card className="p-6">
            <div className="flex items-center gap-4">
              <Avatar name={displayName} size="lg" />
              <div className="min-w-0">
                <p className="truncate text-lg font-bold text-slate-900">{displayName}</p>
                <p className="truncate text-xs text-slate-500">{user?.user?.email}</p>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  <Badge tone="primary">{humanize(user?.academic_level)}</Badge>
                  <Badge tone={user?.user?.is_active ? 'success' : 'danger'}>
                    {user?.user?.is_active ? 'Active account' : 'Inactive'}
                  </Badge>
                </div>
              </div>
            </div>
            <dl className="mt-5 grid gap-3 sm:grid-cols-2">
              <InfoTile icon={User} label="User ID" value={`#${user?.user_id ?? '—'}`} />
              <InfoTile icon={Mail} label="Email" value={user?.user?.email ?? '—'} />
              <InfoTile icon={GraduationCap} label="Academic level" value={humanize(user?.academic_level)} />
              <InfoTile
                icon={BadgeCheck}
                label="Member since"
                value={formatDate(user?.user?.created_at ?? user?.created_at)}
              />
            </dl>
          </Card>

          <Card>
            <CardHeader
              title="Edit profile"
              description="These values are stored by the backend and used when generating study plans."
            />
            <form onSubmit={onSubmit} className="space-y-4 p-5 pt-4" noValidate>
              {error ? (
                <Alert tone="danger" onDismiss={() => setError(null)}>
                  {error}
                </Alert>
              ) : null}
              <Field label="Display name" htmlFor="settings-display-name" error={errors.displayName?.message}>
                <Input
                  id="settings-display-name"
                  maxLength={100}
                  placeholder="Your name"
                  invalid={Boolean(errors.displayName)}
                  {...register('displayName', {
                    maxLength: { value: 100, message: 'Use 100 characters or fewer.' },
                  })}
                />
              </Field>
              <div className="grid gap-4 sm:grid-cols-2">
                <Field
                  label="Daily study hours"
                  htmlFor="settings-hours"
                  error={errors.dailyStudyHours?.message}
                  hint="1–16 hours; used as the planner default."
                >
                  <Input
                    id="settings-hours"
                    type="number"
                    min={1}
                    max={16}
                    step={1}
                    invalid={Boolean(errors.dailyStudyHours)}
                    {...register('dailyStudyHours', {
                      required: 'Daily study hours are required.',
                      min: { value: 1, message: 'At least 1 hour.' },
                      max: { value: 16, message: 'At most 16 hours.' },
                    })}
                  />
                </Field>
                <Field label="Academic level" htmlFor="settings-level">
                  <Select id="settings-level" {...register('academicLevel')}>
                    <option value="high_school">High school</option>
                    <option value="undergraduate">Undergraduate</option>
                    <option value="postgraduate">Postgraduate</option>
                    <option value="other">Other</option>
                  </Select>
                </Field>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Button type="submit" loading={saving} disabled={!isDirty} leftIcon={<Save className="h-4 w-4" />}>
                  Save changes
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => reset()}
                  disabled={saving || !isDirty}
                >
                  Reset
                </Button>
              </div>
            </form>
          </Card>
        </div>

        <div className="space-y-5">
          <Card>
            <CardHeader
              title="Personalization & Memory"
              description="Memories you save here shape future explanations and plans. You control every entry."
            />
            <div className="space-y-4 p-5 pt-4">
              <div className="flex items-center justify-between rounded-xl border border-slate-200 px-3.5 py-3">
                <div className="pr-3">
                  <p className="inline-flex items-center gap-2 text-xs font-semibold text-slate-800">
                    <Brain className="h-4 w-4 text-primary-600" /> Personalization
                  </p>
                  <p className="mt-0.5 text-[11px] leading-relaxed text-slate-500">
                    {memorySettings?.personalization_enabled
                      ? 'On — relevant saved memories are used to tailor answers.'
                      : 'Off — saved memories are stored but never sent to the AI.'}
                  </p>
                </div>
                <button
                  type="button"
                  role="switch"
                  aria-checked={Boolean(memorySettings?.personalization_enabled)}
                  aria-label="Toggle personalization"
                  disabled={!memorySettings || settingsBusy}
                  onClick={togglePersonalization}
                  className={`relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors disabled:opacity-50 ${
                    memorySettings?.personalization_enabled ? 'bg-primary-600' : 'bg-slate-300'
                  }`}
                >
                  <span
                    className={`inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform ${
                      memorySettings?.personalization_enabled ? 'translate-x-6' : 'translate-x-1'
                    }`}
                  />
                </button>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                  Saved memories
                  {memorySettings ? ` · ${memorySettings.stored_memories}/${memorySettings.max_memories}` : ''}
                </p>
                <div className="flex gap-2">
                  <Button size="sm" variant="secondary" leftIcon={<Plus className="h-3.5 w-3.5" />} onClick={openAddMemory}>
                    Add memory
                  </Button>
                  <Button
                    size="sm"
                    variant="ghost"
                    leftIcon={<Trash2 className="h-3.5 w-3.5" />}
                    disabled={!memories.length || memoryBusy}
                    onClick={() => setClearOpen(true)}
                  >
                    Clear all
                  </Button>
                </div>
              </div>

              {memoryLoading ? (
                <p className="text-xs text-slate-400">Loading memories…</p>
              ) : memoryError ? (
                <Alert tone="danger" onDismiss={() => setMemoryError(null)}>
                  {memoryError}
                </Alert>
              ) : memories.length === 0 ? (
                <EmptyState
                  title="No memories saved"
                  description="Add a preference such as “Prefers step-by-step explanations with examples” to personalize answers."
                />
              ) : (
                <ul className="space-y-2">
                  {memories.map((memory) => (
                    <li
                      key={memory.id}
                      className="rounded-xl border border-slate-200 bg-white px-3.5 py-3"
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <Badge tone="primary">{humanize(memory.memory_type)}</Badge>
                            {memory.subject ? <Badge tone="neutral">{memory.subject}</Badge> : null}
                            {!memory.enabled ? <Badge tone="danger">Disabled</Badge> : null}
                          </div>
                          <p className="mt-1.5 text-xs leading-relaxed text-slate-700">{memory.content}</p>
                          <p className="mt-1 text-[10px] text-slate-400">
                            Importance {memory.importance.toFixed(1)} · saved {formatDate(memory.created_at)}
                          </p>
                        </div>
                        <div className="flex shrink-0 gap-1">
                          <button
                            type="button"
                            aria-label={`Edit memory: ${memory.content.slice(0, 40)}`}
                            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                            onClick={() => openEditMemory(memory)}
                          >
                            <Pencil className="h-3.5 w-3.5" />
                          </button>
                          <button
                            type="button"
                            aria-label={`Delete memory: ${memory.content.slice(0, 40)}`}
                            className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                            onClick={() => setDeleteTarget(memory)}
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </div>
                    </li>
                  ))}
                </ul>
              )}

              <p className="flex items-start gap-1.5 text-[11px] leading-relaxed text-slate-400">
                <Info className="mt-0.5 w-3 shrink-0" />
                StudyX never stores passwords, keys or payment details. Conversation turns are not saved
                automatically.
              </p>
            </div>
          </Card>

          <Card>
            <CardHeader title="Appearance" description="Theme preference." />
            <div className="space-y-2 p-5 pt-4">
              <div className="flex items-center justify-between rounded-xl border border-primary-200 bg-primary-50/60 px-3.5 py-3">
                <span className="inline-flex items-center gap-2 text-xs font-semibold text-primary-800">
                  <Sun className="h-4 w-4" /> Light theme (active)
                </span>
                <Badge tone="primary">Default</Badge>
              </div>
              <div className="flex items-center justify-between rounded-xl border border-slate-200 px-3.5 py-3 opacity-70">
                <span className="inline-flex items-center gap-2 text-xs font-semibold text-slate-500">
                  <Moon className="h-4 w-4" /> Dark theme
                </span>
                <Badge tone="neutral">Not implemented</Badge>
              </div>
              <p className="flex items-start gap-1.5 text-[11px] leading-relaxed text-slate-400">
                <Info className="mt-0.5 h-3 w-3 shrink-0" />
                Theme preference is not stored by the backend, so only the light theme is offered. No
                fake preference toggle is shown.
              </p>
            </div>
          </Card>

          <Card>
            <CardHeader
              title="Application information"
              description="Frontend configuration — no secrets are exposed here."
            />
            <dl className="grid gap-3 p-5 pt-4 sm:grid-cols-2">
              <InfoTile icon={GraduationCap} label="Application" value={`StudyX v${APP_VERSION}`} />
              <InfoTile icon={ShieldCheck} label="Backend API" value={API_BASE_URL} mono />
              <InfoTile icon={Sparkles} label="Frontend stack" value="React 18 · TypeScript · Vite · Tailwind" />
              <InfoTile icon={Info} label="AI provider" value="Configured on the backend (mock or OpenAI-compatible)" />
            </dl>
            <div className="px-5 pb-5">
              <p className="mb-2 text-[11px] font-bold uppercase tracking-wide text-slate-400">
                Registered agent skills
              </p>
              {skills.loading ? (
                <p className="text-[11px] text-slate-400">Loading skills…</p>
              ) : skills.error ? (
                <p className="text-[11px] text-rose-500">{skills.error}</p>
              ) : (
                <div className="flex flex-wrap gap-1.5">
                  {(skills.data ?? []).map((skill) => (
                    <Badge key={skill.name} tone="info">
                      {humanize(skill.name)}
                    </Badge>
                  ))}
                </div>
              )}
            </div>
          </Card>

          <Card>
            <CardHeader title="Session" description="Sign out of this browser session." />
            <div className="p-5 pt-4">
              <Button
                variant="danger"
                leftIcon={<LogOut className="h-4 w-4" />}
                onClick={() => setLogoutOpen(true)}
              >
                Log out
              </Button>
              <p className="mt-2 text-[11px] text-slate-400">
                Clearing your access token ends the session immediately.
              </p>
            </div>
          </Card>
        </div>
      </div>

      <Modal
        open={logoutOpen}
        onClose={() => setLogoutOpen(false)}
        title="Log out of StudyX?"
        size="sm"
        footer={
          <>
            <Button variant="secondary" onClick={() => setLogoutOpen(false)}>
              Cancel
            </Button>
            <Button variant="danger" onClick={logout}>
              Log out
            </Button>
          </>
        }
      >
        <p className="text-sm text-slate-600">
          You will be returned to the sign-in page. Your study documents and progress remain stored in
          the backend.
        </p>
      </Modal>

      <MemoryEditor
        open={editorOpen}
        memory={editing}
        busy={memoryBusy}
        onClose={() => {
          setEditorOpen(false);
          setEditing(null);
        }}
        onSubmit={submitMemory}
      />

      <Modal
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title="Delete this memory?"
        size="sm"
        footer={
          <>
            <Button variant="secondary" onClick={() => setDeleteTarget(null)} disabled={memoryBusy}>
              Cancel
            </Button>
            <Button variant="danger" loading={memoryBusy} onClick={confirmDeleteMemory}>
              Delete
            </Button>
          </>
        }
      >
        <p className="text-sm text-slate-600">
          “{deleteTarget?.content ?? ''}” will be removed permanently and will no longer shape your
          answers.
        </p>
      </Modal>

      <Modal
        open={clearOpen}
        onClose={() => setClearOpen(false)}
        title="Clear all memories?"
        size="sm"
        footer={
          <>
            <Button variant="secondary" onClick={() => setClearOpen(false)} disabled={memoryBusy}>
              Cancel
            </Button>
            <Button variant="danger" loading={memoryBusy} onClick={confirmClearMemories}>
              Clear all memories
            </Button>
          </>
        }
      >
        <p className="text-sm text-slate-600">
          This deletes all {memories.length} saved memory item(s) for your account. Your documents,
          notes, quizzes and study plans are not affected. This cannot be undone.
        </p>
      </Modal>
    </div>
  );
}

interface MemoryForm {
  memoryType: MemoryType;
  content: string;
  subject: string;
  topicTags: string;
}

function MemoryEditor({
  open,
  memory,
  busy,
  onClose,
  onSubmit,
}: {
  open: boolean;
  memory: MemoryItem | null;
  busy: boolean;
  onClose: () => void;
  onSubmit: (values: MemoryForm) => Promise<void>;
}) {
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<MemoryForm>({
    defaultValues: {
      memoryType: 'profile',
      content: '',
      subject: '',
      topicTags: '',
    },
  });

  useEffect(() => {
    if (!open) return;
    reset({
      memoryType: memory?.memory_type ?? 'profile',
      content: memory?.content ?? '',
      subject: memory?.subject ?? '',
      topicTags: memory?.topic_tags ?? '',
    });
  }, [open, memory, reset]);

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={memory ? 'Edit memory' : 'Add a memory'}
      description="Write a short, factual note about how you like to study. It is used only for your account."
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={busy}>
            Cancel
          </Button>
          <Button
            loading={busy}
            onClick={handleSubmit(async (values) => {
              await onSubmit(values);
            })}
          >
            {memory ? 'Save changes' : 'Add memory'}
          </Button>
        </>
      }
    >
      <form className="space-y-4" onSubmit={handleSubmit(onSubmit)} noValidate>
        <Field label="Memory type" htmlFor="memory-type" required>
          <Select id="memory-type" {...register('memoryType')} disabled={Boolean(memory)}>
            <option value="profile">Profile</option>
            <option value="learning_preference">Learning preference</option>
            <option value="academic_context">Academic context</option>
            <option value="interaction">Interaction note</option>
          </Select>
        </Field>
        <Field
          label="Memory"
          htmlFor="memory-content"
          required
          error={errors.content?.message}
          hint="Up to 2,000 characters. Do not include passwords, keys or payment details."
        >
          <Textarea
            id="memory-content"
            rows={4}
            maxLength={2000}
            placeholder="Prefers step-by-step explanations with worked examples."
            invalid={Boolean(errors.content)}
            {...register('content', {
              required: 'Describe the memory in a sentence.',
              maxLength: { value: 2000, message: 'Use 2,000 characters or fewer.' },
            })}
          />
        </Field>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Subject (optional)" htmlFor="memory-subject">
            <Input id="memory-subject" maxLength={100} placeholder="Biology" {...register('subject')} />
          </Field>
          <Field label="Tags (optional)" htmlFor="memory-tags" hint="Space-separated keywords.">
            <Input id="memory-tags" maxLength={500} placeholder="exams revision" {...register('topicTags')} />
          </Field>
        </div>
      </form>
    </Modal>
  );
}

function InfoTile({
  icon: Icon,
  label,
  value,
  mono,
}: {
  icon: typeof User;
  label: string;
  value: string;
  mono?: boolean;
}) {
  return (
    <div className="rounded-xl border border-slate-100 bg-slate-50/60 px-3 py-2.5">
      <dt className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wide text-slate-400">
        <Icon className="h-3 w-3" /> {label}
      </dt>
      <dd className={`mt-1 break-words text-xs font-medium text-slate-700 ${mono ? 'font-mono' : ''}`}>
        {value}
      </dd>
    </div>
  );
}
