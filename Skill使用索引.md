---
type: skill-usage-index
updated: 2026-07-08
tags:
  - skills
  - codex
  - ai-collaboration
  - obsidian
---

# Skill 使用索引

文档用途：这是 `/Users/long/Documents/Skills` 的使用入口。不要一次性把所有仓库塞给 AI；先按任务场景选 1-3 个本地仓库，再让 AI 读取对应的 `README.md`、`SKILL.md`、`AGENTS.md` 或 `CLAUDE.md`。

## 当前库存

| 类型 | 数量 |
|---|---:|
| Git 仓库 | 42 |
| 软件开发 / 产品 / UI / 独立开发相关仓库 | 22 |
| 其他 Skills 仓库 | 20 |
| `SKILL.md` 文件 | 10192 |
| `CLAUDE.md` 文件 | 58 |
| `AGENTS.md` 文件 | 69 |

## 最快使用方式

### 1. 让 Codex 先选技能

```text
请先读取 /Users/long/Documents/Skills/Skill使用索引.md。
根据我的任务，只选择最匹配的 1-3 个本地 Skills 仓库。
然后读取这些仓库里的 README.md、SKILL.md、AGENTS.md 或 CLAUDE.md。
不要一次性加载整个 /Users/long/Documents/Skills。

我的任务是：
[写你的任务]
```

### 2. 全库巡检和更新索引

```text
请巡检 /Users/long/Documents/Skills 整个目录，并更新 /Users/long/Documents/Skills/Skill使用索引.md。

要求：
1. 先统计两个主分类下的仓库数量、SKILL.md 数量、CLAUDE.md 数量、AGENTS.md 数量。
2. 每个仓库只写一句话价值说明，不要把上千个内部 skill 全部平铺。
3. 按任务场景重新排序推荐入口，包括：提交代码、debug、代码审查、PRD、MVP、独立 App、iOS、UI、设计、MCP、Obsidian、营销、研究、写作。
4. 给出可直接复制的高质量触发口令。
5. 不删除、不移动、不覆盖任何仓库源码，只更新索引文档。
```

### 3. 让 Codex 从仓库提炼一个新 Skill

```text
请从 /Users/long/Documents/Skills 中选择最适合下面任务的 3 个仓库。
读取它们的 README.md 和关键 SKILL.md 后，提炼成一个新的高质量 Codex Skill 草案。

输出要求：
1. name、description、when_to_use。
2. 执行流程。
3. 输入要求。
4. 质量门槛。
5. 可复制的主 Prompt。

任务：
[写你的任务]
```

## 高频工作流口令

### 提交代码前审查

推荐优先读：
[mattpocock__skills](软件开发-产品-UI-独立开发/mattpocock__skills/README.md)、
[obra__superpowers](软件开发-产品-UI-独立开发/obra__superpowers/README.md)、
[addyosmani__agent-skills](软件开发-产品-UI-独立开发/addyosmani__agent-skills/README.md)、
[github__awesome-copilot](软件开发-产品-UI-独立开发/github__awesome-copilot/README.md)。

```text
请按高标准提交前审查我的代码。
优先读取 /Users/long/Documents/Skills/软件开发-产品-UI-独立开发/mattpocock__skills、
/Users/long/Documents/Skills/软件开发-产品-UI-独立开发/obra__superpowers、
/Users/long/Documents/Skills/软件开发-产品-UI-独立开发/addyosmani__agent-skills 中与 code review、testing、debug、refactor 相关的说明。

检查重点：
1. 行为是否正确。
2. 是否有隐藏 bug、边界条件、并发或状态问题。
3. 是否缺少测试。
4. 是否过度抽象。
5. 是否有安全、性能、可维护性问题。

输出：阻塞问题、建议问题、可暂缓问题、建议测试命令。
```

### Debug / 定位问题

