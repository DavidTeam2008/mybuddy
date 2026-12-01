# AGENTS.md · Duiyi/DesignSystem

> 触发：改 token、通用卡片/行、命中区域或安全区 helper 前先读本页。
> 本页只写增量规则；层级与所有权见 [`docs/02-architecture.md`](../../docs/02-architecture.md)，项目规则见根 [`AGENTS.md`](../../AGENTS.md)。

## 边界

- 只依赖 SwiftUI/UIKit 与 Domain 值类型；不 import Services/Features，不读持久化，不持有业务状态。
- 组件接收值/闭包；不取数、不翻译、不决定任务状态。
- 先复用 `Tokens`、`HistoryRow`、`HomeModuleCard`、`ScreenSafeArea`、`minHitTarget()`，再考虑新组件。

## 视觉与可达性

- 语义颜色、字体、间距来自 `Tokens`；Feature 不硬编码语义色。
- 视觉小于最小命中尺寸的控件必须套 `minHitTarget()`（值以 token 为准）。
- 新交互元素在调用点加 kebab-case `accessibilityIdentifier`；UI 测试用它定位。
- light/dark 与 increased contrast 走 token variants；布局改动补 `DuiyiUITests`。

## 完成

- 纯 token/几何改动配 `DuiyiTests`；导航/布局改动配 `DuiyiUITests`。
- 用户可见或机制变化同步 owner 文档，并跑 `python3 -I tools/check-docs.py`。
