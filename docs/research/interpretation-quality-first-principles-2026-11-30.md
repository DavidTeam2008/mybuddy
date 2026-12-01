# 同传质量第一性原理复盘：剩余杠杆、根本点与方案（2026-11-30）

> Status: snapshot
> Class: durable
> Date: 2026-11-30
> Provenance: mybuddy@3614b71
> Question: 从第一性原理拆解同声传译全链路，当前还能提升质量的环节是哪些，根本点在哪里，方案应该按什么顺序做？
> Confidence: confirmed
> Evidence: portable

> 方法：6 个环节只读深读 + 87 条已做/已否/未做台账 + 12 份双视角对抗裁决 + 红队攻击根因假设 + 完整性批评。代码基线 `3614b71`；未改产品代码、未跑真机夹具。夹具数字来自本机 `.device-state/fixture-runs/`，只作方向性证据，不提交正文/音频。
>
> **结论先行**：本页推翻了「继续优化断句/翻译单元是当前最大语义杠杆」这一初始假设。R0/R1/range-aware 组装把早期的源码保存问题大多兑现成了护栏指标；当前剩余语义错误主要来自 ASR final 内部词错与 MT 引擎的习语/术语/上下文边界，而这两者在 iPhone 13 + D6/D9/D10/D14 下基本不可控。App 还能确定改善的是**测量与归因、输出诚实性、预览/结算连续性、TTS 与采集观测**；语义准确率的下一步只能靠有条件、需新决策的引擎侧实验。研究文档里「语义错误 ≤10%」的目标在当前约束下不可达；本页给出的是可证伪的路径，不是承诺。

---

## 0. 结论摘要

1. **已兑现的护栏**：R0/R1/range-aware 组装、final 权威、无损出站队列、stop/finalize、trusted locale、迟到 final 回填、稳定 preview、U+FFFD 完整性回退与抢占发布已落地。当前夹具的源码覆盖率约 99.4%、去重 WER 约 2.0%、重复前缀 final 为 0；这些是**内容保存护栏**，不是语义保真签收；2026-11-25 的 TED 25.1% 是 pre-R0 的单次真机单人独白基线，不能当作当前值。
2. **剩余语义错误的大头不在断句**：post-fix 84 行语义筛查（LLM、pre-row82-fix、hypothesis）中 24 个源缺陷行有 23 个归因 ASR、1 个归因 assembler（row 82，已修）。row 66 与 row 33 把完整行一次性送入 `TranslationSession` 仍分别译成「我正在努力休息」与「这看起来是个大人物」，直接证明「更多整行上下文」修不了 MT 的习语/解析错误。
3. **ASR 与 MT 是系统拥有者**：ASR 的同音替换/漏词/代词错位发生在 final 文本内部（`past→pastor`、`he's→you's`、`him→them`、`white men/days/life` 缺失），assembler 只能分组、不能补词；D9 冻结 fastResults、D10 冻结 contextualStrings。MT 没有 glossary/context 参数，`.highFidelity` 依赖 Apple Intelligence，iPhone 13 不支持，D6 又把 Apple Intelligence 限定在总结。两者共同决定了当前语义错误率的地板。
4. **App 仍能确定拿到的收益**：
   - **诚实性**：final 翻译失败目前不能把已结算记录标成失败，过期 preview 可能被显示、落库、导出为最终译文（row 48 类；corruption 分支已被 `TranslationFallback` 修到 0，但非 corruption 的 final 失败仍无可见状态，#105）。
   - **预览连续性**：第一次 ASR final 之后，`CaptionProjection` 丢弃所有后续 non-final 更新；采样的 13 分钟运行里分别有 394/709/810 条 post-final volatile ASR 事件、17/36/37 行受影响。用户看到的是提前「结算」的句子，后续修订不可见。
   - **TTS/展示**：TTS 队列硬上限与 oldest eviction 不一致（#109）、`prefersAssistiveTechnologySettings` 缺失（#111）、默认 voice 不主动选 premium、没有 TTS 事件诊断。
   - **采集观测**：无 RMS/peak/clipping/SNR、无 selected data source、无 conversion failure 计数；`.record + [.duckOthers]` 是 SDK 文档不允许的组合（虽然当前不抛错）。
5. **根点不是某一个新算法**：当前构建上**不存在一个可确定改善最终语义的单一代码接缝**。根点是「App 自己的确定性语义杠杆已基本用尽，剩余质量由系统引擎拥有；而团队缺少现场可归因的测量来决定下一步」。因此最高收益的顺序是：先测量/归因，再修确定性的诚实性缺陷，最后只做有证据支持、需新决策的引擎侧实验。
6. **方案**：Wave 0 只读仪表 + held-out/zh→en 语料；Wave 1 四臂语义归因实验（fixture / real-mic / oracle-unit / oracle-word）；Wave 2 provenance/correctness（并入 #105）；Wave 3 rowClosed 展示/预览（并入 #98/#105，不做 speak-on-close）；Wave 4 条件实验（pause-memory 端点、采集模式、用户术语表/alternatives、DictationTranscriber、F1、设备分层 MT）。Wave 2/3 是产品行为变更，必须立 issue/change/spec，并 gate 在 Wave 1 的口径建立之后。

---

## 1. 质量模型与读数口径

同传质量不是单一指标，至少拆成五个维度：

| 维度 | 用户感受 | 当前可测性 |
| --- | --- | --- |
| 语义保真 | 意思有没有被译对、有没有反转/漏译 | 只有 en→zh 单次语义筛查；无 held-out/zh→en/现场语料 |
| 完整与连续 | 有没有丢句、断句、重复、字幕跳变 | 机械覆盖/WER/重复 final 可测；有害断句缺 close-reason 与音频对齐 |
| 及时 | 从最后有声帧到可读译文/朗读的延迟 | 目前只有 job submit→apply；不是用户可感知的端到端 p95 |
| 诚实与稳定 | 失败时是否明说、是否把 preview 冒充 final | provenance/失败状态未建模；#105 未完成 |
| 认知负荷 | 断句、朗读、字号、滚动是否易读 | 无用户研究；TTS 半句伤害未测 |

两个口径必须分开：

