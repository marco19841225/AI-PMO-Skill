
# Ai PMO — Multica SDLC 流程编排 Skill

Ai PMO 是一个 Multica 工作区的 SDLC 流程编排 Skill。新工作区导入后，首次在对话中 `@mention` Ai PMO，即可自动进入配置向导；通常 3～5 分钟即可完成接入，零代码改造。

## 核心能力

- **Spec Pack 自动初始化**：基于「需求」issue 触发
- **SDLC 阶段流转调度**：支持正常模式 / 轻量模式
- **文档产出多路输出**：Git 仓库 / 飞书知识库 / 本地目录
- **飞书项目节点自动流转**：自动探查模板节点和字段
- **飞书 IM 通知**：`@mention` 转发与阶段通知
- **运营轨道**：O_GATE 判定 + 运营任务管理，分类完全自定义

---

## 一、前置条件

| 依赖 | 是否必须 | 说明 |
| --- | :---: | --- |
| Multica 平台 | ✅ 必须 | Skill 运行的底座 |
| 至少一个需求 Agent | ✅ 必须 | 需求 Agent 是硬依赖（R1/R2 链路无可替代） |
| Git 远程仓库 | ❌ 可选 | 关闭后使用本地目录工作 |
| 飞书项目 | ❌ 可选 | 关闭后流程仅在 Multica 内管理 |
| 飞书知识库 | ❌ 可选 | 依赖飞书项目 |
| lark-cli | ❌ 可选 | 飞书 / Wiki 集成时需要 |
| FeishuProjectMcp (MCP) | ❌ 可选 | 飞书集成时需要 |

---

## 二、安装

### 步骤 1：导入 Skill

`Multica → Skill → 新建 Skill → 从 git Hub 导入`

### 步骤 2：绑定 Agent

将 Ai PMO Skill 绑定到工作区的 Agent。

### 步骤 3：首次触发

在任意会话中让该 Agent 读取 Skill。

由于 `references/config.yaml` 中的 `onboarded: false`，Agent 会自动进入配置向导模式，引导你完成 5 步配置。

---

## 三、配置向导（5 步）

### 第一步：问候

Agent 自我介绍并确认是否开始配置。回复「开始」「好」「继续」等即可。

### 第二步：工作区与产品线

- **工作区名称**：Agent 会自动从 Multica 获取，确认即可
- **产品线**：逐条录入产品线名称、触发关键词、Git 仓库地址
- 每个产品线还可配置前端原型仓库（可选）

**示例对话：**

> **Agent**：有几个产品线？请逐个告诉我名称、关键词和 Git 地址。
>
> **你**：一个，叫"智能助手"，关键词 AI、智能，仓库 `git@git.example.com:team/product.git`

### 第三步：团队映射

逐人录入团队成员信息：

- 姓名、Multica username、角色（产品 / 开发 / 测试 / 运营）
- 对应的 Agent（Agent 会自动列出工作区已有 Agent 供选择）

#### 必绑约束

至少需要绑定一个需求 Agent（角色为「产品」且有对应 Agent）。需求 Agent 负责 R1 需求澄清和 R2 PRD 撰写，是整个 SDLC 的必要入口。

第三步结束后，Agent 会执行必绑校验：如果 `person_mapping` 中没有任何人 `role = product` 且 `agent_id` 非空，则不允许进入第四步，直到绑定完成。

> **注意**：测试 Agent 不强制；可以关闭 testing，或由人工执行测试。

### 第四步：集成开关

逐项确认：

| 开关 | 默认 | 作用 |
| --- | :---: | --- |
| Git | 否 | 开启后自动管理远程分支、commit、push |
| 飞书项目 | 否 | 开启后自动创建工作项、流转节点、探查字段 |
| 飞书知识库 | 否 | 开启后自动同步文档到 Wiki（需飞书项目） |
| 飞书通知 | 否 | 开启后阶段流转时推送 IM（需飞书项目） |

全部关闭即为 **Minimal 模式**（纯 Multica 内运行，零外部依赖）。

#### 飞书项目自动探查

当用户选择开启飞书项目并提供 `project_key`、`work_item_type`、`template_id` 后，Agent 会自动使用 MCP 完成以下探查：

- **节点自动发现**：查询模板节点列表，展示给用户做语义映射（"需求澄清 → 哪个节点？"），无需手工查找 `state_xxx` 类的 key
- **字段自动发现**：查询模板自定义字段，展示字段名和 `field_key` 清单
- **枚举值自动获取**：对计划月份、优先级、需求分类等枚举字段，通过 `list_workitem_field_config` 自动获取 `option_id`

