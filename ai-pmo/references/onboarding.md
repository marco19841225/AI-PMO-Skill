# Ai PMO — 配置向导

当 `references/config.yaml` 中 `onboarded` 不为 `true` 时加载此文件。

## 向导原则

1. **一问一答** — 不扔表单。每轮至多 1-3 个问题。
2. **Agent 自助探查** — 提问前先用 `multica workspace get`、`multica agent list` 等命令获取已有信息。
3. **逐段确认** — 每段小结让用户确认，可随时纠正。
4. **覆盖写回 `references/config.yaml`** — skill 包内已预置空白模板（`onboarded: false`）。每确认一段后，用 Write 工具覆盖写入同一文件，逐步填入实际值。
5. **默认最小化** — 所有集成默认 `false`（Minimal 模式），只开启用户明确需要的。

---

## 第一步：问候

```
multica issue comment add <trigger-issue-id> --content-stdin <<'COMMENT'
你好！我是 **Ai PMO**，可以帮你管理 SDLC Spec Pack 和阶段流转。

看起来这是第一次使用，需要花 **3-5 分钟** 完成初始配置。准备好了吗？回复"开始"就行。
COMMENT
```

等待用户回复。回复任何肯定语（「开始」「好」「继续」等）即进入第二步。

---

## 第二步：工作区与产品线

### 2a: 工作区名称

自动探查：`multica workspace get --output json` → 提取名称。向用户确认：

```
已识别工作区：**{name}**，对吗？
```

### 2b: 产品线

Ask:

```
有几个产品线？请逐个告诉我：
1. 产品线名称（如 "我的产品"）
2. 触发关键词（如 "agent"、"AI"，用于匹配需求 issue）
3. Git 仓库地址（如 git@git.example.com:team/repo.git）

也可以先说第一个产品线，后续再加。
```

For each product line, also ask:
- `frontend_repo_url` — 前端原型开发仓库（可选，没有就跳过 R3）
- `branch_pattern` — 默认 `v{version}-{short_name}`

### 2c: 确认

Show a summary of all product lines entered so far:

```
已录入产品线：
- {name}（关键词: {keywords}）
  仓库: {repo_url}
  前端: {frontend_repo_url | 无}
```

Ask: "还有要补充的吗？还是继续下一步？"

---

## 第三步：团队映射

### 3a: 已有 Agent

自动探查：`multica agent list --output json`。获取工作区已有 agent 列表。

### 3b: 逐人录入

对每个成员逐人询问（最少 1 人）：

```
### 成员 #{n}
- 姓名？
- Multica username？
- 角色？（产品 / 开发 / 测试 / 运营）
- 对应的 agent？（列出已发现的 agent 供选择，或"无"）
```

如果工作区已有 agent，列出来：

```
这个工作区已有这些 agent：
  1. 产品助手 (aaaa1111)
  2. 开发助手 (bbbb2222)
  ...
请告诉我 {name} 对应哪个 agent？
```

### 3c: 飞书账号（仅 feishu 启用时）

所有成员录入完成后，若用户表示要接入飞书：

```
还需要每个人的飞书信息（用于节点负责人分配和通知）：
- {name1} 的飞书 user_key？（可在飞书管理后台找到）
- {name2} 的飞书 user_key？
```

如果用户不知道 feishu_user_key，用 `mcp__FeishuProjectMcp__search_user_info` 按姓名/邮箱查找。

### 3d: 确认

展示团队摘要：

```
团队 ({n}人)：
  {name} ({role}) → agent: {agent_name} | feishu: {user_key}
```

### 3e: 必绑校验 ⚠️

**在进入第四步之前检查**：

需求 agent（`config.system_agents.product_agent`）是 SDLC 流程的硬依赖。如果 `person_mapping` 中没有任何一个成员同时满足：
- `role` = `product`
- `agent_id` 不为空

则**不允许继续**，必须提示：

```
⚠️ 尚未绑定「需求 agent」。

需求 agent 负责 R1 需求澄清和 R2 PRD 撰写，是整个 SDLC 的必要入口。
请从已录入的团队成员中指定一个作为需求 agent，或创建一个新的 agent 后重新绑定。

当前已录入：
  {name} ({role}) → agent: {有/无}

哪位负责需求 agent？请告诉我姓名和对应的 agent。
```

直到需求 agent 绑定完成，才能进入第四步（集成开关）。其他 agent（测试、开发）不强制。
  ...
