# 场景 C — 飞书项目同步

**加载条件**：`config.integrations.feishu` 为 true，且阶段流转或 Spec 初始化触发飞书操作。

所有飞书项目交互使用 `mcp__FeishuProjectMcp__*` MCP 工具。每次调用前确认 `config.feishu.project_key` 已配置。

## 连接信息

| 项目 | 来源 |
|------|------|
| project_key | `config.feishu.project_key` |
| work_item_type | `config.feishu.work_item_type` |
| template_id | `config.feishu.template_id` |
| 所有字段 key | `config.feishu.fields.*` |
| 所有节点 key | `config.feishu.node_map.*` |

**节点 key 使用规范**：本文件中所有节点 key 均从 `config.feishu.node_map` 读取。`started` 是飞书平台固定保留节点（不可在模板中自定义），始终为 `"started"`。其余所有节点的 key 由配置向导根据实际模板生成，**不存在默认值**。

## 创建飞书工作项

Spec 初始化（R0）时触发。用 `mcp__FeishuProjectMcp__create_workitem`：

```
mcp__FeishuProjectMcp__create_workitem
  project_key: {config.feishu.project_key}
  work_item_type: {config.feishu.work_item_type}
  fields:
    - field_key: "name"
      field_value: "v{编号} {需求标题}"
    - field_key: "description"
      field_value: "{原始需求描述}"
    - field_key: "template"
      field_value: "{config.feishu.template_id}"
    - field_key: "{config.feishu.fields.plan_month}"
      field_value: "{当前月份 option_id}"
    - field_key: "{config.feishu.fields.category}"
      field_value: "{config.feishu.field_defaults.category_option_id}"
    - field_key: "{config.feishu.fields.priority}"
      field_value: "{config.feishu.field_defaults.priority_option_id}"
    - field_key: "{config.feishu.fields.source}"
      field_value: "{config.feishu.field_defaults.source_option_id}"
```

创建后：
- 工作项自动停在 `started` 节点（飞书平台固定保留节点）
- 设 `started` node_owner：从 `config.person_mapping` 按创建者查 `feishu_user_key`
- 未匹配 → 降级到 `config.person_mapping` 中第一个有 `feishu_user_key` 的人
- 将 `feishu_work_item_id` 和 `feishu_url` 存入 SPEC_REQ metadata

### 节点负责人设置

进入产品侧节点时，用 `update_node` 设 node_owner。产品侧节点 key 从 `config.feishu.node_map` 读取：

- 创建时：`started`（固定）
- 需求澄清：`config.feishu.node_map.clarify`
- 产品设计：`config.feishu.node_map.design`

```bash
mcp__FeishuProjectMcp__update_node
  project_key: {config.feishu.project_key}
  work_item_id: {feishu_work_item_id}
  node_id: {node_key}
  node_owners: ["{feishu_user_key}"]
```

从 `config.person_mapping` 按当前阶段负责人查 `feishu_user_key`。

## 节点流转

用 `mcp__FeishuProjectMcp__transition_node`：

```
mcp__FeishuProjectMcp__transition_node
  project_key: {config.feishu.project_key}
  work_item_id: {feishu_work_item_id}
  node_id: {当前节点 key}
  action: "confirm"
```

**所有节点 key 从 `config.feishu.node_map` 读取，不做预设。**

### 产品侧流转

| 触发 | 从 | 到 | 设 node_owner？ |
|------|-----|----|-----------------|
| R0→R1（正常） | `started` | `{config.feishu.node_map.clarify}` | 是 |
| R0→R2（轻量） | `started` | `{config.feishu.node_map.design}` | 是 |
| R1→R2 | `{config.feishu.node_map.clarify}` | `{config.feishu.node_map.design}` | 是 |
| D0 done | `{config.feishu.node_map.design}` | `{config.feishu.node_map.dev_pending}` | 否 |

### 开发/测试侧流转

D0 之后，所有流转由团队成员在 SPEC_REQ 下 @mention Ai PMO 触发。节点 key 从 `config.feishu.node_map` 读取：

| 触发语 | 流转 |
|--------|------|
| 「进入前端开发」 | `{config.feishu.node_map.dev_pending}` → `{config.feishu.node_map.frontend_dev}` |
| 「进入后端开发」 | `{config.feishu.node_map.dev_pending}` → `{config.feishu.node_map.backend_dev}` |
| 「进入联调」 | `{config.feishu.node_map.frontend_dev}` + `{config.feishu.node_map.backend_dev}` → `{config.feishu.node_map.integration}` |
| 「产品验收」 | `{config.feishu.node_map.acceptance}` → `{config.feishu.node_map.showcase}` |
| 「开始测试」 | → `{config.feishu.node_map.test_plan}` → `{config.feishu.node_map.test_case}` → ... → `{config.feishu.node_map.release_pending}` |
| 「发布」 | → `{config.feishu.node_map.released}` |

## 字段更新

用 `mcp__FeishuProjectMcp__update_field`。字段 key 从 `config.feishu.fields` 读取：

| 时机 | 字段配置 key | 值 |
|------|------------|-----|
| R0（Wiki 版本节点创建后） | `{config.feishu.fields.plan_url}` | `https://example.feishu.cn/wiki/{wiki_version_node}` |
| R2 done | `{config.feishu.fields.plan_url}` | PRD wiki 节点 URL |
| R3（agent 确认，分支已创建） | `{config.feishu.fields.demo_url}` | `https://git.example.com/.../tree/dev-v{编号}` |
| TC done | `{config.feishu.fields.test_case_url}` | TC wiki 节点 URL |
| D0 done（need_frontend） | `{config.feishu.fields.need_frontend}` | `"true"` 或 `"false"` |
| D0 done（need_backend） | `{config.feishu.fields.need_backend}` | `"true"` 或 `"false"` |

## D0 条件节点

当 `{config.feishu.fields.need_frontend}` 和 `{config.feishu.fields.need_backend}` 设置后，飞书节点流自动展开/收缩条件节点。具体条件节点 key 由模板决定，无需人工干预。

## 飞书 → Multica 回读

成员 @mention 注明「同步飞书状态」时：

1. 从 SPEC_REQ metadata 读取 `feishu_work_item_id`
2. `mcp__FeishuProjectMcp__get_node_detail`
3. 获取当前节点信息、负责人、排期
4. 用 `config.feishu.node_map` 将 node_key 反向映射回 SDLC 阶段
5. 对比 Multica issue 状态，更新差异

## 错误处理

- `transition_node` 失败 → 检查前置节点是否全部完成（如 `frontend_dev` + `backend_dev` 都需 done 才能进 `integration`）。用 `get_node_detail` 确认前置节点状态
- `update_node` 失败 → 通过 `search_user_info` 验证 user_key 有效性
- 字段更新失败 → 检查字段值格式（布尔值需传 `"true"`/`"false"` 而非 `true`/`false`）
- 节点 key 在 `node_map` 中未配置 → 回退到配置向导补填后再执行
