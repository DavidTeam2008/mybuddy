# 面对面双 locale 听写质量：A/B 实验方案

> Status: snapshot
> Class: durable
> Date: 2026-11-27
> Provenance: mybuddy@c3d21c3
> Question: Why is face-to-face dual-locale recognition worse, and does single-locale reduce the gap?
> Confidence: confirmed
> Evidence: portable

> 日期：2026-11-27。触发：iPhone 13 面对面播放同一条 TED 片段（BV1aFHh6FE1v，起点相同）时，英文词被切到两行、翻译出错，整体明显差于同传。对照任务：面对面 task 9（12:58:16–12:59:36）与同传 task 8（12:48:55–12:53:20），两份 DEBUG 诊断 JSON 由用户从设置页导出。
>
> 本文只定义实验，不改听写策略。P0（尾随 `...` 不关行）已作为独立修复处理；本实验回答的是“为什么面对面的英文识别本身更差”，尤其是双 locale 并发的成本。

## 0. 结论与边界

- 现有数据能证明两件事：① 面对面的英文 range 在同一词中间断开（`...is di` / `nostic...`），P0 修的是“两行”；② 面对面 80 秒产生 648 条 ASR 结果，其中 427 条来自中文路、417 条被 `.strict` 拒绝，总拒绝率 74%，而英文路拒绝率（约 29%）与同传（约 28%）接近。**不能**从这一次数据证明双 locale 导致了丢音：两次运行的手机摆放、声学环境、时长都不同。
- 因此本实验先隔离“双模型并发成本”，再决定是否改引擎策略；不要在证据不足时直接把面对面切到单路。

## 1. 已知数据

### 1.1 任务对比

| 指标 | 同传 task 8 | 面对面 task 9 |
| --- | --- | --- |
| 时长 | 4 分 25 秒 | 1 分 20 秒 |
| ASR 结果 | 739 | 648 |
| 英文结果 / 拒绝 | 739 / 209（28.3%） | 221 / 65（29.4%） |
| 中文结果 / 拒绝 | — | 427 / 417（97.7%） |
| 总拒绝率 | 28.3% | **74.4%** |
| final / settled 行 | 61 / 54 | 17 / 17 |
| translation submit / apply | 310 / 156 | 106 / 54 |

### 1.2 同一短语的边界

面对面：

```text
row 5  range 20.44–22.90  Lead a group of men to believe an athletic task is di...
row 6  range 22.90–25.06  nostic of sports intelligence.
```

同传：

```text
row 4  range 14.98–17.30  Lead a group of men to believe in athletic task...
row 5  range 17.72–20.30  diagnostic of sports intelligence.
```

面对面的英文路丢了 `diagnostic` 中间的 `ag`；同传保留了完整单词。P0 能把两行合成一行，但无法补回丢掉的音。这是本实验要回答的核心差异。

### 1.3 混杂因素

- 两次不是同一摆放：面对面手机平放，麦克风指向、距离、桌面反射与同传不同。
- 两次时长不同（80 秒 vs 4 分 25 秒），样本量不对等。
- 每次只跑了一遍，ASR 本身有随机性。
- 诊断 JSON 不含正文/音频，词级判断要配合文字稿导出。

## 2. 假设

| 编号 | 假设 | 可观察信号 | 若成立 |
| --- | --- | --- | --- |
| H1 | 双 transcriber + detector 并发争用算力，英文流丢帧/迟到/边界丢音 | 面对面英文 final 延迟更高、边界丢音更多；固定英文单路后改善 | 优先做单活跃 locale 或降低第二路成本 |
| H2 | `.strict` 语言纯度/锁定让英文 volatile 被延迟或丢弃 | 英文拒绝率显著高于同传；final 延迟高 | 调整锁定/纯度策略，而不是改模型 |
| H3 | 声学/摆放差异是主因 | 同一摆放下双路 vs 单路差异消失；不同摆放差异很大 | 先改产品摆放指引/音频处理，不急着改引擎 |
| H4 | range 边界 + `...` 关行是主因 | P0 后两行变一行，但丢音仍在 | P0 已处理；剩余问题归 H1/H2/H3 |

H2 目前证据偏弱：面对面英文拒绝率 29.4%，同传 28.3%，几乎一样。H1 和 H3 是本实验的重点。

## 3. 实验设计

### 3.1 固定条件

