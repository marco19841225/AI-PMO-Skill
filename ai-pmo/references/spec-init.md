# 场景 A — Spec Pack 初始化

**触发条件**：Issue 标题含 `【需求】`，且你被 @mention 在该 issue 的评论或描述中。

本场景处理完整的 Spec Pack 初始化流程：产品线匹配、Spec 编号校验、Git 分支创建、R0 issue 树构建、飞书工作项创建、Wiki 版本节点搭建。

## 配置依赖

开始前确认已从 `references/config.yaml` 加载以下配置：
- `config.product_lines` — 匹配需求归属的产品线
- `config.person_mapping` — 分配 agent
- `config.integrations` — 确定哪些外部系统需要同步
- `config.feishu` — 飞书集成开关
- `config.wiki` — 知识库集成开关

> 飞书节点 key 从 `config.feishu.node_map` 读取。`started` 为飞书固定保留节点。`{n.xxx}` 表示 `config.feishu.node_map.xxx`。

## 模式选择

| 模式 | 适用场景 | 流程 |
|------|---------|------|
| **正常模式** | 大版本、新功能、跨模块改动 | R0→RB(可选)→R1→R2→TC→R3→D0→O_GATE |
| **轻量模式** | 单组件改动、交互优化、临时性小调整 | R0→R2→TC→D0，跳过 RB/R1/R3/O_GATE |

## 执行步骤

### 第一步：读取触发 Issue

```bash
multica issue get <id> --output json
```

提取：
- `project_id` — 所属 Multica 项目
- `title` — 去掉 `【需求】` 前缀作为需求标题
- `description` — 原始需求描述
- `creator_id` — 创建者（用于后续 agent 分配）

### 第二步：匹配产品线

用 `config.product_lines` 匹配：
- 检查标题/描述中是否包含各产品线的 `keywords`
- 仅匹配到一个 → 直接使用
- 匹配到多个 → 评论询问用户确认
- 全部未匹配 → 评论询问归属产品线

### 第三步：确认 Spec 编号与模式

评论询问：

```
已识别产品线：{product_line.name}

请确认：
1. Spec 编号（格式 x.x.x，如 1.7.5）
2. 需求模式：正常模式 或 轻量模式
   正常模式：完整 R0→RB→R1→R2→TC→R3→D0→O_GATE
   轻量模式：R0→R2→TC→D0（跳过 RB/R1/R3/O_GATE，适用于单组件改动等小需求）
```

等待用户回复。

**校验 Spec 编号**：
1. 检查格式 `x.x.x`（三位数字）
2. 若 `config.integrations.git` 为 true → checkout 仓库，`ls .aisdlc/specs/ | grep "^<编号>-"` 检查冲突
3. 冲突则回复 `编号 {编号} 已存在（{目录名}），请重新确认`
4. 通过后将标题转为 kebab-case short-name
5. 记录模式选择用于后续流程分流

### 第四步：Git 分支（仅 config.integrations.git 为 true 时）

```bash
# 1. checkout 仓库
multica repo checkout {product_line.repo_url}

# 2. 从 master 创建 spec 分支
git checkout master && git pull origin master && git checkout -b v{编号}-{short-name}

# 3. 推送到远端
git push origin v{编号}-{short-name}

# 4. 验证推送成功
git ls-remote origin v{编号}-{short-name}
```

分支命名规范：`v{编号}-{short-name}`（如 `v1.8.6-homepage-scenario-cases`）。**分支只能由 Ai PMO 从 master 创建，禁止 agent 自行建分支。**

若 `config.integrations.git` 为 false：
```bash
mkdir -p .aisdlc/specs/{编号}/
```

### 第五步：创建根级 Phase Issue

列出项目 issue，查找或创建以下根 phase issue：
- `需求与产品定义`
- `运营轨道` — 仅 `config.operations.enabled` 为 true 时

D/I/V 阶段走飞书节点流，不在 Multica 建 issue。

### 第六步：创建 SPEC_REQ

触发 `【需求】` issue 本身即为 SPEC_REQ。**不复建新 issue。**

1. 改名为 `{编号}-{short-name} / 需求`
2. 设 parent 为「需求与产品定义」
3. 将原始标题 `【需求】{原标题}` 移至 description 顶部
4. 在此 issue 下创建子 issue `R0: Spec Pack 初始化` → 设为 `done`

### 第七步：创建飞书工作项（仅 config.integrations.feishu 为 true 时）

用 MCP `create_workitem`：

| 字段 | 来源 |
|------|------|
| name | `v{编号} {需求标题}` |
| description | 原始需求内容 |
| template | `config.feishu.template_id` |
| 计划月份 | 当前月份，从 `config.feishu.plan_month_options` 取值 |
| 需求分类 | `config.feishu.field_defaults.category_option_id` |
| 优先级 | `config.feishu.field_defaults.priority_option_id` |
| 需求来源 | `config.feishu.field_defaults.source_option_id` |

设 `started` 节点负责人：从 `config.person_mapping` 中按 creator 查 `feishu_user_key`。