> MCP 探查失败时降级到手动输入，不阻塞流程。

#### 飞书知识库自动探查

开启 Wiki 后，Agent 使用 `lark-cli wiki space list` 列出用户可访问的知识库空间供选择；随后自动列出该空间根节点，供用户选择版本迭代根节点。

#### 运营分类自定义

运营分类完全由用户定义，不预设任何默认值。用户只需告诉 Agent 分类名称（如"内容运营""数据分析"），Agent 自动查询 yyissue 模板节点并引导映射。

#### 运营 yyissue 自动探查

开启运营后，Agent 用 MCP 查询 yyissue 模板的节点列表，展示分类 → 节点映射；同时自动探查「关联执行需求」字段（`link_field_key`），确保 yyissue 能正确关联回主工作项。

### 第五步：确认与写入

Agent 展示完整配置摘要，用户确认后执行：

1. **Write** 覆盖写入 `references/config.yaml`
2. 执行 `multica skill files upsert` 命令同步到 Multica 平台
3. 回复「配置完成」

> **重要**：第二步 upsert 是必须的——本地 Write 不会自动同步到 Multica 平台。若未执行 upsert，下次触发 Agent 读取到的仍是旧模板。

---

## 四、配置详解

### 4.1 四种运行模式

| 模式 | Git | 飞书 | Wiki | 通知 | 适用场景 |
| --- | :---: | :---: | :---: | :---: | --- |
| **Minimal** | ❌ | ❌ | ❌ | ❌ | 个人项目 / 初次体验 |
| **Standard** | ✅ | ❌ | ❌ | ❌ | 团队协作，不用飞书 |
| **Professional** | ✅ | ✅ | ❌ | ❌ | 飞书项目管理 |
| **Full** | ✅ | ✅ | ✅ | ✅ | 完整 SDLC 全链路 |

所有模式都能跑完整 SDLC（包括写代码），区别在于文档和流程的落点。

### 4.2 Minimal 模式详解

全部开关关闭时：

- **SDLC 链路**：`R0 → RB（可选） → R1 → R2 → TC → R3 → D0`
- **无 Git**：Agent 直接在当前工作目录读写，产出写入 `.aisdlc/specs/{版本号}/`
- **无飞书**：全部流程在 Multica issue 内管理
- **无 Wiki**：文档仅存本地 `.aisdlc/` 目录
- **无通知**：沟通都在 Multica issue 评论区

这是最快的开箱路径——零外部依赖，3 分钟配通。

### 4.3 关键配置项

#### 产品线

```yaml
product_lines:
  - name: "智能助手"
    keywords: ["AI", "智能", "助手"]
    repo_url: "git@git.example.com:team/product.git"
    frontend_repo_url: ""                # 可选，无前端项目留空
    branch_pattern: "v{version}-{short_name}"
```

- `keywords` 用于匹配需求 issue，决定归属哪个产品线
- 只有一个产品线时自动匹配，无需询问

#### 团队成员

```yaml
person_mapping:
  - name: "张三"
    username: "zhangsan"
    member_id: "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
    role: "product"                     # product / dev / test / ops
    agent_name: "产品助手"
    agent_id: "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
    feishu_user_key: ""                 # 飞书集成时才需要
    open_id: ""                         # 通知功能时才需要
```

- `role` 决定此人的阶段分配：`product` → 需求 Agent，`dev` → D0 判定，`test` → 测试负责人，`ops` → 运营负责人
- `agent_id` 为空表示此人没有专属 Agent

#### 系统 Agent 强制绑定

```yaml
system_agents:
  product_agent:
    required: true
    label: "需求 agent"
    covers: ["R1", "R2", "RB"]
    description: "负责需求澄清（R1）和 PRD 撰写（R2），是整个 SDLC 的必要入口"
```

需求 Agent 是唯一硬依赖；测试 Agent 不在此列——可关闭 testing 或人工执行。

#### 飞书节点映射

```yaml
feishu:
  node_map:
    started: ""          # 需求规划（飞书固定保留节点 "started"）
    clarify: ""          # 需求澄清节点（由 MCP 自动探查）
    design: ""           # 产品设计节点
    dev_pending: ""      # 待开发节点
    frontend_dev: ""     # 前端开发节点
    backend_dev: ""      # 后端开发节点
    ...
```

