# 场景 F — 飞书通知

**加载条件**：`config.integrations.notifications` 为 true，且需要发送通知。

## 配置来源

| 项目 | 来源 |
|------|------|
| 接收人 open_id | `config.person_mapping` → `open_id` 字段 |
| 工作区名称 | `config.workspace.name` |

## 发送命令

```bash
lark-cli im +messages-send --user-id {open_id} --as bot --markdown $'<消息内容>\n\n[查看详情](<Multica链接>)'
```

## 触发规则

### 一、阶段通知

创建新的 SDLC 阶段 issue 时，向负责人推送飞书私聊。

| 创建阶段 | 通知对象 |
|---------|---------|
| D0/D1/D2 | 开发负责人（person_mapping 中 role 为 dev） |
| I1/I2 | 开发负责人 |
| O_GATE | `config.operations.operator` |

从 `config.person_mapping` 查找接收人的 `open_id`。无 `open_id` 则跳过。

### 二、Issue 创建通知

创建新 phase issue 并指派后：
- 指派给 agent → 通知 agent 所属的人类（按 `agent_id` → `open_id` 查）
- 指派给人类 → 直接通知此人
- **例外**：运营轨道 issue 不发 IM（通过飞书 yyissue 管理）

### 三、@mention 转发

当任意 issue 的评论中包含 member @mention 时：

1. 解析评论中的 member mention
2. 对被提及的每个成员，从 `config.person_mapping` 查 `open_id`
3. 若找到 `open_id` → 转发原评论文本到飞书：

```
{评论原文}

— from multica

[查看详情]({Multica issue/评论链接})
```

4. 无 member @mention → 不转发
5. 无匹配 `open_id` → 跳过该人
6. Ai PMO 自己对成员的 @mention 同样转发

## 不发送的情况

- Agent 对 agent 的 mention（无 open_id）
- 运营轨道子任务更新（通过飞书 yyissue 管理）
- 无 @mention 的例行状态更新

## 消息格式规范

- 控制在 200 字以内，适合手机阅读
- 开头说清需要对方做什么
- 附带 Multica issue 链接
- 谨慎使用 markdown（IM 客户端渲染效果不一）