推荐优先读：
[mattpocock__skills](软件开发-产品-UI-独立开发/mattpocock__skills/README.md)、
[multica-ai__andrej-karpathy-skills](软件开发-产品-UI-独立开发/multica-ai__andrej-karpathy-skills/README.md)、
[OthmanAdi__planning-with-files](软件开发-产品-UI-独立开发/OthmanAdi__planning-with-files/README.md)、
[Graphify-Labs__graphify](软件开发-产品-UI-独立开发/Graphify-Labs__graphify/README.md)。

```text
请用工程化 debug 流程帮我定位问题。
先读取 /Users/long/Documents/Skills/软件开发-产品-UI-独立开发/mattpocock__skills 和
/Users/long/Documents/Skills/软件开发-产品-UI-独立开发/multica-ai__andrej-karpathy-skills 的相关说明。

规则：
1. 先复现和缩小范围，不要直接猜修复。
2. 明确列出已知事实、假设、验证动作。
3. 每一步都说明预期结果和实际结果。
4. 找到根因后再改最小必要代码。
5. 最后补测试或说明为什么无法补。
```

### PRD / MVP / 独立 App

推荐优先读：
[phuryn__pm-skills](软件开发-产品-UI-独立开发/phuryn__pm-skills/README.md)、
[OthmanAdi__planning-with-files](软件开发-产品-UI-独立开发/OthmanAdi__planning-with-files/README.md)、
[obra__superpowers](软件开发-产品-UI-独立开发/obra__superpowers/README.md)、
[multica-ai__andrej-karpathy-skills](软件开发-产品-UI-独立开发/multica-ai__andrej-karpathy-skills/README.md)。

```text
请把下面想法梳理成适合独立开发的 PRD 和 MVP 执行计划。
先读取 /Users/long/Documents/Skills/软件开发-产品-UI-独立开发/phuryn__pm-skills、
/Users/long/Documents/Skills/软件开发-产品-UI-独立开发/OthmanAdi__planning-with-files、
/Users/long/Documents/Skills/软件开发-产品-UI-独立开发/obra__superpowers。

输出：
1. 用户问题和目标用户。
2. MVP 范围，明确哪些不做。
3. 核心用户路径。
4. 功能优先级。
5. 数据模型草案。
6. 技术实现计划。
7. 第一周可执行任务清单。

想法：
[写你的 App 想法]
```

### iOS / SwiftUI 开发

推荐优先读：
[addyosmani__agent-skills](软件开发-产品-UI-独立开发/addyosmani__agent-skills/README.md)、
[mattpocock__skills](软件开发-产品-UI-独立开发/mattpocock__skills/README.md)、
[obra__superpowers](软件开发-产品-UI-独立开发/obra__superpowers/README.md)、
[github__awesome-copilot](软件开发-产品-UI-独立开发/github__awesome-copilot/README.md)。

```text
请按严谨 iOS 工程流程处理这个 SwiftUI 任务。
先读取 /Users/long/Documents/Skills/Skill使用索引.md，并从软件开发类仓库中选择 1-3 个最适合的 skill 参考。

执行要求：
1. 先理解现有 Xcode / SwiftUI / SwiftData 结构。
2. 不引入不必要抽象。
3. UI、状态、数据持久化、错误处理分开检查。
4. 修改后给出验证步骤。
5. 如果有风险，直接指出风险和替代方案。

任务：
[写你的 iOS 任务]
```

### UI / UX / 设计交付

推荐优先读：
[nextlevelbuilder__ui-ux-pro-max-skill](软件开发-产品-UI-独立开发/nextlevelbuilder__ui-ux-pro-max-skill/README.md)、
[Leonxlnx__taste-skill](软件开发-产品-UI-独立开发/Leonxlnx__taste-skill/README.md)、
[alchaincyf__huashu-design](软件开发-产品-UI-独立开发/alchaincyf__huashu-design/README.md)、
[op7418__guizang-ppt-skill](软件开发-产品-UI-独立开发/op7418__guizang-ppt-skill/README.md)。