- **护栏指标**：source coverage、WER、重复 final、空译、U+FFFD。它们回答「内容有没有丢」，不回答「意思有没有对」。
- **语义指标**：按固定评分单元（TED cue / 源 token / 每 100 词）统计 critical+major 语义错误行。行级百分比会随行数变化（pre-R0 175 行 vs post-R0 85 行），不能跨行数直接相减。

现有 25.1% 是 2026-11-25 一次真机、单人、TED 独白、pre-R0 的回归基线；post-fix 84 行筛查是 LLM、pre-row82-fix、local-only 的方向性证据。两者都不是当前 HEAD 的语义测量。Wave 0/1 必须先补这一课。

---

## 2. 全链路九阶段矩阵

| # | 阶段 | 当前机制/事实 | 已确认损失 | 可控性 | 剩余杠杆 | 裁决 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 采集 | `AudioEngineCapturer` 1024 帧 tap；`BufferConverter` 转 analyzer format；`.record/.measurement`；内置底部数据源 | 真机 2026-11-25 会话 vs fixture 差 0.3–0.6pp（在 A/A WER 波动内）；远场/桌面姿态未测；无电平/裁剪/路由/数据源遥测 | 中 | 有界真机基线 + 采集健康遥测；模式/数据源条件 A/B | 并入 #103 做有界基线；不改默认 |
| 2 | 端点 | 1.1 s `silenceCommitMilliseconds` 是「距最后一条被接受的 ASR 结果」；`SpeechDetector.results` 文档为空；range gap 0.75 s；finalize 350 ms | timer 在有声处触发很常见（一个 run 的 77 次 ID 转换中 66 次由 silence timer 关闭）；gap 分支当前几乎不决定 ID（0/77 落在 0.75–1.1 s 窗口） | 中 | close-reason 仪表；先做 1100 vs 2500 ms 一行 A/B；只有证据显示有害断句才做 pause-memory | 条件实验，不直接上 VAD |
| 3 | ASR | `SpeechTranscriber` + fastResults；无 contextualStrings；未请求 alternatives；confidence 只诊断 | final 内部词错（`past→pastor`、`he's→you's`、`him→them`、名字、漏词）；post-fix 24 个源缺陷行中 23 个归因 ASR | 低 | 用户术语表归一；final-only alternatives 选词；DictationTranscriber + 自定义 LM spike | 先测量；有条件实验 |
| 4 | 组装/断句 | range-aware；gap 0.75 s；silence 1.1 s；cap 12 s/120 字；标点不决定行 | post-fix 仅约 1/84 行归因 assembler（row 82，已修）；pre-R0 的 34.1% FRAG/12 个有害断句已过时 | 中 | 逐步做 close-reason + held-out/zh→en 边界复核；L2 保留为 provisional；rowClosed 只做展示/预览 | 维持现状；不做全局 continuation 重写 |
| 5 | 翻译单元/触发 | `TranslationTrigger` 对逗号/省略号也 sendNow；final 完全旁路；整行送 MT | preview sendNow 只占 submit 的约 1–2%；final 文本不受 trigger 影响；45–46% 行有 2–4 次 final submit，但这是 ASR 修订，不是重复翻译 job | 高 | 只做 trailing dot-run 的谓词/文档澄清；rowClosed 恢复预览连续性 | 拒绝 L4 作为语义杠杆 |
| 6 | MT 引擎 | `TranslationSession` `.lowLatency`；无 glossary/context；`.highFidelity` 需 Apple Intelligence | 旧基线 IDIOM 25.0% + TERM 15.9% + REF 9.1% + MOOD 4.5% + NAME 2.3% + FLUENCY 2.3%；row 66/33 整行仍错 | 低 | 设备分层 `.highFidelity`/FM 后编辑（需 D6）；zh→en 语义语料 | 接受为天花板；iPhone 13 不承诺修复 |
| 7 | 输出验证/provenance | `TextIntegrity` 只查 U+FFFD/control/surrogate；`TranslationFallback` 同文重试 + 拆句；final 失败只移除队列 job | final 失败不能标记已结算记录；过期 preview 可被落库/导出（row 48 类）；format/bidi 字符可通过；无 target-language/echo/长度硬门 | 高 | per-utterance provenance；never-legitimate 硬门；counter-only 软不变量；`minimalIdentifier` 比较 | 并入 #105；先计数器后硬门 |
| 8 | 展示/TTS | 只读 final；380 ms settle；1.28×；默认 voice（enhanced 可用但不主动选 premium）；无 TTS 诊断 | 第一次 final 后 394/709/810 条 non-final ASR 更新被投影丢弃；TTS 队列可超上限（#109）；assistive 缺失（#111）；无 TTS 半句/队列事件 | 高 | rowClosed 展示/预览；#109/#111；premium voice 实验；段落分组；TTS 事件 | UX 杠杆，非语义 |
| 9 | 反馈/测量 | 每任务 DEBUG 诊断 ring（4096）；无 held-out/zh→en/现场/用户研究；无 last-voiced p95 | 语义排序无法被证据裁决；fixture 绕过 mic/房间/路由；ring 会丢事件 | 高 | Wave 0/1 的核心 | enabling/high |

---

## 3. 当前构建的真实损失（可复算证据）

### 3.1 语义：ASR 与 MT 是主要残留

- 旧 TED 对照的 44 条实质语义错误分类为 FRAG 34.1%、IDIOM 25.0%、TERM 15.9%、REF 9.1%、MOOD 4.5%、OMIT 4.5%、MOJI 2.3%、NAME 2.3%、FLUENCY 2.3%（见 [simultaneous-translation-quality.md](simultaneous-translation-quality.md) §1.4）。这是 pre-R0 基线。
- post-fix 84 行筛查（[fixture-semantic-review-2026-11-28.md](fixture-semantic-review-2026-11-28.md)）把 24 个源缺陷行归为 23 ASR + 1 assembler；3 个 translation critical 为 rows 33/66/67，14 个 major 多在翻译层。该筛查是 LLM、pre-row82-fix、hypothesis，不是人工签收。
- 两个直接反例：
  - row 66：`I still have ropes. I'm working to break. My goal is fewer over time.` 整行送入 MT，仍把 `break` 译成「休息」。
  - row 33：`... It seems a big one.` 整行送入 MT，仍把 `a big one` 译成「一个大人物」。
- ASR 侧的 `past→pastor`、`he's→you's`、`him→them`、`Cameron Rushell`、`Design thinkinging`、`white men/days/life` 缺失都在 final 文本内部；assembler 不能补词，MT 只能照译。D9/D10 已分别冻结了 fastResults 与 contextualStrings 两条便宜路径。