- 设备：同一台 iPhone 13（iPhone14,5，iOS 27.2.1），同一 DEBUG 构建（含 P0 修复）。
- 音频：同一段 3–5 分钟 TED 英文片段（从同一 TED 起点播放，覆盖 task 8/9 的前 80 秒并延长到 3–5 分钟；确保有多个 range 边界），从同一设备、同一音量、同一位置播放。
- 摆放：手机平放桌面，麦克风朝向声源，距离固定；房间安静；每次开始前确认没有其他人声/脚步声。
- 运行：每臂 3 次，A/B 交错（A B A B A B），避免热降频只影响一臂；每次之间冷却 1 分钟。
- 记录：每次导出诊断 JSON + 文字稿；在文件名/表格里记录臂、轮次、构建 commit、房间/摆放备注。

### 3.2 实验臂

| 臂 | 识别计划 | 目的 |
| --- | --- | --- |
| A（对照） | 当前 `startDualPipeline`：英文 + 中文两个 `SpeechTranscriber` + `SpeechDetector`，`.strict` | 现状基线 |
| B（诊断上界） | 只跑英文单路 `SpeechTranscriber`，`.trustedLocale` | 隔离“双模型并发”的成本；不是最终产品方案（真实面对面需要双语） |
| C（产品候选） | 单活跃 locale + 语言切换：检测到另一语言后重启单路（复用 `restartSingle` 的思路） | 在保留双语能力的前提下降低并发成本 |
| D（可选） | 双路但第二路关闭 `.fastResults`/volatile，或延迟启动 | 如果 API 允许，验证“降低第二路报告频率”是否足够 |

执行顺序：先 A/B（便宜、能直接回答 H1）；若 B 明显优于 A，再做 C（需要改引擎/原型）；若 A≈B，优先查 H3（摆放/声学），D 可选。

### 3.2.1 DEBUG 单路开关（已实现）

- 位置：首页右上角齿轮 → 设置 → DEBUG 区「面对面单路听写（DEBUG）」。
- 关闭 = 臂 A（当前双路，生产默认）；开启 +「对方语言」= 臂 B（英文单路，用于英文 TED）；开启 +「我的语言」= 反向单路。
- 设置持久化；改变在**下一次开始听写**时生效，不会热切当前流。
- 导出诊断 JSON 时在文件名/记录表标注 `A` / `B-peer` / `B-user`；JSON 本身不含臂字段（若出现 `zhHans` ASR 事件，说明至少跑过双路，可辅助核对）。
- Release 构建不编译该开关，不影响生产请求。单测：`ConversationViewModelTests.debugSingleLocaleStartsPeerOnly` / `debugSingleLocaleStartsUserOnly`。

### 3.3 指标

主指标（词级质量）：

- **边界丢音数**：把文字稿与参考 transcript 对齐，统计“参考词在 ASR 行边界被切断或丢音”的次数；重点看 range 结束/开始处。
- **WER**：同一段参考文本的词级错误率；与 P1-3 的 ASR A/B 共用口径。
- **翻译错误数**：沿用 `simultaneous-translation-quality.md` 的实质错误/critical 错误口径，人工对照。

次指标（引擎行为）：

- ASR 结果/秒、各语言结果数、拒绝率、`scriptMismatch` 数；
- final 延迟：`at - 会话音频起点 - (rangeStart + rangeDuration)` 的近似值；音频起点用首条 ASR 事件校准；
- `finalJobCount` / `settledUtterances` / 行数；
- 每个多词短语被拆成多行的次数；
- Instruments：CPU、ANE、热状态；体验层的卡顿/延迟。

### 3.4 判定

- **B 显著优于 A**（边界丢音更少、final 延迟更低，且差异大于轮间方差）：H1 成立，进入 C 的原型/实现；C 需要同时验证真实双语对话（中英各说一段）不退化。
- **A≈B**：双模型并发不是主因，优先做 H3 的摆放/声学对照（同一构建、不同摆放各 3 次）；不要改引擎。
- **C 与 A 质量相当，但拒绝率/延迟明显更低**：把 C 作为面对面候选策略，落到引擎的 `SpeechRecognitionPlan`（单路/双路是策略，不是 ViewModel 分支）。
- **任何臂**：P0 后的行数应下降；若边界丢音仍多，记录具体词和 range，回到 H1/H3。

### 3.5 风险与约束

- `SpeechDetector` 是否暴露可用的语言信号需要先确认；若不暴露，C 需要额外的语言判定/切换启发式，成本上升。
- 切换单路会有 0.5–1 秒的空窗，真实对话可能丢首词；实验要单独统计切换点。
- 3 次可能不足以压过 ASR 随机性；方差大时加到 5 次，或改用配对设计（同一段音频重复）。
- 实验期间不要改 `UtteranceAssembler` 行为；A/B/C/D 共享 P0 后的同一 assembler，否则指标不可比。
- 诊断 JSON 不含正文；词级指标必须用文字稿导出，不要从 JSON 的 `textLength` 推断内容。