```text
请用高标准 UI/UX skill 改进这个界面。
优先读取 /Users/long/Documents/Skills/软件开发-产品-UI-独立开发/Leonxlnx__taste-skill、
/Users/long/Documents/Skills/软件开发-产品-UI-独立开发/nextlevelbuilder__ui-ux-pro-max-skill、
/Users/long/Documents/Skills/软件开发-产品-UI-独立开发/alchaincyf__huashu-design。

要求：
1. 避免默认模板感和 AI slop。
2. 给出视觉方向、信息层级、组件状态、动效建议。
3. 如果要改代码，先说明会影响哪些文件。
4. 移动端和桌面端都要考虑。
```

### MCP / 工具连接

推荐优先读：
[punkpeye__awesome-mcp-servers](软件开发-产品-UI-独立开发/punkpeye__awesome-mcp-servers/README.md)、
[modelcontextprotocol__servers](软件开发-产品-UI-独立开发/modelcontextprotocol__servers/README.md)、
[googleworkspace__cli](软件开发-产品-UI-独立开发/googleworkspace__cli/README.md)、
[larksuite__cli](软件开发-产品-UI-独立开发/larksuite__cli/README.md)。

```text
请帮我为下面任务选择合适的 MCP / CLI 工具方案。
先读取 /Users/long/Documents/Skills/软件开发-产品-UI-独立开发/punkpeye__awesome-mcp-servers、
/Users/long/Documents/Skills/软件开发-产品-UI-独立开发/modelcontextprotocol__servers。

输出：
1. 推荐工具。
2. 为什么适合。
3. 安全风险。
4. 最小可行接入步骤。
5. 不建议接入的情况。

任务：
[写你的自动化或工具连接需求]
```

### Obsidian 知识库整理

推荐优先读：
[kepano__obsidian-skills](其他Skills仓库/kepano__obsidian-skills/README.md)、
[Graphify-Labs__graphify](软件开发-产品-UI-独立开发/Graphify-Labs__graphify/README.md)、
[dair-ai__Prompt-Engineering-Guide](其他Skills仓库/dair-ai__Prompt-Engineering-Guide/README.md)。

```text
请帮我整理 Obsidian 知识库。
优先读取 /Users/long/Documents/Skills/其他Skills仓库/kepano__obsidian-skills。

要求：
1. 先识别现有目录结构和重复主题。
2. 建议 MOC、标签、双链和文件命名规则。
3. 不要随意删除原文件。
4. 先输出调整计划，再执行安全的整理动作。

目标知识库：
[写路径]
```

## 场景选择表