### 3.2 结算/延迟：p95 口径掩盖了真实等待

- 多个 13 分钟 full run 中，45.0–46.2% 的行收到 2–4 次 final submit；每一次都是单调增长的前缀，属于 ASR 修订，不是重复翻译 job。
- 同一行相邻 final submit 的间隔为 3.2–3.9 s（不同 run 口径略有差异）；行 final span 的 p90 约 9–10 s、p95 约 10–11 s、最长 12.8–14.0 s。
- final 翻译从 job submit 到 apply 的 p95 只有 94–106 ms。也就是说，冻结口径的 final p95 之所以看起来达标，是因为它从 job submit 起算，而不是从最后有声帧/最后 ASR final 起算。用户可感知的端到端 p95 尚未测量。

### 3.3 预览连续性：第一次 final 后用户看不到后续修订

`CaptionProjection.ingest` 对已 final 的记录直接拒绝后续 non-final 更新；采样的运行中，第一次 final 之后仍有 394/709/810 条 non-final ASR 事件、影响 17/36/37 行。表现是：当前句一旦出了第一个 final，后续 volatile 修订不再上屏，直到该行最终关闭/翻译。这不是语义错误，但会制造「字幕提前定格、后面改口看不到」的体验。

### 3.4 诚实性：失败可以伪装成成功

- `failTranslation` 只调用 `TranslationPipeline.fail`，移除未 drain 的 job；记录在 ASR final 时已被标成 settled 并持久化，`CaptionProjection.applyTranslation` 保留 preview 文本，`TranscriptExportService` 直接打印 `translatedText`，无 provenance。
- corruption 分支已被 `TranslationFallback` 修到 0 永久失败（`corruption-fallback-full-3`）；但非 corruption 的 final 失败仍可能留下 stale preview，且 Release 没有可见失败状态（#105）。
- 硬不变量方面，`TextIntegrity` 只覆盖 U+FFFD/control/surrogate；format/bidi 字符、target language、source echo、空/标点-only、长度带都没有检查。校准数据（85 行）显示 85/85 有 CJK、0 echo、en→zh compact ratio 0.241–0.636、3/85 含数字、6/85 含 Latin token（多为合法人名/品牌）、否定 cue 失配 13/85（多数是「不同/不相信」这类误报）。因此否定/数字/长度不能做硬门，只能计数。

### 3.5 采集：近场不主导，远场未测

- 2026-11-25 的 TED 会话是真实 iPhone 导出（fixture 注入 2026-11-27 才落地），99.12% coverage / 2.70% dedup WER；当前 fixture 最好约 99.4% / 2.0%。差 0.3–0.6pp，在同配置 WER 2.08–2.83% 的波动内，hypothesis：近场单声源下采集不主导。
- 远场/桌面姿态、噪声、路由、数据源、电平/裁剪都没有测量。`.record + [.duckOthers]` 是 SDK 头文件不允许的组合（DuckOthers 只允许 Ambient/PlayAndRecord/Playback/MultiRoute-default），当前 iPhone 13 上不抛错，属于潜在配置卫生问题，不是质量 A/B。

---

## 4. 已有工作与边界：不要重复造轮子

已实现且不应重新提案的内容（详见 [decisions.md](../decisions.md)、[02-architecture.md](../02-architecture.md) 与各 research 页）：

- R0：标点不决定 `Utterance.id`；R1：silence 关闭 final-only 行；range-aware 组装与 late-final 按 range 修订；max cap。
- final 文本处处权威；无损有序 outbound 队列；`stop()` 先 finalize 再 drain；trusted locale；迟到 final 回填；稳定 preview；U+FFFD 完整性回退；D12 抢占发布 confident incumbent。
- 不应再提：单槽 outbound、shorter-final 丢弃、跨 ID 合并、`continuesFrom/groupID`、投影层 NLTokenizer/NLTagger 重切、按 confidence 丢 final、关闭 fastResults、把 contextualStrings 当 SpeechTranscriber 修复、第三个 transcriber、用 LLM/模板补 ASR 缺词、未证据的 closed-range late volatile 放宽、把 fixture 机械分当语义签收。

与现有 issue 的关系：

- #94–#106 已覆盖 Wave 1 真机验收、finalize/drain、trusted locale、无损队列、preview、迟到回填、range-aware 复测、诊断回放、TED 回放、ASR A/B、混读/短句、失败可见状态。
- #108–#114 是 D6 digest 回退、TTS 队列、手动默认文档、assistive、auto-start、能力门禁、删除导出快照等冲突/文档项；它们不是本页的语义根因，但 #109/#111 应并入 Wave 3 的 TTS 卫生项。
- 本页新增的是：close-reason/endpoint/settle/trigger/capture 只读仪表、oracle-unit/oracle-word 语义归因臂、provenance 的最小状态、rowClosed 展示/预览，以及有条件的 pause-memory/采集/ASR 实验。它们必须按 [work-queue.md](../work-queue.md) 先立 issue；Wave 2/3 是产品变更，不能以「只是测量」名义混过去。

---

## 5. 剩余杠杆与裁决

