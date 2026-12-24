---
name: practice-rsi
description: >
  从用户的工程实践中提取行为特征，生成并迭代属于该用户的专属 skill 集（skill 级 RSI）。
  把明确的纠正、被确认的做法、跨任务复现的模式沉淀为可检验的规则，写回对应 skill 并持续复核。
  当用户说「提取我的习惯」「生成我的专属 skill」「practice rsi」「复盘工程实践」「把这条经验/纠正记进 skill」「更新我的规则」「完善某个 skill」，或在任务收尾、被用户明确纠正做法时使用。
argument-hint: "[capture|distill|evolve|audit]"
---

# Practice RSI

把用户的实际做法（不是模型猜的做法）变成 skill，并让 skill 在使用中持续自更新。

闭环：**观测 capture → 过滤晋升 distill → 写回 evolve → 复核 verify → 审计 audit**。

## 状态

目录：`~/.luckyagent/skills/practice-rsi/state/`

- `ledger.md`：候选特征与命中计数（一行一条观测）
- `evolution.md`：每个 skill 的变更日志（日期 / skill / 改了什么 / 依据 / 备份）
- `history/<skill>-<YYYYMMDD-HHMM>.md`：改动前的旧 SKILL.md 备份

`history/` 为空也要保留目录；状态文件缺失时先按本文格式初始化，再继续。

## 信号分级

| 类型 | 含义 | 例子 |
| --- | --- | --- |
| correction | 用户否定或改写了我的做法，**最强信号** | 「别这么写提交信息」「不要加这个抽象」 |
| confirm | 用户接受/明确要求复用非显然做法 | 「就按这个格式」「以后都带上验证结果」 |
| pattern | 跨任务重复出现的做法，需可追溯证据 | 连续 3 个 PR 都先查远程默认分支 |

不入库：模型自我总结的「好经验」、单次偶然、无证据推测、对第三方的评价。

## 流程

### 1 capture（轻量，随时可做，不打断任务）
完成一步工作或收到明确纠正后，往 `ledger.md` 记一行：

```
- reply-style-01 | 2026-12-24 | correction | scope=reply-style | 技术汇报结论先行，不用机械播报腔 | 证据: <会话日期/用户原话摘要/commit/文件路径> | hits=1 | status=candidate
```

- `id` 用 `<scope>-<两位序号>`，如 `git-commit-01`；晋升、审计、回滚都引用它
- 一条只写一个可观测行为，写成可检验判据：说清做什么 / 不做什么，不写「要仔细」「多思考」
- 证据必须可复查：用户原话摘要、commit、文件路径、会话日期；多条用 `; ` 分隔
- 同 id 同行为再次出现 → 只改 `hits` 与日期/证据，不新增行；行为变了 → 新开一行
- capture 静默执行，不向用户逐条播报

### 2 过滤晋升（distill，硬门防过拟合）
只有满足下列条件才可晋升为 skill 规则：

- correction：用户明确说「以后都这样 / 记住」→ 直接晋升；单次未强调 → candidate，需 hits≥2 或用户确认
- confirm / pattern：hits≥2 且出现在**不同任务或不同日期**，且没有反向证据
- 涉及安全红线或用户明确边界的一次性强纠正（如「别替我发消息」「凭证不要落盘」）→ 可直接晋升
- 永不入库：单次偶然、模型自我总结、无证据推测、凭证/密钥、第三方隐私与聊天原文
- **反例优先于命中数**：一旦出现用户否定，立即降级，不拿旧 hits 压新证据

### 3 写回（evolve）
去向按顺序选，能改就不新建：

1. 已有用户 skill 覆盖该行为 → 最小 diff 改它（加规则，或收紧 description 触发词）
2. 项目特定规则（框架约定、仓库边界）→ 不写 skill，建议写进该仓库 `AGENTS.md` / `docs`，由用户确认
3. 确实跨项目且无归属 → 新建 `user-<domain>` skill；同一领域只维护一个

写规则的要求：

- 每条规则固定四段：**判据**（可检验的行为）/ **适用**（何时用）/ **例外**（何时不用）/ **依据**（ledger id + 证据）
- 规则冲突：旧规则标 `superseded (日期 + 反例)`，不静默删除
- description 必须写触发词与场景，保证下次同类任务能被召回——触发不了等于没写
- 改前先备份旧 SKILL.md 到 `state/history/<skill>-<YYYYMMDD-HHMM>.md`，并在 `evolution.md` 记一行
- 正文保持精简：单个用户 skill 正文不超过约 80 行 / 3KB，超出再拆 `references/`

### 4 复核（verify）
规则晋升后不是终点：

- 后续同类任务里留意用户是否接受新做法：没再纠正且流程顺畅 → 视为一次自然命中
- 被再次纠正 → 用 `history/` 备份回滚 skill，ledger 标 `rejected` 并写明反例，evolution 记「回滚 + 原因」
- 同一规则被自然接受 ≥2 次且无反驳 → 可标 `stable`，不再刷计数

### 5 审计（audit）
触发：用户说 `/practice-rsi audit`，或距上次审计超过 14 天时在任务收尾提一次。扫 ledger 列出：

- 达标待晋升的 candidate
- 超过 30 天无新命中的单次 candidate → 建议 `rejected`
- 与最新证据冲突的 promoted / stable 规则
- 正文超预算、description 触发词过窄的 skill

只输出清单与建议，经用户确认后再改 skill，不自行批量晋升。

## 写入前自检

1. **回放**：拿最近一个反例/纠正，新规则会不会错判它？
2. **触发**：只读 description，下次同类任务能召回吗？
3. **可回退**：旧文件已备份到 `history/`，`evolution.md` 有记录
4. **克制**：一个领域一个 skill，正文精简，新规则先加正文，不急着拆 references
5. **脱敏**：规则里不含凭证、密钥、住址、联系方式、他人私聊原文

## 输出口径

- 汇报只给：新增/修改了哪个 skill、哪条规则、依据哪条证据、是否需要用户拍板
- 不替用户决定价值观或边界；规则冲突时把两种做法摆出来问
