# AGENTS.md · Duiyi/Features

> 触发：改 ViewModel / View / 导航入口 / 任务条交互前先读本页。
> 本页只写增量规则；机制、分层与模块所有权见 [`docs/02-architecture.md`](../../docs/02-architecture.md)，项目规则见根 [`AGENTS.md`](../../AGENTS.md)。
## 依赖与并发

- Features 只依赖 Domain + Services 协议；VM 通过构造器注入 gate、store、synthesizer、preferences，不 new 具体 Service。
- 不 import `Speech` / `AVFoundation` / `SwiftData`；`Translation` 只允许在共享 `Shared/TranslationHostView.swift`。
- 不直读 SwiftData；历史详情走 `TaskStoreV2` 结果化只读查询，失败显示存储横幅而不是空列表。
- VM 是 `@MainActor`；`await` 后回主线程再改 UI；长 I/O 交给 Service；不用 `Task.detached` 改 UI。
- 回调用 `Task { @MainActor in ... }`；任务取消后不得写入过期状态。

## 翻译与字幕

- VM 通过 `TranslationPipeline.submit` 提交；pipeline 负责 job、防抖、sequence、去重、preview 有界、final 不丢的 outbound 队列。
- Preview 由 `TranslationTrigger` 三选一（sendNow / debounce / drop）；final 旁路 gate；不要把短片段绕过 gate。
- final 译文一律应用；preview 更短或 sequence 不新时丢弃；`TextIntegrity` 拒绝 U+FFFD，坏结果重试/拆分后才失败。
- live Host 用 `outboundRevision` + `takeNextOutboundJob` drain 到空；不要只观察“最新 job”。
- 结束后的迟到 final 经 `LateTranslationBackfill` 回填；preview 不回填。
- 字幕读 VM 的 `PaneState`/内存，不读 SwiftData；落盘异步，View 不等待。
- 面对面默认 D13 手动换手：`activeSpeaker` 决定单路语言与听者 pane；切 turn 先 pause + drain 再 start，不结束任务；自动模式是备选。

## 任务与 UI

- 任务生命周期在 `TaskLifecycle`：`beginTask`/`endTask`/`pauseListening`；VM 不自建防抖、restore 或空稿判断。
- 停止/结束/新建前先 pause，再 await `drainSpeechTask()`，最后 snapshot/reset；不要先 cancel consumer。
- transcript / 历史 / 导出全量；只有显示窗口有界（面对面每侧、同传 pane、会议按 D7 分段）。
- 新增入口必须有 kebab-case `accessibilityIdentifier`；改入口同步 `DuiyiUITests`；View 复用 `Shared/` 与 `DesignSystem`。
- 新模块：`FeatureID` → `AppCoordinator` route → `FeatureRegistry` → `Features/<Name>/` → `AppRoute`/`RootView` → UI 测试。
- 完成：VM/纯逻辑 `DuiyiTests`；导航/布局 `DuiyiUITests`；语音/翻译/TTS 真机验证；不能操作设备写“未验证”。
