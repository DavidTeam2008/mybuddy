# AGENTS.md · DuiyiUITests

> 触发：新增/修改 UI 测试或无障碍标识前先读本页。
> 本页只写 UI 测试的增量约束；真机入口与坑见 [`README.md`](../README.md) 与 [`docs/decisions.md`](../docs/decisions.md)「v1 冻结口径」。

## 1. 基本事实

- 用 XCTest（`XCTestCase`），不是 Swift Testing；`continueAfterFailure = false`。
- 现有 13 个用例分布在 `HistoryDeleteTests.swift`、`HitTargetTests.swift`、`LaunchPerformanceTests.swift`、`SimultaneousFlowTests.swift`；后者含需要真机 `SpeechTranscriber` 的压力用例。
- 模拟器入口：Xcode Test action / `xcodebuild test`；真机入口：Xcode 真机运行或手动 `xcodebuild`（原 harness 脚本未随提取保留）。

## 2. 启动前置

- 所有用例经 `UITestApp.make` 启动：它加 `-duiyi.onboardingComplete YES`（否则 `fullScreenCover` 盖住首页、按钮 not hittable），并用 `-duiyi.storeFile` / `-duiyi.prefsSuite` 把 SwiftData 和 UserDefaults 重定向到本次测试专用的容器；真机跑 UI 测试不得碰开发者真实历史、语言对或换手偏好。
- 该参数只跳过引导，不授予麦克风/语音识别权限；权限用 SpringBoard 轮询显式点“允许”，不要只靠 `addUIInterruptionMonitor`。
- 依赖全新安装状态时先卸载 App（模拟器 `simctl uninstall`），不要依赖残留状态。

## 3. 定位与导航

- 只用 `accessibilityIdentifier`：`home-module-<feature>`、`home-history`、`taskbar-new-task` / `taskbar-end-task`、`listening-control`、`caption-live` / `caption-history` / `caption-source`、`nav-home` / `nav-history`、`langchip-*`、`history-row-<uuid>`、`history-swipe-delete`、`history-delete-confirm` / `detail-delete-confirm`。
- 不用中文文案或坐标定位；历史卡片可能在首屏下方，需要 `swipeUp()`。
- 历史页无系统返回键，返回用 `nav-home`；新增 UI 入口先补 identifier 再写断言。

## 4. 真机顺序与故障

1. 手机亮屏解锁；首次跑 UI 需过一次“Enable UI Automation”密码弹窗。
2. 先预热 `testmanagerd`（原 `warm` 脚本未随提取保留；可用 Xcode 先跑一次单元测试预热）；不要手敲 xcodebuild UI 命令，否则易复现 exit 74。
3. `exit 74` / automation 超时 = 环境问题（预热/密码弹窗），不是代码失败；锁屏时脚本 exit 2。
4. `mobilebuildmcp` 的设备 ID 与 Xcode/`devicectl` 的硬件 UDID 不同，别混用；本地设备信息写 `AGENTS.local.md`（如存在，不入库）。

## 5. 语音用例

- `testSimultaneousListeningPressure` 只在模拟器 `XCTSkip`（无 `SpeechTranscriber`），skip 原因必须写清；真机上 `SpeechTranscriber.isAvailable == false` 直接失败，不得用 skip 掩盖能力缺失，也不得 mock 能力检查或改断言变绿。
- 真机验证：先启动测试，等 App 进入同传并开始监听（`listening-control` 文案变化）后，Mac 用 `say -v Samantha` 外放并持续到采集窗口结束；手机放扬声器旁 30–50 cm。先播完再跑会在 build/安装和测试前置期间播完，导致假失败。
- `measure` 会先跑一次丢弃的暖场再跑计时（`iterationCount + 1`）；本用例两次窗口都采集字幕，任一次听到语音即可。没有可听语音时失败是有意的：语音测试不接受无声环境下的假绿。
- 用例断言至少一行 `caption-history`、行内容非空、且至少一行含汉字译文（本用例固定 English → 中文；译文未落定时 `displayText` 会回退英文原文）。字幕/译文的确定性质量门禁在 `tools/fixture-run.sh`（`emptyTranslationRows == 0` 等），语义正确性仍按 `docs/research/simultaneous-translation-quality.md` 人工评审。
- 日志里的字幕可直接与原句比对；不要放宽断言掩盖识别差异。

## 6. 性能用例

- `testColdLaunch` 用 `XCTApplicationLaunchMetric`，并与其他 UI 用例一样跳过引导、使用隔离 store/prefs；当前用例是 Debug/模拟器 3 次迭代的回归冒烟，不能支撑性能结论。`AppLaunchTracker` 240–280ms 是“进程创建 → 首帧提交”口径；0.31–0.33s 仅作历史参考，两者不可混引。
- 模拟器会把 pre-main 高估 20 倍以上；性能结论必须 Release 真机、n≥10、同口径（见 [`docs/decisions.md`](../docs/decisions.md) D1 与 [`docs/research/startup-performance-case.md`](../docs/research/startup-performance-case.md)）。

## 7. 完成判据

- 导航/布局：模拟器 Xcode Test action；语音/真机行为：Xcode 真机测试或手动验证。
- 不能操作设备时写“未验证”+ 手动步骤，不得声称已验证；测试产物（截图/trace）不提交。
