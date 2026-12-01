# AGENTS.md · Duiyi/App

> 触发：改入口、依赖组装、导航、偏好、预览或 DEBUG 夹具前先读本页。
> 本页只写增量规则；分层与模块所有权见 [`docs/02-architecture.md`](../../docs/02-architecture.md)，项目规则见根 [`AGENTS.md`](../../AGENTS.md)。

## 组装与入口

- `AppEnvironment` 是唯一组合根：构造具体 Service、引擎、gate、store、synthesizer、exporter，并以协议注入；Feature/VM 不 new 具体 Service。
- `DuiyiApp` 只持有 `@State AppEnvironment` 与 `AppCoordinator`，通过 environment 注入；不写字幕/翻译业务规则。
- `AppEnvironment.init` 不做存储 I/O；`DeferredTaskStore` 在首帧后用 utility 队列打开，失败暴露 `unavailable` + retry，不静默回退内存 store。
- 语音引擎只实例化一次；`speechGate` 是唯一仲裁接缝，不要为单个 VM 再建引擎。

## 导航与模块

- `AppRoute` 是唯一路由词汇；`RootView.destination` 按 case 分发。
- 新模块：`FeatureID` case → `FeatureRegistry` 行 → `Features/<Name>/` → `AppRoute` case → `RootView` 分支 → UI 测试。
- 首页模块卡来自 `FeatureRegistry.modules`；历史是 toolbar 路由，不是模块卡。

## 偏好、预览与夹具

- `PreferencesStore` 是唯一 `UserDefaults` 所有者；通过注入使用，不在 Feature 直读 `UserDefaults.standard`。
- UI 测试通过 `-duiyi.prefsSuite` / `-duiyi.storeFile` 隔离；预览用 suite-scoped defaults；不改开发者真实 store/偏好。
- `PreviewSupport` 与 `Debug*` 不是生产路径；DEBUG 入口必须带 `#if DEBUG`，原始证据留 `.device-state/`。

## 完成

- 入口/导航改动配 `DuiyiUITests`；偏好/默认值改动配 `DuiyiTests` 并同步 owner 文档。
- 提交前跑 `python3 -I tools/check-docs.py`。