| 杠杆 | 阶段 | 证据 | 语义收益 | 成本/风险 | 裁决 |
| --- | --- | --- | --- | --- | --- |
| L1 pause-memory 端点 | 端点 | timer 是 result-idle；66/77 转换由 silence 关闭；fixture 上多数边界有真实停顿 | 低/未测 | 中/中；连续噪声、吸收停顿、quiet talker | 条件实验：先 1100 vs 2500 ms 一行 A/B；只做 pause-memory，不做瞬时 VAD；不碰 ID |
| L2 sentence continuation | 组装 | pre-R0 的 12 个有害断句已多为一行的 post-R0 现状；0/77 是 gap 分支而非 silence 分支 | 低（当前基线） | 中/中；误 merge、说话人混淆 | provisional：先 close-reason + held-out/zh→en 边界复核，再决定是否重定向到 silence 边界 |
| L3 rowClosed 展示/预览 | 结算/展示 | 第一次 final 后 394/709/810 条 non-final 更新被丢弃；final 语义文本不变 | 无语义；预览连续性/诚实性 | 中/中；产品状态、迁移、D12 冲突 | 实验：display-only；不做 speak-on-close；不改 preemption 发布；并入 #98/#105 |
| L4 preview terminator | 触发 | final 完全旁路；preview sendNow 只占 1–2% submit | 0（final） | 低/低 | 拒绝作为语义杠杆；只修 trailing dot-run 谓词/文档 |
| L5 provenance + 不变量 | 输出验证 | row 48 类 stale preview；非 corruption final 失败无状态；硬门校准误杀风险高 | 0–0.6pp（MOJI/empty 已基本兑现） | 中/中；迁移、误杀、#105 重叠 | 并入 #105：先 counters，只保留 never-legitimate 硬门；`minimalIdentifier`；不 persist-only |
| L6 采集基线 | 采集 | 真机 vs fixture 差 0.3–0.6pp；远场未测；无遥测 | 未知 | 中/低；房间/姿态/功率 | 有界 #103 基线 + 遥测；不改默认；mode/data source 只做条件 A/B |
| ASR 用户术语表 | ASR | 唯一 Apple 支持的词表路径（后置、同 ID、不补词） | 中（名字/术语子集） | 中/中；误替换、产品/隐私决策 | 条件实验：opt-in、精确最长匹配、held-out 误替换率；排在 DictationTranscriber 前 |
| ASR final-only alternatives | ASR | 正确候选可能含专名；无选词器 | 低–中 | 中/高；候选不含正确名、资源/延迟 | 条件实验：只对有术语表的 locale，确定性选词，不改 volatile/fast |
| DictationTranscriber + 自定义 LM | ASR | 唯一 Apple 支持的词汇/口音/远场提示路径 | 未知，可能高 | 高/高；换引擎、资源、隐私 | later spike：只在 Wave 1 显示 ASR 为主根因且新决策后做；Release 不启用 |
| MT `.highFidelity`/FM | MT | 需 Apple Intelligence；iPhone 13 不支持；D6 限定 | 未知（设备分层） | 高/高；决策、延迟、无质量承诺 | 单独 track：D6 决策 + 支持设备 A/B；不作为 iPhone 13 路径 |
| TTS/展示 | 展示 | #109/#111；默认 voice 不主动选 premium；无 TTS 事件 | 无语义 | 低/低 | Wave 3：队列/assistive 修复；premium voice 实验；段落分组 |
| 测量 | 反馈 | 25.1% 单次 pre-R0；无 held-out/zh→en/现场；无 last-voiced p95 | enabling | 低–中 | Wave 0/1 的核心；先做 current-build 重评分与四臂归因 |

---

## 6. 根本点：证据支持什么、不支持什么

### 6.1 根因层级（按证据强度，不按愿望）

1. **ASR final 内部词错**（confidence high）。23/24 个源缺陷行归因 ASR；assembler 不能恢复 final 中不存在的词；MT 会把错词照译或放大。D9/D10 关闭了便宜的配置路径；仍可做的是 opt-in 术语表、final-only alternatives、DictationTranscriber spike。
2. **MT 引擎的习语/术语/上下文边界**（confidence high）。旧基线 IDIOM+TERM=40.9%，加上 REF/MOOD/NAME/FLUENCY 后更大；row 66/33 整行仍错，说明「更多行上下文」不是解。`TranslationSession` 没有 glossary/context；`.highFidelity`/FM 在 iPhone 13 不可用且受 D6 限制。
3. **测量与归因缺口**（confidence high）。唯一语义基线是单次 pre-R0 真机独白；没有 held-out、zh→en、现场/噪声、last-voiced p95、用户研究。没有这些，无法排序 ASR/MT/采集/单元，投资会默认流向已兑现的结构性工作。
4. **诚实性与展示连续性**（confidence confirmed）。provenance、preview 连续性、TTS 队列/assistive 是可确定的 App 侧缺陷，但不是语义准确率；它们决定用户是否被误导、字幕是否连续。
5. **采集**（confidence low）。近场单声源证据不支持采集主导；远场/桌面姿态是未测变量，可能把现场拉回 fixture 水平，也可能更高。
6. **残余翻译单元/断句**（confidence medium）。当前 post-fix 仅约 1/84 行归因 assembler；pre-R0 的 34.1% FRAG 已过时。L2 的目标群应从 gap 分支重定向到 silence 分支，并先在 held-out/zh→en 上复核。

### 6.2 为什么下调「断句是主根因」

- 初始假设来自 2026-11-25 的 pre-R0 TED 对照：34.1% 的语义错误是 FRAG，12 个有害断句。该基线早于 R0（标点不再决定行）与 range-aware 组装。
- post-R0 的 84 行筛查中，引用的有害断句对（rows 8/10/66/83）已多为一行；row 66 拿到整行仍错，row 33 也是。
- 对 `row82-fix-full-1` 的 77 次 ID 转换只读 census：0 次落在「gap > 0.75 s 且 result 间隔 ≤ 1.1 s」的窗口；66 次由 silence timer 关闭，7 次是连续 range + ≤1.1 s，4 次 gap > 0.75 s 但 result 间隔 > 1.1 s 由 silence 先关。gap 分支当前几乎不决定 ID，继续重写它没有目标群。
- 这不是说断句永远不重要，而是说：**在当前构建上，它不是剩余语义错误的最大来源**；它更适合作为展示/预览连续性问题（L3），而不是语义杠杆。

### 6.3 诚实的天花板

- 旧基线 44 条语义错误中，FRAG 15 条（34.1%）、IDIOM+TERM 18 条（40.9%）、其余 REF/MOOD/OMIT/MOJI/NAME/FLUENCY 11 条。即使把所有 FRAG 都消除，算术上限也只是把 25.1% 降到约 16.6%（hypothesis，且 FRAG 里还有 MT 解析与 ASR 漏词，现实收益更低）。
- 即使 ASR 也理想修复，IDIOM/TERM/REF/MOOD 等 MT 侧份额仍在；地板约 15%（算术估计，hypothesis）。
- 因此研究文档里的「语义错误 ≤10%」在 iPhone 13 + D6/D9/D10/D14 下不可达；可承诺的是「不把错误藏起来、可测量、可归因、在支持的设备上探索更强 MT」。任何更大的语义跃迁都需要改决策（D6/D9/D10/D14）或换设备能力。

### 6.4 一句话根点

