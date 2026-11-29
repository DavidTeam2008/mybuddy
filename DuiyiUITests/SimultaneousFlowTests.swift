import Speech
import XCTest

/// 端到端压力 + 字幕/翻译断言。
///
/// 拆成两个用例，因为两件事对**运行环境**的要求不同：
/// - `testSimultaneousListeningPressure`：需要真实端侧听写和可听语音，只能在支持
///   `SpeechTranscriber` 的真机跑；模拟器上显式 skip 并写明原因。
/// - `testHomeModuleNavigation`：纯导航，任何环境都能跑，保留覆盖率。
final class SimultaneousFlowTests: XCTestCase {
    private let timeout: TimeInterval = 15
    private var isolationID = ""

    override func setUpWithError() throws {
        continueAfterFailure = false
        isolationID = UITestApp.isolationID(for: self)
    }

    /// 启动 App 并隔离本次运行的数据。
    ///
    /// 引导页、SwiftData 与 UserDefaults 的隔离统一由 `UITestApp.make` 负责；
    /// 真机跑 UI 测试时不会碰开发者真实的历史、语言对或换手偏好。
    private func launchApp() -> XCUIApplication {
        let app = UITestApp.make(
            storeFile: "simultaneous-\(isolationID)",
            prefsSuite: "simultaneous-\(isolationID)"
        )
        app.launch()
        handleSystemAlerts(app)
        return app
    }

    /// 端侧转写能力判据。
    ///
    /// 只做**同步**检查：本用例必须留在主线程（`XCUIApplication.launch()` 明确要求
    /// main thread），所以这里不能 `await`。`isAvailable` 已足够——实测中
    /// locale(en-US)/locale(zh-CN) 都受支持，唯一失败项就是 `isAvailable`；
    /// 真正的 locale 不匹配会由 App 自己抛出 `languageUnsupported`。
    func testSimultaneousListeningPressure() throws {
        guard SpeechTranscriber.isAvailable else {
            #if targetEnvironment(simulator)
            throw XCTSkip("""
                跳过真实听写路径：模拟器没有端侧转写器（SpeechTranscriber.isAvailable=false）。
                该路径必须在真机验证；真机上能力缺失会让本用例失败，而不是 skip。
                """)
            #else
            XCTFail("""
                真机 SpeechTranscriber.isAvailable=false：端侧转写能力缺失。
                能力缺失在真机上不是可接受的 skip，请检查设备与语言资源。
                """)
            return
            #endif
        }

        let app = launchApp()

        // XCTest 先跑一次丢弃的暖场，再跑 1 次计时（iterationCount + 1）。
        // 两次窗口都采集字幕：操作者只需在测试运行期间播放，任一次听到即可；
        // 只保留最后一次会因“语音落在暖场”而假失败。
        let options = XCTMeasureOptions()
        options.iterationCount = 1
        var snapshots: [CaptionSnapshot] = []
        measure(metrics: [XCTMemoryMetric(), XCTCPUMetric(), XCTClockMetric()], options: options) {
            enterSimultaneousAndStart(app)
            sleep(20)
            snapshots.append(captureCaptions(app, tag: "AFTER-20S-\(snapshots.count + 1)"))
            tapListeningControl(app)
            app.buttons["nav-home"].tap()
        }

        assertCaptionsProduced(snapshots)
        try assertHomeModuleNavigation(app)
    }

    /// 纯导航覆盖：面对面进出 → 历史进出 → 回到首页。
    /// 不依赖端侧听写，因此在模拟器上也应稳定通过。
    func testHomeModuleNavigation() throws {
        let app = launchApp()
        try assertHomeModuleNavigation(app)
    }

