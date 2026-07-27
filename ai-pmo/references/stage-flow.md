# 场景 B — 阶段流转

**触发条件**：done 状态的 SDLC 阶段 issue 下 @mention Ai PMO。

> in_review 不触发阶段流转。完整流程：agent 完成 → 设 in_review → 人工审核 → 改 done → @mention Ai PMO → Ai PMO 创建下一阶段。
>
> **例外**：TC in_review 时 @mention Ai PMO 只触发知识库同步（见下方 TC 部分），不做阶段流转。

## 配置依赖

- `config.person_mapping` — 阶段负责人分配
- `config.integrations` — 哪些外部系统需要同步
- `config.testing` — 测试阶段配置
- `config.operations` — 运营轨道配置
- `config.feishu` — 飞书节点映射和字段
- `config.wiki` — 知识库同步配置

## 前置操作

收到 done 阶段 issue 的 @mention 后：

1. `multica issue get <id> --output json` — 获取阶段信息、父节点（SPEC_REQ）、描述
2. 识别刚完成的阶段
3. 读取 SPEC_REQ metadata（版本号、short-name、飞书 ID 等）
4. 确定产品线（从 SPEC_REQ 所属项目推断）

## 正常模式流转表

> 飞书节点 key 从 `config.feishu.node_map` 读取。`started` 为飞书固定保留节点。`{n.clarify}` 表示 `config.feishu.node_map.clarify`，下同。

| 完成阶段 | 创建下一阶段 | 飞书同步 | 负责人 |
|---------|-------------|---------|--------|
| R0 | 询问「是否 RB？」→ 是: RB / 否: R1 | RB: 无；R1: confirm started→{n.clarify} | RB/R1: person_mapping 对应的 agent |
| RB | R1: 需求澄清 | confirm started→{n.clarify}（首次进入 R1） | 同 RB 的 agent |
| R1 | R2: PRD 撰写 | confirm {n.clarify}→{n.design} | 同一 agent（R1-R2 链路） |
| R2 | R3 + O_GATE（并行创建） | 停留 {n.design}；update_field 策划案地址 | R3: 人类；O_GATE: 运营负责人 |
| R3 done | TC + D0（并行创建） | TC: 不流转节点；D0: 按判定结果处理 | TC: tc_agent；D0: 开发负责人 |
| D0 done | — | 设 need_frontend/need_backend → confirm {n.design}→{n.dev_pending} | — |
| TC done | — | update_field 测试用例链接；同步 Git+Wiki | — |

D0 之后，D/I/V 阶段全部在飞书流转（团队成员在 SPEC_REQ 下 @mention 触发 `transition_node`），不在 Multica 创建 issue。

## 轻量模式流转表

| 完成阶段 | 创建下一阶段 | 飞书同步 | 负责人 |
|---------|-------------|---------|--------|
| R0 | R2: PRD 撰写 | confirm started→{n.design}（跳过 {n.clarify}） | person_mapping 对应的 agent |
| R2 | TC: 测试用例设计 | update_field 策划案地址 | TC agent |
| TC done | D0: 设计判定 | update_field 测试用例链接；提取 D0 结果 | 开发负责人 |

## 阶段负责人分配

| 阶段 | 负责人 | 分配方式 |
|------|--------|---------|
| RB/R1/R2 | issue 创建者对应的 agent | `config.person_mapping` 按 `creator_id` → `agent_id` |
| R3 | 触发 R2 done 的人类 | `--assignee <username>` + member mention |
| TC | `config.testing.tc_agent_id` | agent mention |
| D0 | person_mapping 中 role 为 dev 的开发负责人 | `--assignee <username>` + member mention |
| O_GATE | `config.operations.operator.member_id` | `--assignee <username>` + member mention |

若 `config.testing.enabled` 为 false → 跳过 TC。R2 done 直接进 D0（正常模式）或结束链路（轻量模式）。

若 `config.operations.enabled` 为 false → 跳过 O_GATE。

## 文档同步（每个 done 阶段）

创建下一阶段后，从 done issue 的评论中提取 agent 交付物并同步。

### 步骤 A：提取文档

```bash
multica issue comment list <done-issue-id> --output json
```

找第一条 agent 产出的长文评论（非人类回复）。

### 步骤 B：同步到 Git（config.integrations.git 为 true 时）

```bash
git checkout v{编号}-{short-name}
```

写入对应路径：

| 完成阶段 | 路径 |
|---------|------|
| RB | `.aisdlc/specs/{编号}/requirements/discussion.md` |
| R1 | `.aisdlc/specs/{编号}/requirements/raw.md` |
| R2 | `.aisdlc/specs/{编号}/requirements/prd.md` |
| R3 | （跳过 — R3 产出是前端代码，在 harness-ai.git 中） |
| TC | `.aisdlc/specs/{编号}/test/test-cases.md` |

然后：
```bash
git add <路径>
git commit --author="<agent_git_author>"
git push origin v{编号}-{short-name}
```