所有节点 key 由配置向导通过 MCP 自动探查模板生成，无默认值。`started` 是飞书平台固定保留节点，始终为 `"started"`。

#### 飞书字段枚举

```yaml
feishu:
  plan_month_options: {}    # MCP 自动获取 12 个月的 option_id
  field_defaults: {}        # MCP 自动获取 category/priority/source 的 option_id
```

配置向导用 `list_workitem_field_config` 自动查询并填入，用户无需手工查找枚举值。

#### 运营分类

```yaml
operations:
  categories:
    - name: "内容运营"
      node_key: ""              # 飞书模板中的执行节点 key
      acceptance_node: ""       # 飞书模板中的验收节点 key
    - name: "数据分析"
      node_key: ""
      acceptance_node: ""
```

分类完全由用户定义，节点 key 在飞书启用时通过 MCP 探查 yyissue 模板自动获取。

### 4.4 增量更新配置

配置完成后可随时调整，直接告诉 Agent：

| 你说 | 效果 |
| --- | --- |
| 「加个产品线」 | 逐项询问新产品线 → 追加到配置 |
| 「新来了张三」 | 逐项询问新成员 → 追加到团队 |
| 「张三离职了」 | 从团队中移除 |
| 「飞书关了」 | 关闭飞书集成 |
| 「开 Git」 | 开启 Git 集成 |
| 「改需求 agent 为李四」 | 更换需求 Agent 绑定 |

增量更新同样需要 **Write + upsert** 两步写入。

---

## 五、SDLC 流程说明

### 5.1 正常模式（完整链路）

```
R0 → RB（可选） → R1 → R2 → TC → R3 → D0 → O_GATE → D/I/V
```

| 阶段 | 名称 | 负责 | 产出 |
| :---: | --- | --- | --- |
| R0 | Spec Pack 初始化 | Ai PMO | Issue 树 + Git 分支 + 飞书工作项 |
| RB | 需求讨论（可选） | 需求 Agent | `discussion.md` |
| R1 | 需求澄清 | 需求 Agent | `raw.md` |
| R2 | PRD 撰写 | 需求 Agent | `prd.md` |
| TC | 测试用例设计 | 测试 Agent | `test-cases.md` |
| R3 | 原型设计 | 人类（可选 Agent） | 前端原型代码 |
| D0 | 设计判定 | 开发负责人 | 判定结论 |
| O_GATE | 运营判定 | 运营负责人 | 运营任务清单 |
| D/I/V | 开发 / 测试 / 发布 | 团队 | 飞书节点流转 |

### 5.2 轻量模式（精简链路）

```
R0 → R2 → TC → D0
```

跳过 RB、R1、R3、O_GATE。适用于单组件改动、交互优化等小需求。

### 5.3 触发方式

| 场景 | 如何触发 |
| --- | --- |
| 创建新需求 | 创建标题含「需求」的 issue，在描述或评论中 `@mention` Ai PMO |
| 阶段完成 | 将 SDLC 阶段 issue 改为 `done`，在评论中 `@mention` Ai PMO |
| TC 审核 | TC Agent 完成测试用例后设为 `in_review` 并 `@mention` Ai PMO |
| 同步飞书状态 | 在 `SPEC_REQ` 评论中 `@mention` Ai PMO 并注明「同步飞书状态」 |

### 5.4 Issue 状态流转规范

```
Agent 完成工作 → 设为 in_review → 人工审核 → 改为 done → @mention Ai PMO → 自动创建下一阶段
```

- `in_review` 不触发阶段流转
- `blocked` 仅用于外部依赖阻塞，不用于等待人类回复
- Agent 等待人类确认时保持 `in_progress`

---

## 六、飞书集成

### 6.1 自动探查能力

配置向导阶段，Agent 会自动使用 MCP 完成：

| 探查项 | MCP 工具 | 产出 |
| --- | --- | --- |
| 模板节点列表 | `get_workitem_field_meta` | `config.feishu.node_map` |
| 自定义字段映射 | `list_workitem_field_config` | `config.feishu.fields` |
| 枚举 option_id | `list_workitem_field_config` | `plan_month_options` + `field_defaults` |
| Wiki 空间列表 | `lark-cli wiki space list` | `config.wiki.space_id` |
| Wiki 节点树 | `lark-cli wiki nodes list` | `config.wiki.root_node_token` |
| yyissue 节点列表 | `get_node_detail` | `config.operations.categories[].node_key` |
| yyissue 关联字段 | `list_workitem_field_config` | `config.yyissue.link_field_key` |

