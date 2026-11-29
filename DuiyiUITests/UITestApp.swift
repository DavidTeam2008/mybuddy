import XCTest

/// One launch path for every UI test.
///
/// - `-duiyi.onboardingComplete YES` skips the onboarding cover; without it the
///   home buttons exist in the accessibility tree but are not hittable.
/// - `-duiyi.storeFile` redirects SwiftData to a throwaway store
///   (`DebugIsolatedStore`, DEBUG only).
/// - `-duiyi.prefsSuite` redirects UserDefaults to a throwaway suite
///   (`PreferencesStore.makeDefault`, DEBUG only).
///
/// Device runs therefore never seed, delete or reconfigure the developer's
/// real history, language pair or face-to-face turn-mode settings.
enum UITestApp {
    /// File-name-safe identity for one test instance. XCTest creates a new
    /// instance per test method, and the per-instance UUID makes a repeated
    /// run start from an empty isolated store and defaults instead of
    /// restoring the previous run's unfinished task.
    static func isolationID(for testCase: XCTestCase) -> String {
        "\(type(of: testCase))-\(testCase.name)-\(UUID().uuidString)".replacingOccurrences(
            of: "[^A-Za-z0-9_-]+",
            with: "-",
            options: .regularExpression
        )
    }

    static func make(
        storeFile: String,
        prefsSuite: String,
        additionalArguments: [String] = []
    ) -> XCUIApplication {
        let app = XCUIApplication()
        app.launchArguments += [
            "-duiyi.onboardingComplete", "YES",
            "-duiyi.storeFile", storeFile,
            "-duiyi.prefsSuite", prefsSuite,
        ]
        app.launchArguments += additionalArguments
        return app
    }
}