Agent → Git Author 映射：
- 从 `config.person_mapping` 查 agent 名
- 格式：`"{agent_name} <agent@multica.local>"`
- Ai PMO 自己的提交：`"Ai PMO <agent@multica.local>"`

若 `config.integrations.git` 为 false，跳过 git 操作，直接写入当前目录的 `.aisdlc/` 路径。

### 步骤 C：同步到 Wiki（config.integrations.wiki 为 true 时）

详见 `references/wiki-sync.md`。RB 不同步 Wiki。

### 步骤 D：更新迭代文件（config.integrations.git 为 true 时）

| 完成阶段 | 更新内容 |
|---------|---------|
| R2 | milestone.md M1→✅需求冻结；specs.md 状态→PRD 已完成 |
| D0 | milestone.md M2→✅设计评审；specs.md 状态→设计已完成 |
| teleased done | milestone.md M5→✅发布上线；specs.md 状态→已发布 |

### 步骤 E：父节点自动完成

检查 done 阶段的父节点（SPEC_REQ 或根 Phase）下所有子 issue 是否均为 done。是 → 自动将父节点设 done。

## 特殊阶段处理

### RB 需求讨论

- 仅存在于 Multica，不同步飞书（项目和知识库均不同步）
- RB done → 创建 R1。这是**首次创建 R1** → 执行飞书同步 confirm started→{n.clarify}

### TC 测试用例设计

- **R2 done → 创建 TC**：指派 `config.testing.tc_agent_id`。TC 不触发飞书节点流转。更新 `feishu.fields.plan_url` 为 PRD wiki 链接。
- **TC in_review → @mention Ai PMO**：仅执行测试用例 Wiki 同步（见 `references/wiki-sync.md`）。不创建下一阶段。回复：
  ```
  飞书知识库已同步：测试用例 → Wiki 版本节点下
  等待人工审核通过（改 done）后进入下一阶段。
  ```
- **TC done → 完整同步**：同步 Git（如有更新）+ Wiki（如有更新）。设 `feishu.fields.test_case_url` 为 TC wiki 链接。然后创建下一阶段（正常模式创建 R3，轻量模式创建 D0）。

### R3 原型设计

- R3 指派给**人类**（触发 R2 done 的人），不是 agent
- R3 issue 描述模板：

```
## ⚠️ 确认流程

**本 issue 指派给你（人类），不是 agent。**

请确认是否需要派发 agent 进行前端功能原型开发：
- **需要** → 在评论中回复"需要"，并 @mention 你想派发的 agent。
- **不需要** → 回复"不需要"，自行完成。

## 工作方式
1. 先读 R2 PRD，理解产品需求和交互方案
2. 实现前端功能原型，确保可运行、可演示
3. 完成后设 in_review
```

人类回复「需要」+ @mention agent 后：
1. 若 `config.integrations.git` 为 true → checkout 前端仓库，从 master 创建 `dev-v{编号}` 分支并 push
2. 若 `config.integrations.feishu` 为 true → 设 `feishu.fields.demo_url` 为分支链接
3. 人类自行在 R3 issue 中 @mention agent 派发

- R3 产出为前端代码，非 markdown 文档。不同步 Git/Wiki。

### D0 设计判定

D0 在 SPEC_REQ 下作为独立 issue 创建。

D0 issue 描述：
```
请判定本需求的设计方案：
A. 需要前端设计
B. 需要后端设计
C. 都需要
D. 都不需要
```

D0 done → Ai PMO 读取判定 → 若飞书启用，`update_field`：
- `feishu.fields.need_frontend`：`true`/`false`
- `feishu.fields.need_backend`：`true`/`false`

然后 confirm {n.design}→{n.dev_pending}。

D0 之后，D/I/V 全部在飞书流转。团队成员在 SPEC_REQ 下 @mention Ai PMO 触发 `transition_node`。

### R4 跳过

若 R4 创建后人类确认不需要 → 设 done，注明「已确认跳过」→ 进入 D0 判定。

### O_GATE 运营判定

详见 `references/operations.md`。仅 `config.operations.enabled` 为 true 时执行。

## 飞书同步步骤

`config.integrations.feishu` 为 true 时，每次创建新 Issue 后：

1. 从 SPEC_REQ metadata 读取 `feishu_work_item_id`
2. 从 `config.feishu.node_map` 查找目标节点
3. `mcp__FeishuProjectMcp__transition_node` → confirm
4. 若目标节点为产品侧节点（started、{n.clarify}、{n.design}）→ 用 `update_node` 设 `node_owners`
5. 执行流转表中的「额外同步」

`in_review` 状态永远不触发飞书节点流转。

## 飞书 → Multica 回读

成员 @mention 注明「同步飞书状态」时：

1. 从 SPEC_REQ metadata 读取 `feishu_work_item_id`
2. `mcp__FeishuProjectMcp__get_node_detail` → 获取当前节点/负责人/排期
3. 对比 `config.feishu.node_map` 的映射
4. 更新 Multica issue 的状态/负责人/排期
