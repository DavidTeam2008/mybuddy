# Harness Engineering 评估与本仓库 v1 落地方案（2026-11-30）

> Status: snapshot
> Class: durable
> Date: 2026-11-30
> Provenance: mybuddy@3614b71
> Question: 如何用 instructions / state / verification / scope / lifecycle 五子系统评估本仓库的代码熵、文档熵、测试熵、文档-代码一致性与指令导航，并设计一个 skill + 配套脚本的 v1 落地方案？
> Confidence: confirmed
> Evidence: portable

> 方法：只读审计。基线 `3614b71`（2026-11-30，工作区另有未提交的 research 页与索引行，不影响本页计数）；读路由、全部 live docs、checker 源码与测试、工具脚本、模块 `AGENTS.md`、skills/plugins/MCP 清单；运行 docs checker、静态检查与确定性工具测试；静态核对测试计数、架构边界与 3–5 条高价值文档声明。未改产品代码/测试，未跑单测、UI 或真机。外部主张只引用打开过的一手页面；用户 brief 作为待验证材料，不当作事实来源。
>
> **结论先行**：本仓库不是“从零建 harness”，而是“已有较强 harness，但五子系统强弱不均”。指令层紧凑、可解析、链接全通，但覆盖有洞（3 个源码目录无模块规则、tools/发布无路由）；验证层最强（22 条 checker 规则、34 个 checker 变异测试、575 个单测声明静态核对通过），但测试不在 pre-commit/CI 门内；范围层最弱（4 条架构依赖规则只自动检查 1 条，无 WIP=1/文件复杂度上限）；状态层依赖外部 GitHub issue，缺少仓库内交接；文档熵受控，但 checker 对 research 头、spec/module 预算、链接锚点、冲突过期、语义重复仍有盲区。**五子系统不是 OpenAI/Anthropic/LangChain/Fowler 的共同定义，而是 walkinglabs 课程的实战分类；可以借它做审计镜头，不能把它当作行业标准原文。** v1 采用 skill 准入规则（SA1–SA8）替代固定 allowlist，`harness-audit` 作为第一个准入 skill；审计脚本先在 `.device-state/` 影子运行。

---

## 0. 结论摘要

1. **已有 harness 的底子好于预期**：`AGENTS.md` 75 行 / 5,640 B，`docs/README.md` 127 行 / 11,381 B（合计约 4.5k tokens 估算），95 个入口链接全部可解析；`tools/check-docs.py` 22 条规则（20 条 blocking、2 条 advisory），`tools/test-tools.sh` 的 34/34 变异用例通过；`tools/check-static.sh` PASS；在 `3614b71` 上 checker 为 0 findings。
2. **“五子系统”出处需要纠偏**：instructions / state / verification / scope / lifecycle 的逐字定义来自 walkinglabs 的 `learn-harness-engineering` 课程（MIT），不是 OpenAI、Anthropic、LangChain 或 Martin Fowler 站点原文。OpenAI 的 harness 文章没有正式定义、也没有五分类；Fowler 站点的 memo 是 Birgitta Böckeler 的三组归纳；LangChain 给的是 “Agent = Model + Harness” 与组件清单；Anthropic 讲的是长任务 harness 设计与 context engineering。
3. **指令导航“能走通主路，走不通支路”**：产品行为、架构机制、测试、bug 调查都能从 `AGENTS.md` 到达具体文档；但 `Duiyi/App`（13 文件 / 2,062 行）、`Duiyi/Domain`（28 / 3,254）、`Duiyi/DesignSystem`（5 / 454）没有模块 `AGENTS.md`，`tools/` 没有规则页，D2 要求的发布工程没有操作路由。116 个源码文件中 46 个（约 40%）不在模块规则的最近覆盖内。
4. **指令层还有两处自相矛盾**：`docs/README.md` 说“从路由表最多再读两份文档”，但产品行为路线实际要求 `01` → `specs/README` → `changes/README`（三份）；同页说入口约 210 行，实际 75 + 127 = 202 行。两个都不致命，但会让 agent 在“读多少”上自行解释。
5. **验证层强在“文档/静态”，弱在“测试生命周期”**：pre-commit 只跑 `check-static.sh`、严格 checker 与 skill guard；不跑单测、UI、TTS/utterance 验证器。仓库无 CI 配置、无覆盖率、无 test plan、无单测计数单调门禁（`doc-facts.json` 的 575 只防文档漂移；父仓库的 `make check-tests` 未随提取保留）。Swift 6 strict concurrency 已开，但没有 warnings-as-errors。
6. **范围层是最窄的一环**：`docs/02-architecture.md` 写了 4 条非 App 的依赖方向规则（Features/Domain/Services/DesignSystem），`tools/check-static.sh` 只自动检查 Domain 的 import 白名单与 Domain→Services 类型引用；Features 的 Speech/AVFoundation/SwiftData 禁令、跨 Feature VM、Services→Feature VM、DesignSystem 业务状态都没有机器门。无文件/函数/复杂度上限；生产代码有 4 个文件超过 800 行（最大 `UtteranceAssembler.swift` 1,706 行 / 54 个函数 / 13 个类型）。
7. **状态/生命周期是“文档强、会话弱”**：`docs/specs`（1 current + 2 imported）、`docs/changes`（0 active + 1 archived）、`docs/decisions.md`（14 条 D）、`docs/research`（审计时 16 页）构成了可靠的仓库内状态；但“正在做什么”只在 GitHub issue，clone 后没有 `gh` 就不可见；没有 session 开始/结束/交接协议；7 条 known conflict 的 `Review by` 只检查格式、不检查过期；本机 `.device-state` 已 3.4 GB，无保留策略。
8. **文档-代码一致性是“已登记冲突 + 未登记陈述”两层**：7 条 known conflict 都有 tracker，checker 能验证其中 5 条代码探针；2 条 manual 探针永远不会因代码变化而自动关闭。另有两处未登记的 README 陈述需要限定或更正：“Harness / evidence / agent tooling from the source repo 未随提取保留”没有说明“旧层未带、当前仓库新建了同类层”，容易被读成当前没有 harness；以及“docs 已对齐冻结的 v1 决策”与 7 条 open conflict 不一致。
9. **v1 方案**：设计 `harness-audit`（只读、确定性脚本 + 模型判断），输出 5 个子系统等级 + 5 个熵轴的证据化评分、每条 finding 的一句建议方向，以及本地报告里 benefit/cost 前 3–5 项的建议方案（改动点 / 验证 / 风险与回滚 / 是否需 change）；默认写 `.device-state/harness/<date>-<sha>/`，按需发布去敏摘要到 `docs/research/`，发布页只保留证据与排序、省略方案。skill 治理采用准入规则（2026-12-01）：删除固定 allowlist，新增按 SA1–SA8 确定性准入；四个历史 skill 进封闭 legacy 名单；`harness-audit` 作为第一个准入 skill。

---

## 1. 方法与来源

### 1.1 基线、范围与证据口径

- 基线：`mybuddy@3614b71`（`main`，2026-11-30）。工作区有 `docs/research/README.md` 的未提交修改和本页；不改变代码/测试事实。
- 本页只审计 **Swift-only 产品提取仓库**。用户 brief 描述的是 OC 基建 + 自研 RN 框架 + Swift/SwiftUI 的三轨业务；三轨只用于工具栈讨论（§2.3），不把 RN/OC 事实混入本仓库计数。
- 外部来源：只用打开过的一手页面（官方文档、官方博客、官方仓库）；用户 brief 中引用的二手博客只用于“需要纠偏的主张”，并明确标注其性质。
- 置信标签：
  - `confirmed`：在 `3614b71` 直接读到、命令复算，或一手页面原文明确写出。
  - `hypothesis`：有证据支持但未做对照实验/未运行，例如评分阈值、收益排序。
  - `unverified`：未运行或未打开，例如 610 expanded 用例、UI 12 pass + 1 skip、TTS 29 failures。

### 1.2 复算命令

```bash
git rev-parse --short HEAD
git status --short
python3 -I tools/check-docs.py
python3 -I tools/check-docs.py --json
tools/check-static.sh
tools/test-tools.sh
rg -c '^\s*@Test\b' DuiyiTests -g '*.swift'
rg -c 'func test' DuiyiUITests
find Duiyi DuiyiTests DuiyiUITests -name '*.swift' -print0 | xargs -0 wc -l
rg -n '^#{1,3} ' docs/*.md docs/agents/*.md
git worktree list
du -sh .device-state .device-derived
```

计数口径与 `docs/verification.md` 一致：单测按行首 `@Test` 声明，UI 按 `func test`；本页只确认“声明数”，不把 runner 的 expanded 数当已复算事实。

### 1.3 置信约定

- 本页 `Confidence: confirmed` 指仓库事实与一手来源已确认；**所有评分、阈值、收益排序、v1 设计选择都是 `hypothesis`**，因为它们没有经过两次以上真实审计的校准。
- 每个审计发现都在 §4.7 标注 `confirmed` / `hypothesis` / `unverified`。

---

## 2. 业界方法论：一手来源与纠偏

### 2.1 一手来源表