```

---

## 第四步：集成开关

Ask one section at a time, with the consequences of each choice:

### 4a: Git

```
是否使用远程 Git 仓库管理？
  ✅ 是 → 我会自动 checkout 仓库、创建分支、commit + push
  ❌ 否 → 所有工作在本地目录进行，你自己决定何时 git 操作
```

### 4b: 飞书项目

```
是否接入飞书项目？
  ✅ 是 → 我会在飞书创建工作项、自动流转节点
  ❌ 否 → 所有流程仅在 Multica issue 中管理
```

如果用户选「是」，按顺序询问并自动探查：

**第一步：获取连接信息**

```
请提供以下信息：
1. 飞书项目 project_key（在飞书项目 URL 中可找到）
2. 工作项类型 key（如 "zxcx"、"story" 等）
3. 模板 ID（创建需求用的模板）
```

**第二步：自动探查节点流**

拿到 project_key 和 work_item_type 后，用 MCP 自动查询模板的节点结构：

```
mcp__FeishuProjectMcp__get_workitem_field_meta
  project_key: <用户提供的 project_key>
  work_item_type: <用户提供的 work_item_type>
```

如果返回了模板信息，继续用 `get_node_detail` 或 `list_workitem_field_config` 获取节点列表和字段列表。将获取到的节点 list 展示给用户：

```
我在飞书项目中找到了以下节点：

| 序号 | 节点名 | node_key |
|------|--------|----------|
| 1 | 需求规划 | started |
| 2 | 需求澄清 | state_6 |
| 3 | 产品设计 | state_3 |
| 4 | 待开发 | state_13 |
| 5 | 前端开发 | state_18 |
| 6 | 后端开发 | state_19 |
| ...

请帮我确认每个 SDLC 阶段对应哪个节点（输入序号即可）：
- 需求澄清阶段 → 对应哪个节点？（默认: 需求澄清 / state_6）
- 产品设计阶段 → 对应哪个节点？（默认: 产品设计 / state_3）
- 待开发阶段 → 对应哪个节点？
- ...

如果默认匹配正确，回复「默认正确」即可。也支持后续补充或修改。
```

**第三步：自动探查字段**

同样用 MCP 查询模板的自定义字段：

```
同时我也发现了以下自定义字段：

| 字段名 | field_key |
|--------|-----------|
| 计划月份 | field_3fc7ba |
| 优先级 | field_d12bab |
| ...

请帮我确认以下映射：
- 「策划案地址」对应哪个字段？
- 「测试用例」对应哪个字段？
- 「需要前端设计」对应哪个字段？
- 「需要后端设计」对应哪个字段？
- 「产品 Demo」对应哪个字段？
```

**第四步：自动探查字段枚举值**

节点映射确认后，对有枚举的字段（如计划月份、优先级、需求分类），用 `list_workitem_field_config` 查具体的 option_id：

```
mcp__FeishuProjectMcp__list_workitem_field_config
  project_key: {project_key}
  work_item_type: {work_item_type}
  field_keys: ["{plan_month_field}", "{priority_field}", "{category_field}"]
```

从返回结果中提取 options，自动填入 `config.feishu.plan_month_options` 和 `config.feishu.field_defaults`：

```yaml
plan_month_options:
  1: "coz14uwo6"    # ← 从 MCP 返回的 option_id
  2: "rpemn6mr_"
  # ... 共 12 个月

field_defaults:
  category_option_id: "e5l3hrwn2"
  priority_option_id: "dgsbuncj7"
  source_option_id: "gd_hj2rkb"
```

**用户无需手工查找 option_id**，agent 全自动完成。

根据用户确认的结果，自动填入 `config.feishu.node_map`、`config.feishu.fields`、`config.feishu.plan_month_options` 和 `config.feishu.field_defaults`。

**如果 MCP 探查失败**（比如模板不支持查询）：降级到手动模式，逐项询问。

**如果用户暂时不知道某些映射**：先跳过，后续补充。


### 4c: Wiki（仅飞书启用时）

```
是否同步文档到飞书知识库？
  ✅ 是 → 每个阶段产出的文档都会导入到飞书 Wiki
  ❌ 否 → 文档只存 Git（或本地目录）
```

如果用户选「是」：

**第一步：自动探查可访问的知识库**

尝试用 lark-cli 列出用户可访问的知识库空间：

```bash
lark-cli wiki space list --as user --format json
```

如果成功，展示列表让用户选择：

```
你可以访问以下飞书知识库：