    /// 持久化的未结束任务在重启后恢复时显示「继续任务」提示，且不依赖语音。
    func testRestoredTaskShowsResumePrompt() throws {
        let app = launchApp()
        startMeetingTask(app)
        app.terminate()

        let relaunched = launchApp()
        let meeting = relaunched.buttons["home-module-meeting"]
        XCTAssertTrue(meeting.waitForExistence(timeout: timeout), "home meeting entry missing")
        meeting.tap()

        XCTAssertTrue(
            relaunched.staticTexts["meeting-resume-prompt"].waitForExistence(timeout: timeout),
            "restored unfinished meeting task did not show its resume prompt"
        )
    }

    /// 已推入页面从屏幕左边缘右滑应返回上一级。
    func testSwipeBackFromModule() throws {
        let app = launchApp()
        let f2f = app.buttons["home-module-faceToFace"]
        XCTAssertTrue(f2f.waitForExistence(timeout: timeout), "home faceToFace entry missing")
        f2f.tap()
        XCTAssertTrue(app.buttons["nav-home"].waitForExistence(timeout: timeout), "module page did not open")

        let start = app.coordinate(withNormalizedOffset: CGVector(dx: 0.01, dy: 0.5))
        let end = app.coordinate(withNormalizedOffset: CGVector(dx: 0.75, dy: 0.5))
        start.press(forDuration: 0.05, thenDragTo: end)

        XCTAssertTrue(
            app.buttons["home-module-simultaneous"].waitForExistence(timeout: timeout),
            "edge swipe did not return to home"
        )
    }

    private func assertHomeModuleNavigation(_ app: XCUIApplication) throws {
        // 进出二级页面覆盖：面对面进出、历史进出
        let f2f = app.buttons["home-module-faceToFace"]
        XCTAssertTrue(f2f.waitForExistence(timeout: timeout), "home faceToFace entry missing")
        f2f.tap()
        XCTAssertTrue(app.buttons["nav-home"].waitForExistence(timeout: timeout))
        app.buttons["nav-home"].tap()

        let history = app.buttons["home-history"]
        if !history.waitForExistence(timeout: 5) {
            app.swipeUp()
        }
        XCTAssertTrue(history.waitForExistence(timeout: timeout), "home history entry missing")
        history.tap()
        // 历史页用系统大标题 toolbar（隐藏返回），经 nav-home 回首页
        let historyHome = app.buttons["nav-home"]
        XCTAssertTrue(historyHome.waitForExistence(timeout: timeout), "history nav home missing")
        historyHome.tap()
        XCTAssertTrue(app.buttons["home-module-simultaneous"].waitForExistence(timeout: timeout),
                      "did not return to home")
    }

    /// 会议页新建任务不需要语音；等待任务条变为 active，确保 `startNew` 已落盘。
    private func startMeetingTask(_ app: XCUIApplication) {
        let meeting = app.buttons["home-module-meeting"]
        XCTAssertTrue(meeting.waitForExistence(timeout: timeout), "home meeting entry missing")
        meeting.tap()

        let newTask = app.buttons["taskbar-new-task"]
        XCTAssertTrue(newTask.waitForExistence(timeout: timeout), "new task button missing")
        // Let the restore bootstrap settle so a stale restored task cannot race
        // the new-task tap.
        sleep(1)
        newTask.tap()
        confirmReplaceTaskIfNeeded(app)

        let endTask = app.buttons["taskbar-end-task"]
        XCTAssertTrue(endTask.waitForExistence(timeout: timeout), "end task button missing")
        let deadline = Date().addingTimeInterval(timeout)
        while !endTask.isEnabled && Date() < deadline {
            Thread.sleep(forTimeInterval: 0.1)
        }
        XCTAssertTrue(endTask.isEnabled, "new meeting task was not persisted")
    }