**当前不存在一个可确定改善最终语义的单一代码接缝；App 的确定性语义杠杆已基本用尽，剩余质量由 ASR/MT 系统引擎拥有。下一步的最高杠杆是：用现场可归因的测量决定是否值得改引擎路径，同时修掉 App 自己能确定的诚实性/连续性问题；不要再用「更多上下文」的名义堆单元契约。**

---

## 7. 方案

> 顺序按 benefit/cost：先做便宜且能改变决策的测量；再做已确认的正确性修复；产品行为变更必须 gate 在测量口径建立之后，并按 [work-queue.md](../work-queue.md) 立 issue。Wave 2/3 不是「只是测量」，会引入新状态/字段，必须走 change/spec。

### Wave 0 — 只读仪表与语料（无行为变更）

目标：把「行为什么关闭、final 为什么重复、trigger 为什么发送、采集电平如何、失败是否可见」变成可计数事实；补齐 held-out 与 zh→en 语料；不改 Release 行为。

具体：

- `UtteranceAssembler` 在所有 close 点发 DEBUG-only `speech.rowClose`（reason: gap/silence/cap/language/nameSwap/preemption/stop；gapSeconds；rangeContiguous；utteranceID；不含正文）。先对现有 `asr.drop`/`speech.preemption`/`speech.start` 做一次 census，避免重复造事件；新事件挂到 #102 或子 issue。
- `BilingualSpeechEngine.finalizeFromSilence` 发 `speech.endpoint`（resultIdleMs、hasOpenRange、hasVolatile、timerAction）；为 L1 的 pause-memory 提供基线。若 Wave 0 需要「有声」代理，用 allocation-free 的 RMS/peak 聚合移出音频线程，或先用 range 连续性/ASR final 代理，并预注册阈值。
- `TranslationPipeline`/`TranslationJobPump` 发 `translation.settle`（per-utterance final submits、finalApplied、lastFinalFailedWithoutApply），与 #105 的 provenance 对齐，不另起状态机。
- `TranslationTrigger` 发 `translation.trigger`（action、endClass、estimatedWords）；`.drop` 分支也要记录，保证 sendNow/debounce/drop 全可见。
- `AudioEngineCapturer`/`DebugMicABRun` 发聚合 `audio.capture`（RMS dBFS p10/p50/p90、peak、clipping%、copy nil、convert throw、route、selected data source、sample rate）；在音频线程外聚合，仅 DEBUG。
- 语料：保留 13 分钟 TED 作校准；新增不同讲者/口音的 en→zh held-out；**zh→en 语义夹具必须与 Wave 1 同期立项**，否则本页所有语义结论只能 scope 到 en→zh，不能用于 v1 中↔英发布签收。zh→en 还要覆盖中文 ASR 的 purity/幻觉/标点/数字格式，不能只复用 en→zh rubric。
- current-build 重评分：在 HEAD（post-row82、post-TranslationFallback、D12）跑一次完整夹具，固定评分单元（TED cue / 源 token / 每 100 词）与行级双口径；记录 run ID/build/date/限制。不要用 row82-fix-full-1（2 permanent failures/2 rejected corruptions）或 pre-row82 的 84 行筛查当 current 基线。
- 采集卫生：把 `.record + [.duckOthers]` 从两个 `.record` 分支移除，作为独立配置修复；不要把这件事和采集模式 A/B 绑在一起。

验收：诊断单测断言新字段且无正文/音频；Release 不编译新事件；在同一夹具上重放，100% 行关闭可归因；A/A 同构建两次，WER/coverage 在既有容差内；current-build 语义评分与 zh→en 语料状态记录在案。

### Wave 1 — 四臂语义归因实验（不改产品）

目标：回答「当前语义损失中，采集/ASR、单元、MT 各占多少」，替换 25.1% 的单次 pre-R0 基线。

四臂（同一 build、iPhone 13、同一 13 分钟 TED 段、固定音量/距离/房间、n≥3 交错；如要做 1–2pp 结论则 n≥5）：

- **A：fixture 注入 + 生产行**。已有 #103 覆盖。
- **B：0.5–1 m 桌面姿态真机麦克风 + 生产行**。仅作一次有界研究基线，记录 fixture-injection §4.2/§5 的例外；不作为永久回归门。
- **C：用 B 的 ASR final 词序列重排为 oracle 句/段行，再经同一 `TranslationSession` 翻译**。只改单元，不改词；测单元契约上限。
- **D：用 TED ground-truth 词序列，经同一 `.lowLatency` 配置翻译**。去掉 ASR/assembler，只测 MT 天花板；最好做成 2×2（ASR 词 × 单元）设计。

评分：预注册 rubric（severity critical/major/minor；category FRAG/IDIOM/TERM/REF/MOOD/OMIT/MOJI/NAME/FLUENCY；attribution ASR/MT/assembler）；固定单元；LLM 初筛 + 人工抽检 critical/major；评分者间一致性；盲评。指标：固定单元语义错误率、WER/coverage、last-ASR-final 与 last-voiced p95、TTS/预览事件、采集协变量。

决策规则（预注册）：

- 若 D 仍有约 15–20% major/critical，MT 天花板确认；不要再把单元契约当主杠杆。
- 若 C−B < 5pp 且 assembler-attributable < 1/3 行，停止单元契约投入。
- 若 B−A 在 coverage/exact 上 ≥2pp 差或 WER ≥2pp 差（2/3 配对同向，且电平正常/无裁剪），采集/ASR 优先，启动 Wave 4b。
- 若 C−B ≥5pp，单元连续性/rowClosed 进入产品决策（仍需 latency/UX 评估）。
- 3 对只能筛查大效应（sign test 全同向 p=0.25）；不要把「未检测到」写成「证明无差异」。

验收：报告 A/B/C/D 的配对差、按 category/severity 的语义错误率、WER、p95、A/A 噪声；结论按「检测到/未检测到大效应」表述；不改产品默认。

### Wave 2 — provenance/correctness 收口（并入 #105）

目标：final 翻译失败不再以过期 preview 冒充最终译文；只做诚实性与数据完整性，不声称语义提升。这是产品行为变更，必须走 #105 的 change/spec。

具体：