用户只需确认语义映射，无需手工查找任何 key。

### 6.2 开启后自动执行的操作

| 时机 | 操作 |
| --- | --- |
| R0 初始化 | 创建飞书工作项 + 设 `started` 节点负责人 |
| R0 → R1 | confirm `started` → 需求澄清节点 |
| R1 → R2 | confirm 需求澄清 → 产品设计节点 |
| R2 done | 更新策划案地址为 PRD wiki 链接 |
| TC done | 更新测试用例链接 |
| D0 done | 设前后端设计开关，confirm 产品设计 → 待开发节点 |

节点 key 全部从 `config.feishu.node_map` 动态读取，不预设固定值。

### 6.3 知识库同步

| 阶段 | Wiki 节点名 | 格式 |
| :---: | --- | --- |
| R1 | 需求澄清 | 文档 |
| R2 | PRD | 文档 |
| TC | 测试用例 | 表格 |

> R1/R2 使用覆盖更新（Wiki 链接不变）；TC 因飞书限制需删旧建新。

### 6.4 飞书通知

| 触发 | 通知对象 |
| --- | --- |
| D0/D1/D2/I1/I2 创建 | 开发负责人 |
| O_GATE 创建 | 运营负责人 |
| 评论含 `@mention` | 被 @ 的成员 |

---

## 七、常见问题

<details>
<summary><b>Q: 我只想用最基本的，最少要配什么？</b></summary>

使用 **Minimal 模式**。只需要：

1. 工作区名称（自动识别）
2. 一个产品线（名称 + 关键词）
3. 一个需求 Agent（产品角色 + `agent_id`）

3 分钟搞定，其他全关。
</details>

<details>
<summary><b>Q: 需求 Agent 是什么？为什么必须绑定？</b></summary>

需求 Agent 是负责 R1 需求澄清和 R2 PRD 撰写的 Agent。`system_agents.product_agent.required: true` 将其标记为硬依赖；没有它，SDLC 链路在 R0 后无法继续。向导第三步结束时会强制执行校验，不绑完不允许继续。
</details>

<details>
<summary><b>Q: 没有 Git 仓库能跑吗？</b></summary>

能。关闭 Git 集成后，Agent 会在当前工作目录下直接读写，产出写入 `.aisdlc/` 目录中。你自己决定何时执行 git 操作。
</details>

<details>
<summary><b>Q: 飞书项目模板和我们的不一样怎么办？</b></summary>

不需要手动适配。配置向导中提供 `project_key` 和 `template_id` 后，Agent 会自动用 MCP 查询模板的节点列表和字段列表，让你做语义映射（"需求澄清 → 选哪个节点？"），无需手工查找 `state_xxx` 或 `field_xxx` 型的 key。

如果 MCP 探查失败，会降级到手动输入模式。
</details>

<details>
<summary><b>Q: 运营分类怎么定义？</b></summary>

技能包不预设任何默认分类。配置向导中你只需告诉 Agent 分类名称（如"内容运营""数据分析"），Agent 会自动查询 yyissue 模板节点让你做映射。
</details>

<details>
<summary><b>Q: 怎么新增 / 删除团队成员？</b></summary>

随时告诉 Agent「加人」「删人」，Agent 会进入增量配置模式，只问变动部分，不动其他配置。写入后会自动调用 upsert 同步到平台。
</details>

<details>
<summary><b>Q: Skill 更新了，配置要改吗？</b></summary>

Agent 启动时会对比 `config.template.yaml` 和你的 `config.yaml`。如果有新增字段，Agent 会主动提醒你确认；纯格式调整的字段会自动补入。
</details>

<details>
<summary><b>Q: 运营轨道怎么用？</b></summary>

R2 完成后会自动执行 O_GATE 判定（仅正常模式）。运营负责人列出事项后，Ai PMO 会自动创建飞书 yyissue 工作项并归类到对应节点。运营任务在飞书 UI 中执行，不在 Multica 建 issue。
</details>

<details>
<summary><b>Q: 配置写完后下次触发还是旧模板？</b></summary>

确认向导最后一步执行了 upsert。本地 Write 只改磁盘文件，upsert 才同步到 Multica 平台。增量更新同样需要 upsert。
</details>

---

## 八、技术细节

### 8.1 配置文件同步

```
Write references/config.yaml  （本地文件）
       │
       ▼
multica skill files upsert   （同步到 Multica 平台）
```

两步必须都执行，缺一不可。
