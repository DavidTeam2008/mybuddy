# AGENTS.md · Duiyi/Services

> 触发：改 Speech / Audio / Translation / SpeechSynthesis / Persistence / Export / Summary / Permissions 前先读本页。
> 本页只写增量规则；分层、链路与不变量见 [`docs/02-architecture.md`](../../docs/02-architecture.md)，项目规则见根 [`AGENTS.md`](../../AGENTS.md)。
## 语音

- 三个常驻 VM 共享 `AppEnvironment.speechGate` 与唯一 `BilingualSpeechEngine`；不要给每个 VM 建引擎或在 VM 直接调 `SpeechRecognizing`。
- gate 用 owner + generation 仲裁；新 start 取代旧 owner，旧 stop no-op；只有当前流非预期结束才报 `recognitionInterrupted`。
- `BilingualSpeechEngine()` 只在组合根实例化；其它位置注入 `any SpeechSessionGating`。
- 单语种 live-caption 用 `.trustedLocale`；双 locale 降级与 `meetingNotes` 保持 `.strict`；不要顺手改听写策略或脚本计数。
- ASR A/B 的 `.fastResults` / `contextualStrings` 只用于实验；`SpeechTranscriber` 当前不消费 `contextualStrings`，不要据此改默认。
- Range-aware 组装的 range、final、volatile、closed-range 规则以 `docs/02-architecture.md` §4 为准；标点不决定 `Utterance.id`。
- `stop()` 先停采集，finalize（1 s 上限），给消费者 300 ms 收 final，再兜底；不要先 cancel consumer 或丢当前 range 的 final。
## 翻译与持久化

- `TranslationSession` 只出现在 `*TranslationHostView` 的 `.translationTask`；Services 不持有、不调用。
- `TranslationJobBridge` / `TranslationJobPump` 只做 per-utterance 合并与 drain；job 形成、防抖、过期丢弃仍在 `Features/Shared/TranslationPipeline`。
- 存储分 `TaskStore`（availability/prepare/retry）与 `TaskStoreV2`（结果化读写）；不要恢复 success-only 或静默吞错。
- `TaskLifecycle.persist` 统一 250 ms 防抖；结束/清屏/后台用 `flush()`；`TaskStoreV2.end` 原子判空，失败保持未结束。
- `DeferredTaskStore` 打开失败保持 `unavailable` 并提供 retry；绝不静默回退内存 store；写失败只重试一次。
- `SwiftDataTaskStore` 关闭 autosave，显式 `save()` + 失败 `rollback()`；View/VM 不直读 SwiftData。
- 损坏译文（U+FFFD/可疑控制字符）在读取/导出时视为空，不静默替换成别的文字。
## 诊断与测试

- `DiagnosticsRecorder` 是唯一 sink；payload 只含 ID、语言、长度、时间、失败类与 App/设备元数据，不写正文/音频。
- DEBUG fixture-only raw ASR dump 必须同时有 `-duiyi.fixtureAudio`；证据不提交/上传；麦克风与 Release 不写 raw text。
- 测试用假引擎、`InMemoryTaskStore`、`ScriptedTaskStore`、假合成器；不得 mock 能力检查变绿。
- 真机夹具只替换 `AudioCapturing`，后面的 ASR/组装/翻译/落库必须是真的；入口 `tools/fixture-run.sh`。
- 新协议放 `ServiceProtocols.swift` 或所属目录，由 `AppEnvironment` 注入；预览替身放 `../App/PreviewSupport.swift`。
- 完成：Service 变更配单测；真机链路补真机验证；不能操作设备写“未验证”+手动步骤。