## 4. 交付物

1. 一张 A/B（必要时 A/C）对比表：边界丢音数、WER、翻译错误数、拒绝率、final 延迟、行数。
2. 一段结论：H1/H2/H3 哪个成立；是否建议把面对面切到单活跃 locale；若不切换，给出音频/摆放或双路调优建议。
3. 若 C 胜出：在 `docs/02-architecture.md` §4.1 记录 `SpeechRecognitionPlan` 的单/双路选择，并开实现 ticket；不要在 ViewModel 里加 `isFaceToFace` 分支。

## 5. 关联

- 路线图：`docs/04-roadmap.md` P1-3（ASR 精度 A/B）与 P1-1（range 组装）。
- 同传质量基线：`docs/research/simultaneous-translation-quality.md`。
- 诊断导出：`docs/agents/device-testing.md` §6.1。

## 6. 2026-11-27 首轮 A/B 结果（单路 vs 双路）

> iPhone 13，面对面，同一段 TED；单路 task 12（07:19:27–07:22:01），双路 task 13（07:24:24–07:27:27）。单路开关：DEBUG「对方语言」。

| 指标 | 单路 | 双路 |
| --- | --- | --- |
| ASR 结果 | 470（全英文） | 1095（中文 687，全部被拒；英文 408） |
| English final | 35 | 37 |
| settled 行 | 29 | 34 |
| 拒绝率 | 23.4% | 英文约 29.9%，中文 100% |
| 结束 | 正常 | 英文 ASR 在 07:27:05 后停止，中文继续到 07:27:15，07:27:27 结束；收听按钮红（`.failed(.recognitionInterrupted)`） |

观察：

- 单路开关生效：单路 JSON 没有任何 `zhHans` ASR 事件。
- 双路的 English stream 先停、中文流继续但全被拒；疑似一个 transcriber 失败后引擎结束了整条 utterance stream。诊断目前只记录 ASR 结果，没有 speech failure 事件（哪个 transcriber/什么错误），这是 P0-6b 的缺口。
- 2026-11-27 已补该缺口（PR #91）：失败 transcriber 写 `speech.failure`（language/errorDomain/errorCode/recovery），双路失败自动把失败语种重启为单路 `.trustedLocale`（meetingNotes 仍 `.strict`）；重启失败记 `restartFailed` 后结束。真机未验证。
- 单路与同传的 ASR 请求相同（`[english]`、`.trustedLocale`、`.liveCaptions`），final 率也接近（约 0.227/s vs 0.230/s）。文字稿并非全面退化：单路在 `Highlight her female identity`、`your circumstances`、`Cameron Russell`、`doctor's lab coat`、`They'll perform better` 等行更好；坏行集中在 `agstic`、`. of the painters coat`、`noich`、孤立的 `we`、末行合并。双路/同传也有自己的坏行。
- 结论：这次数据不支持“单路全面差于同传”；差异更像手机摆放/声学 + 单次波动。双路则明确更贵、更脆。下一步先做**同摆放**的 single vs simultaneous 对照，再决定是否把手动 turn + 单活跃 locale 作为面对面模式。

## 7. P1-1 抢占修复：真实设备麦克风 A/B（2026-11-28）

> 目的：验证 `-duiyi.assemblerPreemptionPublish` 在真实 Conversation/Meeting 双 locale 麦克风路径上是否保留可见 incumbent，而不是只靠合成音频。不是 ASR 质量 A/B，也不是翻译质量 A/B。

### 7.1 臂与构建

- 同一台 iPhone 13、同一 DEBUG 构建（`6650972` 或更新）；只切换 launch arg：
  - A：`-duiyi.assemblerPreemptionPublish no`（生产默认）
  - B：`-duiyi.assemblerPreemptionPublish yes`（实验）
- 每次用新的 `-duiyi.storeFile fixture-preempt-<arm>-<n>`，避免历史任务污染；**不要**传 `-duiyi.fixtureAudio`，走真实麦克风。
- Conversation：automatic 模式、双语言，确认 `speech.start` 的 `usingDual=true` 且 requested/active 包含两种语言。Meeting：打开多语言模式，同样确认 `usingDual=true`。
- 先用 en/ja 做机制臂（两种模型都能稳定产生 challenger）；再用产品 en/zh 做真实频率/路由臂。中文 strict 纯度可能拒绝混合 hallucination，若 en/zh 没有 applied preemption，只能报告“未触发”，不能据此判断修复无效。

### 7.2 触发脚本

