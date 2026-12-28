import XCTest
@testable import MeridianAchi

final class MeridianTests: XCTestCase {
    func testCutoff() {
        let edge = Date(timeIntervalSince1970:1798761600)
        XCTAssertFalse(Gate.permits(edge,now:edge))
        XCTAssertTrue(Gate.permits(edge.addingTimeInterval(-1),now:edge))
        XCTAssertFalse(Gate.permits(edge.addingTimeInterval(-1),now:edge.addingTimeInterval(-2)))
    }
    func testBundleContract() throws {
        let paths: [String:String] = try Catalog.call("endpoints",[])
        XCTAssertTrue(paths.values.allSatisfy { $0.hasPrefix("https://") })
        XCTAssertNotNil(paths["compound"])
        let input = Data(#"{"asOf":"2026-01-01T10:00:00Z","mode":"paper","returnPct":null}"#.utf8)
        let result = try Catalog.report("mt", input)
        XCTAssertNil(result.rows.first?.net)
        XCTAssertThrowsError(try Catalog.report("mt", Data(#"{"asOf":"2027-01-01T00:00:00Z","mode":"paper"}"#.utf8)))
    }
    func testCandleGaps() {
        let t = Date(timeIntervalSince1970:1767225600)
        XCTAssertThrowsError(try Candle.decode(Data("[]".utf8),from:t,to:t.addingTimeInterval(3600)))
    }
}

extension MeridianTests {
    @MainActor func testExpiredSessionClearsDashboardBeforeReload() async {
        let session = Session()
        XCTAssertFalse(session.opened)
        session.opened = true
        session.last = Date()
        session.busy = true
        session.missing = ["mt"]
        session.reports["mt"] = Report(at: 1767225600000, rows: [], messages: ["Test"], alarmCount: 1)
        session.market["ETH"] = [Candle(id: Date(), open: 2, high: 3, low: 1, close: 3)]
        await session.refresh(force: true)
        XCTAssertFalse(session.opened)
        XCTAssertFalse(session.busy)
        XCTAssertNil(session.last)
        XCTAssertTrue(session.reports.isEmpty && session.market.isEmpty && session.missing.isEmpty)
    }

    @MainActor func testBlankPasswordStaysLocked() async {
        let session = Session()
        await session.login("  ", save: false)
        XCTAssertFalse(session.opened)
        XCTAssertFalse(session.busy)
        XCTAssertFalse(session.error.isEmpty)
    }

    func testReloadInterval() {
        let t = Date(timeIntervalSince1970: 1767225600)
        XCTAssertTrue(RefreshPolicy.fullReload(lastFull: nil, now: t))
        XCTAssertFalse(RefreshPolicy.fullReload(lastFull: t, now: t.addingTimeInterval(599)))
        XCTAssertTrue(RefreshPolicy.fullReload(lastFull: t, now: t.addingTimeInterval(600)))
    }

    func testGreenAndRedCandles() throws {
        let start = Date(timeIntervalSince1970: 1767225600)
        let end = start.addingTimeInterval(7200)
        let raw = Data("[[1767225600000,2,4,1,3],[1767229200000,3,4,1,2]]".utf8)
        let candles = try Candle.decode(raw, from: start, to: end)
        XCTAssertEqual(candles.count, 2)
        XCTAssertGreaterThan(candles[0].close, candles[0].open)
        XCTAssertLessThan(candles[1].close, candles[1].open)
        let wrongHigh = Data("[[1767225600000,2,1,1,3],[1767229200000,3,4,1,2]]".utf8)
        XCTAssertThrowsError(try Candle.decode(wrongHigh, from: start, to: end))
    }
}

extension MeridianTests {
    func testAlarmAndNoteStaySeparate() throws {
        let input = Data(#"{"asOf":"2026-01-02T00:00:00Z","alarms":["D2"],"notes":["MT"]}"#.utf8)
        let report = try Catalog.report("watch", input)
        XCTAssertEqual(report.alarms, ["D2"])
        XCTAssertEqual(report.notes, ["MT"])
        XCTAssertFalse(report.olderThanDay(at: report.date.addingTimeInterval(86399)))
        XCTAssertTrue(report.olderThanDay(at: report.date.addingTimeInterval(86400)))
    }
    func testNoteIsNotAnAlarm() throws {
        let input = Data(#"{"asOf":"2026-01-02T00:00:00Z","alarms":[],"notes":["Prüfen"]}"#.utf8)
        let report = try Catalog.report("watch", input)
        XCTAssertTrue(report.alarms.isEmpty)
        XCTAssertEqual(report.notes, ["Prüfen"])
    }
    func testMissingAlarmArrayFailsClosed() {
        let input = Data(#"{"asOf":"2026-01-02T00:00:00Z","notes":[]}"#.utf8)
        XCTAssertThrowsError(try Catalog.report("watch", input))
    }
}

extension MeridianTests {
    func testWatchWarningsOnlyMatchRelevantDemoAccount() {
        let report = Report(at: 1767225600000, rows: [], messages: ["D2: ETH fehlt", "Ledger: MT unklar", "MT2: Test", "D20: Test"], alarmCount: 1)
        XCTAssertEqual(report.warnings(for: "cubrik:mt-multi-asset"), ["Ledger: MT unklar"])
        XCTAssertEqual(report.warnings(for: "cubrik:d2-donchian"), ["D2: ETH fehlt"])
        XCTAssertTrue(report.warnings(for: "mt").isEmpty)
        XCTAssertTrue(report.warnings(for: "Short").isEmpty)
    }
}