    private func enterSimultaneousAndStart(_ app: XCUIApplication) {
        // 1. 首页 → 同声传译
        let siEntry = app.buttons["home-module-simultaneous"]
        XCTAssertTrue(siEntry.waitForExistence(timeout: timeout), "home simultaneous entry missing")
        siEntry.tap()

        // 2. 方向固定为 English → 中文（幂等：已是该方向时跳过点选）
        setDirection(app, badge: "direction-source", chip: "langchip-english")
        setDirection(app, badge: "direction-target", chip: "langchip-zhHans")
        sleep(8)

        // 3. 新任务（如已有任务会弹确认框，统一处理）
        let newTask = app.buttons["taskbar-new-task"]
        XCTAssertTrue(newTask.waitForExistence(timeout: timeout), "new task button missing")
        newTask.tap()
        confirmReplaceTaskIfNeeded(app)

        // 4. 开始监听，并用控制钮文案变化证明已进入 listening（而非静默失败）
        let micLabelBefore = listeningLabel(app)
        tapListeningControl(app)
        grantPermissionsIfNeeded()
        sleep(3)
        let micLabelAfter = listeningLabel(app)
        print("MIC-LABEL before=[\(micLabelBefore)] after=[\(micLabelAfter)]")
        XCTAssertNotEqual(micLabelBefore, micLabelAfter, "mic tap did not change state; listening never started")
    }

    /// 显式授予麦克风 / 语音识别权限。
    ///
    /// 为什么不能只靠 `addUIInterruptionMonitor`：monitor 只在**下一次交互**时
    /// 才被 XCTest 调用。这里的时序是 —— `tap()` 先落地，App 的
    /// `PermissionService.requestAccess()` 随后才 await 权限弹窗；此后测试直接
    /// `sleep` + 读 label，中间没有任何交互，monitor 永远等不到触发时机，
    /// 断言就会以「按钮文案没变」的形式失败，掩盖真正的「权限没授予」。
    ///
    /// 首次安装会连续弹两个：麦克风 → 语音识别，所以这里循环处理。
    /// 只点明确匹配到白名单文案的按钮，不乱点「不允许」。
    private func grantPermissionsIfNeeded(rounds: Int = 6, timeout: TimeInterval = 8) {
        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        let allowTitles = ["允许", "Allow", "好", "OK", "好，允许"]

        for round in 1...rounds {
            let alert = springboard.alerts.firstMatch
            let found = alert.waitForExistence(timeout: timeout)
            let labels = springboard.alerts.allElementsBoundByIndex.map { $0.label }
            print("PERM-CHECK round=\(round) exists=\(found) alerts=\(labels)")
            guard found else { return }

            let allow = alert.buttons.allElementsBoundByIndex.first { button in
                allowTitles.contains(button.label)
            }
            guard let allow else {
                XCTFail("出现未识别的权限弹窗，按钮文案：\(labels)")
                return
            }
            print("PERM-TAP round=\(round) tapped=\(allow.label)")
            allow.tap()
        }
    }

    private func setDirection(_ app: XCUIApplication, badge: String, chip: String) {
        let badgeButton = app.buttons[badge]
        XCTAssertTrue(badgeButton.waitForExistence(timeout: timeout), "\(badge) missing")
        // 已是目标语言时徽章 label 含该语言名，跳过（避免触发重复的模型准备）
        if badgeButton.label.contains(chipLabel(chip)) { return }
        badgeButton.tap()
        let chipButton = app.buttons[chip]
        XCTAssertTrue(chipButton.waitForExistence(timeout: timeout), "\(chip) missing")
        chipButton.tap()
    }

    private func chipLabel(_ chip: String) -> String {
        switch chip {
        case "langchip-english": return "English"
        case "langchip-zhHans": return "中文"
        case "langchip-japanese": return "日本語"
        case "langchip-korean": return "한국어"
        case "langchip-thai": return "ไทย"
        case "langchip-vietnamese": return "Tiếng Việt"
        default: return chip
        }
    }

    private struct CaptionSnapshot {
        var live = ""
        var history: [String] = []
        var source = ""
    }

