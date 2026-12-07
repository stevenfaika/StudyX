# StudyX — 答辩前最终检查清单

**用途：** 答辩当天按时间顺序执行，确保系统、演示、问答和提交物全部就绪。
**配套文件：** `StudyX-Mock-Defense-QA.md`（第 16 节主速查表）、`StudyX-Live-Demo-Guide.md`、`submission-checklist.md`。

状态：`[ ]` 未确认 · `[x]` 已确认

---

## 1. T-24 小时：内容与证据

### 1.1 必背数字（5 个）

- [ ] **206** — 后端 pytest 全部通过
- [ ] **39** — 前端 Vitest 全部通过（10 个文件）
- [ ] **95** — 实时 HTTP 检查（40 + 24 + 31）
- [ ] **60** — harness 场景：59 通过 / 0 失败 / 1 跳过；已执行场景通过率 100%
- [ ] **16** — 数据库表；外键干净、无孤儿行

补充数字（被追问时使用）：

- [ ] harness 平均 **306.1 ms/场景**，run ID `harness-20261205T163802Z-468`
- [ ] 9 个意图、6 个自定义技能 + 1 个通用兜底、9 个工具
- [ ] JWT HS256、60 分钟；bcrypt cost 12

### 1.2 四个开场白（说一句，停一秒）

- [ ] "Final verified results."（Q19）
- [ ] "A skip is not a failure."（Q20）
- [ ] "The biggest limitation is…"（Q21）
- [ ] "I don't — not in the factual sense."（Q23）
- [ ] 备用："Nine steps."（Q12）

### 1.3 必须能说清的边界

- [ ] 默认 provider 是 MockProvider，**未评估真实 LLM 的事实质量**
- [ ] harness 验证结构、路由、持久化、安全，**不验证事实正确性**
- [ ] 文档与记忆检索是词法的，**无 embedding、无 OCR**
- [ ] SQLite + 单进程适合课程部署，**不是 10,000 并发的压测结论**
- [ ] 60 个场景不要报成 "60/60"；应报 **59 通过、1 跳过**

### 1.4 材料

- [ ] 学生姓名、学号、导师姓名已替换所有 `[Student Name]` / `[Supervisor Name]`
- [ ] PPT 18 页，逐页有演讲备注；已导出 PDF 备份
- [ ] 最终报告、用户手册、README 已导出 PDF（如学院要求）
- [ ] 主速查表打印一份放在手边

---

## 2. T-2 小时：环境与演示

### 2.1 配置

- [ ] `backend/.env` 存在，包含 `SECRET_KEY`、`DATABASE_URL`、`FRONTEND_ORIGINS`
- [ ] `LLM_PROVIDER=mock`（除非你已明确准备好真实 key 并愿意现场承担风险）
- [ ] `FRONTEND_ORIGINS` 包含 `http://localhost:5173,http://127.0.0.1:5173`
- [ ] 若演示 harness：确认使用的账号在 `HARNESS_ADMIN_EMAILS` 中；为空时仅**最早注册的账号**可执行
- [ ] 演示账号可以正常登录（不要在现场猜密码）

### 2.2 启动后端

```powershell
cd d:\Trae\StudyX\backend
# 如使用虚拟环境，先激活
python -m uvicorn app.main:app --port 8000
```

- [ ] 健康检查返回 200：`curl.exe -s http://127.0.0.1:8000/api/health`
- [ ] 启动日志无异常堆栈

### 2.3 启动前端

```powershell
cd d:\Trae\StudyX\frontend
npm run dev
```

- [ ] 打开 `http://localhost:5173` 能正常加载（当前 Vite 绑定 IPv6 localhost；若 `127.0.0.1` 打不开属正常）
- [ ] 登录成功，`/dashboard` 可访问
- [ ] 发一条 agent 消息，响应中 `provider` 为 `mock`（与默认配置一致）
- [ ] 如演示 harness：`/harness` 可见历史报告，且当前账号有执行权限

### 2.4 演示顺序（详见 Live Demo Guide）

- [ ] 登录 → Dashboard → Homework → AI Notes → Flashcards → Test Prep
- [ ] → Study Planner → Progress → Documents → Settings/Memory → Harness
- [ ] 时间不足时只演示：登录、Homework、Notes、Quiz、Harness（5 分钟版）

### 2.5 兜底准备

- [ ] 12 张界面截图可离线打开（`docs/final-submission/assets/`）
- [ ] harness 历史报告可离线打开（`backend/reports/harness/`）
- [ ] 报告 PDF 与 PPT PDF 在本地，不依赖网络
- [ ] 关闭通知、自动更新；接通电源；准备手机热点

---

## 3. T-30 分钟：现场

- [ ] 投影/分辨率正常，浏览器缩放 100%，字号可读
- [ ] 两个标签页：应用、报告/速查表
- [ ] 后端与前端的终端窗口可见，便于展示运行状态
- [ ] 计时器就绪（主题 45–75 秒，追问 20–30 秒）
- [ ] 水、纸质速查表、演示顺序卡
- [ ] 关闭聊天软件、邮件和无关浏览器标签