真实麦克风下最容易复现的是“短 incumbent + 立即被长 challenger 抢占”：

1. 扬声器/人声 A 说 1–2 s 英文片段，截断在短语中间（如 `They also cause us to bump into each other—`）。
2. 约 1.0 s 后 B 立即说 4–6 s 目标语言（日语优先；产品臂中文），中间不留静音；可略微提高 B 的音量，让 challenger 文本长度超过 incumbent 的 `1.5× + 2`。
3. 停止 3 s，让 assembler 按静音关行；重复 5 次/轮。
4. 固定手机位置、朝向、音量；A/B 交错（A B A B A B），每轮之间冷却 1 分钟。

### 7.3 每次运行要留下的证据

- 设置页 DEBUG 导出诊断 JSON；用 `docs/agents/device-testing.md` §6.1 拉 SwiftData store；保留每轮屏幕录制/关键截图。
- 诊断中必须看到 `speech.start`（双 locale）、`speech.preemption`（`applied`、`incumbentVisible`、`queuedFinal`、`incumbentUtteranceID`）与 `asr.result`（同一 utteranceID 的 final）。
- 文字稿按最新 task 导出；不要用旧 run 的 store。

### 7.4 指标与判定

主指标（每个 interrupted turn）：

- B 中 `applied=true && incumbentVisible=true` 的抢占，`queuedFinal=true` 且同 `incumbentUtteranceID` 有 final/asr 行；A 中同条件应 `queuedFinal=false` 且该行只存在于 preview/屏幕。
- 内容保留率 = 保留的 incumbent 文本 turn 数 / 发生的 visible preemption turn 数。

护栏：

- wrong-side rows、跨语言串行、duplicate `Utterance.id` 不增加；
- final p95 不超过 A 的 +100 ms 或 +10%（取较大者）；
- 空译、U+FFFD、`corruptedOutput`/permanent failure 不增加；
- Translation submit/apply 量不异常上升。

判定：至少 10 个真实 visible preemption turn/臂，且 Conversation 与 Meeting 都覆盖；B 保留率明显高于 A、护栏无回退，才把默认改为 publish。否则保持 DEBUG-only，记录未触发/样本不足，不签收 P1-1。

### 7.5 局限

- ASR 抢占是随机的；没有 applied preemption 的运行不是阴性结果。
- 合成/扬声器脚本可复现机制，但不能替代双人真实对话；原计划的 10 分钟中英真实对话按 D11 暂缓。
- `speech.preemption` 事件不含正文；可见性/内容保留必须用屏幕录制 + 文字稿，不能从长度推断。

### 7.6 2026-11-28/29 真机执行：实现、数据与决策

> 设备：iPhone 13（iPhone14,5），iOS 27.2.1，同一 DEBUG 构建。Mac 内置扬声器播放，iPhone 麦克风采集；**没有** `-duiyi.fixtureAudio`。所有 Conversation run 的 `speech.start` 都是 `usingDual=true`、requested/active `[english, japanese]`；Meeting 是 `[english, zhHans]`。

#### 7.6.1 实现

- `DebugMicABRun`（DEBUG-only）：`-duiyi.micABModule conversation|meeting`、`-duiyi.micABUserLanguage`、`-duiyi.micABPeerLanguage`、`-duiyi.micABDuration`；自动打开模块、建任务、开始监听、到点结束、导出诊断并写无正文 marker。它不替换音频采集，仍走真实麦克风。
- 真机脚本同时传 `-duiyi.prefsSuite micab-<run-id>`，语言/换手/autoStart 写入隔离 UserDefaults；不会覆盖真实 App 的面对面设置。早期版本没有隔离，曾把设备持久值写成 automatic（manual 默认本身未变，见 D13）。
- `tools/mic-ab-run.sh`：Mac 播放脚本音频、轮询 ready/done、拉诊断与隔离 SwiftData store；证据在 `.device-state/mic-ab/runs/<run-id>/`，不提交。
- `tools/mic-ab-analyze.py`：把 `speech.preemption.incumbentUtteranceID` 关联到 SwiftData `ZTRANSCRIPTENTITY.ZID`，区分 final / mixed-script final / preview，并汇总 A/B。

真机命令：

```bash
tools/mic-ab-run.sh --run-id cja-a-7 --arm a \
  --module conversation --user-language english --peer-language japanese \
  --audio .device-state/mic-ab/audio/p11-kana-6cycles.wav
tools/mic-ab-run.sh --run-id cja-b-10 --arm b \
  --module conversation --user-language english --peer-language japanese \
  --audio .device-state/mic-ab/audio/p11-kana-6cycles.wav
python3 tools/mic-ab-analyze.py
```