- per-utterance translation state：`none | preview | finalPending | finalApplied | finalFailed`，key 仍为 `Utterance.id`（D8 不变）；进入 `CaptionProjection.Record/CaptionLine`、`TranscriptEntry`、`TranscriptEntity`。legacy 非空译文默认 `unknown`/按 `isFinal` 推导，不要一律 `finalApplied`（row 48 曾是 stale preview）。
- `TranslationPipeline.fail` 只在 `job.isFinal` 且该 job 是该 utterance 最新 final 时标记 `finalFailed`；preview 失败不标记；后续 final revision 可恢复 `finalApplied`。保留 preview 文本 + 状态，不做 persist-only-finalApplied。
- 硬门只保留 never-legitimate：现有 `TextIntegrity`、bidi/BOM、source 含字母时的 punctuation-only、空/空白；ZWJ/ZWSP 只 strip 不 reject。target-language 用 `Locale.Language.minimalIdentifier`（`zh` vs `zh-Hans`；nil=unknown），不要用 `AppLanguage.rawValue/localeIdentifier`。zero-script/echo/长度/否定/数字只做 DEBUG 计数，不做硬门（85 行校准中否定误报 13/85，数字只有 3/85）。
- source integrity：ASR/source 文本也做 U+FFFD/control/format 检查；坏源文不落库/导出。
- SwiftData 迁移：先设计 schemaVersion/migration，旧 store 打开与恢复必须验证；D5 数据不丢是硬边界。
- TTS 仍只读 final；可见失败状态与 #105 统一，不另起并行状态机。

验收：final 失败时不再把 preview 标为 final；不丢正确 preview 文本；export/history 显示 provenance；误杀 corpus（Cameron Rushell、2024、emoji ZWJ、OpenAI GPT-5）不被 hard gate 误杀；targetLanguage 单测覆盖 `zh`/`zh-Hans`；endTask/background/kill 不丢行；D8 identity verifier 全绿。

### Wave 3 — rowClosed 展示/预览（并入 #98/#105）

目标：恢复 row 未关闭时的预览连续性，并让「已结算」与「行已关闭」分离；不改变 final 源文本，不做 speak-on-close。产品行为变更，必须立 issue/spec。

具体：

- `Utterance.isFinal` 保持 F0（ASR phrase finality），新增 `isRowClosed`（默认 nil 时按 `isFinal` 兼容旧 fixture）。只有 `UtteranceAssembler` 在所有 close 点设置；每个 close 路径恰好发一次，包括 final-only silence、cap、language/nameSwap、confident preemption、stop；非 confident preemption 不得因此发布 incumbent（D12 不变，close-without-final 或 display-only）。
- `publish` 的去重签名要纳入 rowClosed 或豁免 rowClosed 事件，避免 same-text close 被吞；但不要因此增加重复 final submit。
- `TranslationSubmission/TranslationJob` 增 `settles`（默认 = isFinal），仅供 `CaptionProjection` 与 TTS 决策；`CaptionProjection` 在 row open 时接受 non-final 更新，rowClosed 后丢弃；`phase=streaming` 直到 rowClosed。持久化不 gate on rowClosed（D5/后台 flush 安全）。
- v1 不做 speak-on-close；TTS 仍读 final。若未来要评估，另开 issue，先测用户可接受延迟与 p95。
- 交互：#95/#97/#99/#100/#106 的 finalize/drain、出站队列、迟到回填、range-aware、混读都要加 rowClosed 用例；不要静默翻转现有 F0 测试。
- TTS/展示卫生：修 #109 队列上限/oldest eviction 与 #111 assistive 设置；枚举 `AVSpeechSynthesisVoice.speechVoices()`，在默认/增强/优质中选最高可用（不新增用户音色设置）；补 TTS 事件；段落分组只做 view-only。

验收：close event 每个路径恰好一次；final-only 行在 stop 前也进 transcript/export；same-text close 不被 publish 吞；同 fixture A/B 中 per-ID final 源文本 byte-identical；预览可见性提升但 translation p95 回退 ≤500ms、outbound 不积压；不新增 data loss；D8 verifier 与全量单测绿。

### Wave 4 — 条件实验（只有 Wave 0/1 显示目标时启动）

- **4a pause-memory 端点**（仅当真机 close-reason/harmful-boundary 显示 timer 在有声处关闭行）：先跑 `silenceCommitMilliseconds` 1100 vs 2500 ms 一行 A/B；两者都不改默认。若需要 VAD，只做 pause-memory（自上次 result 以来检测到 ≥H 的声学停顿才允许 `silenceTimedOut`），不做瞬时 veto；只选择何时调用既有 `assembler.silenceTimedOut()`，绝不创建/合并 ID。连续噪声/音乐必须有 hard cap（2.5–3 s）并测永不关闭/误 merge。
- **4b 采集模式/数据源**（仅当 B−A ≥2pp）：`.default` vs `.measurement` 5 对/臂；必要时 `.videoRecording` 仅诊断；数据源 bottom vs front/back 先探针。并入 #103 的子 issue，不改默认；guardrail 包含 voice-out/echo/TTS 路由。
- **4c ASR 术语表/alternatives**：opt-in、后 assembler、同 ID、精确最长整词/短语匹配、不插入删除、不改数字否定；≤100 条、无正则、不自动学习；held-out 测误替换率。alternatives 只对 final、只对有术语表的 locale，候选必须含 canonical/alias 且匹配 span 外前后缀逐字相等、token 数不变；volatile 永远 alternatives[0]。都需要产品/隐私/存储决策；排在 DictationTranscriber 前。
- **4d DictationTranscriber + 自定义 LM**：只在 Wave 1 显示 ASR 是最大可动根因且新决策后做 DEBUG spike；顺序换引擎、不并发第三 transcriber、Release 不启用；评估资源/延迟/隐私/App Store 合规。
- **4e F1/speak-on-close**：只有 C−B ≥5pp 且产品接受「更晚 final 换更完整句子」才另开 ticket；先测 last-voiced p95 与用户接受度。v1 不做。
- **4f 设备分层 MT**：`.highFidelity`/FM 后编辑只在 Apple Intelligence 设备上评估，需 D6 决策；iPhone 13 保持 `.lowLatency` 回退；不承诺质量，先做设备 A/B。
- **4g 端点/首词延迟实验**（仅在 Wave 1 显示首词丢失或 final 延迟尾重时）：`modelRetention`（`.whileInUse`/`.lingering`）、`SpeechAnalyzer.Options.priority(.userInitiated)`、`SpeechDetector` sensitivity 的 A/B；它们不改变语义，只影响冷启动/首词/延迟尾；不改默认。