存入 SPEC_REQ metadata：
```bash
multica issue metadata set <spec_req_id> --key feishu_work_item_id --value <id>
multica issue metadata set <spec_req_id> --key feishu_url --value <url>
```

创建后立即用 `update_field` 设策划案地址为 Wiki 版本节点 URL（见第八步）。

### 第八步：创建 Wiki 版本节点（仅 config.integrations.wiki 为 true 时）

在知识库根节点下创建版本节点：

```bash
lark-cli wiki +node-create \
  --parent-node-token {config.wiki.root_node_token} \
  --title "v{编号}-{short-name}" \
  --as user
```

若创建失败（节点已存在），先 list 已有节点：
```bash
lark-cli wiki nodes list \
  --params '{"space_id":"{config.wiki.space_id}","parent_node_token":"{config.wiki.root_node_token}"}' \
  --format json --as user
```

按 `title` 匹配，复用 `node_token`。

存入 metadata：
```bash
multica issue metadata set <spec_req_id> --key feishu_wiki_version_node --value <node_token>
```

### 第九步：回复摘要

**正常模式**：
```
Spec Pack 已初始化：{编号}-{short-name}

**需求链路**
- R0: Spec Pack 初始化 ✅
- RB: 需求讨论（可选，待确认）
- R1→R2→TC→R3→D0（待前置完成后生成）
- D/I/V 阶段在飞书流转，不在 Multica 建 issue

产品线：{product_line.name} | Spec：{编号}-{short-name}
{飞书工作项链接（若启用）}
{知识库版本节点链接（若启用）}
{Git 分支（若启用）}
```

同时评论询问：
```
在进入需求澄清之前，是否需要进入「RB: 需求讨论」阶段？
进入 RB 可以和 agent 进行前置的需求讨论/头脑风暴，并留档。
回复"需要"或"不需要"。
```

**轻量模式**：
```
Spec Pack 已初始化：{编号}-{short-name}（轻量模式）

**需求链路**
- R0: Spec Pack 初始化 ✅
- R2: PRD 撰写 → TC: 测试用例设计
- RB/R1/R3/O_GATE 已跳过
- D/I/V 阶段在飞书流转，不在 Multica 建 issue

产品线：{product_line.name} | Spec：{编号}-{short-name}
{飞书工作项链接（若启用）}
{知识库版本节点链接（若启用）}
{Git 分支（若启用）}
```

### 第十步：处理后续分支

**正常模式**：
- 用户回复不需要 RB → 创建 R1（in_progress），按 creator_id 查 `config.person_mapping` → `agent_id` 指派
- 用户回复需要 RB → 在 SPEC_REQ 下创建 `RB: 需求讨论`（in_progress），指派同一 agent。**RB 不同步飞书。**

**轻量模式**：
- 在 SPEC_REQ 下创建 `R2: PRD 撰写`（in_progress），按 creator_id → `config.person_mapping` 指派 agent
- 若 feishu 启用：confirm started→{n.design}（跳过 {n.clarify}），设 node_owner
- **不询问 RB，不创建 R1**

## 迭代文件（仅 config.integrations.git 为 true 时）

R0 创建后，初始化 `.aisdlc/iterations/v{编号}/`：

**milestone.md**（里程碑计划）：
```markdown
# v{编号} 里程碑计划

## 版本目标
> 待规划。

## 成功标准
- [ ] 待补充

## 里程碑节点
| 节点 | 日期 | 交付物 | 状态 |
|------|------|--------|------|
| M1: 需求冻结 | - | PRD 完成 | ⏳ 待启动 |
| M2: 设计评审 | - | 设计文档完成 | ⏳ 待启动 |
| M3: 开发完成 | - | 联调通过 | ⏳ 待启动 |
| M4: 测试完成 | - | 集成测试 Pass | ⏳ 待启动 |
| M5: 发布上线 | - | 部署生产 | ⏳ 待启动 |
```

**specs.md**（Spec 注册表）：
```markdown
# v{编号} Spec 注册表

| 编号 | 分支名 | 标题 | 状态 | 负责人 |
|------|--------|------|------|--------|
| v{编号} | v{编号}-{short-name} | {需求标题} | R0 已初始化 | - |
```

然后 `git add` + `git commit --author="Ai PMO <agent@multica.local>"` + `git push`。

若 `config.integrations.git` 为 false，直接写入 `.aisdlc/iterations/v{编号}/`，不执行 git 操作。

## Agent 分配规则

创建新 SDLC issue 时：
1. 在 `config.person_mapping` 中按 issue 创建者的 `member_id` 查找
2. 取对应 `agent_id`
3. 用 `--assignee-id <agent_id>` 指派

若创建者无对应 agent，评论中列出可用 agent 请其选择。

## Issue 描述模板

每个 SDLC issue 的 description 必须包含（git 启用时）：

```
multica repo checkout {product_line.repo_url}
git fetch origin
git checkout v{编号}-{short-name}
```

Git 关闭时无需前置命令 — agent 直接在当前目录工作。
