# 场景 E — 飞书知识库同步

**加载条件**：`config.integrations.wiki` 为 true，且某阶段的文档需同步到飞书知识库。

## 配置来源

| 项目 | 来源 |
|------|------|
| space_id | `config.wiki.space_id` |
| root_node_token | `config.wiki.root_node_token` |
| 版本节点 token | SPEC_REQ metadata `feishu_wiki_version_node` |

## 阶段 → Wiki 映射

| 完成阶段 | Wiki 节点名 | 类型 | Metadata Key（节点） | Metadata Key（底层文档） |
|---------|-----------|------|---------------------|------------------------|
| R1 | 需求澄清 | docx | `feishu_wiki_r1_node` | `feishu_wiki_r1_obj` |
| R2 | PRD | docx | `feishu_wiki_r2_node` | `feishu_wiki_r2_obj` |
| TC | 测试用例 | sheet | `feishu_wiki_tc_node` | — |

RB 不同步 Wiki。R3 产出为代码，不是文档 — 不同步 Wiki。

## SPEC_REQ Metadata 完整清单

| Key | 内容 | 设置时机 |
|-----|------|---------|
| `feishu_work_item_id` | 飞书项目工作项 ID | R0 初始化 |
| `feishu_url` | 飞书项目工作项 URL | R0 初始化 |
| `feishu_wiki_version_node` | Wiki 版本节点 token | R0 初始化 |
| `feishu_wiki_r1_node` | 需求澄清 Wiki 节点 token | R1 done |
| `feishu_wiki_r1_obj` | 需求澄清底层文档 obj_token | R1 done |
| `feishu_wiki_r2_node` | PRD Wiki 节点 token | R2 done |
| `feishu_wiki_r2_obj` | PRD 底层文档 obj_token | R2 done |
| `feishu_wiki_tc_node` | 测试用例 Wiki 节点 token | TC in_review |

## 文档同步流程

### 步骤零：检查是否已有节点

```bash
multica issue metadata list <spec_req_id> --output json
```

- `feishu_wiki_{stage}_node` 有值 → **更新分支**
- 无值 → **首次创建分支**

### 更新分支（docx 阶段：R1/R2）

直接覆盖更新，Wiki 链接保持稳定：

```bash
# 从 git 分支提取文件
git show v{编号}-{short-name}:.aisdlc/specs/{编号}/requirements/{文件名}.md > /tmp/{stage}_{编号}.md

# 覆盖更新
lark-cli docs +update \
  --doc {feishu_wiki_{stage}_node} \
  --markdown @/tmp/{stage}_{编号}.md \
  --mode overwrite \
  --as user
```

### 更新分支（sheet 阶段：TC）

`docs +update` 不支持 sheet，需删旧建新：

```bash
# 删除旧 wiki 节点
lark-cli wiki +node-delete --node-token {旧token} --obj-type wiki --yes --as user

# 然后走「首次创建分支」流程
```

### 首次创建分支

#### 第一步：提取文件

```bash
git show v{编号}-{short-name}:.aisdlc/specs/{编号}/{路径}/{文件名}.md > /tmp/{stage}_{编号}.md
```

各阶段 Git 路径：

| 阶段 | Git 路径 | 文件名 |
|------|---------|--------|
| R1 | `requirements/` | `raw.md` |
| R2 | `requirements/` | `prd.md` |
| TC | `test/` | `test-cases.md` |

当 `config.integrations.git` 为 false 时，从本地 `.aisdlc/` 目录取文件。

#### 第二步：导入飞书 Drive

**docx 阶段（R1/R2）** — 直接导入 markdown：

```bash
lark-cli drive +import --file /tmp/{stage}_{编号}.md --type docx --name "{Wiki节点名}" --as user
```

**sheet 阶段（TC）** — 先转 CSV 再导入：

```bash
python3 .claude/skills/ai-pmo/scripts/md-to-csv.py /tmp/{stage}_{编号}.md /tmp/{stage}_{编号}.csv

lark-cli drive +import --file /tmp/{stage}_{编号}.csv --type sheet --name "{Wiki节点名}" --as user
```

若 `drive +import` 返回 `ready: false`，轮询：

```bash
lark-cli drive +task_result --scenario import --ticket {TICKET}
```

#### 第三步：迁入 Wiki

```bash
# docx
lark-cli wiki +move --obj-type docx --obj-token {obj_token} \
  --target-space-id {config.wiki.space_id} \
  --target-parent-token {feishu_wiki_version_node} --as user

# sheet
lark-cli wiki +move --obj-type sheet --obj-token {obj_token} \
  --target-space-id {config.wiki.space_id} \
  --target-parent-token {feishu_wiki_version_node} --as user
```

#### 第四步：存 Metadata

```bash
multica issue metadata set <spec_req_id> --key feishu_wiki_{stage}_node --value <新node_token>
# docx 阶段额外存储：
multica issue metadata set <spec_req_id> --key feishu_wiki_{stage}_obj --value <obj_token>
```

## 版本节点创建（R0 初始化时）

```bash
lark-cli wiki +node-create \
  --parent-node-token {config.wiki.root_node_token} \
  --title "v{编号}-{short-name}" \
  --as user
```

若创建失败（节点已存在），先 list 已有节点匹配：

```bash
lark-cli wiki nodes list \
  --params '{"space_id":"{config.wiki.space_id}","parent_node_token":"{config.wiki.root_node_token}"}' \
  --format json --as user
```

从 `items` 中找 `title` 匹配的 `node_token` 复用。

## TC in_review 特殊处理

TC agent 设 in_review 并 @mention Ai PMO 时：
1. 执行 stage=tc 的完整 wiki 同步流程（如上所述）
2. 若已有旧 TC wiki 节点 → 删旧建新（sheet 局限）
3. **不**创建下一阶段，**不**流转飞书项目节点

## 超时与重试

- `drive +import` 约 60s 超时 → 用 `drive +task_result` 轮询
- `wiki +move` 可能需要 30 次 × 2s 轮询 → `drive +task_result --scenario wiki_move --task-id {TASK_ID}`
- 所有 wiki 操作必须 `--as user`
- Markdown 导入 docx 上限 20MB

## 无 Git 降级

当 `config.integrations.git` 为 false 时，文档提取方式变更：

不以 `git show` 取文件，改为直接从本地 `.aisdlc/specs/{编号}/` 路径读取。其余 Wiki 同步流程不变。