---

## 4. 演示失败预案

### 4.0 通用三步（任何故障都先套这三句）

1. **承认，不道歉过度：** "The demo environment isn't cooperating."
2. **限定影响：** "This affects the live view, not the verified result."
3. **切证据 + 后续：** "I'll show the preserved evidence, and diagnose it after the session."

原则：**不在台上做超过 60 秒的故障排查。** 语速放慢，不要连续说 "sorry"。

### 4.1 后端启动失败

> "The API process didn't come up in time, so I won't debug it live. The backend is verified by 206 passing tests and 95 live HTTP checks, and the response contract is documented. I'll walk through the request flow here, show the verified outputs, and diagnose the startup issue right after the session."

动作：打开启动日志指出最后一行；切到截图与测试报告；不要在台上反复重启。

### 4.2 前端无法连接 API

> "The frontend is running, but it can't reach the API. The two likely causes are the backend port or the CORS allow-list. Rather than spend the panel's time on it, I'll show the same screens from the verified run and the API responses from the test log. The integration itself was verified by 95 live checks."

动作：只快速确认一次 8000 端口；仍失败立即切截图。

### 4.3 LLM 提供商不可用

> "The default provider is MockProvider, which makes no network call — so this is not a provider outage, it's the configured behaviour. A real provider is enabled only through environment variables, and its answer quality was not evaluated in this submission. What I can demonstrate is the pipeline: routing, validation, persistence and safe failure."

动作：不要现场填真实 key；说明这是设计选择，不是故障。

### 4.4 Harness 执行超时

> "The run hasn't returned within the demo window, so I'll use the preserved report instead. The final run is `harness-20261205T163802Z-468`: 60 scenarios, 59 passed, 0 failed, 1 skipped, average 306.1 milliseconds per scenario. Every run is timestamped and kept, so the result is reproducible rather than a one-off screenshot."

动作：直接打开 `backend/reports/harness/` 下的 Markdown 报告。

### 4.5 登录失败

> "The demo account isn't authenticating. Registration is part of the verified flow, so I'll create a fresh account and continue. I won't display any credentials on screen."

动作：现场注册新账号；若仍失败，切到已登录界面的截图。**绝不猜测或展示真实密码。**

### 4.6 网络中断

> "The application runs locally — FastAPI, SQLite and the React build are all on this machine — so the core demo is unaffected. Only an external LLM or web search would need the network; with the default provider, no outbound call is made."

动作：继续本地演示；不要打开依赖外网的页面。

### 4.7 绝对不要说的话

- "It worked five minutes ago."（无意义，且显得失控）
- "This is the venue's laptop / network."（推责）
- "Let me try one more time."（连续重试超过一次）
- "I don't know why."（改为："I'll diagnose it after the session."）
- 任何编造的错误原因或"刚才通过了"的未经验证说法

---

## 5. 问答纪律

- [ ] 结论先行，再给一个事实或数字，最后一句边界
- [ ] 主题答案 45–75 秒；追问 20–30 秒；超过 90 秒主动收住
- [ ] 每题只报一个数字，确保准确
- [ ] 不防御：承认局限，给出下一步
- [ ] 不知道时用四步法：澄清 → 回答已知 → 标记边界 → 给验证方法

**绝不说：**

- "The AI answers are always correct."
- "We passed 60 out of 60."
- "The harness proves the answers are correct."
- "I used a real LLM."
- "It scales to thousands of users."

---

## 6. 提交物清单

- [ ] 最终报告（`StudyX-Final-Project-Report.md` / PDF）
- [ ] 演示文稿（`StudyX-Final-Presentation.pptx` / PDF）
- [ ] 用户手册（`StudyX-User-Manual.md` / PDF）
- [ ] 源代码（`backend/`、`frontend/`）
- [ ] 答辩问答与速查表（`StudyX-Mock-Defense-QA.md`）
- [ ] README 与提交清单（`README.md`、`submission-checklist.md`）
- [ ] 截图与 harness 报告（如学院要求附证据）

---

## 7. 最后 5 分钟自检

- [ ] 能不看稿说出 206 / 39 / 95 / 60 / 16
- [ ] 能不看稿说出四个开场白
- [ ] 能解释 "59 通过、1 跳过、已执行 100%"
- [ ] 能解释为什么 harness 不证明答案正确
- [ ] 能说出默认 provider 是 Mock 以及如何切换真实 provider
- [ ] 应用已在浏览器中登录并停在 Dashboard
- [ ] harness 历史报告已打开或可一键打开
- [ ] 截图、PDF、演示脚本均有本地副本
- [ ] 姓名、学号、导师信息已填写
- [ ] 计时器与水已就位

全部勾选后，按 `StudyX-Mock-Defense-QA.md` 第 16 节速查表过一遍开场白，即可进入答辩。