每个实验独立 flag、独立验收、独立回滚；Release 默认不变。

### 不建议做

- 不要继续重写 gap-branch continuation / 全局 sentence-row 契约；当前目标群在 silence 分支，且 post-fix assembler 归因只有约 1/84。
- 不要用瞬时能量 VAD 直接决定 `Utterance.id` 或 veto 1.1 s timer；ID 只能由 assembler 决定（D8）。
- 不要把 comma preview 当语义杠杆翻转（PR #82 已明确保留）；只修 trailing dot-run 的谓词/文档。
- 不要用 zero-script/echo/长度/否定/数字做硬门；这些在 85 行校准里误杀合法名称/数字。
- 不要用 `persist-only-finalApplied` 或 rowClosed gate 持久化/导出/TTS；D5 数据不丢。
- 不要把 highFidelity/FM/DictationTranscriber 当作 iPhone 13 的默认路径；不要用 fixture 机械指标签收语义质量。
- 不要在没有 current-build 语义基线、没有 zh→en 语料、没有 held-out 的情况下宣布「质量提升 n%」。

---

## 8. 指标与实验设计

| 指标 | 定义 | 目标/用途 | 来源 |
| --- | --- | --- | --- |
| `semantic_error_rate` | 固定评分单元（TED cue / 源 token / 每 100 词）的 critical+major 错误；同时报行级 | 先建 current-build 基线；不沿用 25.1% 当前值；±2pp 非劣需 CI 支持 | Wave 0/1 blinded review |
| `assembler_attributable_rows` | 每 100 行中「recognized but dropped / wrong ID merge / lost clause」归因 assembler 的行 | 0；任何 >0 定位到具体 close path | semantic review + rowClose |
| `harmful_boundary_rate` | 每 100 行中有害 split+merge；split=同句被切成两行，merge=两句合并且译文受损 | 不高于基线；L1 只有 >1% 才启动 | boundary review + 音频/range 代理 |
| `source_coverage` | ground-truth token 存在性 (N−D)/N | ≥99%（v1 冻结口径），held-out 不低基线 1pp | `tools/fixture-score.py` |
| `dedup_WER` | 去重复前缀 final 后的 WER | 夹具容差内；不劣基线 1pp | `score.json` |
| `duplicate_prefix_finals` | 同一 final 前缀被存成独立行的对数 | 0 | transcript + diagnostics |
| `final_p95_from_last_voiced` | 最后有声帧/最后 ASR final → final 译文 applied 的 p95；不得从 job submit 起算 | ≤3 s（v1 口径）；Wave 3 preview 改动回退 ≤500ms | 新增 endpoint/settle 事件 |
| `multi_final_asr_revisions` | 收到 >1 次 final submit 的 settled 行占比；注明这是 ASR 修订，不是重复 job | 只作观测；不要设 ≤5% 目标，不要抑制合法修订 | translation.settle |
| `capture_health` | RMS dBFS p10/p50/p90、peak、clipping%、copy nil、convert throw、route/selected source/sample rate | clipping >0.1% 判 run 无效；copy/convert 失败=0；电平落在语音区间 | audio.capture（DEBUG） |
| `close_reason_census` | gap/silence/cap/language/nameSwap/preemption/stop 的分布 | 100% 可归因；含 close-without-final/reset/restart/failure | speech.rowClose |
| `A_A_noise` | 同 build、同配置两次 run 的 WER/coverage/语义差 | 每个 A/B 必报；不要跨 build/config 混用 | 同构建 A/A |
| `preview_visibility` | 第一次 final 后仍可上屏的 non-final 更新占比/数量 | rowClosed 后应恢复；不增加队列/CPU 回退 | CaptionProjection + ASR 事件 |
| `tts_events` | 队列深度、dropped、voiceQuality、rate、endsWithTerminator、finished/cancelled | 补齐 #109/#111 与半句伤害 | 新增 TTS 事件 |

实验设计要点：

- 固定单元、固定评分协议、盲评、人工抽检 critical/major；报告评分者间一致性。
- 3 对只能筛查大效应；要做 1–2pp 结论至少 5 对或用 row-level 配对；预注册单位/功效/CI。
- A/A 必须同 build/同配置；不要把不同 run 的 2.08–2.83% 当 A/A。
- 「未检测到差异」不等于「证明无差异」；报告效应量与 CI。
- 所有诊断不含正文/音频；raw 证据留在 `.device-state/`，提交脱敏结论与路径。

---

## 9. 决策点、风险与未验证

### 需要显式决策

- **新 D 提案**：任何 ASR 术语表/alternatives/DictationTranscriber、F1/speak-on-close、session mode 默认变更、rowClosed 产品语义，都需要新的 D 编号与 change/spec；本页不修改 D6/D8/D9/D10/D12/D14。AGENTS.md 规定决策只以 D 编号记录，不能用「本页说不改 D」来绕过。
- **D6**：`.highFidelity`/Foundation Models 后编辑只在 Apple Intelligence 设备上评估；需要决策与 iPhone 13 回退，不作为 v1 阻断。
- **#105**：失败可见状态的产品契约未定；Wave 2 的 UI/导出语义必须与 #105 合并，不能另起并行状态机。
- **#109/#111**：TTS 队列与 assistive 的 code-doc 冲突先决定再修。
- **D12**：Wave 3 的 rowClosed 不得发布非 confident incumbent；preemption 行为不变，必要时 close-without-final/display-only。

### 主要风险

