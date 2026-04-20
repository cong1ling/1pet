# 1pet 设计说明

## 项目目标

`1pet` 是一个面向新手的 Python 终端宠物项目，目标是用尽量少的技术栈做出“可安装、可持久化、可互动、可扩展”的 CLI 小应用。

它优先解决四件事：

- 启动简单：安装后直接使用 `1pet` 命令。
- 反馈直接：每个命令都有明确的终端输出和可见状态变化。
- 状态可保存：关闭终端后宠物仍然存在。
- 架构轻量：尽量用标准库 + `typer` + `rich` 完成核心体验。

## 当前功能

- 孵化系统：基于用户名、seed、reroll 生成稳定宠物。
- 宠物图鉴：18 个物种、5 档稀有度、shiny 变体。
- RPG 属性：`CHAOS`、`SNARK`、`DEBUGGING`、`WISDOM`、`PATIENCE`。
- 基础互动：`feed`、`play`、`talk`、`dress`。
- Buddy Shell：直接输入 `1pet` 进入交互模式，不再只是一次性命令调用。
- LLM 对话：`talk` 可切到 OpenAI-compatible 模式，生成更个性化回复。
- 终端动画：ASCII 三帧待机动画，基于 `rich.live` 刷新。
- 持久化：数据写入 `~/.1pet/pet.json`。
- 每日签到：`checkin` 维护 streak 并发放奖励。
- Git 反应：`react` 读取最新 commit 并生成宠物吐槽。
- 闲置演进：宠物会随着时间推移自然变饿、掉幸福度，并显示 `Mood`。

## 目录结构

```text
1pet/
├─ pyproject.toml
├─ requirements.txt
├─ README.md
├─ 1pet-design.md
└─ src/
   └─ onepet/
      ├─ __init__.py
      ├─ __main__.py
      ├─ cli.py
      ├─ constants.py
      ├─ dialogue.py
      ├─ generator.py
      ├─ git_tools.py
      ├─ models.py
      ├─ render.py
      ├─ state.py
      └─ storage.py
```

## 模块职责

### `cli.py`

- 定义所有 Typer 命令。
- 处理命令参数、错误提示、用户输出。
- 在进入交互前先加载宠物并刷新闲置状态。
- 提供 Buddy shell，让用户在一个持续会话里连续和宠物互动。

### `generator.py`

- 负责稳定生成宠物。
- 输入是 `owner + seed + reroll_count`。
- 输出是确定性的宠物结果，便于复现和 reroll。

### `models.py`

- 用 `dataclass` 定义宠物数据结构。
- 控制 JSON 序列化与反序列化。

### `storage.py`

- 负责宠物存档的读取与写入。
- 默认优先使用平台更稳定的本地目录，在 Windows 上优先走 `%LOCALAPPDATA%\1pet`。
- 支持通过 `ONEPET_HOME` 覆盖默认存档位置。
- 与 CLI 隔离，后续替换成 SQLite 也比较容易。

### `render.py`

- 管理 ASCII 外观、动画帧和状态表格。
- 保持 UI 逻辑与业务逻辑分离。

### `dialogue.py`

- 负责普通对话和 git commit 吐槽文案。
- 当前是规则式文本，未来可以替换为 LLM。

### `llm.py`

- 封装 LLM 配置读取和请求发送。
- 采用 OpenAI-compatible `chat/completions` 约定，降低接入不同模型供应商的成本。
- LLM 不可用时，`talk` 自动回退到本地规则文案。

### `state.py`

- 负责宠物随时间自然变化的逻辑。
- 现在是每 4 小时做一次轻量衰减。
- 这里也负责生成 `Mood`，避免把状态判断散落到 CLI 和渲染层。

### `git_tools.py`

- 封装对 git 的读取。
- 当前只读取最新 commit，后续可以扩展到分支、未提交改动、commit 频率等。

## 命令设计

```bash
1pet
1pet buddy
1pet hatch [--seed TEXT] [--reroll]
1pet status
1pet feed [FOOD]
1pet play [ACTIVITY]
1pet talk [MESSAGE]
1pet llm-status
1pet checkin
1pet react [REPO_PATH]
1pet watch [--cycles N] [--speed FLOAT]
1pet dress [ACCESSORY]
```

命令设计原则：

- 默认行为要直观，尽量少参数。
- 直接输入 `1pet` 就应该进入程序本体，而不是只看到帮助文本。
- 每个命令只做一件清晰的事。
- 输出既要有趣，也要让用户看得懂状态变化。

## 数据模型

当前 `pet.json` 主要包含以下字段：

- 身份信息：`owner`、`seed`、`reroll_count`
- 外观信息：`species`、`rarity`、`shiny`、`name`、`accessory`
- 成长信息：`stats`、`level`
- 状态信息：`hunger`、`happiness`、`checkin_streak`
- 时间信息：`created_at`、`last_interaction`、`last_state_tick`、`last_checkin_date`
- 扩展信息：`last_commit_hash`、`memories`

这种结构适合早期开发，因为：

- JSON 容易读写和调试。
- 新手容易理解。
- 后续新增字段时兼容成本低。

## 为什么这样实现

### 选择 `typer`

- 比 `argparse` 更适合快速做体验好的 CLI。
- 自动帮助文本更好看。
- 命令定义更接近 Python 函数，适合新手阅读。

### 选择 `rich`

- 终端面板、颜色、动画能力足够强。
- 不需要手写大量 ANSI 控制码。
- 对“终端宠物”这种偏表现型项目很合适。

### 选择 JSON 持久化

- 不需要数据库即可完成跨会话保存。
- 单文件可备份，可删除，可手动修改。
- 对 v1 阶段足够轻。

### 选择 OpenAI-compatible 接口

- 不把 1pet 和某一家 SDK 绑定死。
- 用户可以用同一套环境变量快速切换不同模型服务。
- 即使网络、密钥或模型不可用，也能保留本地规则对话作为回退。

## 后续可扩展方向

- LLM 对话模式：让 `talk` 根据上下文生成更个性化输出。
- 配件系统升级：配件加成、配件稀有度、配件解锁。
- Git 深度联动：对 `commit`、`branch`、`stash`、`merge conflict` 做不同反应。
- 成就系统：签到、满级、shiny、连续喂养、提交频率。
- 商店系统：通过签到或互动积累点数兑换配件。
- 多宠物档位：允许用户维护多个宠物存档。
- 数据层升级：从 JSON 迁移到 SQLite。

## 适合新手的开发顺序

1. 先跑通 `hatch`、`status`、`feed`、`play`。
2. 再补动画和颜色表现。
3. 再补签到、git 联动、时间状态演进。
4. 最后再接 LLM 或更复杂的系统。

这个顺序的好处是：每一步都能立即看到结果，不容易在复杂架构上卡住。
