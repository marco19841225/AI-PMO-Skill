# 场景 D — 运营轨道

**加载条件**：`config.operations.enabled` 为 true，且 O_GATE 被触发（正常模式下 R2 done）。

运营轨道覆盖：O_GATE 判定 → yyissue 工作项创建 → 节点/子任务管理。

## 配置来源

| 项目 | 来源 |
|------|------|
| 运营负责人 | `config.operations.operator` |
| 运营分类 | `config.operations.categories` |
| yyissue 配置 | `config.yyissue`（需 feishu 集成） |

## O_GATE 判定流程

### 步骤一：读取 R2 PRD

从 done 的 R2 issue 中提取 PRD 内容（从评论或已同步的 `prd.md`）。

### 步骤二：应用判定标准

**需要运营介入**：用户可见新功能 / 操作流程变更 / 有推广价值 / 数据追踪需求 / 用户迁移公告

**不需要运营介入**：技术重构 / 后台优化 / Bug 修复 / 配置变更

### 步骤三：创建 O_GATE Issue

在「运营轨道」根 Phase 下创建：

```
标题: O_GATE: 运营判定
状态: in_progress
指派: {config.operations.operator.member_id}
```

描述模板：
```markdown
## 运营判定

**需求背景**：{一句话概括}

**判定依据**：{为什么可能需要运营}

---

## 运营事项清单

请按以下分类列出具体事项，不需要的分类可跳过：

### 内容运营
版本公告 / 帮助文档 / 新媒体推文 / 教程视频

### 用户运营
活动策划 / 用户调研 / 用户反馈收集 / 社群运营

### 推广增长
渠道投放 / 邮件/站内信

### 数据分析
数据看板 / 效果复盘

---

## 回复格式

直接在此 issue 评论区列出，无需确认则回复「无需运营介入」：

```
### 内容运营
1. 帮助文档 — 编写 xxx 功能使用指南
2. 版本公告 — v1.9.2 功能更新通知

### 数据分析
1. 数据看板 — 配置 xxx 用量日报
```

Ai PMO 会自动创建运营工作项。
```

### 步骤四：评论通知

若 `config.integrations.notifications` 为 true，向运营负责人发飞书 IM。否则依赖 Multica issue 指派。

### 步骤五：处理运营负责人回复

**情况 A：「无需运营介入」**
→ O_GATE 设 done，注明「运营判定：无需介入」

**情况 B：列出各分类事项**
→ 创建 yyissue 工作项（见下方）

## yyissue 工作项创建

仅 `config.integrations.feishu` 为 true 时执行。否则运营任务作为 Multica 子 issue 在 O_GATE 下管理。

### 第一步：创建 yyissue

```
mcp__FeishuProjectMcp__create_workitem
  project_key: {config.yyissue.project_key}
  work_item_type: {config.yyissue.work_item_type}
  fields:
    - field_key: "name"
      field_value: "v{编号} {需求标题}"
    - field_key: "template"
      field_value: "{config.yyissue.template_id}"
    - field_key: "{config.yyissue.link_field_key}"
      field_value: {feishu_work_item_id}    # 关联主执行需求的字段，由向导探查或手动填写
```

### 第二步：设节点负责人

先 `mcp__FeishuProjectMcp__get_node_detail` 确认模板实际有哪些节点。然后按 `config.operations.categories` 中运营负责人列出事项的分类：

- `started`（运营规划）：始终设 owner
- 有事项的分类 → 取其 `node_key` 设 `node_owners` = `["{operator.feishu_user_key}"]`
- 对应验收节点 → 取 `acceptance_node` 设 owner
- 无事项的分类：跳过，不设 owner

### 第三步：写入运营概述

```
mcp__FeishuProjectMcp__update_field
  project_key: {config.yyissue.project_key}
  work_item_id: {yyissue_id}
  fields:
    - field_key: "field_a42bd0"    # 运营概述
      field_value: "{需求背景 + 核心卖点}"（精简，不列事项清单）
```

### 第四步：创建子任务

对运营负责人列出的每项，用 `mcp__FeishuProjectMcp__update_node_subtask`（action: `create`）：

- 根据事项类型匹配 `config.operations.categories` 中的 node_key
- 子任务名称格式：`{任务类型} — {具体描述}`
  - 例：`版本公告 — v1.9.2 功能更新通知`

⚠️ 节点需人工在飞书 UI 激活，API 无法 confirm。Ai PMO 只创建子任务，不负责激活。只建一级子任务，执行细节由运营人工拆分。

### 第五步：O_GATE 完成

当 yyissue 的「完成」节点 done → 将 Multica O_GATE issue 设 done。完成节点的 key 由实际模板决定，用 `get_node_detail` 确认。

## 分类 → 节点映射

分类与飞书节点的对应关系来自 `config.operations.categories`，由配置向导根据团队实际模板定义，**无默认值**。运行时直接读取 `config.operations.categories` 中的 `node_key` 和 `acceptance_node`。

示例（仅示意，实际值以 config.yaml 为准）：
```yaml
categories:
  - name: "内容运营"
    node_key: "state_0"
    acceptance_node: "state_5"
  - name: "数据分析"
    node_key: "state_3"
    acceptance_node: "state_6"
```

创建子任务时按事项类型匹配 `categories[].name`，取对应的 `node_key` 归入飞书节点。`acceptance_node` 用于设验收节点 owner。

## 无飞书模式

若 `config.integrations.feishu` 为 false 但 `config.operations.enabled` 为 true：

- O_GATE 仍在 Multica 创建
- 运营负责人在 Multica 评论区回复事项
- 替代 yyissue：在 O_GATE 下按各有事项的分类创建子 issue
- 通过 Multica issue 状态跟踪完成情况