音频由 `say` + `ffmpeg` 生成（本地、不提交）：1.1 s 英文 `They also cause`（音量 0.55），紧接着 5.9 s 日语假名句（音量 1.0），紧接 2.5 s 静音；6 个循环。英文与日文之间**没有静音**，否则 0.75 s range gap 会先关行，抢占不会发生。Meeting 用 6.2 s 中文句替换日语。

#### 7.6.2 结果

| 臂 | 模块 | runs | applied events | unique incumbent | clean final | mixed final | preview | queuedFinal |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A（no） | Conversation en/ja | 4 | 13 | 12 | 0 | 1 | 11 | 0 |
| B（yes） | Conversation en/ja | 7 | 19 | 18 | 17 | 0 | 1 | 18 |
| A（no） | Meeting en/zh | 3 | 8 | 8 | 1 | 7 | 0 | 0 |
| B（yes） | Meeting en/zh | 4 | 7 | 7 | 7 | 0 | 0 | 7 |

- Conversation 干净保留率：A **0/12 = 0%**，B **17/18 = 94.4%**。
- Meeting 干净保留率：A **1/8 = 12.5%**，B **7/7 = 100%**。A 的 7 行虽然 final，但源文是英文+中文混合；final 不等于内容完整。
- B 的唯一 preview 是**非 confident incumbent**（日语 5 字）被英文抢占：`shouldPreserve` 要求 `incumbentConfident`，这里仍走旧丢弃路径。A 同样丢失；不是 B 新增回归，但仍是残余缺口。

#### 7.6.3 根因与修正

1. **产品路径**：A 的 `preemptsIfNeeded` 在抢占时 `rangeStates.removeValue` + `clearText`，不发布 open volatile；英文 preview 只存在于内存，文字稿没有该行。后续同 ID 的日文结果把它变成混合行。B 在 `beginNextUtterance` 前发布 visible incumbent final、关闭 range，再给 challenger 新 ID。
2. **诊断归因 bug（已修）**：`speech.preemption.incumbentUtteranceID` 原来在 `beginNextUtterance` 之后读取，记成了 challenger 的新 ID；真机 A/B 第一次 join 全部错位。已改为抢占前捕获 `incumbentID`，并给两个抢占测试加 `events[0].incumbentUtteranceID == english.id` 断言。
3. **visible-final 重复（已修）**：B 最初用 `queueFinalForBoundary` 重新 join range state，可能把已 reconciliation 的短语再拼一次（真机出现 `They also cause They also cause...`）。现在抢占专用 `queueVisibleFinalForPreemption` 只发布用户已经看到的 `texts[locked]`；修后 3 次 B Conversation + 1 次 B Meeting 无重复短语。

#### 7.6.4 护栏

- 所有 run：0 duplicate `Utterance.id`、0 U+FFFD、0 `permanentFailureCount`；Conversation 0 空 final 译文。
- Conversation translation apply p95（按 run 中位数）：A 186.1 ms（170.7–197.6），B 182.4 ms（177.1–188.2）；无回退。
- Meeting 不产生翻译，`ZTRANSLATEDTEXT` 为空是设计行为，不能算空译失败。
- 每次运行都确认 `speech.start.usingDual=true`；没有单路 fallback 混入。

#### 7.6.5 决策

按 §7.4 预注册门槛：Conversation 已超过 10 个 visible preemption/臂，Meeting 覆盖，B 干净保留率显著高于 A，护栏无回退。2026-11-29 用户决定采用 B（D12）：**Release 默认 `publishesPreemptedIncumbent=true`**，`-duiyi.assemblerPreemptionPublish no` 保留为回滚/对比开关。决策依据与残余风险：

1. 音频是 Mac 扬声器脚本，不是双人真实对话；§7.5 的 10 分钟真人验证尚未做，且用户 2026-11-29 决定暂时不做（D11）。
2. B 仍有 1/18 非 confident incumbent 走旧丢弃路径；P1-1 的 ASR 随机漏词/专名问题也未解决，不能签收 P1-1。用户接受该残余风险，先把默认行为切到 B。
3. 最近 3 次 B 是 visible-final 修正后的样本；真人对话确认没有新的重复/串行仍按 D11 暂缓。

D12 已记录用户 2026-11-29 的决定：**Release 默认改为 B**，同时 D11 的“暂时不做 10 分钟真人 Conversation + Meeting”继续有效，真人验证未排期。`-duiyi.assemblerPreemptionPublish no` 保留为灰度回滚；不要因为默认切换或机械指标达标就标记 P1-1 完成。
