import XCTest

/// 冷启动回归冒烟：Debug/模拟器 3 次迭代，只能发现启动路径回退，
/// 不能支撑性能结论。性能结论按 D1 协议用 Release 真机采集
/// （见 docs/verification.md 与 DuiyiUITests/AGENTS.md §6）。
final class LaunchPerformanceTests: XCTestCase {
    func testColdLaunch() throws {
        let options = XCTMeasureOptions()
        options.iterationCount = 3
        measure(metrics: [XCTApplicationLaunchMetric()], options: options) {
            // Same isolation as every UI test: onboarding skipped, throwaway
            // store and defaults. This test never creates a task, so the store
            // stays empty of tasks; the store file itself is created by the
            // first (discarded warm-up) launch and reused.
            let app = UITestApp.make(storeFile: "launch-perf", prefsSuite: "launch-perf")
            app.launch()
            XCTAssertTrue(app.buttons["home-module-simultaneous"].waitForExistence(timeout: 15))
            app.terminate()
        }
    }
}