| 任务场景 | 首选仓库 |
|---|---|
| 创建自己的 Skill | [agentskills__agentskills](软件开发-产品-UI-独立开发/agentskills__agentskills/README.md), [anthropics__skills](软件开发-产品-UI-独立开发/anthropics__skills/README.md), [vercel-labs__skills](软件开发-产品-UI-独立开发/vercel-labs__skills/README.md) |
| 复杂软件开发流程 | [obra__superpowers](软件开发-产品-UI-独立开发/obra__superpowers/README.md), [OthmanAdi__planning-with-files](软件开发-产品-UI-独立开发/OthmanAdi__planning-with-files/README.md), [mattpocock__skills](软件开发-产品-UI-独立开发/mattpocock__skills/README.md) |
| 代码审查 / Debug / 重构 | [mattpocock__skills](软件开发-产品-UI-独立开发/mattpocock__skills/README.md), [addyosmani__agent-skills](软件开发-产品-UI-独立开发/addyosmani__agent-skills/README.md), [github__awesome-copilot](软件开发-产品-UI-独立开发/github__awesome-copilot/README.md) |
| PRD / 产品策略 / MVP | [phuryn__pm-skills](软件开发-产品-UI-独立开发/phuryn__pm-skills/README.md), [OthmanAdi__planning-with-files](软件开发-产品-UI-独立开发/OthmanAdi__planning-with-files/README.md) |
| UI / UX / 品牌视觉 | [Leonxlnx__taste-skill](软件开发-产品-UI-独立开发/Leonxlnx__taste-skill/README.md), [nextlevelbuilder__ui-ux-pro-max-skill](软件开发-产品-UI-独立开发/nextlevelbuilder__ui-ux-pro-max-skill/README.md), [alchaincyf__huashu-design](软件开发-产品-UI-独立开发/alchaincyf__huashu-design/README.md) |
| PPT / 演示 / 发布材料 | [op7418__guizang-ppt-skill](软件开发-产品-UI-独立开发/op7418__guizang-ppt-skill/README.md), [alchaincyf__huashu-design](软件开发-产品-UI-独立开发/alchaincyf__huashu-design/README.md) |
| MCP / Agent 工具生态 | [punkpeye__awesome-mcp-servers](软件开发-产品-UI-独立开发/punkpeye__awesome-mcp-servers/README.md), [modelcontextprotocol__servers](软件开发-产品-UI-独立开发/modelcontextprotocol__servers/README.md), [hesreallyhim__awesome-claude-code](其他Skills仓库/hesreallyhim__awesome-claude-code/README.md) |
| Google / 飞书自动化 | [googleworkspace__cli](软件开发-产品-UI-独立开发/googleworkspace__cli/README.md), [larksuite__cli](软件开发-产品-UI-独立开发/larksuite__cli/README.md) |
| Obsidian 知识管理 | [kepano__obsidian-skills](其他Skills仓库/kepano__obsidian-skills/README.md), [Graphify-Labs__graphify](软件开发-产品-UI-独立开发/Graphify-Labs__graphify/README.md) |
| 营销 / 增长 / 文案 | [coreyhaines31__marketingskills](其他Skills仓库/coreyhaines31__marketingskills/README.md), [f__prompts.chat](其他Skills仓库/f__prompts.chat/README.md), [blader__humanizer](其他Skills仓库/blader__humanizer/README.md) |
| 学术 / 科研 | [Imbad0202__academic-research-skills](其他Skills仓库/Imbad0202__academic-research-skills/README.md), [K-Dense-AI__scientific-agent-skills](其他Skills仓库/K-Dense-AI__scientific-agent-skills/README.md) |
| 安全 / 渗透 / 合规 | [mukul975__Anthropic-Cybersecurity-Skills](其他Skills仓库/mukul975__Anthropic-Cybersecurity-Skills/README.md), [affaan-m__ECC](软件开发-产品-UI-独立开发/affaan-m__ECC/README.md) |
| 视频 / 内容生产 | [calesthio__OpenMontage](其他Skills仓库/calesthio__OpenMontage/README.md), [op7418__guizang-ppt-skill](软件开发-产品-UI-独立开发/op7418__guizang-ppt-skill/README.md) |
| 最近 30 天信息检索 | [mvanhorn__last30days-skill](其他Skills仓库/mvanhorn__last30days-skill/README.md), [KKKKhazix__khazix-skills](其他Skills仓库/KKKKhazix__khazix-skills/README.md) |

## 软件开发 / 产品 / UI / 独立开发仓库