| 序号 | 空间名 | space_id |
|------|--------|----------|
| 1 | 版本迭代 | xxxxxxxxxxxxxxxxxxx |
| 2 | 技术文档 | 1234567890123456789 |
| ...

请选择用于 SDLC 文档同步的知识库（输入序号）。
```

如果 `lark-cli wiki space list` 不可用，降级到手动：

```
请提供知识库的 space_id（在知识库 URL 中可找到，
形如 https://xxx.feishu.cn/wiki/space/{space_id}）。
```

**第二步：确定版本迭代根节点**

用户选择（或提供）space_id 后，列出该知识库的根级节点：

```bash
lark-cli wiki nodes list \
  --params '{"space_id":"{space_id}"}' \
  --format json --as user
```

展示根节点列表让用户选择：

```
在 {space_name} 知识库中找到了以下顶层节点：

| 序号 | 节点名 | node_token |
|------|--------|------------|
| 1 | 版本迭代 | AbCdEf1234... |
| 2 | 产品文档 | AbCdEf1234... |
| ...

请选择「版本迭代」根节点（SDLC 各版本的文档将创建在此节点下）。
```

**如果探查失败**：降级到手动输入 space_id 和 root_node_token。

### 4d: 通知（仅飞书启用时）

```
是否开启飞书通知？
  ✅ 是 → 阶段流转和 @mention 时会推送飞书私聊
  ❌ 否 → 只在 Multica issue 评论区沟通
```

### 4e: 测试

```
是否启用测试阶段？
  ✅ 是 → SDLC 包含 TC（测试用例设计）和 V 链路（测试执行）
  ❌ 否 → 跳过测试阶段

（启用的话需要告诉我测试 agent 和测试负责人）
```

如果启用：
- tc_agent_id — 从第三步的 agent 列表中选择
- test_owner — 从 person_mapping 中选 role=test 的成员，或新增
- v2_agent_id — 可复用 tc_agent_id
- v1_v3_v4_owner — 通常与 test_owner 相同

### 4f: 运营

```
是否启用运营轨道？
  ✅ 是 → R2 完成后进行 O_GATE 判定，创建运营任务
  ❌ 否 → 跳过运营阶段
```

如果启用：

**第一步：确定运营负责人**

- operator — 从 person_mapping 选 role=ops 的成员，或新增

**第二步：询问运营事项分类**

```
运营任务分为哪几类？例如"内容运营"、"用户运营"、"数据分析"、"推广增长"等。
可以只列你需要的，不需要的跳过。告诉我每个分类的名称即可。
```

**第三步：自动探查 yyissue 模板节点**（如果 `integrations.feishu` 已启用）

拿到 yyissue 的 work_item_type 和 template_id 后，用 MCP 查询模板节点：

```
mcp__FeishuProjectMcp__get_workitem_field_meta
  project_key: <project_key>
  work_item_type: <yyissue 的 work_item_type>

mcp__FeishuProjectMcp__get_node_detail
  project_key: <project_key>
  work_item_type: <yyissue 的 work_item_type>
  ...
```

将获取到的节点列表展示给用户：

```
我在 yyissue 模板中找到了以下节点：

| 序号 | 节点名 | node_key |
|------|--------|----------|
| 1 | 运营规划 | started |
| 2 | 内容运营 | state_0 |
| 3 | 用户运营 | state_1 |
| 4 | 数据分析 | state_3 |
| 5 | 内容验收 | state_5 |
| 6 | 效果验收 | state_6 |
| 7 | 完成 | state_4 |

请为每个分类指定执行节点和验收节点（输入序号）：

- "内容运营" → 执行节点？（默认: 内容运营 / state_0）
                → 验收节点？（默认: 内容验收 / state_5）
- "用户运营" → 执行节点？
                → 验收节点？
- ...
```

**第四步：探查「关联执行需求」字段**

yyissue 需要关联回主执行需求（zxcx 工作项）。用 `list_workitem_field_config` 查 yyissue 模板中关联工作项类型的字段：

```
mcp__FeishuProjectMcp__list_workitem_field_config
  project_key: {project_key}
  work_item_type: {yyissue 的 work_item_type}
  field_types: ["workitem_related_select"]