    /// Reads and prints the caption column, then returns the labels so the
    /// caller can assert after the measurement block.
    private func captureCaptions(_ app: XCUIApplication, tag: String) -> CaptionSnapshot {
        let live = app.staticTexts.matching(identifier: "caption-live").firstMatch
        let source = app.staticTexts.matching(identifier: "caption-source").firstMatch
        let history = app.staticTexts.matching(identifier: "caption-history").allElementsBoundByIndex

        let snapshot = CaptionSnapshot(
            live: live.exists ? live.label : "",
            history: history.map { $0.label },
            source: source.exists ? source.label : ""
        )

        print("===CAPTIONS-\(tag)-LIVE===")
        print("live: [\(snapshot.live)]")
        print("===CAPTIONS-\(tag)-HISTORY===")
        for line in snapshot.history {
            print("hist: [\(line)]")
        }
        print("===CAPTIONS-\(tag)-SOURCE===")
        print("src: [\(snapshot.source)]")
        print("===CAPTIONS-\(tag)-MIC===")
        print("mic: [\(listeningLabel(app))]")
        return snapshot
    }

    /// The pressure test is the only UI test that observes the real speech
    /// path, so it must fail when no captions or no translation were produced.
    ///
    /// Translation-quality scoring (empty translations, U+FFFD, WER, coverage)
    /// belongs to `tools/fixture-run.sh`, which runs the same pipeline from a
    /// deterministic audio file and asserts `emptyTranslationRows == 0`.
    private func assertCaptionsProduced(_ snapshots: [CaptionSnapshot]) {
        let history = snapshots.flatMap { $0.history }
        XCTAssertFalse(
            history.isEmpty,
            """
            两个 20 秒采集窗口都没有 caption-history：听写/字幕链路没有产出。
            真机运行期间确认 Mac 扬声器在播放语音（见 DuiyiUITests/AGENTS.md §5）。
            """
        )
        XCTAssertTrue(
            history.allSatisfy {
                !$0.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
            },
            "caption-history 含空行"
        )

        // 本用例固定 English → 中文。译文未落定时 displayText 会回退到英文
        // 原文，所以“至少一行含汉字”能区分真译文与回退原文。
        let translatedRows = history.filter {
            $0.range(of: "\\p{Han}", options: .regularExpression) != nil
        }
        XCTAssertFalse(
            translatedRows.isEmpty,
            "有字幕行但没有任何中文译文：翻译链路没有产出"
        )
    }

    private func listeningLabel(_ app: XCUIApplication) -> String {
        if app.buttons["listening-control"].waitForExistence(timeout: 5) {
            return app.buttons["listening-control"].label
        }
        return app.otherElements["listening-control"].label
    }

    // MARK: - helpers

    private func handleSystemAlerts(_ app: XCUIApplication) {
        addUIInterruptionMonitor(withDescription: "system permission") { alert in
            for title in ["允许", "Allow", "好", "OK", "好，允许"] {
                if alert.buttons[title].exists {
                    alert.buttons[title].tap()
                    return true
                }
            }
            return false
        }
    }

    private func confirmReplaceTaskIfNeeded(_ app: XCUIApplication) {
        // beginTask 的二次确认框（confirmationDialog），仅在已有任务时出现
        sleep(1)
        let sheets = app.sheets
        if sheets.count > 0 {
            for button in sheets.buttons.allElementsBoundByIndex {
                let label = button.label
                if label.contains("新任务") || label.contains("New") || label.contains("新建") {
                    button.tap()
                    return
                }
            }
            // 兜底：点 sheet 第一个非取消按钮
            if sheets.buttons.count > 1 {
                sheets.buttons.element(boundBy: 0).tap()
            }
        }
        // 触发一次中断监控（权限弹窗等）
        app.tap()
    }

    private func tapListeningControl(_ app: XCUIApplication) {
        // 先按 button 查，再按其他元素查（ZStack + gesture 的曝光形态按系统版本略有差异）
        if app.buttons["listening-control"].waitForExistence(timeout: timeout) {
            app.buttons["listening-control"].tap()
            return
        }
        let other = app.otherElements["listening-control"]
        XCTAssertTrue(other.waitForExistence(timeout: timeout), "listening control missing")
        other.tap()
    }
}
