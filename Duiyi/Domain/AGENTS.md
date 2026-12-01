# AGENTS.md · Duiyi/Domain

> 触发：改纯模型、路由、任务语义、文案、错误、投影或完整性规则前先读本页。
> 本页只写增量规则；机制与模块所有权见 [`docs/02-architecture.md`](../../docs/02-architecture.md)，项目规则见根 [`AGENTS.md`](../../AGENTS.md)。

## 依赖边界

- Domain 是依赖根：只允许 Foundation/CoreGraphics 级导入；不 import SwiftUI、Speech、AVFAudio、Translation、SwiftData、FoundationModels。
- 不引用 Services 或 Features 的类型；共享算法放这里，由上层调用。
- 纯值类型/纯函数；不做 I/O，不持有任务或 UI 状态。

## 模型与不变量

- `Utterance.id` 是一次逻辑话语的唯一身份；`isFinal`/`isRevision` 是权威标记；修订不得换 id。
- `CaptionProjection` 是唯一有序 record store；显示窗口从它派生；清屏只推进 display generation，不删 record。
- 任务/转写上限和默认值由 [`docs/01-product-design.md`](../../docs/01-product-design.md) 或 [`docs/decisions.md`](../../docs/decisions.md) 拥有；本页不复制、不私改。
- `LanguageRouter`、`ScriptCounts`、`TranslationTrigger`、`TextIntegrity` 是纯策略；不要混入 UI/Services。
- `Copy.swift` / `Copy+Platform.swift` 是六语文案面；保持 key 对齐，不把行为写进文案。

## 测试

- Domain 改动在 `DuiyiTests` 用纯输入覆盖；不需要模拟器/真机。
- 涉及上限/默认值时同步 owner 文档，并跑 `python3 -I tools/check-docs.py`。