| 风险 | 说明 | 缓解 |
| --- | --- | --- |
| 过度 merge | L2/L1 可能把不同说话人或两句合成一行 | 只在 silence 分支、paused-memory、hard cap；conversation/meeting 默认不启用；close-reason 先测 |
| 延迟回退 | rowClosed/speak-on-close 可能把 final/TTS 推迟 | v1 不做 speak-on-close；last-voiced p95 门禁；Wave 3 预览回退 ≤500ms |
| 迁移/数据丢失 | provenance/rowClosed 新字段 | schema migration + 旧 store 打开 + D5 不丢；legacy unknown |
| 误杀 | 硬不变量误杀合法名称/数字 | 只保留 never-legitimate 硬门；软不变量计数；held-out 校准 |
| 夹具≠现场 | fixture 绕过 mic/房间/路由 | Wave 1 四臂 + 采集遥测；结论标 unverified |
| 样本量不足 | 3 对只能筛查大效应 | n≥5 或 row-level 配对；预注册功效/CI |
| LLM 评分偏差 | 语义筛查非人工签收 | 人工抽检 critical/major；评分者间一致性 |
| 无 zh→en | D3/D4 中↔英是发布阻断，但语义证据几乎全 en→zh | Wave 0/1 同期立 zh→en 语料；否则所有语义结论 scope 到 en→zh |
| 预览量放大 | rowClosed 恢复预览可能增加翻译提交/CPU | preview cap/backpressure；#97 队列 guardrail；p95/功耗观测 |
| D12 冲突 | 非 confident preemption 不能发布 | close-without-final/display-only；不改 D12 |

### 未验证

- 远场/桌面姿态/噪声下的采集损失；B−A 的大小。
- C−B（单元契约）在真实音频上的语义增益；oracle 行是否自然。
- DictationTranscriber + 自定义 LM 在 iPhone 13/D14 下的可行性、延迟、隐私/合规。
- zh→en 的语义错误结构是否与 en→zh 相同。
- current-build 的真实语义错误率；25.1% 只是 pre-R0 单次基线。
- 用户是否接受更晚 final / 更长行；TTS 半句的实际伤害。
- `Response.targetLanguage` 是否会与请求不同（当前 fixture 总是配置对，检查可能是 tautology）。
- format/bidi 字符是否真会从框架输出；当前 85 行未观察到。
- `.default`/`.videoRecording` 是否改变 SpeechTranscriber WER；只有 SDK 注记说 `.measurement` 关闭部分 dynamics。

---

## 10. 一手来源

### Apple API

- [SpeechAnalyzer](https://developer.apple.com/documentation/speech/speechanalyzer)、[finalize(through:)](https://developer.apple.com/documentation/speech/speechanalyzer/finalize(through:))、[volatileRange](https://developer.apple.com/documentation/speech/speechanalyzer/volatilerange)、[bestAvailableAudioFormat](https://developer.apple.com/documentation/speech/speechanalyzer/bestavailableaudioformat(compatiblewith:))
- [SpeechTranscriber](https://developer.apple.com/documentation/speech/speechtranscriber)、[ReportingOption](https://developer.apple.com/documentation/speech/speechtranscriber/reportingoption)、[Preset](https://developer.apple.com/documentation/speech/speechtranscriber/preset)、[Result](https://developer.apple.com/documentation/speech/speechtranscriber/result)、[Result.alternatives](https://developer.apple.com/documentation/speech/speechtranscriber/result/alternatives)、[ConfidenceAttribute](https://developer.apple.com/documentation/foundation/attributescopes/speechattributes/confidenceattribute)
- [SpeechDetector](https://developer.apple.com/documentation/speech/speechdetector)、[SpeechDetector.Result](https://developer.apple.com/documentation/speech/speechdetector/result)
- [TranslationSession](https://developer.apple.com/documentation/translation/translationsession)、[Strategy](https://developer.apple.com/documentation/translation/translationsession/strategy)、[Request](https://developer.apple.com/documentation/translation/translationsession/request)
- [AVAudioSession](https://developer.apple.com/documentation/avfaudio/avaudiosession)、[AVAudioSession.Mode](https://developer.apple.com/documentation/avfaudio/avaudiosession/mode)、[AVAudioSession.CategoryOptions](https://developer.apple.com/documentation/avfaudio/avaudiosession/categoryoptions)
- [AVSpeechSynthesizer](https://developer.apple.com/documentation/avfaudio/avspeechsynthesizer)、[AVSpeechSynthesisVoice](https://developer.apple.com/documentation/avfaudio/avspeechsynthesisvoice)

### 仓库证据

- 历史基线：[simultaneous-translation-quality.md](simultaneous-translation-quality.md)（2026-11-25 TED 对照、25.1% 分类、pre-R0）
- ASR 根因：[asr-accuracy-root-cause-2026-11-28.md](asr-accuracy-root-cause-2026-11-28.md)（final 内部词错、D9/D10、术语表/alternatives/DictationTranscriber）
- 分段语义：[speech-transcriber-segmentation.md](speech-transcriber-segmentation.md)（phrase/range、F0/F1、silence timer）
- 夹具语义：[fixture-semantic-review-2026-11-28.md](fixture-semantic-review-2026-11-28.md)（84 行、23 ASR/1 assembler、rows 33/66/67/48）
- 夹具注入：[fixture-injection.md](fixture-injection.md)（mic/房间/路由绕过、真机只做声学冒烟）
- 双 locale 质量：[face-to-face-dual-locale-quality.md](face-to-face-dual-locale-quality.md)
- 决策：[decisions.md](../decisions.md)；架构：[02-architecture.md](../02-architecture.md)；选型：[03-tech-choices.md](../03-tech-choices.md)；路线：[04-roadmap.md](../04-roadmap.md)
- 冲突：[known-conflicts.md](../known-conflicts.md)（#108–#114）
- 工具：`tools/fixture-run.sh`、`tools/fixture-score.py`、`tools/mic-ab-run.sh`、`tools/fixtures/ted-cue132-331.tsv`
- 本机证据（不提交正文/音频）：`.device-state/fixture-runs/p13-a-baseline-360`、`row82-fix-full-1`、`corruption-fallback-full-3`、`p13-full-context-2`、`fix-full-edge`；以上 run 的 build/commit 见各自 `fixture-info.txt`/`score.json`。

---

## 11. 附：本页新增的判据与不作数声明

- 本页的「四臂」、close-reason/endpoint/settle/trigger/capture 事件、provenance 状态、rowClosed 语义都是**方案**，不是已实现事实；Wave 2/3 需要 issue/change/spec。
- 本页的 394/709/810、17/36/37、45–46%、3.2–3.9 s、p90 9–10 s、p95 10–11 s、94–106 ms 等数字来自本机 diagnostics 只读复算，受 ring buffer 丢事件与运行差异影响；它们是方向性证据，不是发布签收。
- 本页不把 fixture 机械覆盖率、WER、重复 final 当语义质量；也不把 25.1% 当当前值。
- 本页不做用户研究；「更完整句子 vs 更晚 final」的用户取舍未验证，不能替用户做决定。
