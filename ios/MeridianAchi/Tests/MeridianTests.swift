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