| # | 来源（URL） | 它实际说了什么 | 证据级别 | 日期 |
| --- | --- | --- | --- | --- |
| 1 | [OpenAI — Harness engineering: leveraging Codex in an agent-first world](https://openai.com/index/harness-engineering/) | 一个 3→7 人团队用 Codex 在约 5 个月、约 1M 行、约 1,500 PR 的仓库里“0 行手写代码”；`AGENTS.md` 是约 100 行的“地图，不是 1,000 页手册”；`docs/` 是 system of record；自定义 linter/结构测试执行不变量；后台 GC 任务扫文档漂移并开小 PR；用日志/DevTools/截图做验证。文章没有给 harness 正式定义，也没有五分类。 | 一手官方博客；`confirmed` | external: 2026-02-11 |
| 2 | [Birgitta Böckeler / martinfowler.com — Harness Engineering - first thoughts](https://martinfowler.com/articles/exploring-gen-ai/harness-engineering-memo.html) | 把 harness 解释为“tooling and practices we can use to keep AI agents in check”；把 OpenAI 的做法归纳为 context engineering、architectural constraints、garbage collection 三组；指出 OpenAI 文中 “harness” 只出现一次，且功能/行为验证讨论不足。作者不是 Martin Fowler。 | 一手 memo；`confirmed` | external: 2026-02-17 |
| 3 | [LangChain — The Anatomy of an Agent Harness](https://www.langchain.com/blog/the-anatomy-of-an-agent-harness) | 明确写 “Agent = Model + Harness” 与 “If you're not the model, you're the harness”；harness 是“every piece of code, configuration, and execution logic that isn't the model itself”；列出 system prompts、tools/skills/MCPs、bundled infrastructure、orchestration、hooks/middleware；明确说清单不穷尽；没有五子系统。 | 一手厂商博客；`confirmed` | external: 2026-03-10 |
| 4 | [Anthropic — Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps) | harness 是“the scaffold surrounding the model”；用 planner / generator / evaluator 三 agent；用文件做 handoff；讨论 context reset vs compaction；evaluator 用 Playwright 按硬阈值逐条验收；承认 evaluator 有成本、不是固定 yes/no。 | 一手工程博客；`confirmed` | external: 2026-03-24 |
| 5 | [Anthropic — Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) | context 是有限 attention budget；system prompt 要在“right altitude”；just-in-time retrieval / progressive disclosure；compaction、structured note-taking、subagents。全文不使用 “harness”。 | 一手工程博客；`confirmed` | external: 2025-09-29 |
| 6 | [Anthropic — Writing effective tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents) | 少量任务导向工具优于 API 镜像；名字/描述/错误信息要可操作；输出要 token-efficient；用真实 workflow 做 eval。全文不使用 “harness”。 | 一手工程博客；`confirmed` | external: 2025-09-11 |
| 7 | [Claude Code — Best practices](https://code.claude.com/docs/en/best-practices) | 区分“模型可能照做的指令”与“harness 确定性执行的 hook/deny/managed setting”；`CLAUDE.md` 要短（memory 指南建议 <200 行）；路径相关规则放在路径过滤的规则目录；skill 只在需要时加载全文；要给 agent 一个能返回 pass/fail 的 check。 | 官方文档；`confirmed` | external: accessed 2026-11-30 |
| 8 | [Claude — Building agents with the Claude Agent SDK](https://claude.com/blog/building-agents-with-the-claude-agent-sdk) | 称 Claude Code 背后的“agent harness”被重命名为 Claude Agent SDK；设计原则是“give your agents a computer”；强调 tools、context、verification 的循环；没有五分类。 | 一手厂商博客；`confirmed` | external: 2025-09-29 |
| 9 | [walkinglabs/learn-harness-engineering](https://github.com/walkinglabs/learn-harness-engineering) | 五子系统的逐字定义：Instructions “Tell the agent what to do, in what order, and what to read before starting”；State “Track what's been done, what's in progress, and what's next”；Verification “Only a passing test suite counts as evidence”；Scope “Constrain the agent to one feature at a time”；Session Lifecycle “Initialize at the start. Clean up at the end. Leave a clean restart path for the next session.” README 列出五子系统，课程目录把 L02 对应到该主题；仓库 MIT；带 `audit-harness.sh` 和 `harness-creator` skill。 | 一手课程仓库；`confirmed` | external: 2026-08（README “What's New”） |
| 10 | [OpenAI — Introducing Codex](https://openai.com/index/introducing-codex/) | 云端隔离 sandbox；`AGENTS.md` 是按目录树作用、越深越优先的导航/测试/约定文件；agent 可跑 test harness/linter/type checker，并给出 terminal log/test output 引用；文章不把 Codex 叫 harness（只出现 “test harnesses”）。页面标注已过时。 | 一手官方博客；`confirmed` | external: 2025-05-16（updated 2025-06-03） |
| 11 | [ESLint — Core concepts](https://eslint.org/docs/latest/use/core-concepts/) | “a configurable JavaScript linter”；规则是核心构件；自定义 parser（如 TypeScript）与 processor 扩展文件类型；默认只覆盖 JS。Hooks 依赖、no-any 等需要插件/配置，不是 ESLint 核心自动给的。 | 官方文档；`confirmed` | external: accessed 2026-11-30 |
| 12 | [SwiftLint](https://realm.github.io/SwiftLint/) | “a tool to enforce Swift style and conventions”；200+ 规则；由志愿者维护；MIT；可 opt-in、analyzer、custom regex；在 Swift 文件目录运行。 | 官方文档；`confirmed` | external: accessed 2026-11-30（文档 0.65.1） |
| 13 | [Semgrep — Supported languages](https://docs.semgrep.dev/supported-languages) | Semgrep Code 支持 35+ 语言；Swift 为 Generally available（跨函数 dataflow、60+ Pro rules）；JavaScript/TypeScript GA；**Objective-C 不在表内，也不在 experimental 列表**。 | 官方文档；`confirmed` | external: accessed 2026-11-30 |
| 14 | [Clang Static Analyzer](https://clang-analyzer.llvm.org/) | Clang 项目的一部分，C++ 库实现；分析 C、C++、Objective-C；找“deep program bugs”；可用 scan-build、IDE、Xcode 运行；100% open source（页面未写具体 license）。 | 官方项目页；`confirmed` | external: accessed 2026-11-30 |
| 15 | [Meta Infer](https://github.com/facebook/infer) | 分析 Java、C、C++、Objective-C；MIT license。GitHub 页面没有列具体 bug 类别与发布时间。 | 官方仓库；`confirmed`（语言/license），bug 类别 `unverified` | external: accessed 2026-11-30 |
| 16 | [OCLint](https://oclint.org/) | 静态分析 C、C++、Objective-C；命令行可进 CI；最新发布 “Releasing OCLint 21.10”，日期 2021-10-26。 | 官方站点；`confirmed` | external: 2021-10-26 |
| 17 | [dependency-cruiser](https://github.com/sverweij/dependency-cruiser) | 遍历 JavaScript/TypeScript/LiveScript/CoffeeScript 依赖，按自定义规则验证并报告违规；可查循环依赖、缺失依赖、orphan、prod→dev 依赖；MIT。 | 官方仓库；`confirmed` | external: accessed 2026-11-30 |
| 18 | [Sonar — Quality gates for AI code（SonarQube Server 2026.3）](https://docs.sonarsource.com/sonarqube-server/2026.3/quality-standards-administration/ai-code-assurance/quality-gates-for-ai-code) | AI Code Assurance = 标记含 AI 生成代码 + 应用 qualified gate；“Sonar way for AI Code” 新代码条件：无新 issue、所有新 hotspot 已审、新代码覆盖率 ≥80%、新代码重复率 ≤3%；整体：Security A、所有 hotspot 已审、Reliability C。 | 官方文档；`confirmed` | external: accessed 2026-11-30（2026.3） |
| 19 | [Exemplar — AI coding entropy](https://www.exemplar.dev/blog/ai-coding-entropy) | “Amplification Law” 是 vendor blog 的心智模型：“agents amplify whatever quality was already present”；没有作者、日期、研究、数据或引用；页面带 “Schedule a briefing” 等销售信息。 | 二手营销博客；`confirmed`（其性质），主张本身 `unverified` | external: accessed 2026-11-30 |

### 2.2 对用户 brief 的纠偏

- **“2026 年由 OpenAI、Anthropic、LangChain 及 Martin Fowler 等共同推崇”**：时间上大致成立（2026-02 至 2026-03 集中出现），但不是共同标准。OpenAI 文章没有正式定义；Fowler 站点的 memo 是 Böckeler 的个人归纳，并明确说 OpenAI 文中 “harness” 只出现一次；Anthropic 更早的 context engineering 文章全文不用 “harness”；LangChain 给的是公式和组件清单。`confirmed`（来源 1–5、8）。
- **“Harness 由 instructions / state / verification / scope / lifecycle 五个子系统组成”**：这不是上述四家的一手定义，而是 walkinglabs 课程的定义（来源 9）。它可以作为教学/审计框架，但把它写成“主流实战框架的共识”会过度归因。`confirmed`。
- **“Agent = Model + Harness”**：出自 LangChain 的 Vivek Trivedy（来源 3），不是 OpenAI 或 Fowler。`confirmed`。
- **“Semgrep CE 三端通用（OC / Swift / RN）”**：Semgrep 官方语言表把 Swift、JS/TS 列为 GA，但 **Objective-C 不在支持表内**（来源 13）。OC 端应靠 Clang Static Analyzer / Infer / OCLint，或把 OC 规则写成 generic pattern（能力有限，不能当作语义分析）。`confirmed`。
- **“OCLint 对新 Xcode/Apple Clang 跟进较慢”**：官方最新发布是 21.10（external: 2021-10-26），与“慢”一致；是否仍能配合当前工具链需在目标机验证。`confirmed`（停更事实）/ `unverified`（当前可用性）。
- **“Sonar 卡死认知复杂度 <15、函数 <50–100 行、~0% 重复率”**：Sonar 官方 “Sonar way for AI Code” 的门是：新代码无新 issue、hotspot 全审、覆盖率 ≥80%、重复率 ≤3%；整体 Security A / Reliability C。认知复杂度与函数长度可以是自定义规则，但不是该 gate 的默认条件；0% 重复率也不是默认值。`confirmed`（来源 18）。
- **“50 个并发 Agent 会以百倍速度复制坏模式”**：没有一手研究支持；Exemplar 是营销博客，无数据/日期。应降级为 `hypothesis`，不能作为投资论据。`confirmed`（其营销性质）。
- **“Clang Analyzer 只管 OC 内存/崩溃”**：官方描述是 C/C++/ObjC 的 “deep program bugs”，不只内存；`confirmed`（来源 14）。**“Infer 专抓跨文件 nullability/资源/并发”**：官方仓库只确认语言与 MIT，bug 类别未在该页列出；`unverified`。

### 2.3 工具栈结论（三轨业务，非本仓库 v1）

- **Swift/SwiftUI**：SwiftLint（风格/长度/复杂度，MIT、志愿者维护）+ Xcode Clang Static Analyzer（C/OC/C++ 目标）+ Swift 6 strict concurrency；Semgrep Swift 可补团队业务红线（Swift GA）。
- **RN/JS/TS**：ESLint（含 react-hooks/TS 插件，按项目配置）+ dependency-cruiser（模块依赖方向）+ Semgrep JS/TS（团队红线）。
- **OC 基建**：Clang Static Analyzer（增量、PR）+ Infer（夜间/专项，MIT）+ OCLint（可选；官方最新发布停在 2021-10，先用 `-Wall -Wextra` + clang-format + Semgrep 兜底）。
- **平台门**：Sonar AI Code Assurance 是“标记 + qualified gate”的平台能力，不是 linter；是否支持目标 Swift/OC 版本需单独确认（`unverified`）。
- **最小组合**：ESLint + SwiftLint + Semgrep（Swift/JS/TS 红线）+ Clang Static Analyzer；Infer 夜间；OCLint 延后或跳过。与 brief 的“四件套”结论一致，但必须修正 Semgrep 的 OC 支持表述。

---

## 3. 五子系统：定义、出处与本仓库映射

### 3.1 定义与出处

- **出处**：五子系统逐字定义见 walkinglabs `learn-harness-engineering` README（课程把 L02 对应到此主题；来源 9）；其仓库的 `audit-harness.sh` 把检查分成 Instructions / Tools / Environment / State / Feedback / Session continuity 等组，并不是严格按五个名字一一对应。
- **性质**：这是一个 MIT 课程 + 审计脚本 + `harness-creator` skill 的实战框架，不是 ISO/行业标准，也不是 OpenAI/Anthropic/LangChain 的官方分类。`confirmed`。
- **可用性**：它的文件假设（`PROGRESS.md`、`feature_list.json`、`Makefile`、`init.sh`）针对它自己的 Electron/TS 课程项目；直接套到本仓库会产生假阴性，甚至违反本仓库的“GitHub issues 是队列”规则。

### 3.2 映射表

| 子系统 | walkinglabs 定义 | 本仓库现有机制 | 映射判断 |
| --- | --- | --- | --- |
| Instructions | 告诉 agent 做什么、按什么顺序、开始前读什么 | `AGENTS.md` → `docs/README.md` → `docs/AGENTS.md` → 模块 `AGENTS.md`；`docs/skills-map.md`；`.claude/skills/*/SKILL.md` | **强映射**。路由/索引/模块规则/技能四层都有；缺 App/Domain/DesignSystem/tools/发布路由。 |
| State | 记录做完什么、正在做什么、下一步是什么 | `docs/specs`（R#/S# 契约）、`docs/changes`（proposal/design/tasks/delta）、`docs/decisions.md`（D#）、`docs/research`、GitHub issues、`docs/04-roadmap.md` | **部分映射**。长期状态在仓库内很强；“正在做什么”只在外部 issue；没有 session handoff。 |
| Verification | 只有通过的测试才算证据，agent 不能无证据宣布完成 | `tools/check-docs.py`（22 规则 + 34 变异测试）、`tools/check-static.sh`、`tools/test-unit.sh`、`tools/test-ui.sh`、`tools/test-tools.sh`、两个 bounded verifier、pre-commit | **强映射**。确定性门与测试包装器都强；测试不在 pre-commit/CI，无覆盖率/规范追溯。 |
| Scope | 约束 agent 一次只做一个 feature，不越界、不半途而废 | `docs/changes/<id>/tasks.md` 的 Scope allow/deny、3–7 个任务、Acceptance/Covers；D 系列的 v1 冻结；模块依赖表 | **部分映射**。change 级 scope 很强；没有 WIP=1、worktree 策略、文件/函数/复杂度上限；4 条依赖规则只自动查 1 条。 |
| Lifecycle | 开始初始化、结束清理、留下可重启路径 | change 生命周期（propose→design→plan→apply→archive）、`docs/changes/archive/manifest.json` SHA-256、provenance/status 头、known-conflict `Review by`、docs archive | **部分映射**。change/archive 生命周期强；没有 session 开始/结束/交接；冲突过期不检查；`.device-state` 无保留策略。 |

### 3.3 不能直接移植的部分

- **不要新增 `PROGRESS.md` / `feature_list.json`**：它们会成为第二个工作队列/状态家，违反 `docs/work-queue.md` 与 checker DOC019。状态应继续落在 GitHub issue + `docs/changes` + `docs/specs`。
- **不要新增 `Makefile`**：README 明确说父仓库的 Makefile/harness gates 未随提取保留；本仓库用 `tools/*.sh` 包装器。walkinglabs 的 “make check” 检查在本仓库应映射为 `tools/check-docs.py` + `tools/check-static.sh` + `tools/test-tools.sh`。
- **不要把 “Scope = 一次一个 feature” 直接写成新规则**：本仓库的 scope 已有 change `Scope allow/deny`；缺的是 WIP=1 与边界执行的机械化，而不是再写一份规则。
- **不要把 “Session Lifecycle” 做成新状态机**：先复用 issue 的 claim/close 与 change 的 tasks/archive；只补“开始读什么、结束交什么”的操作页。

---

## 4. 本项目 Harness 现状审计

### 4.1 指令子系统与导航

#### 4.1.1 硬指标

| 项 | 值 | 证据 |
| --- | --- | --- |
| 根路由 | `AGENTS.md` 75 行 / 5,640 B | `wc -l -c` |
| 详细索引 | `docs/README.md` 127 行 / 11,381 B | `wc -l -c` |
| 目录规则 | `docs/AGENTS.md` 90 行 / 8,092 B | `wc -l -c` |
| 入口路径估算 | 路由 + 索引约 4.5k tokens（按 ASCII/4 + CJK×0.95 的粗略估算） | 本页脚本/手算；`hypothesis`（tokenizer 未实测） |
| 预算 | 根 `AGENTS.md` ≤78、`docs/README.md` ≤150；由 DOC017 强制；当前 75/127 | checker 源码 `BUDGETS` |
| 路由链接 | `AGENTS.md` 29 个本地链接、`docs/README.md` 66 个，全部存在 | 本地解析；checker DOC001 0 findings |
| 任务路由 | `AGENTS.md` 8 行任务表；`docs/README.md` 10 个 onboarding 问题 | 文档 |
| 模块规则 | `Duiyi/Features` 30 行、`Duiyi/Services` 30 行、`DuiyiTests` 47 行、`DuiyiUITests` 47 行 | 4 个 `AGENTS.md` |
| 模块覆盖 | 5 个源码顶层目录中 2 个有 `AGENTS.md`；46/116 个 Swift 文件、5,770/20,035 行生产代码不在模块规则最近覆盖内 | `find`/`wc` 汇总 |
| 项目 skills | 4 个：`record-change`、`archive-change`、`verify-utterance-identity`、`verify-tts-text-fidelity` | `.claude/skills/*/SKILL.md` |
| 外部 skills/plugins | 6 个 enabled plugin bundles；mattpocock 1.3.2 提供 research/code-review/tdd/domain-modeling/to-spec/to-tickets/triage/wayfinder 等 | 用户级 settings 与插件 cache；仓库无版本声明 |
| MCP | 本会话可见 xcode、testflight、app-store-connect、agent-device、maestro、mobilebuildmcp；仓库无 `.mcp.json`/项目 settings | 用户级 `.claude.json`；仓库内仅 device-testing 提到 agent-device/mobilebuildmcp |

工具清单与角色（只列名字与一句话，不展开内容）：

| 类别 | 清单与角色 |
| --- | --- |
| 项目 skills | `record-change`：把 to-spec issue 记成 `docs/changes/<id>/`；`archive-change`：归档 change、写 manifest、合并 delta；`verify-utterance-identity`：有界穷举 D8 身份；`verify-tts-text-fidelity`：有界核对 TTS 文本保真 |
| 外部 plugin bundles | mattpocock-skills 1.3.2：研究/评审/TDD/领域建模/to-spec/to-tickets/triage/wayfinder 等工程流程；callstack testing/building-react-native-apps：RN 测试/构建模式；swift-lsp：Swift LSP；chrome-devtools-mcp：浏览器自动化；expo：Expo 工作流 |
| MCP | xcode：Xcode 构建/测试/文档动作；mobilebuildmcp：Apple 构建/模拟器/测试；agent-device：真机/模拟器 UI 自动化；maestro：YAML UI flow/云；testflight：TestFlight/ASC 测试数据；app-store-connect：ASC 管理 |

#### 4.1.2 六个任务的导航走查

| 任务 | 实际路径 | 跳数 | 结果 |
| --- | --- | --- | --- |
| 改产品行为 | `AGENTS.md` → `docs/01` → `docs/specs/README.md` → `docs/changes/README.md` → `/record-change` | 4–5 | 能到达，但与“最多再读两份文档”冲突；agent 需自行决定是否读完三份。 |
| 改架构/机制 | `AGENTS.md` → `docs/02` → “nearest module AGENTS.md” | 2 | 对 Features/Services 可到达；对 App/Domain/DesignSystem 没有 nearest 页，链在此断。 |
| 加/改测试 | `AGENTS.md` → `README.md` → `docs/verification.md` → `DuiyiTests/AGENTS.md` | 3 | 能到达写法/命令/计数；但“测试计数门禁”不存在，页内也说明了父仓库门禁未保留。 |
| 调查 bug | `AGENTS.md` → `docs/agents/device-testing.md` → `docs/AGENTS.md` §4 → `docs/research/README.md` → 写 research 页 | 4 | 能到达；真机工具依赖用户级 MCP/agent-device，仓库无锁定。 |
| 发布/上架 | `AGENTS.md` → `docs/decisions.md` D2 | 1 | **断链**：没有 `release.md` 操作页，也没有发布 MCP/流程；roadmap 无发布 issue。 |
| 改工具/checker | `AGENTS.md` → `docs/AGENTS.md` §7（checker） | 1–2 | **部分断链**：tools 目录没有 `AGENTS.md`，没有“新增规则/改 fixture/改脚本”的流程页；`tools/` 有 4,448 行脚本、18 个顶层文件。 |

#### 4.1.3 指令层结论

- **主路清晰**：产品、测试、bug 调查的主路能从 `AGENTS.md` 到达具体文档；架构对 Features/Services 清晰，对另外 3 个目录断链。根路由第一屏就回答“what is this repo”；入口体量远低于 Claude Code 文档建议的 <200 行 `CLAUDE.md` 量级（本仓库是 75 行路由 + 127 行索引）。`confirmed`。
- **支路有洞**：模块规则只覆盖 2/5 源码目录；`tools/` 与发布没有路由；外部 skills/MCP 没有仓库级声明/版本锁定。`confirmed`。
- **两处文本自相矛盾**：读预算“两份” vs 实际三份；入口“~210 行” vs 202 行。`confirmed`。
- **总体判断**：一个 AI agent 能“快速了解项目全貌”，但不能“无歧义地覆盖所有改动面”；缺口集中在模块级增量规则、工具链和发布生命周期。`confirmed`（基于走查）。

### 4.2 状态子系统

- **长期状态强**：`docs/decisions.md` 14 条 D；`docs/specs` 1 current（transcript-export）+ 2 imported（navigation、language-catalog）；`docs/changes` 1 archived（promote-transcript-export）+ 0 active；`docs/research` 审计时 16 页（9 durable / 7 snapshot）；`docs/verification.md` 是测试计数/矩阵的单一 home。`confirmed`。
- **进行中状态弱**：`gh issue list --state open` 是唯一“正在做什么”查询；仓库内没有当前 sprint/claim 的镜像。clone 后没有 `gh` 认证/网络时，agent 只能看到历史 issue 引用，不能看到活动工作。`confirmed`。
- **冲突状态**：`docs/known-conflicts.md` 7 条 open（#108–#114），5 条代码探针、2 条 manual；`Review by: 2026-12-15` 只检查格式，不检查是否过期；manual 探针永远视为“仍匹配”，不会自动关闭。`confirmed`（checker 源码 DOC018）。
- **证据状态**：`.device-state` 3.4 GB、`.device-derived` 172 MB，均 gitignored；没有保留/清理策略。`confirmed`（`du`）。

### 4.3 验证子系统

- **文档门**：`tools/check-docs.py` 22 条规则；`tools/test-tools.sh` 本机跑 13 个 Python 工具测试 + 34 个 checker 变异用例，全部通过；`python3 -I tools/check-docs.py` 在 `3614b71` 为 0 findings。`confirmed`。
- **静态门**：`tools/check-static.sh` PASS；检查 Domain 的禁用 import、Domain→Services 类型引用、旧 Host 路径、`DEVELOPMENT_TEAM` diff、空 `Localizable.xcstrings` key。`confirmed`。
- **测试门**：575 个 `@Test` 声明（39 个文件）、13 个 UI `func test`（4 个文件）静态核对通过；`tools/test-unit.sh` 先跑工具测试，`tools/test-ui.sh` 解析 xcresult 并只允许已知 simulator speech skip；UI runner 崩溃可换 simulator 重试一次。`confirmed`（静态计数/脚本行为）。
- **未验证/缺口**：610 expanded 用例、12 pass + 1 skip、TTS 29 failures 未运行；pre-commit 不跑单测/UI/验证器；无 CI、无覆盖率、无 test plan、无单测计数单调门禁。`confirmed`（缺配置文件）/ `unverified`（运行结果）。
- **隔离/flaky**：`UITestApp` 为每个 UI 用例生成 UUID 隔离 SwiftData/UserDefaults；单测用 `InMemoryTaskStore`/`ScriptedTaskStore`；UI runner 崩溃可换 simulator 重试一次；无 `XCTExpectFailure`；“测试只增不减”写在 `DuiyiTests/AGENTS.md`，但没有机器执行。`confirmed`。
- **警告策略**：`SWIFT_VERSION=6.0`、`SWIFT_STRICT_CONCURRENCY=complete`；没有 `SWIFT_TREAT_WARNINGS_AS_ERRORS` / `GCC_TREAT_WARNINGS_AS_ERRORS`。`confirmed`（pbxproj）。
- **规范追溯**：只有 3 个 capability spec（1 current、2 imported）；575 个测试没有 R#/S# 追溯，`Covers` 只在 active change 的 tasks 里使用。`confirmed`。

### 4.4 范围子系统

- **change 级 scope 强**：`docs/AGENTS.md` 要求 `tasks.md` 带 Change/Issue/Base/Scope allow/Scope deny/Acceptance/Verify/Evidence/Archive gate，3–7 个任务，每个任务 Files/Verify/Expected/Covers，每个 A# 至少被一个任务覆盖；checker DOC010 强制。`confirmed`。
- **WIP 级 scope 弱**：没有 WIP=1 规则；`AGENTS.md` 不提 worktree；`git worktree list` 显示两个 `.claude/worktrees/agent-*` 分支（`feat/conversation-manual-turn`、`fix/speech-failure-fallback`），说明并行工作是事实存在，但没有对应策略。`confirmed`。
- **架构边界只自动查 1/4**：`docs/02-architecture.md` §1 的 4 条非 App 依赖方向规则中，`check-static.sh` 只检查 Domain 的 import 与 Domain→Services 类型引用；Features 的 Speech/AVFoundation/SwiftData 禁令、跨 Feature VM、Services→Feature VM、DesignSystem 业务状态无机器门。当前代码没有发现违反（`rg` 未命中），但“没有违反”不等于“有门”。`confirmed`。
- **文件/函数规模无门**：生产代码 4 个文件 >800 行；`UtteranceAssembler.swift` 1,706 行 / 54 个 func / 13 个 type，`BilingualSpeechEngine.swift` 1,019 / 41 func / 7 type，`InterpretationViewModel.swift` 1,007 / 55 func / 1 type，`ConversationViewModel.swift` 832。无文件/函数/圈复杂度/nesting 限制。`confirmed`。
- **重复概念**：未发现 `Copy.swift` 与 `Copy+Platform.swift` 的跨文件重复长字符串（交集 0）；但两文件合计 1,009 行 / 238+246 条长字符串，是 Domain 最大的非模型代码块，六语文案改动面集中在这里。`confirmed`（交集/计数）。

### 4.5 生命周期子系统

- **change/archive 生命周期强**：proposal/design/tasks/delta 四件套；archive manifest 记录每个文件 SHA-256；DOC011 校验不可变性；当前 1 个 archived change。`confirmed`。
- **session 生命周期弱**：没有“开始读什么、结束交什么、如何重启”的 session 协议；没有 `PROGRESS.md`/`init.sh`/clean-state checklist（也不应新增，见 §3.3）。`confirmed`。
- **冲突生命周期弱**：见 §4.2；`Review by` 过期不报警。`confirmed`。
- **证据生命周期弱**：`.device-state` 3.4 GB；`docs/evidence/README.md` 只规定“raw 证据留在这里”，没有保留期/清理命令。`confirmed`。

### 4.6 四类熵 + 指令导航

审计时非 archive Markdown 的层分布：顶层 13、research 17（16 页 + 索引；本页加入后为 18）、specs 4、changes 6（含模板）、agents 6、evidence/media 2；另有 archive 16。`GitHub issue` 在 19 个文件 / 43 行出现；checker 的 DOC019 只查本地队列表、roadmap 行、change Issue 字段与 live status，不能区分“链接”与“重复规则”。`confirmed`（计数）。

#### 4.6.1 高价值文档-代码交叉核对

| 声明 | 代码/命令 | 结果 |
| --- | --- | --- |
| 575 单测 / 13 UI | `rg -c '^\s*@Test\b' DuiyiTests` 汇总；`rg -c 'func test' DuiyiUITests` | 匹配 |
| README 构建命令 | `Duiyi.xcodeproj` 存在共享 scheme `Duiyi`；destination 为 iPhone 17 Pro Max | 匹配 |
| `02` 的模块清单 | `Duiyi` 下 5 个顶层目录；`Features` 下 8 个模块目录 | 匹配 |
| `02` 的 `AppRoute` 5 个 case | `Duiyi/App/AppRoute.swift` 5 个 case | 匹配 |
| `02` 的 AppEnvironment 依赖表 13 项 | 代码 13 个 release 属性 + 1 个 DEBUG fixture 属性 | 匹配（表未列 DEBUG） |
| README “harness / evidence / agent tooling from the source repo 未随提取保留” | 当前仓库有新建的 checker、hooks、skills、research、evidence；原句未限定“旧层” | **需限定/改写** |
| README “docs 已对齐 v1 决策” | `known-conflicts.md` 有 7 条 open | **不一致** |

| 轴 | 关键证据 | 等级（0–4） | 置信 |
| --- | --- | --- | --- |
| 代码熵 | 116 个生产 Swift 文件 / 20,035 行；4 个 >800 行；无 SwiftLint/SwiftFormat/ESLint/Semgrep/clang-format/Infer/OCLint 配置；4 条依赖规则只查 1 条；无 warnings-as-errors；源码 TODO/FIXME = 0 | 2 | `confirmed`（计数/配置）；等级是 `hypothesis` |
| 文档熵 | 审计时 48 个非 archive Markdown / 525,751 B；16 个 research 页；4 个 spec；22 条 checker 规则；34 个变异测试；0 findings；7 条 open conflict；13 个 fact / 7 个 conflict 探针（其中 3 个 manual） | 3 | `confirmed`（计数）；等级是 `hypothesis` |
| 测试熵 | 575 单测 / 39 文件；13 UI / 4 文件；单测:生产 LOC = 13,915:20,035 ≈ 0.69；最大测试文件 1,695 行；无 CI/覆盖率/test plan/计数门禁；1 个已知 UI skip | 2 | `confirmed`（计数/配置）；等级是 `hypothesis` |
| 文档-代码一致性 | checker 0；7 条 open conflict（5 代码 + 2 manual）；README 两处未登记陈述（一处需限定、一处与冲突不一致）；测试计数/构建命令/模块清单/AppRoute 交叉核对通过 | 2 | `confirmed`（冲突/陈述）；等级是 `hypothesis` |
| 指令导航 | 75/127 行入口；95 个链接全通；4 个模块 AGENTS；6 个任务走查中 2 个断链/半断链；读预算与行数两处小矛盾 | 3 | `confirmed`（走查）；等级是 `hypothesis` |

### 4.7 发现清单

严重度定义：**H** = 会让 agent 走错/让漂移无门合入；**M** = 造成返工或需要人工兜底；**L** = 打磨项。

| ID | 子系统/轴 | 发现 | 严重度 | 证据 | 置信 |
| --- | --- | --- | --- | --- | --- |
| H-INS-01 | 指令 | App/Domain/DesignSystem 无模块 `AGENTS.md`；路由却说“nearest module AGENTS.md” | M | 3 个目录无文件；46/116 文件、5,770/20,035 行 | `confirmed` |
| H-INS-02 | 指令 | `tools/` 无 `AGENTS.md`/路由；4,448 行脚本只有 checker 的 §7 说明 | M | `find tools`、`docs/AGENTS.md` | `confirmed` |
| H-INS-03 | 指令 | 读预算“最多两份”与实际 3 份路线冲突；入口“~210 行”与实际 202 行不符 | L | `docs/README.md` 文本 vs 75+127 | `confirmed` |
| H-INS-04 | 指令 | 外部 skills/plugins/MCP 无仓库级声明/版本锁定；换机器可能缺 to-spec/triage/agent-device 等 | M | 仓库无 `.mcp.json`/settings/plugin manifest；用户级 6 MCP + 6 plugin | `confirmed` |
| H-INS-05 | 指令/生命周期 | D2 规定的发布工程没有发布操作页/路由/roadmap issue（决定本身见 [`decisions.md`](../decisions.md)） | M | `rg` 无 release 文档；roadmap 只列 #94–#106 | `confirmed` |
| H-STATE-01 | 状态 | 进行中工作只在 GitHub issue；clone 离线不可见 | M | `docs/work-queue.md`；仓库无 active change/claim 镜像 | `confirmed` |
| H-STATE-02 | 状态/生命周期 | 无 session 开始/结束/交接协议；重启依赖对话记忆 | M | 无 `PROGRESS`/handoff 文档；只有 change tasks | `confirmed` |
| H-STATE-03 | 状态/生命周期 | known-conflict `Review by` 不检查过期；2 条 manual 探针不会自动关闭 | M | checker DOC018 源码 | `confirmed` |
| H-VER-01 | 验证 | pre-commit 不跑单测/UI/验证器；无 CI | M | `.githooks/pre-commit`；无 CI 配置 | `confirmed` |
| H-VER-02 | 验证/测试 | 无覆盖率、无 test plan、无单测计数单调门禁；575 测试无 R#/S# 追溯 | M | 无配置文件；3 个 spec | `confirmed` |
| H-VER-03 | 验证/代码 | 无 warnings-as-errors；Swift 6 strict concurrency 之外警告可累积 | M | pbxproj | `confirmed` |
| H-SCOPE-01 | 范围/代码 | 4 条架构依赖规则只自动查 1 条（Domain）；其余靠人工 | H | `docs/02-architecture.md` §1 vs `check-static.sh` | `confirmed` |
| H-SCOPE-02 | 范围/代码 | 无文件/函数/复杂度上限；4 个生产文件 >800 行，最大 1,706 | M | `wc -l`、func/type 计数 | `confirmed` |
| H-SCOPE-03 | 范围/生命周期 | 无 WIP=1/worktree 策略，但已有两个并行 worktree | L | `git worktree list` | `confirmed` |
| H-LIFE-01 | 生命周期 | `.device-state` 3.4 GB 无保留/清理策略 | L | `du -sh` | `confirmed` |
| H-DOC-01 | 文档/验证 | checker 盲区：research 的 Date/Class/Question/Confidence、spec ≤200 预算、模块 AGENTS 预算、锚点、语义重复、doc 新鲜度 | M | checker 源码 `check_headers_and_placeholders` / `BUDGETS` / `check_links` | `confirmed` |
| H-DOC-02 | 文档-代码 | README 的“源仓库 harness/evidence/agent tooling 未随提取保留”未限定新旧层，易被读成当前没有这些层；“docs 已对齐 v1”与 7 条 open conflict 不一致 | M | `README.md` vs 仓库树/`known-conflicts.md` | `confirmed` |
| H-DOC-03 | 文档-代码 | 入口“~210 行”是陈旧计数 | L | 75+127=202 | `confirmed` |
| H-TEST-01 | 测试 | 最大测试文件 1,695 / 1,628 行；无按 subject 拆分门槛 | M | `wc -l` | `confirmed` |
| H-CODE-01 | 代码 | 最大生产文件 1,706 行；`UtteranceAssembler` 同时承担 54 个函数/13 个类型 | M | `wc -l`、`rg` 计数 | `confirmed` |

---

## 5. V1 skill 设计：`harness-audit`

### 5.1 名称、调用、输入

- **名称**：`harness-audit`（名词短语；与现有 `record-change` / `verify-*` 命名一致）。
- **调用（目标形态）**：`/harness-audit [--scope <area>] [--commit <sha>] [--full] [--publish] [--json]`。
- **输入**：
  - 仓库根（默认当前工作目录，必须含 `AGENTS.md` 与 `tools/check-docs.py`）。
  - `--scope`：`all | instructions | state | verification | scope | lifecycle | code | docs | tests | doc-code`，默认 `all`。
  - `--commit`：默认 `HEAD`；报告记录 SHA 与 dirty 状态。
  - `--full`：额外跑 `tools/test-unit.sh`（需用户明确同意；仍不跑 UI/真机）。
  - `--publish`：把去敏摘要（不含 Top-N 方案）写入 `docs/research/` 并注册索引；默认只写 `.device-state/harness/`。
  - `--baseline <metrics.json>`：与上一次 JSON 比较，只报新增/已解决。
- **不输入**：issue/PR 编号不是必需；审计不依赖 `gh`，但会把“issue 不可见”记为状态发现。

### 5.2 工作流（确定性 vs 模型判断）

1. **记录基线（确定性）**：`git rev-parse HEAD`、`git status --short`、`git worktree list`；写入 `metrics.json` 的 `repo` 段。若 dirty，报告标 `dirty: true`，评分仍可做，但“发布页”需用户确认。
2. **跑确定性采集（确定性）**：`audit.py all --json`；内部调用 `check-docs.py --json`、`check-static.sh`、`test-tools.sh`（只读/快速），不重复实现 checker 规则。
3. **指令走查（模型判断 + 脚本辅助）**：脚本给出路由链接/模块文件/预算；模型按固定 6 个任务（产品、架构、测试、bug、发布、工具）记录跳数与断链。跳数上限建议 ≤5；超过或断链即记 finding。
4. **文档-代码抽检（模型判断）**：从 checker 的 13 个 fact/7 个 conflict 之外，抽 3–5 条高价值陈述（测试计数、构建命令、模块清单、AppRoute、AppEnvironment 依赖）核对；每条标 `confirmed` / `hypothesis` / `unverified`。不把抽检结果写成新的 fact home。
5. **熵增审阅（模型判断）**：看最大文件/最大测试/最大文档、重复概念、未登记冲突；用固定阈值表（§5.3）定级；不凭形容词。
6. **评分（确定性阈值 + 模型复核）**：`score.py` 按 `rubric.json` 算 5 子系统 + 5 轴等级；模型只解释证据、不手改分数，并为每条 finding 写一句建议方向（指向 owner 文档或具体动作，不写 owner/优先级/日期）。总分仅作趋势参考，不作 KPI。
7. **写报告（确定性模板 + 模型填结论）**：默认 `.device-state/harness/<YYYY-MM-DD>-<sha>/report.md` 与 `metrics.json`；`--json` 只输出 JSON。报告含：结论、分数卡、硬事实、6 任务走查、发现表（含建议方向）、benefit/cost 排序、Top-N 建议方案（本地）、未验证。
8. **按需发布（模型判断 + 用户确认）**：只有 `--publish` 才在 research 目录写 `harness-evaluation-YYYY-MM-DD.md`；必须带 research 头、注册 `docs/research/README.md`、只放去敏结论/命令/路径；发布页省略建议方向列与 Top-N 方案块，只保留证据、发现与排序；不写 owner/priority/next-step 表；不创建 issue。

### 5.3 评分 rubric

**通用等级**（每个维度 0–4）：

- 0：没有该机制。
- 1：有临时做法，无固定入口。
- 2：有文档/脚本，但靠人执行或覆盖不全。
- 3：有确定性门且当前通过，覆盖主要路径。
- 4：有确定性门 + 漂移检测/基线/定期 GC，且新代码不会绕过。

| 维度 | 2 分锚点 | 3 分锚点 | 4 分锚点 | 证据来源 |
| --- | --- | --- | --- | --- |
| Instructions | 路由存在且链接有效，但模块/工具/发布有洞 | 路由 + 模块规则 + 预算 + 技能映射，主路全通 | 上述 + 路由/预算/模块覆盖自动检查 + 读深度预算 | 脚本计数 + 6 任务走查 |
| State | specs/changes/decisions 存在，进行中状态在外部 | 上述 + archive manifest + issue 链接 + 冲突 tracker | 上述 + session 交接 + 冲突过期检查 + 证据保留 | 文件计数 + checker |
| Verification | 有 checker/静态/测试脚本，靠人跑 | 上述 + pre-commit + 测试包装器 + 变异测试 | 上述 + CI + 覆盖率/规范追溯 + warnings-as-errors | checker JSON + 配置扫描 |
| Scope | 有 change Scope allow/deny 或依赖表 | 上述 + 至少一半边界规则自动检查 | 上述 + WIP=1/worktree 策略 + 全边界 + 文件/复杂度 ratchet | `check-static` + 脚本 |
| Lifecycle | 有 change/archive 流程 | 上述 + manifest/status/provenance | 上述 + session 协议 + 冲突 SLA + 证据 GC | 文件/checker |
| Code entropy | 无 linter，但有静态边界 | 有边界/警告门，覆盖主要模块 | 全边界 + 复杂度/重复 ratchet + 新代码警告门 | 脚本计数 |
| Docs entropy | 有索引/checker，但有盲区 | 链接/注册/头/预算/fact 探针全过 | 上述 + 锚点/新鲜度/语义重复/冲突 SLA | checker JSON |
| Test entropy | 有测试包装器，无 CI/覆盖 | CI + 计数门 + skip 策略 | 上述 + 覆盖率趋势 + 规范追溯 + 大文件 ratchet | 脚本/CI |
| Doc-code | 有 known-conflict 登记 | 探针覆盖主要常量 + 冲突有 tracker | 上述 + 高价值声明探针 + 新鲜度 | checker JSON + 抽检 |
| Instruction navigation | 主路可走，支路断 | 6 任务全通，模块/工具/发布有入口 | 上述 + 入口预算/自动覆盖/外部工具声明 | 走查 |

**关键红线（任一失败直接标红，不靠总分抵消）**：checker 失败；`check-static.sh` 失败；测试计数漂移；未登记 doc；绝对本地路径；新增第二状态家；改动模块但无模块规则；发布路径无入口。

### 5.4 报告格式与位置

```text
# Harness audit — <YYYY-MM-DD> @ <sha>

> Status: snapshot
> Class: durable | snapshot
> Date: <YYYY-MM-DD>
> Provenance: mybuddy@<sha>
> Question: <one question>
> Confidence: confirmed | hypothesis | unverified
> Evidence: portable | local-only

## 0. 结论（≤6 条）
## 1. 分数卡（5 子系统 + 5 轴；等级 + 证据）
## 2. 硬事实（metrics 表；每行带命令/来源）
## 3. 指令走查（6 任务 × 跳数 × 断链）
## 4. 发现（本地版：ID / 轴 / 严重度 / 证据 / 置信 / 建议方向；发布版去掉建议方向）
## 5. Benefit/cost 排序（不含 owner/priority）
## 6. Top-N 建议方案（仅本地报告；发布页省略）
## 7. 未验证与局限
```

- 默认路径：`.device-state/harness/<YYYY-MM-DD>-<sha>/report.md` + `metrics.json`；本地证据不提交。
- 发布路径：research 目录下的 `harness-evaluation-YYYY-MM-DD.md`，并加 `docs/research/README.md` 行；只放去敏摘要，raw JSON 留在 `.device-state`。
- 建议方向：每条 finding 一句，指向 owner 文档或具体动作；不写 owner、优先级、日期，不构成队列。
- Top-N 方案：按 benefit/cost 取前 3–5 项，每项写改动点、验证命令、风险与回滚、是否需 change；标 `hypothesis`，不替代立项后的 issue/`docs/changes/`。
- 发布页（`--publish`）的第 4 节不含建议方向列、且省略第 6 节；只保留证据、发现与排序。方案的家是本地报告或立项后的 issue/change，不是研究页。
- 本地报告上限建议 240 行（含 Top-N 方案），发布页建议 ≤120 行；重复运行只写 delta，不复制整页。

### 5.5 与现有机制集成

| 现有机制 | 集成方式 | 不做什么 |
| --- | --- | --- |
| `tools/check-docs.py` | 用 `--json` 读结果；审计脚本只汇总，不复制 22 条规则 | 不改 checker 规则、不在审计里重写链接/头检查 |
| `tools/check-static.sh` | 作为验证/范围证据调用 | 不把 Domain 特例推广成唯一架构门 |
| `tools/test-*.sh` | 默认只跑 `test-tools.sh`；`--full` 才跑单测 | 不默认跑 UI/真机；不把 skip 当 pass |
| `verify-utterance-identity` / `verify-tts-text-fidelity` | 作为“验证资产”清单；有 `--full` 时可显式运行 | 不改 SKILL.md；不把 TTS 已知 29 failures 当新回归 |
| mattpocock research | 审计结论用 research 页发布；方法/证据引用一手来源 | 不写第二个 research 索引 |
| mattpocock code-review | 把 harness finding 作为 review 的 Standards 轴输入 | 不复制 code-review 的检查清单 |
| mattpocock domain-modeling | 词表漂移作为 docs entropy 子项 | 不新建 ADR/术语目录 |
| record-change / archive-change | 把 change/archive 结构作为 lifecycle 证据（DOC010/011） | 不替代两个 adapter，不自动 archive |
| GitHub issues | 状态证据只读 `gh issue list`；报告不建 issue | 不把报告变成队列/owner 表 |
| MCP（xcode/mobilebuildmcp/agent-device/maestro/testflight/ASC） | 仅在用户要求时取 build/test/release 证据；报告标工具可用性 | 不假设 MCP 一定存在；不把 MCP 输出当唯一证据 |

### 5.6 反熵护栏

- **不新增事实家**：报告只链接 `docs/verification.md`、`docs/decisions.md`、`docs/02-architecture.md` 等 owner；不复制 D 值、测试计数、阈值。
- **不复制规则**：checker 规则只存在于 `tools/check-docs.py`；评分阈值只存在于 harness 脚本目录的 `rubric.json`；流程/rubric 解释只存在于 `harness-audit.md` 操作页。三处各司其职，不互相复述数字。
- **输出位置**：raw 在 `.device-state/harness/`；committed 只放去敏 research 页；不新增 reports/audits 之类的新文档层。
- **保留策略**：脚本默认只保留最近 10 次本地 run；发布页按“每次基线/重大变化”一篇，不按每次运行一篇。
- **只读默认**：v1 不改产品代码/测试/文档；`--publish` 是唯一写 `docs/` 的开关。
- **稳定 ID**：finding 用 `H-<AREA>-NN`；重复运行 diff ID，不按措辞 diff。
- **基线比较**：只报 new/resolved；不把分数上涨当质量提升，除非证据变化。
- **无 owner/priority**：报告只给 benefit/cost 排序和候选 issue 标题；不写 owner、截止日期、next-step 表。
- **方案分层**：逐条建议方向与 Top-N 建议方案只进本地报告；发布页两者都省略，只保留证据、发现与排序；方案标 `hypothesis`，立项后以 issue/`docs/changes/` 为准。
- **skill 准入**：新 skill 只做薄指针（canonical frontmatter + 单 `docs/agents` 指针 + 注册表行）；已跟踪 skill 不可变；准入规则只在 skill-admission 规则页（拟新增于 `docs/agents/`）。

### 5.7 skill 准入：从固定名单到准入规则（2026-12-01 已选）

**决定**：删除 `tools/check-docs.py` 的固定 `PROJECT_SKILLS` 名单，改成一套确定性准入规则：新项目 skill 满足 SA1–SA8 即可进入，四个历史 skill 进入封闭的 `LEGACY_SKILLS` 豁免名单；以后新增 skill 不再改 checker 常量。这是对“精确扩 allowlist”的替代，不是简单放开 SKILL.md。

**为什么不继续扩名单**：固定名单每加一个 skill 就要同时改 checker、规则和测试；名单本身会成为新的熵源。准入规则把“谁能进”变成条件，而不是把“谁已经进”写死。

**v1 确定性核心（SA1–SA8）**：

| ID | 条件 | 确定性判定 |
| --- | --- | --- |
| SA1 | 路径与名字 | staged path 必须 fullmatch 下方 SA1 正则；名字 = 目录名；与 HEAD 中已跟踪 skill 名 casefold 后不得重复 |
| SA2 | 只允许新增；`.claude/**` deny-by-default | 枚举全部 staged 路径并按 casefold `.claude/` 过滤；每条记录必须是 `A` 且路径满足 SA1；`skill.md`、支持文件、`commands/agents/settings`、gitlink 一律拒绝；解析失败 fail closed |
| SA3 | 普通文件、非空 | index stage 0、mode 恰好 `100644`、blob 非空；先查 mode 再读内容；拒绝 `100755`/`120000`/`160000`/intent-to-add（index 扫描，`git add -N` 不经过 diff） |
| SA4 | 规范 frontmatter | 起始 `---\n`、结束首个 `---`；恰好三键且顺序固定；`name` = 目录；`description` 单行双引号、1–200 字符；`disable-model-invocation: true`；拒绝 BOM/CR/无效 UTF-8/块标量/tag/anchor/重复/未知键/缩进 |
| SA5 | 薄正文 | 结束 `---` 后去掉一个前导空行；文件以恰好一个 `\n` 结尾；行数 ≤20（含中间空行）、字符 ≤1500（code points，不含换行）；只允许 `\n`；blob ≤16 KB；拒绝绝对本地路径 |
| SA6 | 单一指针 | 正文只允许一个不同的反引号路径，fullmatch 下方 SA6 正则，至少出现一次；拒绝 Markdown 链接、fragment `#`、外部 URL、反引号 `..`、反斜杠和其他路径 token；绝对本地路径归 SA5 |
| SA7 | 同提交程序页 + 注册 | 目标必须在同一 staged 集合为 A/M，index stage 0、mode `100644`、非空；`docs/skills-map.md` 必须 A/M，且 index 中有、HEAD 中没有一行新行：首列恰为 `` `<name>` (repo skill) ``，行内解析到同一目标（支持 `docs/agents/x.md` 和 docs 相对 `agents/x.md`）；HEAD 已有的旧行不算 |
| SA8 | 常驻一致性 | 默认 checker 每次跑：HEAD 中每个规范 `.claude/skills/*/SKILL.md` 必须有 skills-map 行；非 legacy skill 的行必须指向已跟踪的 `docs/agents/*.md`，且与 body 指针一致；每个 `(repo skill)` 行必须对应已跟踪 skill；tracked 非规范路径归 SA1。`LEGACY_SKILLS` 只含 `record-change`、`archive-change`、`verify-tts-text-fidelity`、`verify-utterance-identity`，封闭、不接受新增 |

SA1 / SA6 正则：

```text
\.claude/skills/[a-z0-9]+(-[a-z0-9]+)*/SKILL\.md
docs/agents/[a-z0-9]+(-[a-z0-9]+)*\.md
```

**规范 SKILL.md（`harness-audit` 示例）**：

```markdown
---
name: harness-audit
description: "Audit this repository against the Harness Engineering five subsystems and entropy axes."
disable-model-invocation: true
---

Read `docs/agents/harness-audit.md` and follow it for the requested scope. This is an explicit, read-only audit: do not edit product code, create issues, or commit.
```

**规范注册表行**：

```markdown
| `harness-audit` (repo skill) | `docs/agents/harness-audit.md` | audit report in `.device-state/harness/` | thin pointer; admitted per skill-admission |
```

**checker 实现要点**：

- 删除 `PROJECT_SKILLS`，新增 `LEGACY_SKILLS`（只减不增）与 `collect_skill_findings()` / `guard_skills()`；H1 语义改为“已跟踪不可变 + 新 skill 准入”。
- staged 路径用 `-z` + `--no-renames` + `core.quotePath=false` 解析；不要用 `startswith/endswith` 过滤，非 ASCII/引号路径必须进入失败分支而不是被跳过；按 casefold `.claude/` 过滤以覆盖 `.CLAUDE/` 变体。
- 重复基线用 `git ls-tree -r -z --name-only HEAD`，不要用 `git ls-files`（会把候选自己算成重复）；tracked 非规范路径单独报 SA1。
- mode/OID 用 `git ls-files -s -z -- <path>`；内容用 `git show :<path>` 读 bytes；strict UTF-8；空 blob 拒绝。额外扫描 index，捕获 `git add -N` 的空 blob。
- unborn HEAD 不跳过：`git diff --cached` 对空树仍可用，准入在 staged `.claude/` 上运行；HEAD 读取失败（损坏 HEAD、ls-tree 失败）exit 2，不返回 OK。
- 目标与注册必须在同一 staged 集合；index 是唯一权威，不回落工作区；注册行从 index 与 HEAD 的 `docs/skills-map.md` 行集对比得出，不解析 diff 配置。
- 注册行用统一 parser：跳过 fence、HTML 注释和 4 空格缩进代码，按 `|` 分列；HEAD 已有的行不算；两个新 skill 不能互相满足对方的行。
- frontmatter/正文用字节级规则，不引入 YAML 依赖；行数/字符数按 SA5 定义。
- SA8 放进默认 checker；H1 加进规则目录和 `--rules`；`--guard-skills` 保留为 pre-commit 入口；`.githooks/pre-merge-commit` 对 clean non-ff merge 跑同一 guard。
- 诊断统一为 `H1 SA<n>`，一次列全；exit 0 通过 / 1 策略失败 / 2 git plumbing 失败。
- H1 明确不受 `--baseline`/`--warn-only` 软化；`--json` 输出结构化 findings，避免用基线压掉准入失败。
- 阈值漂移：规则页的 20 行 / 1500 字符 / 200 字符 / 16384 字节与 checker 常量由 `tools/test-check-docs.py` 对拍。
- 当 staged 变更包含 `tools/check-docs.py`、`tools/test-check-docs.py` 或规则页时，pre-commit 额外跑 `tools/test-check-docs.py`；若 staged 版本与工作区不一致则拒绝提交。

**同步改动**：

| 文件 | 改动 |
| --- | --- |
| skill-admission 规则页（新，`docs/agents/` 下） | 规则页：SA1–SA8、canonical 模板、legacy 名单、迁移、非目标 |
| `AGENTS.md` | 硬规则改为纯指针（指向规则页）+ 第三方/mattpocock 不可编辑；不重述条件 |
| `docs/AGENTS.md` §5 | 同样只放指针 |
| `docs/README.md` | Process 行注册 skill-admission 规则页；更新“project adapters are allowlisted”旧句 |
| `docs/skills-map.md` | 注册表；把 `record-change` / `archive-change` 两行补上各自的程序页；新 skill 按模板加行 |
| `docs/ownership-matrix.tsv` | 新增一行“skill 准入规则”，home 指向规则页，checker 为 H1 |
| `tools/check-docs.py` | SA1–SA8；删除 `PROJECT_SKILLS`；H1 进规则目录/`--rules`；SA8 默认运行 |
| `tools/test-check-docs.py` | 替换两条 H1 旧用例；补准入矩阵、真实 hook 全链路、merge hook、staged/worktree 漂移、阈值漂移测试 |
| `.githooks/pre-commit` / `.githooks/pre-merge-commit` / `tools/install-hooks.sh` / `tools/test-tools.sh` | checker/规则页变更时额外跑变异测试；clean non-ff merge 跑同一 guard；staged 与工作区不一致时拒绝提交 |

规则页措辞避开 DOC022 的 sole-source 词表；sole-home 由 `docs/ownership-matrix.tsv` 行声明，或把规则页加入 `SOLE_SOURCE_ALLOWED`。

**迁移**：

1. 开一个 issue + 一次 change/PR（治理/工具，不改产品行为）：规则页 + 文档同步 + checker + 测试同一提交。
2. 四个历史 skill 进 `LEGACY_SKILLS`，不改它们的 SKILL.md；只把 `record-change` / `archive-change` 的 skills-map 行补上程序页链接（`verify-*` 保持 legacy 形态）。
3. `harness-audit` 作为第一个准入 skill：SKILL.md + harness-audit 程序页（`docs/agents/` 下，待建）+ skills-map 行 + docs/README 注册同一提交。
4. 以后加 skill 只改规则页/注册表，不改 `LEGACY_SKILLS`；规则本身要改，则规则页 + checker + 测试同一 PR。

**测试矩阵（v1 最小集）**：

- 合法新 skill + 程序页 + 注册行 + docs/README 注册，走真实 hook 链（`check-static.sh` + `--guard-skills` + 全 checker）→ pass；程序页未注册 → DOC004 fail。
- 非规范路径（`skill.md`、大写、非 ASCII、嵌套、支持文件）→ fail，不是 skip；修改/删除/重命名历史 skill → fail。
- frontmatter：缺键、未知键、块标量、重复键、201 字符 description、带引号 name → fail；正文 20/21 行、1500/1501 字符、CR、>16 KB → 边界。
- 指针：无、两个、指向事实家、外部 URL、绝对路径（SA5）、带 fragment、Markdown 链接、反引号 `..` → fail。
- 目标/注册：未 staged、被删除、符号链接、空 blob、行只在 HEAD、行指向别的页、缺 `(repo skill)`、行在 HTML 注释/缩进代码/围栏中、docs 相对路径（如 agents/x.md）→ fail/pass。
- mode：`100755`、`120000`、`160000`、intent-to-add → fail；两个新 skill 同提交 → 各匹配各的注册行，不能互相满足。
- 准入后删除程序页或注册行 → SA8 fail；unborn HEAD 仍跑 staged 准入（不跳过），常驻检查从首个 commit 开始。
- clean non-ff merge 带非法 `.claude/` 路径 → pre-merge-commit 中止；staged checker 与工作区不一致 → pre-commit 中止。
- 规则页阈值与 checker 常量不一致 → 漂移测试 fail。
- 临时测试仓库必须 hermetic：`GIT_CONFIG_GLOBAL=/dev/null`、显式 user/email、`core.autocrlf=false`、`diff.renames=false`；mode 用 `git update-index --chmod`/`--cacheinfo` 构造，避免依赖文件系统符号链接。

**评审修正（4 视角，2026-12-01）**：初稿 12 条压成 8 条；`skill.md` 大小写、git C-quoting、index/worktree 混用三个 blocker 分别并入 SA2/SA7；补上 `docs/README.md` 注册与 ownership matrix；固定名单改为封闭 legacy 名单；表格/围栏/语义启发式降为非目标，交给 PR review。

**实现评审修正（2026-12-01 第二轮）**：orphan HEAD 不再跳过（改为对 staged 集合运行准入，HEAD 读取失败 exit 2）；index 扫描补 intent-to-add；SA7/SA8 统一 registry parser 并用 index-vs-HEAD 判新行；SA6 真正拒绝 Markdown 链接/fragment/反引号 `..`；新增 `pre-merge-commit`、真实 hook 链测试和 staged/worktree 漂移拒绝。

**非目标与残余风险**：

- 不检查程序页语义；`docs/agents/*.md` 的内容由 docs review/CODEOWNERS 负责。
- 不支持修改、退休、重命名已跟踪 skill；v2 再定 manifest 例外。
- `.claude/commands|agents|settings` 的合法变更 v1 一律拒绝，需要时另开策略；`.mcp.json` 和根配置不在范围。
- pre-commit / pre-merge-commit 只是本地门：`--no-verify`、cherry-pick/rebase/fast-forward、服务端 PR merge 仍可绕过；clean non-ff merge 已由 pre-merge-commit 覆盖，CI 后续补。
- 四个历史 skill 不符合新模板（长 description、表格、无显式调用），只做 grandfather，不回溯改造。
- `verify-*` 的 SKILL.md 内含“sync commit”更新循环，与 add-only 不可变存在既存冲突；本页不解决，另开决策。
- 阈值数字在规则页和 checker 各有一份，靠漂移测试而非单源消除。

**v2 候选**：PR 范围 CI 必检 + `CODEOWNERS` 覆盖 `.claude/**`、`docs/agents/**`、`tools/check-docs.py`；程序页内容门；修改/退休/重命名 manifest；阈值单源；若采用 `.claude/commands|agents` 再开准入。

---

## 6. 落地形式：脚本、目录与顺序

### 6.1 建议目录（v1 影子模式）

```text
tools/harness/
  audit.py          # 只读采集：instructions/code/docs/tests/doc-code
  score.py          # 按 rubric.json 打分；--baseline diff
  audit.sh          # 编排：audit.py + check-docs --json + check-static + test-tools
  rubric.json       # 唯一阈值家：等级锚点/红线/权重
docs/agents/
  harness-audit.md  # 唯一流程/rubric 解释页；由 router 链接
docs/research/
  harness-evaluation-YYYY-MM-DD.md  # 仅 --publish 时生成；注册 research/README
```

按 §5.7 准入规则，再加：

```text
.claude/skills/harness-audit/SKILL.md   # 薄指针（示例 3 行；上限 20 行）；canonical 三键 frontmatter；单个 docs/agents 指针
```

`SKILL.md` 按 §5.7 的 canonical 模板：`name`、双引号单行 `description`（触发条件：需要评估 harness/熵增/文档-代码一致性/指令导航）、`disable-model-invocation: true`；正文只放一个指向 harness-audit 程序页的反引号指针（`docs/agents/` 下）和“默认只读、不建 issue、不提交”的边界。

### 6.2 脚本确定性检查

| 脚本 | 确定性检查 | 输出 |
| --- | --- | --- |
| `audit.py instructions` | 入口行数/字节；路由链接存在；模块 `AGENTS.md` 覆盖；`docs/README.md` 行数 vs 声明；skills 目录；`docs/skills-map.md` 条目 vs 实际 skill | JSON + 表 |
| `audit.py code` | Swift 文件/LOC 按目录；最大文件；func/type 计数；禁用 import；linter/formatter 配置；warnings 设置；TODO/FIXME；xcstrings 规模 | JSON |
| `audit.py docs` | 按层计数；最大页；链接/注册/头（复用 checker JSON）；research 头字段；spec/module 行数；archive manifest；open conflict 数/过期；fact 探针分布 | JSON |
| `audit.py tests` | `@Test` / `func test` 计数；文件数；最大测试文件；测试:生产 LOC；skip；CI/test plan/覆盖率配置；包装器存在 | JSON |
| `audit.py doc-code` | 调 `check-docs.py --json`；汇总 DOC012/13/18；列出 manual 探针；不重复实现探针 | JSON |
| `score.py` | 按 `rubric.json` 算等级/红线；`--baseline` 只输出 new/resolved | JSON + Markdown |
| `audit.sh` | 串联上述 + `check-static.sh` + `test-tools.sh`；失败时保留日志到 `.device-state/harness/` | exit code + report 骨架 |

**运行预算**：不含单测时目标 <10 秒；`test-tools.sh` 本机 <1 秒；`--full` 的单测时间未测（`unverified`），报告记录实际耗时。

### 6.3 只靠模型判断的部分

- 6 任务导航走查的“是否真的到达”“是否歧义”。
- 文档陈述与代码语义是否一致（checker 探针之外）。
- 重复概念/过度抽象/命名漂移。
- 评分的“为什么是这个等级”与证据引用。
- 每条 finding 的一句话建议方向。
- benefit/cost 排序与候选 issue 标题。
- Top-N 建议方案的修复路径（改动点、验证命令、风险与回滚、是否需 change）；标 `hypothesis`，不替代 issue/change。
- 报告结论的措辞与置信标签。

### 6.4 v1 最小范围 vs v2 候选

| 范围 | v1（本仓库，影子模式） | v2 候选 |
| --- | --- | --- |
| 指令 | 计数、链接、模块覆盖、6 任务走查 | 路由/预算/模块覆盖自动检查；tools 目录的 `AGENTS.md`；发布路由 |
| 代码 | 计数、最大文件、lint 配置、边界覆盖现状 | SwiftLint/SwiftFormat；全边界脚本；文件/复杂度 ratchet；Semgrep Swift 规则；warnings-as-errors |
| 文档 | checker JSON 汇总、research 头、冲突/事实统计 | 锚点检查；research 头强制；spec/module 预算；冲突过期；新鲜度；语义重复抽检 |
| 测试 | 计数、文件、比例、CI/覆盖率配置检查 | CI（GitHub Actions）；覆盖率趋势；单测计数门禁；spec→test 追溯；大测试文件拆分 |
| 状态/生命周期 | 冲突/archive/issue 可见性检查 | session 交接页；冲突 SLA；`.device-state` GC；发布 checklist |
| skill 治理 | SA1–SA8 准入 + 封闭 legacy 名单 + 同提交注册 | PR 范围 CI/CODEOWNERS；程序页内容门；修改/退休/重命名 manifest |
| 三轨 | 不纳入 | ESLint/RN、SwiftLint、Semgrep（Swift/JS/TS）、Clang SA、Infer 夜间、dependency-cruiser；Sonar 平台门评估 |

### 6.5 Benefit/cost 顺序（建议）

1. **先修指令断链**（模块 AGENTS ×3、tools 路由、README 两处过期陈述）：成本低、直接减少 agent 走错；不改产品行为。
2. **落 harness 审计脚本 + 影子流程**：成本中、收益高；先让“熵”可测量，再谈治理。
3. **补 checker 盲区**（research 头、预算、锚点、冲突过期）：成本低–中、收益中高；全部是确定性规则。
4. **全架构边界脚本**（4 条依赖规则 + 新文件 ratchet）：成本低、收益高；直接针对代码熵。
5. **SwiftLint + Semgrep Swift + 新代码 warnings-as-errors**：成本中、收益中高；只卡新代码/变更文件，避免历史告警阻塞。
6. **CI 测试门 + 覆盖率趋势**：成本高、收益高；macOS runner 成本要先算。
7. **spec→test 追溯 + 大测试文件拆分**：成本中高、收益中；在 CI 稳定后做。
8. **session 交接 + `.device-state` 保留策略**：成本低、收益中；先写操作页，不新增状态家。
9. **三轨工具栈**：成本高、收益高，但不属于本仓库 v1；先在本仓库验证 rubric，再复制到三轨。

这份顺序就是本仓库第一份 Top-N 建议方案的候选来源；v1 本地报告取前 3–5 项展开为改动点、验证命令、风险与回滚、是否需 change，发布页只保留排序。

skill 准入规则与第 2 项同批落地：先改规则页、checker 和测试，再用它准入 `harness-audit`；不要先加一个例外路径，再回头补规则。

### 6.6 候选 issue（未立项，不构成队列）

- `docs: cover App, Domain, DesignSystem and tools with incremental AGENTS rules`
- `docs: clarify README harness-retention and v1-alignment claims`
- `tooling: add read-only harness audit scripts and shadow procedure`
- `tooling: replace the fixed skill allowlist with admission checks (SA1–SA8)`
- `tooling: enforce all four architecture dependency rules`
- `tooling: add SwiftLint and changed-file warning gate`
- `ci: run docs, static, tooling and unit gates on pull requests`
- `docs: add the D2 release operations route`
- `tooling: enforce research headers, budgets and conflict review-by in check-docs`
- `test: add spec-to-test trace and split the largest test files`

不指定 owner、优先级或日期；按 `docs/work-queue.md`，要开工时先立 GitHub issue。

---

## 7. 风险、反模式与开放问题

### 7.1 主要风险

| 风险 | 说明 | 缓解 |
| --- | --- | --- |
| 评分假精度 | 0–4 等级来自阈值，不等于质量真值 | 等级必须带证据/命令；总分只作趋势；两次以上校准前标 `hypothesis` |
| 审计变新负担 | 每次跑都写长报告/新页面，制造文档熵 | 默认 `.device-state`；发布仅按需；本地报告 ≤240 行、发布页 ≤120 行；delta 优先 |
| 规则复制 | 脚本重写 checker 规则，两份真相漂移 | 只调 `check-docs.py --json`；阈值只在 `rubric.json` |
| 历史告警阻塞 | 一上 SwiftLint/warnings-as-errors 全库失败 | 只卡新文件/变更行；legacy 基线；ratchet |
| 第二状态家 | 照搬 `PROGRESS.md`/`feature_list.json` | 明确禁止；状态继续用 issue + changes + specs |
| MCP 依赖 | 报告假设 xcode/mobilebuildmcp/agent-device 一定可用 | 脚本不依赖 MCP；报告标 `unverified`；设备证据走 device-testing |
| 审计越权 | 自动改代码/建 issue/改现有 SKILL.md | v1 只读；`--publish` 才写 research；不创建 issue |
| 准入规则被绕过 | 新 skill 成为未审的指令面 | deny-by-default `.claude/**`；`-z` 解析；index 扫描（intent-to-add）；index-only 目标；canonical 模板；同提交程序页 + 注册；SA8 常驻；pre-merge-commit |
| 程序页内容未审 | 薄 SKILL.md 指向任意操作页 | `docs/agents/*.md` 走 docs review；v2 加 CODEOWNERS/内容门 |
| 准入规则过重 | 维护成本高于 allowlist | v1 只做 8 条确定性核心；语义启发式归 PR review |

### 7.2 反模式

- 把 walkinglabs 的 `PROGRESS.md`、`feature_list.json`、`Makefile` 当成“标准”搬进来；它们与本仓库的单一 issue 队列和工具包装器冲突。
- 把五子系统写成这些来源的“共同标准”；出处是课程，不是标准。
- 用“50 个 agent 会放大坏模式”这种营销论断做投资理由；没有一手数据。
- 为了让评分好看，改阈值/删 finding；应改证据或标 `unverified`。
- 在 pre-commit 里跑全量单测/UI；会让提交变慢并诱发绕过；CI/夜间更合适。
- 给每个 finding 配 owner/priority/next-step 表；研究页不是队列。
- 把本地 Top-N 方案当成立项后的 change 计划；它只是 `hypothesis` 建议，立项后仍以 issue/`docs/changes/` 为准。
- 把 skill 准入规则做成大而全的语义审查/20 条启发式；v1 只做 8 条确定性核心，内容 review 归 PR/CODEOWNERS。
- 把 `check-docs.py` 的 0 findings 当成“文档-代码完全一致”；它只覆盖 13 个 fact + 7 个 conflict 探针。

### 7.3 需要用户决策的开放问题

1. **skill 准入**（已决 2026-12-01）：采用 SA1–SA8 准入规则，替代固定 allowlist；`harness-audit` 作为第一个准入 skill。仍需定：正文 20 行/1500 字符预算、是否要求 issue、v2 是否支持修改/退休 skill。
2. **v1 边界**：只做本 Swift 仓库，还是同时设计三轨（OC/RN/Swift）适配层？本页按前者做实验，后者只给工具栈。
3. **报告落点**：默认 `.device-state` + 按需发布，还是每次审计都提交一篇 research 页？后者会增加文档熵。
4. **是否允许 `--full` 跑单测**：审计默认只跑工具测试；单测耗时/模拟器依赖是否可接受？
5. **治理策略**：只卡新代码/变更文件，还是要求全库清零？本页建议 ratchet，不搞“大爆炸”清理。
6. **CI 预算**：是否接受 GitHub Actions macOS runner 的成本与时延？UI 测试是否只夜间/打标签跑？
7. **发布路由**：是否现在补 `release.md` 操作页（覆盖 D2 的发布工程），还是等发布 issue 立项？
8. **审计写权限**：`--publish` 是否允许改 `docs/research/README.md`，还是只输出草稿由人合并？

---

## 8. 一手来源清单

访问日期均为 2026-11-30；发布日期含 `external:` 前缀，表示外部资料日期，不是本仓库历史。所有 URL 均在本次会话打开并核对过关键句；未打开的内容不列入。

| # | 来源 | 用于本页的主张 | 证据级别 | 日期 |
| --- | --- | --- | --- | --- |
| 1 | https://openai.com/index/harness-engineering/ | AGENTS.md 地图、docs system of record、linter/结构测试、GC、验证回路；无五分类 | `confirmed` | external: 2026-02-11 |
| 2 | https://martinfowler.com/articles/exploring-gen-ai/harness-engineering-memo.html | harness 三组归纳；OpenAI 文中 harness 只出现一次；验证讨论不足 | `confirmed` | external: 2026-02-17 |
| 3 | https://www.langchain.com/blog/the-anatomy-of-an-agent-harness | “Agent = Model + Harness”；组件清单；无五分类 | `confirmed` | external: 2026-03-10 |
| 4 | https://www.anthropic.com/engineering/harness-design-long-running-apps | planner/generator/evaluator；文件 handoff；reset vs compaction；硬阈值验收 | `confirmed` | external: 2026-03-24 |
| 5 | https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents | context budget、right altitude、JIT、compaction、notes、subagents；不用 harness | `confirmed` | external: 2025-09-29 |
| 6 | https://www.anthropic.com/engineering/writing-tools-for-agents | 少量任务工具、清晰描述、token 效率、可操作错误、真实 eval | `confirmed` | external: 2025-09-11 |
| 7 | https://code.claude.com/docs/en/best-practices | 指令 vs 确定性 harness；CLAUDE.md 短；路径规则；skills 渐进披露；给 check | `confirmed` | external: accessed 2026-11-30 |
| 8 | https://claude.com/blog/building-agents-with-the-claude-agent-sdk | Claude Code harness → Agent SDK；tools/context/verification 循环 | `confirmed` | external: 2025-09-29 |
| 9 | https://github.com/walkinglabs/learn-harness-engineering | 五子系统逐字定义；课程 L02 对应主题；audit-harness.sh；harness-creator；MIT | `confirmed` | external: 2026-08 |
| 10 | https://openai.com/index/introducing-codex/ | 沙箱；AGENTS.md 目录作用域；跑测试/linter；日志引用；不称 Codex 为 harness | `confirmed` | external: 2025-05-16（updated 2025-06-03） |
| 11 | https://eslint.org/docs/latest/use/core-concepts/ | 可配置 JS linter；规则；parser/processor 扩展；Hooks 规则需插件 | `confirmed` | external: accessed 2026-11-30 |
| 12 | https://realm.github.io/SwiftLint/ | Swift 风格/convention；200+ 规则；志愿者；MIT | `confirmed` | external: accessed 2026-11-30 |
| 13 | https://docs.semgrep.dev/supported-languages | Swift GA；JS/TS GA；Objective-C 不在支持表 | `confirmed` | external: accessed 2026-11-30 |
| 14 | https://clang-analyzer.llvm.org/ | C/C++/ObjC；deep bugs；scan-build/Xcode | `confirmed` | external: accessed 2026-11-30 |
| 15 | https://github.com/facebook/infer | Java/C/C++/ObjC；MIT；bug 类别未列 | `confirmed`（语言/license） | external: accessed 2026-11-30 |
| 16 | https://oclint.org/ | C/C++/ObjC；最新 21.10 | `confirmed` | external: 2021-10-26 |
| 17 | https://github.com/sverweij/dependency-cruiser | JS/TS/LiveScript/CoffeeScript 依赖规则；MIT | `confirmed` | external: accessed 2026-11-30 |
| 18 | https://docs.sonarsource.com/sonarqube-server/2026.3/quality-standards-administration/ai-code-assurance/quality-gates-for-ai-code | AI Code Assurance 标记 + qualified gate；80% 新覆盖、≤3% 新重复、无新 issue 等 | `confirmed` | external: accessed 2026-11-30 |
| 19 | https://www.exemplar.dev/blog/ai-coding-entropy | “Amplification Law” 是营销心智模型；无研究/日期/数据 | `confirmed`（性质） | external: accessed 2026-11-30 |

### 仓库内证据

- 路由与规则：[`AGENTS.md`](../../AGENTS.md)、[`docs/README.md`](../README.md)、[`docs/AGENTS.md`](../AGENTS.md)、[`docs/ownership-matrix.tsv`](../ownership-matrix.tsv)、[`docs/work-queue.md`](../work-queue.md)。
- 验证：[`tools/check-docs.py`](../../tools/check-docs.py)、[`tools/check-static.sh`](../../tools/check-static.sh)、[`tools/test-tools.sh`](../../tools/test-tools.sh)、[`tools/lib/xcode-test.sh`](../../tools/lib/xcode-test.sh)、[`docs/verification.md`](../verification.md)。
- 状态/冲突：[`docs/decisions.md`](../decisions.md)、[`docs/specs/README.md`](../specs/README.md)、[`docs/changes/README.md`](../changes/README.md)、[`docs/known-conflicts.md`](../known-conflicts.md)、[`tools/doc-facts.json`](../../tools/doc-facts.json)、[`docs/invariants.tsv`](../invariants.tsv)。
- 指令/模块：[`docs/skills-map.md`](../skills-map.md)、[`Duiyi/Features/AGENTS.md`](../../Duiyi/Features/AGENTS.md)、[`Duiyi/Services/AGENTS.md`](../../Duiyi/Services/AGENTS.md)、[`DuiyiTests/AGENTS.md`](../../DuiyiTests/AGENTS.md)、[`DuiyiUITests/AGENTS.md`](../../DuiyiUITests/AGENTS.md)。
- 架构：[`docs/02-architecture.md`](../02-architecture.md)；设备：[`docs/agents/device-testing.md`](../agents/device-testing.md)；证据策略：[`docs/evidence/README.md`](../evidence/README.md)。

### 附：本页的不作数声明

- 本页的评分、阈值、benefit/cost 顺序、skill 准入规则都是 `hypothesis`，不是已验证的方法论；需要在两个以上 commit 上重复审计后校准。
- 610 expanded 单测、12 pass + 1 skip、TTS 29 failures 均未运行，标 `unverified`；本页只确认静态声明数。
- 本页不把 `check-docs.py` 的 0 findings 当作“没有文档-代码冲突”；它只覆盖已登记探针，未登记陈述仍需 §5.2 的模型抽检。
- 本页不创建 issue、不指定 owner、不排期；候选 issue 只是标题，按 [`docs/work-queue.md`](../work-queue.md) 需另行立项。
