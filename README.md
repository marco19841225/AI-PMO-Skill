
# Ai PMO — Multica SDLC 流程编排 Skill

Ai PMO 是一个开箱即食的 Multica 工作区 skill。新工作区 import 后，首次 @mention 自动进入配置向导，3-5 分钟对话完成接入。

## 核心能力

- **Spec Pack 自动初始化**：`【需求】` issue + @mention → 自动创建 Issue 树、Git 分支、飞书工作项
- **SDLC 阶段流转**：阶段 done + @mention → 自动创建下一阶段、同步文档、流转飞书节点
- **多路文档输出**：Git 仓库 / 飞书知识库 / 本地目录，按开关选择
- **飞书自动探查**：提供 project_key 后，agent 自动查询模板节点和字段，无需手工找 key
- **飞书通知**：阶段流转和 @mention 时推送 IM

## 快速开始

```
1. multica skill import ai-pmo
2. 将 skill 绑定到 agent
3. @mention agent → 自动进入 5 步配置向导
4. 配置完成 → 在任意含【需求】的 issue 中 @mention 即可
```

## 运行模式

| 模式 | 外部依赖 | 配通时间 |
|------|---------|---------|
| Minimal | 无 | ~3 分钟 |
| Standard | Git | ~3 分钟 |
| Full | Git + 飞书 + lark-cli + MCP | ~5 分钟 |

## 必要依赖

- **需求 agent**（硬依赖）：至少绑定一个，否则 SDLC 链路无法启动
- 其他 agent（测试、开发）可关闭对应的集成开关

## 完整文档

飞书知识库：https://yxgb3sicy7.feishu.cn/wiki/ILD3wIuOniLZnHkSqHDc7aChnbc

## 文件结构

```
ai-pmo/
├── SKILL.md                    入口（启动自检 + 场景路由）
├── config.template.yaml        配置结构参考
├── references/
│   ├── config.yaml              预置空白模板
│   ├── onboarding.md            配置向导
│   ├── spec-init.md             场景 A: Spec 初始化
│   ├── stage-flow.md            场景 B: 阶段流转
│   ├── feishu-sync.md           场景 C: 飞书同步
│   ├── operations.md            场景 D: 运营轨道
│   ├── wiki-sync.md             场景 E: 知识库
│   └── notifications.md         场景 F: 通知
└── scripts/
    └── md-to-csv.py              测试用例转换
```