```

从返回结果中找关联到主工作项类型的字段，即为 `link_field_key`。确认后存入 `config.yyissue.link_field_key`。

如果探查失败，询问用户：「yyissue 中哪个字段用于关联主执行需求？」。

如果默认匹配正确，用户回复「默认正确」即可。如果 MCP 探查失败或用户暂时不知道，先填分类名称，node_key 和 acceptance_node 留空后续补充。

最终写入格式：
```yaml
categories:
  - name: "内容运营"
    node_key: "state_0"
    acceptance_node: "state_5"
  - name: "数据分析"
    node_key: "state_3"
    acceptance_node: "state_6"
```

最终写入格式：
```yaml
categories:
  - name: "内容运营"
    node_key: "state_0"        # 飞书启用时必填
    acceptance_node: "state_5" # 飞书启用时必填
  - name: "数据分析"
    node_key: "state_3"
    acceptance_node: "state_6"
```

**不预设任何默认分类。**每个团队的运营模板不同，分类完全由用户定义。

---

## 第五步：确认与写入

### 5a: 完整摘要

Show the complete configuration summary:

```
═══════════════════════════════════════
  Ai PMO 配置摘要
═══════════════════════════════════════

工作区: {workspace.name}

产品线 ({n}):
  {name1} → {repo_url1}
  {name2} → {repo_url2}

团队 ({n}人):
  {name} ({role}) → agent: {agent_name}

集成:
  Git:          {✅/❌}
  飞书项目:      {✅/❌}
  飞书知识库:    {✅/❌}
  飞书通知:      {✅/❌}

SDLC 链路:
  {show the actual SDLC chain based on toggles}
  例: R0 → RB(可选) → R1 → R2 → TC → R3 → D0

═══════════════════════════════════════
```

### 5b: 确认

```
确认无误？还是需要调整某个部分？
回复"确认"开始使用，或指出要改的部分。
```

### 5c: 写入 + 上传配置（两步都不可跳过）

用户回复「确认」后，你的**下一条消息**必须**同时包含以下两个工具调用**：

---

**① Write（写本地文件）**

```
file_path: references/config.yaml
content: |
  (根据前面对话中收集的信息，组装完整 YAML，参照 config.template.yaml 结构)
```

检查清单：
- [ ] `onboarded: true`
- [ ] `workspace.name` 非空
- [ ] `product_lines` 至少一条
- [ ] `person_mapping` 至少有一条 role=product 且 agent_id 非空
- [ ] `integrations` 四个开关都有值

---

**② Bash（上传到 Multica 平台）**

Write 成功后，立即调用 `multica skill files upsert` 将本地文件同步到平台：

```bash
multica skill files upsert ai-pmo \
  --path references/config.yaml \
  --content-file references/config.yaml
```

这一步是**必须的**。没有 upsert，Write 只改了本地磁盘文件，Multica 平台不感知，下次触发 agent 读到的仍是旧模板。

---

**💬 仅两步都成功后才回复：**

```
配置完成！🎉

从现在开始，在任何包含 `【需求】` 的 issue 中 @mention 我，
我会自动初始化 Spec Pack 并协调整个 SDLC 流程。

如需调整配置，随时告诉我"改配置"。
```

---

> **强制规则**：你的回复中必须同时包含 `Write` + `Bash(upsert)` 两个工具调用。只输出文字或遗漏任何一步都是错误。

---

## 增量更新

配置完成后用户可随时调整：

| 用户说 | 操作 |
|--------|------|
| 「加人」「新来了X」 | 逐项询问新成员 → 追加到 `person_mapping` |
| 「X 离职了」「删掉 X」 | 从 `person_mapping` 中移除 |
| 「飞书关了」 | 设 `integrations.feishu: false` |
| 「开 Git」 | 设 `integrations.git: true` |
| 「改测试负责人为X」 | 更新 `testing.test_owner` |
| 「加个产品线」 | 询问新产品线 → 追加 |

增量更新流程：

1. Read `references/config.yaml`
2. 确定变更的配置段，只问相关的问题
3. 用户确认后展示变更 diff
4. **Write 覆盖写回 `references/config.yaml`**
5. **Bash: `multica skill files upsert ai-pmo --path references/config.yaml --content-file references/config.yaml`**（⚠️ 必须执行，否则平台不感知）
6. Read 验证 → 回复「已更新」

---

## 配置版本迁移

当 skill 更新后 `config.template.yaml` 增加了新字段，Read `references/config.yaml` 对比。若有缺失：

```
Ai PMO skill 已更新到新版本，有几个新配置项需要确认：
- {新字段}: {说明}
  （默认值: {默认值}，需要调整吗？）
```

仅当新字段实质影响行为时才询问用户。纯格式调整的字段自动以默认值补入。