| 仓库 | 精简说明 | 适合任务 |
|---|---|---|
| [anthropics__skills](软件开发-产品-UI-独立开发/anthropics__skills/README.md) | Anthropic 官方 Skills 示例库，适合学习标准结构、复杂文档处理和生产级 skill 写法。 | 创建自己的 skill、参考官方格式、文档/表格/PDF/PPT 工作流 |
| [agentskills__agentskills](软件开发-产品-UI-独立开发/agentskills__agentskills/README.md) | Agent Skills 开放标准说明，解释 `SKILL.md`、脚本、引用资料和资源组织方式。 | 校验 skill 格式、设计可跨工具使用的 skill |
| [obra__superpowers](软件开发-产品-UI-独立开发/obra__superpowers/README.md) | 面向 coding agent 的完整软件开发方法论，强调需求澄清、设计签核、TDD、YAGNI、DRY。 | 复杂功能开发、从需求到实现、避免 agent 乱写 |
| [vercel-labs__skills](软件开发-产品-UI-独立开发/vercel-labs__skills/README.md) | Agent Skills 生态 CLI，可安装、使用、分发 skills。 | 安装 skill、测试 skill、跨工具迁移 |
| [vercel-labs__agent-skills](软件开发-产品-UI-独立开发/vercel-labs__agent-skills/README.md) | Vercel 出品的 coding agent skills，偏 Web 项目、性能、部署、设计规范。 | Web 项目优化、Vercel 成本/性能审计、前端交付 |
| [addyosmani__agent-skills](软件开发-产品-UI-独立开发/addyosmani__agent-skills/README.md) | Addy Osmani 的工程实践 skills，适合代码质量、性能、产品工程和 agent 协作。 | 代码审查、性能优化、架构判断、工程质量 |
| [mattpocock__skills](软件开发-产品-UI-独立开发/mattpocock__skills/README.md) | 面向真实工程的轻量 composable skills，强调不要把流程变复杂。 | Debug、测试、重构、TypeScript/前端工程 |
| [multica-ai__andrej-karpathy-skills](软件开发-产品-UI-独立开发/multica-ai__andrej-karpathy-skills/README.md) | Karpathy 风格 coding agent 行为约束，重点防止错误假设、过度抽象和盲目改代码。 | 重大改动前的行为准则、提高 Codex 稳定性 |
| [affaan-m__ECC](软件开发-产品-UI-独立开发/affaan-m__ECC/README.md) | 跨 agent harness 的大型工程操作系统，包含 skills、hooks、记忆、安全扫描和多工具适配。 | 多 AI 工具协同、工程规范、安全扫描、跨平台 agent 配置 |
| [Graphify-Labs__graphify](软件开发-产品-UI-独立开发/Graphify-Labs__graphify/README.md) | 把项目代码、文档、PDF、图片、视频映射为知识图谱，用图查询代替纯 grep。 | 大项目理解、知识库结构分析、代码关系追踪 |
| [OthmanAdi__planning-with-files](软件开发-产品-UI-独立开发/OthmanAdi__planning-with-files/README.md) | 文件持久化计划系统，用 `task_plan.md`、`findings.md`、`progress.md` 抗上下文丢失。 | 长任务、跨会话开发、复杂重构、执行计划落地 |
| [github__awesome-copilot](软件开发-产品-UI-独立开发/github__awesome-copilot/README.md) | GitHub Copilot 的 agents、instructions、skills、hooks、MCP 和工作流集合。 | Copilot 生态、代码助手配置、团队 instructions |
| [googleworkspace__cli](软件开发-产品-UI-独立开发/googleworkspace__cli/README.md) | Google Workspace CLI，覆盖 Drive、Gmail、Calendar 等 API，并内置 agent skills。 | Gmail/Drive/Calendar 自动化、办公流工具调用 |
| [larksuite__cli](软件开发-产品-UI-独立开发/larksuite__cli/README.md) | 飞书 / Lark 官方 CLI，覆盖消息、文档、多维表格、日历、邮件、任务等。 | 飞书自动化、企业知识库、表格/文档/日程操作 |
| [nextlevelbuilder__ui-ux-pro-max-skill](软件开发-产品-UI-独立开发/nextlevelbuilder__ui-ux-pro-max-skill/README.md) | 大量 UI 推理规则和风格库，帮助 agent 产出更强的 UI/UX 方案。 | 界面改版、设计评审、视觉风格探索 |
| [Leonxlnx__taste-skill](软件开发-产品-UI-独立开发/Leonxlnx__taste-skill/README.md) | 反 AI slop 的前端设计 skill，强化布局、字体、动效、间距和审美。 | 高质感前端、移动端界面、品牌视觉参考 |
| [phuryn__pm-skills](软件开发-产品-UI-独立开发/phuryn__pm-skills/README.md) | PM skills 市场，覆盖 discovery、strategy、PRD、launch、metrics、AI shipping。 | PRD、MVP、产品策略、北极星指标、发布计划 |
| [op7418__guizang-ppt-skill](软件开发-产品-UI-独立开发/op7418__guizang-ppt-skill/README.md) | 网页 PPT、配图、封面生成 skill，内置电子杂志和瑞士国际主义两套风格。 | 演示文稿、产品发布材料、封面图 |
| [alchaincyf__huashu-design](软件开发-产品-UI-独立开发/alchaincyf__huashu-design/README.md) | 面向可交付设计的 skill，支持 App 原型、产品动画、PPT、信息图等。 | 设计交付、品牌资产转视觉、宣传内容 |
| [Shubhamsaboo__awesome-llm-apps](软件开发-产品-UI-独立开发/Shubhamsaboo__awesome-llm-apps/README.md) | LLM 应用案例合集，包含 agent、RAG、多模态、生成式 UI 等方向。 | 找应用灵感、独立产品选题、Agent App 参考 |
| [punkpeye__awesome-mcp-servers](软件开发-产品-UI-独立开发/punkpeye__awesome-mcp-servers/README.md) | MCP server 大型索引，适合查找可接入的外部工具和数据源。 | MCP 选型、工具扩展、自动化能力规划 |
| [modelcontextprotocol__servers](软件开发-产品-UI-独立开发/modelcontextprotocol__servers/README.md) | MCP 官方参考 server 实现，用于学习 MCP SDK 和安全边界。 | 自建 MCP server、理解协议、参考实现 |

## 其他 Skills 仓库

| 仓库 | 精简说明 | 适合任务 |
|---|---|---|
| [VoltAgent__awesome-agent-skills](其他Skills仓库/VoltAgent__awesome-agent-skills/README.md) | 人工筛选的 Agent Skills 集合，强调真实团队使用而非批量生成。 | 找高质量 skill、做 skill 选型 |
| [ComposioHQ__awesome-claude-skills](其他Skills仓库/ComposioHQ__awesome-claude-skills/README.md) | Claude Skills 大集合，包含大量 app automation 和常见业务工具技能。 | 工具自动化、SaaS 连接、批量寻找可复用 skill |
| [sickn33__antigravity-awesome-skills](其他Skills仓库/sickn33__antigravity-awesome-skills/README.md) | 超大型 Antigravity / OpenClaw skills 集合，内部 skill 数量最多。 | 海量 skill 检索、寻找冷门工具自动化 |
| [VoltAgent__awesome-openclaw-skills](其他Skills仓库/VoltAgent__awesome-openclaw-skills/README.md) | OpenClaw 社区 skills 索引，适合了解本地 AI assistant 的技能生态。 | OpenClaw 选型、本地 agent 技能参考 |
| [hesreallyhim__awesome-claude-code](其他Skills仓库/hesreallyhim__awesome-claude-code/README.md) | Claude Code 资源合集，覆盖 skills、agents、status lines、plugins 和开发工具。 | Claude Code 生态、插件/agent 灵感 |
| [alirezarezvani__claude-skills](其他Skills仓库/alirezarezvani__claude-skills/README.md) | 大型生产级 Claude Code skills 和 plugins 库，覆盖工程、DevOps、营销、安全、管理层角色。 | 跨领域 agent 能力库、企业流程、角色型 skill |
| [kepano__obsidian-skills](其他Skills仓库/kepano__obsidian-skills/README.md) | Obsidian 专用 Agent Skills，适合笔记、链接、结构化知识管理。 | Obsidian 知识库整理、MOC、双链和标签 |
| [coreyhaines31__marketingskills](其他Skills仓库/coreyhaines31__marketingskills/README.md) | 面向创始人和技术营销的 skills，覆盖转化、SEO、文案、分析和增长工程。 | Landing page、增长实验、产品营销 |
| [K-Dense-AI__scientific-agent-skills](其他Skills仓库/K-Dense-AI__scientific-agent-skills/README.md) | 科研 agent skills，覆盖生物、化学、医学、科学数据库和科研工作流。 | 科研分析、文献和数据工作流、科学工具 |
| [Imbad0202__academic-research-skills](其他Skills仓库/Imbad0202__academic-research-skills/README.md) | 学术研究 skills，覆盖论文规划、文献、引用、质量检查和写作校准。 | 论文、文献综述、学术写作、引用检查 |
| [mukul975__Anthropic-Cybersecurity-Skills](其他Skills仓库/mukul975__Anthropic-Cybersecurity-Skills/README.md) | 网络安全 skills 大库，覆盖多个安全领域和框架映射。 | 安全审计、威胁建模、渗透测试学习、合规 |
| [calesthio__OpenMontage](其他Skills仓库/calesthio__OpenMontage/README.md) | 视频和内容生产工作流，支持从参考视频到剪辑、素材和 pipeline。 | 视频创作、内容剪辑、短视频分析 |
| [f__prompts.chat](其他Skills仓库/f__prompts.chat/README.md) | 大型开源 prompt 库，适合找通用角色提示词和任务模板。 | 快速找 prompt、写作、角色扮演、通用任务 |
| [dair-ai__Prompt-Engineering-Guide](其他Skills仓库/dair-ai__Prompt-Engineering-Guide/README.md) | Prompt engineering 学习指南，覆盖提示技术、RAG、Agent 和论文资料。 | 学习提示工程、构建高质量 prompt、方法论参考 |
| [mvanhorn__last30days-skill](其他Skills仓库/mvanhorn__last30days-skill/README.md) | 最近 30 天人物/事件信息搜索 skill，适合做近期动态检索。 | 最新动态、人物/公司近况、信息监控 |
| [yusufkaraaslan__Skill_Seekers](其他Skills仓库/yusufkaraaslan__Skill_Seekers/README.md) | 多语言 skills 集合，适合探索各类个人效率和通用能力。 | 通用 skill 搜索、多语言参考 |
| [KKKKhazix__khazix-skills](其他Skills仓库/KKKKhazix__khazix-skills/README.md) | 作者日常自用 skills，包含 AI 热点、磁盘清理、横纵分析、文风等。 | AI 热点、产品/公司研究、本机整理 |
| [tanweai__pua](其他Skills仓库/tanweai__pua/README.md) | 提示词和内容表达相关集合，使用时需要注意伦理边界和具体任务适配。 | 文案研究、表达方式分析、谨慎使用 |
| [blader__humanizer](其他Skills仓库/blader__humanizer/README.md) | Humanizer skill，让文本更自然、更像真人写作。 | 文案润色、邮件、简历、社交内容 |
| [teng-lin__notebooklm-py](其他Skills仓库/teng-lin__notebooklm-py/README.md) | NotebookLM 相关 Python / skill 项目，适合知识资料转播客或结构化处理。 | NotebookLM、知识材料处理、音频内容 |

## 本地 Skill 触发口令

### independent-app-project-starter

```text
使用 independent-app-project-starter，根据这个需求创建一个独立 App 项目：
[你的需求]
```

注释：输入一个 App 想法，让 Codex 自动起名、在 `/Users/long/Documents/Dev/` 建完整版 00-06 + 99 知识库，生成双轨文档，并把 `06_代码工程/开发执行步骤.md` 作为后续 Codex 编码主入口；不得生成“轻账本”那种扁平简版结构。

## 维护规则

1. 新增仓库后，先更新 [仓库索引](仓库索引.md)，再更新本文件。
2. 对超大型仓库只做仓库级说明，不在本文件展开全部内部 `SKILL.md`。
3. 真正执行任务时，优先读取相关仓库的 `README.md`，再读取少量相关 `SKILL.md`。
4. 如果要把某个外部 skill 变成你自己的 Codex skill，先用“让 Codex 从仓库提炼一个新 Skill”的口令生成草案，再安装到 `~/.codex/skills`。
