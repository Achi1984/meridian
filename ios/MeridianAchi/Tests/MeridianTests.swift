import JavaScriptCore
import CryptoKit
import XCTest
@testable import MeridianAchi

final class MeridianTests: XCTestCase {
    func testM6OperationIsNotPositionCountOrProfit() throws {
        let data = Data(#"{"id":"v12-winners140:ALGO 120","name":"ALGO 120","unit":"USDT","group":"V12","at":100000,"open":0,"net":-20,"operation":"observing"}"#.utf8)
        let a = try JSONDecoder().decode(Account.self,from:data)
        XCTAssertEqual(a.operationAt(a.date,missing:[]), .observing)
        XCTAssertEqual(a.operationAt(a.date,missing:["v12-winners140"]), .gap)
        XCTAssertEqual(a.operationAt(a.date.addingTimeInterval(3600),missing:[]), .gap)
        XCTAssertEqual(PaperOperation.assess("running",age:0,failed:false), .running)
        XCTAssertEqual(PaperOperation.assess("bars",age:500,failed:false), .bars)
        XCTAssertEqual(PaperOperation.assess("bars",age:3600,failed:false), .gap)
        XCTAssertEqual(PaperOperation.assess("paused",age:0,failed:false), .paused)
        XCTAssertEqual(PaperOperation.assess("retired",age:90000,failed:false), .stopped)
        XCTAssertEqual(PaperOperation.assess("observing",age:-1,failed:false), .gap)
        XCTAssertEqual(PaperOperation.assess(nil,age:10,failed:false), .unknown)
        XCTAssertEqual(PaperOperation.assess("fresh",age:10,failed:false), .unknown)
    }
    func testStopMemoDirectionAndProfitSide() throws {
        let now = Date()
        let m = try XCTUnwrap(StopMemo.parse("ABC-M Short 100,5 99 104",at:now,order:nil))
        XCTAssertEqual(m.edge,1.5)
        XCTAssertEqual(m.buffer,5)
        XCTAssertFalse(m.matches(nil,now:now))
        XCTAssertNotNil(StopMemo.parse("XYZ LONG 100 102 95",at:now,order:nil))
        for bad in ["ABC SHORT 100 102 105","ABC SHORT 100 98 99","ABC LONG 100 99 98","ABC LONG 100 100 95","ABC LONG 100 nan 95","ABC LONG 1.000,00 1100 900"] {
            XCTAssertNil(StopMemo.parse(bad,at:now,order:nil))
        }
    }
    func testMemoNeverReplacesExchangeWarning() throws {
        let now = Date(timeIntervalSince1970:1798502400)
        let t = now.timeIntervalSince1970*1000
        let m = try XCTUnwrap(StopMemo.parse("ABC SHORT 100 98 104",at:now,order:"A"))
        let row = Depot.Margin.Row(id:"A",token:"ABC",category:"x",value:0)
        let current = Depot.Margin(observed:t,rows:[row])
        XCTAssertTrue(m.matches(current,now:now))
        XCTAssertFalse(m.matches(.init(observed:t,rows:[row,row]),now:now))
        XCTAssertFalse(m.matches(.init(observed:t,rows:[.init(id:"B",token:"ABC",category:"x",value:0)]),now:now))
        XCTAssertFalse(m.matches(current,now:now.addingTimeInterval(900)))
        var series = VenueSeries()
        series.stopMemo = m
        var restored = try JSONDecoder().decode(VenueSeries.self,from:JSONEncoder().encode(series))
        XCTAssertEqual(restored.stopMemo,m)
        restored.prune(now:now.addingTimeInterval(86400))
        XCTAssertNil(restored.stopMemo)
        let alert = Depot.Risk.Alert(symbol:"ABC",side:"SHORT",distance:4,kind:"position",mark:100,boundary:104)
        let risk = Depot.Risk(checked:t,count:1,full:true,alerts:[alert])
        var center = RiskCenter()
        XCTAssertTrue(center.ingest(risk,at:now,elapsedMS:1))
        XCTAssertEqual(center.status(now),.alert)
    }
    func testCompletePortfolioPersistsWithoutServerHistory() throws {
        let t = 1798502400000.0
        var series = VenueSeries()
        func record(_ dt: Double, names: [String] = ["Pionex","Ledger","OKX"], expired: Bool = false) {
            let at = t + dt
            let rows = names.map { Depot.Venue(name:$0,at:at,until:expired ? at : at+120000,usd:50) }
            let depot = Depot(accounts:rows,history:[],holdings:[],pricedAt:at,fx:nil,fxUntil:nil,risk:nil,pionexHistory:[])
            series.record(depot,now:Date(timeIntervalSince1970:at/1000))
        }
        record(0); record(0); record(120000)
        record(240000,names:["Pionex","Ledger"])
        record(360000,names:["OKX","OKX","Ledger"])
        record(480000,expired:true)
        let now = Date(timeIntervalSince1970:t/1000+500)
        let saved = try JSONDecoder().decode(VenueSeries.self,from:JSONEncoder().encode(series))
        let rows = saved.portfolio([],now:now)
        XCTAssertEqual(rows.map { $0.value },[150,150])
        XCTAssertNil(rows.first?.flow)
        let merged = saved.portfolio([DailyReturn(at:t,value:155,flow:3)],now:now)
        XCTAssertEqual(merged.map { $0.value },[155,150])
        XCTAssertEqual(merged.first?.flow,3)
        XCTAssertTrue(saved.portfolio([],now:now.addingTimeInterval(31*86400)).isEmpty)
    }
    func testOwnerGuidanceForIncompleteAndExpiredRisk() {
        XCTAssertTrue(RiskCenter.Status.incomplete.guidance(nil).contains("Pionex"))
        XCTAssertTrue(RiskCenter.Status.expired.guidance(nil).contains("aktualisieren"))
        XCTAssertTrue(RiskCenter.Status.alert.titleForOwner(5).contains("5 %"))
    }
    func testLiteCoverageIsIndependentOfWalletFreshness() throws {
        let js = try XCTUnwrap(JSContext())
        let source = try XCTUnwrap(Bundle.main.url(forResource:"Catalog",withExtension:"js"))
        js.evaluateScript(try String(contentsOf:source,encoding:.utf8))
        js.evaluateScript("Date.now = () => 1798761602000")
        let raw = """
        {"private":true,"data":{
          "pionexAccount":{"walletStatus":"OK","walletObservedAt":1798761600000,"wallet":{"totalInUsdt":1},
            "liteSources":{"contracts":0,"list":"NULL_RESULTS","accountDetail":"NULL_POSITIONS","id":"OMIT_ME"}},
          "pionexAccountSync":{"status":"OK","lastAttemptAt":1798761600000,"lastSuccessAt":1798761600000},
          "pionexLiquidationMonitor":{"checkedAt":1798761600000,"attemptAt":1798761600000,"thresholdPct":10,
            "coverageComplete":false,"status":"PARTIAL","alerts":[],"checkedCount":11,"unknownCount":1,
            "unknownReasons":{"LITE_SYMBOL":1},"liteCoverage":{"total":1,"checked":0}}}}
        """
        let fn = try XCTUnwrap(js.objectForKeyedSubscript("depotProjection"))
        let body = try XCTUnwrap(fn.call(withArguments:[raw,"","","","","1798761600000",""])?.toString())
        XCTAssertFalse(body.contains("OMIT_ME"))
        let depot = try JSONDecoder().decode(Depot.self,from:Data(body.utf8))
        let start = Date(timeIntervalSince1970:1798761600)
        let risk = try XCTUnwrap(depot.currentRisk(start.addingTimeInterval(2)))
        XCTAssertEqual(depot.healthCode,"FRESH")
        XCTAssertFalse(risk.full)
        XCTAssertEqual(risk.openCount,1)
        let gap = try XCTUnwrap(risk.liteGap)
        XCTAssertEqual(gap.checked,0)
        XCTAssertEqual(gap.total,1)
        XCTAssertTrue(gap.explanation(start.addingTimeInterval(899)).contains("Bot-Liste"))
        XCTAssertFalse(gap.explanation(start.addingTimeInterval(900)).contains("Bot-Liste"))
        XCTAssertNil(depot.currentRisk(start.addingTimeInterval(1800)))
    }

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
        XCTAssertThrowsError(try Catalog.report("mt", Data(#"{"asOf":"2999-01-01T00:00:00Z","mode":"paper"}"#.utf8)))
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

extension MeridianTests {
    func testLegacyLongFixedLivesInArchive() throws {
        let t = 1767225600000
        let legacy:[[String:Any]] = ["Long","Short"].map { side in
            ["branch":"legacy-"+side+"-fixed","name":"BTC "+side+" fixed","role":"legacy","observed_ms":t,"health":"fresh"]
        }
        let body:[String:Any] = ["as_of_ms":t,"accounts":[],"legacy":legacy]
        let report = try Catalog.report("v12-winners140", JSONSerialization.data(withJSONObject:body))
        XCTAssertEqual(report.rows.map { $0.group },["Archiv","Vergleich"])
    }

    func testMatchedV12Comparison() throws {
        let t = 1767225600000
        let now = Date(timeIntervalSince1970: Double(t)/1000)
        var rows = [[String:Any]]()
        for i in 0...8 {
            let profit = i == 1 ? 20 : 10
            let base = i == 2 ? 5000 : 1000
            let item: [String:Any] = [
                "branch":"v12-test-\(i)", "version":"test", "family": i == 3 ? "basket" : "single",
                "initial_usdt":base, "total_net_usdt":profit, "equity_usdt":base + profit + (i == 4 ? 1 : 0),
                "role": i == 5 ? "forward" : "paper", "health":"fresh", "closed": i == 6 ? 0 : 2,
                "observed_ms": t - (i == 7 ? 1000 : 0), "start_ms": t - (i == 8 ? 60000 : 120000)
            ]
            rows.append(item)
        }
        let body: [String:Any] = ["as_of_ms":t, "accounts":rows, "legacy":[]]
        let report = try Catalog.report("v12-winners140", JSONSerialization.data(withJSONObject: body))
        let groups = Comparison.matched(report, now: now)
        XCTAssertEqual(groups.count, 1)
        XCTAssertEqual(groups.first?.rows.compactMap(\.netPct), [2.0,1.0])
        XCTAssertNil(groups.first?.rows.first?.reportedCost)
        XCTAssertTrue(Comparison.matched(report, now: now.addingTimeInterval(86400)).isEmpty)
    }

    func testClosedPerformanceAndUnknownFees() throws {
        let raw = #"{"id":"Short","name":"BTC","group":"Paper","unit":"USDT","at":1767225600000,"started":1767225500000,"initial":1000,"trades":[{"at":1767225580000,"net":-110},{"at":1767225520000,"net":100,"fee":2}]}"#
        let account = try JSONDecoder().decode(Account.self, from: Data(raw.utf8))
        XCTAssertEqual(account.balances.map(\.balance), [1000,1100,990])
        XCTAssertEqual(try XCTUnwrap(account.closedDrawdown), 10, accuracy: 0.0001)
        XCTAssertNil(account.closedFees)
    }
}

extension MeridianTests {
    func testBarometerDatesAndCriteria() throws {
        let raw = #"{"day":1767312000000,"asof":"2026-01-01","fetched":1767315600000,"phase":"bear","score":7.74,"count":42,"btc30":-17,"ethbtc30":15,"breadth7":11,"beat_btc90":38,"criteria":{"btc30":true,"ethbtc30":true,"breadth7":true,"beat_btc90":false},"passed":3,"watch":false}"#
        let report = try Catalog.report("barometer", Data(raw.utf8))
        let pulse = try XCTUnwrap(report.pulse)
        XCTAssertEqual(pulse.title, "Bärenmarkt")
        XCTAssertEqual(pulse.passed, 3)
        XCTAssertEqual(pulse.values, [-17,15,11,38])
        XCTAssertTrue(report.rows.isEmpty)
        XCTAssertFalse(pulse.stale(fetched: report.date, now: report.date.addingTimeInterval(107999)))
        XCTAssertTrue(pulse.stale(fetched: report.date, now: report.date.addingTimeInterval(108000)))
        for (old, new) in [("7.74","110"),("1767315600000","32472144000000"),("2026-01-01","2026-01-03"),("false}","true}")] {
            let input = raw.replacingOccurrences(of: old, with: new)
            XCTAssertThrowsError(try Catalog.report("barometer", Data(input.utf8)))
        }
    }
}

extension MeridianTests {
    func testViennaBoundaryAndFunding() throws {
        let raw = #"{"id":"Short","name":"BTC","group":"Paper","unit":"USDT","at":1767315600000,"through":1767315600000,"started":1767225600000,"initial":1000,"trades":[{"at":1767308399000,"net":20,"fee":2},{"at":1767308400000,"net":-10,"fee":1,"funding":-0.5}]}"#
        let account = try JSONDecoder().decode(Account.self, from: Data(raw.utf8))
        let day = try XCTUnwrap(ClosedPeriod(account, period: .day))
        XCTAssertEqual(day.points.first?.balance, 1020)
        XCTAssertEqual(day.net, -10)
        XCTAssertEqual(day.sum(\.funding), -0.5)
        for period in [ReportingPeriod.week, .month, .all] {
            let item = try XCTUnwrap(ClosedPeriod(account, period: period))
            XCTAssertEqual(item.net, 10)
            XCTAssertNil(item.sum(\.funding))
            XCTAssertEqual(item.partial, period != .all)
        }
    }

    func testWatchNoticeRequiresNewAlarm() {
        let now = Date(timeIntervalSince1970: 1767315600)
        let old = Report(at: 1767315500000, rows: [], messages: [], alarmCount: 0)
        let alert = Report(at: 1767315600000, rows: [], messages: ["Private"], alarmCount: 1)
        XCTAssertNil(WatchNotice(previous: nil, current: alert, now: now))
        XCTAssertNil(WatchNotice(previous: alert, current: alert, now: now))
        XCTAssertNil(WatchNotice(previous: old, current: alert, now: Gate.cutoff))
        XCTAssertFalse(WatchNotice(previous: old, current: alert, now: now)?.body.contains("Private") ?? true)
    }

    func testWLDLedgerAndMTSeries() throws {
        let raw = #"{"observed_ms":1767315600000,"start_ms":1767225600000,"rules":{"initial_usdt":1000},"accounts":{"baseline":{"trades":1,"net":2,"total_net":3,"equity":1003,"ledger":[{"exit_bar_ms":1767312000000,"net":2,"fees":0.1,"slippage":0.05,"funding_paid":0.2}]}}}"#
        let report = try Catalog.report("wld-breakout-forward", Data(raw.utf8))
        let row = try XCTUnwrap(report.rows.first)
        XCTAssertEqual(row.net, 3)
        XCTAssertEqual(row.trades?.first?.funding, -0.2)
        XCTAssertEqual(ClosedPeriod(row, period: .all)?.net, 2)
        let mt = #"{"asOf":"2026-01-02T03:00:00Z","mode":"paper","curve":[["2026-01-01",1],["2026-01-02",1.01]]}"#
        let values = try Catalog.report("mt", Data(mt.utf8))
        XCTAssertEqual(try XCTUnwrap(values.rows.first?.daily?.last?.value), 1, accuracy: 0.0001)
    }
}

extension MeridianTests {
    func testDepotProjectionAndExpiry() throws {
        let now = Int(Date().timeIntervalSince1970*1000)-5000
        let date = Date(timeIntervalSince1970: Double(now)/1000)
        let raw = """
        {"private":true,"data":{"portfolio":{"pionexEquityUsd":80,"pionexEquityCurrency":"USD","pionexEquityUpdatedAt":\(now),"ledgerManualSnapshot":{"source":"USER_MANUAL_SNAPSHOT","observedAt":"2026-01-01T10:00:00.000Z","holdings":[{"symbol":"BTC","quantity":"0.01"}]},"manualVenueBalances":[{"venue":"OKX","source":"OKX_READ_API_ASSET_VALUATION","updatedAt":\(now),"valueUsd":20}]},"pionexLiquidationMonitor":{"checkedAt":\(now),"thresholdPct":10,"coverageComplete":false,"status":"PARTIAL","alerts":[],"checkedCount":1,"unknownCount":1}}}
        """
        let prices = #"[{"symbol":"BTCUSDT","price":"50000"}]"#
        let usd = "{\"price\":\"1\",\"time\":\(now)}"
        let eur = "{\"price\":\"0.9\",\"time\":\(now)}"
        let depot: Depot = try Catalog.call("depotProjection", [raw,"",prices,usd,eur,String(now)])
        XCTAssertEqual(depot.total(date),600)
        XCTAssertEqual(depot.rate(date,euro:true),0.9)
        XCTAssertEqual(depot.currentRisk(date)?.full,false)
        XCTAssertNil(depot.currentRisk(date.addingTimeInterval(1801)))
        XCTAssertNil(depot.total(date.addingTimeInterval(181)))
        XCTAssertNil(depot.total(date.addingTimeInterval(901)))
        let missing: Depot = try Catalog.call("depotProjection", [raw,"","",usd,eur,String(now)])
        XCTAssertNil(missing.total(date))
        XCTAssertEqual(missing.accounts.first?.usd,80)
        XCTAssertEqual(missing.holdings.first?.quantity,"0.01")
    }
    func testCredentialsStayOnPrivateReadPaths() async {
        for url in ["https://api.exchange.coinbase.com/products/USDT-USD/ticker",
                    "https://data-api.binance.vision/api/v3/ticker/price",
                    "https://\(Reader.gateway)/api/private/dashboard?other=1"] {
            do {
                _ = try await Reader.read(url,password:"invalid-test-value")
                XCTFail("Unexpected request")
            } catch Failure.denied {} catch { XCTFail("Unexpected error") }
        }
    }
}

extension MeridianTests {
    func testSessionSeriesUsesSeparateSourceTimesAndIgnoresDuplicates() {
        let t = 1768000000000.0
        let now = Date(timeIntervalSince1970:t/1000)
        var series = VenueSeries()
        func sample(_ stamp:Double) -> Depot {
            let venues = [
                Depot.Venue(name:"OKX",at:t-300000,until:t+900000,usd:200),
                Depot.Venue(name:"Ledger",at:t-800000,until:t+900000,usd:500),
                Depot.Venue(name:"Pionex",at:t,until:t-1,usd:100)]
            return Depot(accounts:venues,history:[],holdings:[],pricedAt:stamp,fx:nil,fxUntil:nil,risk:nil,pionexHistory:[])
        }
        for stamp in [t-120000,t,t,t-60000,t+1000] {
            series.record(sample(stamp),now:now)
        }
        XCTAssertEqual(series.points("Ledger").map { $0.at },[t-120000,t])
        XCTAssertEqual(series.points("OKX").count,1)
        XCTAssertTrue(series.points("Pionex").isEmpty)
        series.record(sample(t),now:Gate.cutoff)
        XCTAssertTrue(series.points("Ledger").isEmpty)
    }
    func testChartNearestUsesObservedPointsOnly() {
        let points = [DailyReturn(at:1000,value:40),DailyReturn(at:4000,value:20)]
        XCTAssertNil(VenueSeries.nearest(nil,in:points))
        XCTAssertNil(VenueSeries.nearest(Date(),in:[]))
        XCTAssertEqual(VenueSeries.nearest(Date(timeIntervalSince1970:3),in:points)?.value,20)
    }
    func testArchiveSeparatesTradingFromSpotAndCarriesAlertPrices() throws {
        let t = Int(Date().timeIntervalSince1970*1000)-5000
        let raw = """
        {"private":true,"data":{"pionexLiquidationMonitor":{"checkedAt":\(t),"thresholdPct":10,"coverageComplete":true,"status":"ALERT","alerts":[{"symbol":"BTC","kind":"position","side":"LONG","distancePct":8,"liquidationPrice":92,"markPrice":100}],"checkedCount":1,"unknownCount":0}}}
        """
        let history = """
        {"version":"7.64-CANONICAL-PORTFOLIO-HISTORY-V3","source":"POSTGRES_CANONICAL_HISTORY","points":[{"timestamp":\(t),"totalUsd":100,"spotUsd":70,"tradingUsd":30,"sourceStatus":{"spot":"STRICT_AUTHORITY","trading":"PIONEX_EQUITY","tradingFresh":true,"tradingAuthorityVersion":"PIONEX_FRESH_V1","tradingSource":"TEST","tradingUpdatedAt":\(t)}}],"rawPointCount":1,"excludedIncompletePoints":0}
        """
        let depot: Depot = try Catalog.call("depotProjection",[raw,history,"","","",String(t)])
        XCTAssertEqual(depot.history.first?.value,100)
        XCTAssertEqual(depot.pionexHistory.first?.value,30)
        XCTAssertEqual(depot.risk?.alerts.first?.boundary,92)
        XCTAssertEqual(depot.risk?.alerts.first?.mark,100)
        let bad = history.replacingOccurrences(of:"PIONEX_EQUITY",with:"UNVERIFIED")
        let missing: Depot = try Catalog.call("depotProjection",[raw,bad,"","","",String(t)])
        XCTAssertTrue(missing.pionexHistory.isEmpty)
    }
}

extension MeridianTests {
    func testReadAndVerifyAreDistinct() {
        XCTAssertEqual(Reader.accept(verification:false),"application/json")
        XCTAssertEqual(Reader.accept(verification:true),"application/vnd.meridian.access+json")
        XCTAssertTrue(Reader.monthURL.hasSuffix("?range=1m"))
    }
    func testDietzWithDepositAndWithdrawal() throws {
        let start = DailyReturn(at:1,value:100,flow:10)
        let middle = DailyReturn(at:2,value:150,flow:60)
        let end = DailyReturn(at:3,value:140,flow:40)
        let result = try XCTUnwrap(FlowResult([start,middle,end]))
        XCTAssertEqual(result.net,30)
        XCTAssertEqual(result.change,10)
        XCTAssertEqual(result.percent,8)
        XCTAssertNil(FlowResult([start,DailyReturn(at:2,value:150),end]))
        XCTAssertNil(FlowResult([end,start]))
        XCTAssertNil(FlowResult([DailyReturn(at:1,value:0,flow:0),end])?.percent)
    }
    func testRiskLightRequiresCoverage() {
        XCTAssertEqual(RiskLight(nil),.amber)
        XCTAssertEqual(RiskLight(Depot.Risk(checked:1,count:0,full:true,alerts:[])),.amber)
        XCTAssertEqual(RiskLight(Depot.Risk(checked:1,count:1,full:false,alerts:[])),.amber)
        XCTAssertEqual(RiskLight(Depot.Risk(checked:1,count:1,full:true,alerts:[])),.green)
        let alert = Depot.Risk.Alert(symbol:"BTC",side:"LONG",distance:8,kind:"position",mark:100,boundary:92)
        XCTAssertEqual(RiskLight(Depot.Risk(checked:1,count:1,full:false,alerts:[alert])),.red)
    }
    func testDeviceHistoryRoundTripAndIsolation() throws {
        let file = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        let store = DeviceHistory(url:file,key:SymmetricKey(size:.bits256))
        defer { try? store.remove() }
        var state = VenueSeries()
        let now = Date()
        let t = now.timeIntervalSince1970*1000 - 2000
        let venue = Depot.Venue(name:"OKX",at:t,until:t+900000,usd:42)
        let depot = Depot(accounts:[venue],history:[],holdings:[],pricedAt:t,fx:nil,fxUntil:nil,risk:nil,pionexHistory:[])
        state.record(depot,now:now)
        try store.save(state)
        let loaded = try store.load(now:now)
        XCTAssertEqual(loaded.points("OKX").first?.value,42)
        XCTAssertTrue(loaded.points("Ledger").isEmpty)
        XCTAssertThrowsError(try DeviceHistory(url:file,key:SymmetricKey(size:.bits256)).load(now:now))
        XCTAssertNoThrow(try store.load(now:Gate.cutoff))
        try store.remove()
        XCTAssertTrue(try store.load(now:now).points("OKX").isEmpty)
    }
    func testMonthlyArchiveAndFlowValidation() throws {
        let t = Int(Date().timeIntervalSince1970*1000)-5000
        let raw = """
        {"version":"7.64-CANONICAL-PORTFOLIO-HISTORY-V3","source":"POSTGRES_CANONICAL_HISTORY","points":[{"timestamp":\(t),"totalUsd":100,"spotUsd":70,"tradingUsd":30,"cumulativeCashflowUsd":25,"cashflowAdjustedTotalUsd":75,"sourceStatus":{"spot":"STRICT_AUTHORITY","trading":"PIONEX_EQUITY","tradingFresh":true,"tradingAuthorityVersion":"PIONEX_FRESH_V1","tradingSource":"TEST","tradingUpdatedAt":\(t)}}],"rawPointCount":1,"excludedIncompletePoints":0}
        """
        let shell = #"{"private":true,"data":{}}"#
        let d: Depot = try Catalog.call("depotProjection",[shell,raw,"","","",String(t),raw])
        XCTAssertEqual(d.history.count,1)
        XCTAssertEqual(d.history.first?.flow,25)
        XCTAssertNil(d.pionexHistory.first?.flow)
        let bad = raw.replacingOccurrences(of:"TotalUsd\":75",with:"TotalUsd\":77")
        let m: Depot = try Catalog.call("depotProjection",[shell,"","","","",String(t),bad])
        XCTAssertEqual(m.history.count,1)
        XCTAssertNil(m.history.first?.flow)
    }
}

extension MeridianTests {
    func testPaperCursorAndFlatTrade() throws {
        let raw = #"{"id":"Short","name":"BTC","group":"Paper","unit":"USDT","at":1767315600000,"through":1767315600000,"started":1767225600000,"initial":1000,"closed":3,"trades":[{"at":1767308399000,"net":20},{"at":1767308400000,"net":-10},{"at":1767308400000,"net":0}]}"#
        let row = try JSONDecoder().decode(Account.self,from:Data(raw.utf8))
        let all = try XCTUnwrap(ClosedPeriod(row,period:.all))
        XCTAssertEqual(all.wins,1)
        XCTAssertEqual(try XCTUnwrap(all.winRate),100.0/3,accuracy:0.00001)
        XCTAssertNil(all.selected(nil))
        XCTAssertEqual(all.selected(Date(timeIntervalSince1970:1767308399.5))?.balance,1020)
        XCTAssertEqual(all.selected(Date(timeIntervalSince1970:1767308400))?.balance,1010)
        XCTAssertEqual(ClosedPeriod(row,period:.day)?.winRate,0)
        let incomplete = raw.replacingOccurrences(of:"closed\":3",with:"closed\":4")
        XCTAssertNil(ClosedPeriod(try JSONDecoder().decode(Account.self,from:Data(incomplete.utf8)),period:.all))
    }
    func testOpenPaperTradeDoesNotCountAsWin() throws {
        let raw = #"{"instrument":"WLD-USDT-SWAP","observed_ms":1767315600000,"start_ms":1767225600000,"rules":{"initial_usdt":1000},"accounts":{"baseline":{"trades":0,"net":0,"total_net":3,"equity":1003,"ledger":[],"unrealized_net":3,"position":{"side":-1,"entryAt":1767312000000,"entryFill":0.25,"quantity":100,"stop":0.26,"target":0.22,"entry_catchup":true}}}}"#
        func decode(_ text:String) throws -> Account {
            let report = try Catalog.report("wld-breakout-forward",Data(text.utf8))
            return try XCTUnwrap(report.rows.first)
        }
        let row = try decode(raw)
        XCTAssertEqual(row.open,1)
        XCTAssertEqual(row.position?.side,"SHORT")
        XCTAssertEqual(row.position?.unrealized,3)
        XCTAssertTrue(row.position?.catchup == true)
        XCTAssertNil(try XCTUnwrap(ClosedPeriod(row,period:.all)).winRate)
        XCTAssertNil(try decode(raw.replacingOccurrences(of:"1767312000000",with:"1798761600000")).position)
        XCTAssertNil(try decode(raw.replacingOccurrences(of:"0.25",with:"-1")).open)
    }
}

extension MeridianTests {
    func testDepotModeAtUTCTransition() {
        let edge = Gate.cutoff
        let before = edge.addingTimeInterval(-1)
        XCTAssertFalse(Gate.depotOnly(at:before))
        XCTAssertEqual(Gate.deadline(from:before),edge)
        XCTAssertFalse(Gate.depotOnly(at:edge))
        XCTAssertEqual(Gate.deadline(from:edge),edge.addingTimeInterval(900))
        XCTAssertTrue(Gate.depotDate(edge,now:edge))
        XCTAssertFalse(Gate.depotDate(edge,now:before))
        XCTAssertFalse(Gate.permits(edge,now:edge.addingTimeInterval(1)))
        XCTAssertFalse(Gate.depotOnly(at:edge.addingTimeInterval(366*86400)))
    }

    func testClosedSpotPaths() {
        let end = Int64(Gate.cutoff.timeIntervalSince1970)*1000
        let path = "https://api.binance.com/api/v3/klines?interval=1h&limit=168&symbol=SOLUSDT&startTime=\(end-604800000)&endTime=\(end-1)"
        XCTAssertTrue(Reader.allows(path,authenticated:false,now:Gate.cutoff))
        XCTAssertFalse(Reader.allows(path,authenticated:true,now:Gate.cutoff))
        XCTAssertFalse(Reader.allows(path+"&extra=1",authenticated:false,now:Gate.cutoff))
        XCTAssertTrue(Reader.allows(path.replacingOccurrences(of:"SOL",with:"XRP"),authenticated:false,now:Gate.cutoff))
        XCTAssertFalse(Reader.allows(path.replacingOccurrences(of:"SOL",with:"XYZ"),authenticated:false,now:Gate.cutoff))
        let future = path.replacingOccurrences(of:String(end-1),with:String(end+3599999))
            .replacingOccurrences(of:String(end-604800000),with:String(end-601200000))
        XCTAssertFalse(Reader.allows(future,authenticated:false,now:Gate.cutoff))
    }

    func testRollingNetworkPaths() throws {
        let sources:[String:String] = try Catalog.call("endpoints",["1798761600000"])
        XCTAssertFalse(sources.isEmpty)
        for t in [Gate.cutoff,Gate.cutoff.addingTimeInterval(86400)] {
            XCTAssertNil(sources["v4-funding-spread-stage-b"])
            for path in sources.values {
                XCTAssertTrue(Reader.allows(path,authenticated:false,now:t))
                XCTAssertFalse(Reader.allows(path,authenticated:true,now:t))
                XCTAssertFalse(Reader.allows(path+"?other",authenticated:false,now:t))
            }
            for path in ["https://raw.githubusercontent.com/Achi1984/meridian/v12-data/output/report.json","https://api.binance.com/api/v3/klines",Reader.ledgerQuotes+"?symbol=BTCUSDT",Reader.dashboardURL+"/other"] {
                XCTAssertFalse(Reader.allows(path,authenticated:false,now:t))
                XCTAssertFalse(Reader.allows(path,authenticated:true,now:t))
            }
            for path in [Reader.dashboardURL,Reader.historyURL,Reader.monthURL] {
                XCTAssertTrue(Reader.allows(path,authenticated:true,now:t))
                XCTAssertFalse(Reader.allows(path,authenticated:false,now:t))
            }
            for path in [Reader.usdQuote,Reader.eurQuote,Reader.ledgerQuotes] {
                XCTAssertTrue(Reader.allows(path,authenticated:false,now:t))
                XCTAssertFalse(Reader.allows(path,authenticated:true,now:t))
            }
        }
    }

    func testIsolatedClockPrivateDepotAndMonitoring() throws {
        let js = try XCTUnwrap(JSContext())
        let source = try XCTUnwrap(Bundle.main.url(forResource:"Catalog",withExtension:"js"))
        js.evaluateScript(try String(contentsOf:source,encoding:.utf8))
        js.evaluateScript("Date.now = () => 1798761602000")
        let raw = """
        {"private":true,"data":{"portfolio":{"pionexEquityUsd":80,"pionexEquityCurrency":"USD","pionexEquityUpdatedAt":1798761600000,"ledgerManualSnapshot":{"source":"USER_MANUAL_SNAPSHOT","observedAt":"2027-01-01T00:00:00.000Z","holdings":[{"symbol":"BTC","quantity":"0.01"}]},"manualVenueBalances":[{"venue":"OKX","source":"OKX_READ_API_ASSET_VALUATION","updatedAt":1798761600000,"valueUsd":20}]},"pionexLiquidationMonitor":{"checkedAt":1798761600000,"thresholdPct":10,"coverageComplete":true,"status":"OK","alerts":[],"checkedCount":1,"unknownCount":0},"research":{"secret":"OMIT_ME"}}}
        """
        let history = """
        {"version":"7.64-CANONICAL-PORTFOLIO-HISTORY-V3","source":"POSTGRES_CANONICAL_HISTORY","points":[{"timestamp":1798761600000,"totalUsd":600,"spotUsd":520,"tradingUsd":80,"sourceStatus":{"spot":"STRICT_AUTHORITY","trading":"PIONEX_EQUITY","tradingFresh":true,"tradingAuthorityVersion":"PIONEX_FRESH_V1","tradingSource":"TEST","tradingUpdatedAt":1798761600000}}],"rawPointCount":1,"excludedIncompletePoints":0}
        """
        let quote = #"{"price":"1","time":1798761600000}"#
        let prices = #"[{"symbol":"BTCUSDT","price":"50000"}]"#
        let fn = try XCTUnwrap(js.objectForKeyedSubscript("depotProjection"))
        let body = try XCTUnwrap(fn.call(withArguments:[raw,history,prices,quote,quote,"1798761600000",""])?.toString())
        XCTAssertFalse(body.contains("OMIT_ME"))
        let depot = try JSONDecoder().decode(Depot.self,from:Data(body.utf8))
        let now = Gate.cutoff.addingTimeInterval(2)
        XCTAssertEqual(depot.total(now),600)
        XCTAssertEqual(depot.history.first?.value,600)
        XCTAssertEqual(RiskLight(depot.currentRisk(now)),.green)
        XCTAssertNil(depot.currentRisk(now.addingTimeInterval(1800)))
        var series = VenueSeries()
        series.record(depot,now:now)
        XCTAssertEqual(series.points("Ledger").first?.value,500)
        XCTAssertNil(js.exception)
        js.evaluateScript("decodeReport('mt', JSON.stringify({asOf:1798761600000,mode:'paper'}))")
        XCTAssertNil(js.exception)
        js.evaluateScript("decodeReport('research', JSON.stringify({as_of:1798761600000,research:{as_of:1798761600000,rows:[]}}))")
        XCTAssertNotNil(js.exception)
    }
}

final class DashboardReviewTests: XCTestCase {
    func testGapHasOpenBoundariesAndNoPhantomMeasurements() {
        let start = DailyReturn(at:1798761600000,value:100)
        let end = DailyReturn(at:start.at+3600000,value:110)
        let split = HistorySegments([start,end])
        XCTAssertNil(DashboardReview.gap(at:nil,in:split))
        XCTAssertNil(DashboardReview.gap(at:start.date,in:split))
        XCTAssertNil(DashboardReview.gap(at:end.date,in:split))
        XCTAssertNotNil(DashboardReview.gap(at:start.date.addingTimeInterval(60),in:split))
        let continuous = HistorySegments([start,DailyReturn(at:start.at+1800000,value:105),end])
        XCTAssertNil(DashboardReview.gap(at:start.date.addingTimeInterval(60),in:continuous))
    }

    func testBotShelvesSeparateEvidenceFromReports() throws {
        let data = Data(#"[{"id":"a","name":"ALGO","group":"V12","at":100000,"unit":"USDT","operation":"observing"},{"id":"b","name":"Fear","group":"Signal","at":100000,"unit":""},{"id":"c","name":"Paused","group":"Demo","at":100000,"unit":"USD","operation":"paused"},{"id":"d","name":"Retired","group":"Paper","at":100000,"unit":"USD","operation":"retired"},{"id":"e","name":"Open","group":"Paper","at":100000,"unit":"USD","operation":"gap","open":1},{"id":"f","name":"Stopped","group":"Paper","at":100000,"unit":"USD","operation":"stopped"},{"id":"g","name":"Old","group":"Archiv","at":100000,"unit":"USD","operation":"observing"}]"#.utf8)
        let rows = try JSONDecoder().decode([Account].self,from:data)
        let now = rows[0].date
        XCTAssertEqual(rows.map { BotShelf.place($0,now:now,missing:[]) },
                       [.operating,.reports,.reports,.archive,.operating,.archive,.archive])
        XCTAssertEqual(BotShelf.place(rows[0],now:now.addingTimeInterval(3600),missing:[]),.reports)
        XCTAssertEqual(BotShelf.place(rows[0],now:now,missing:["a"]),.reports)
        XCTAssertLessThan(BotShelf.priority(rows[4],favorites:[]),BotShelf.priority(rows[0],favorites:["a"]))
    }

    func testArchiveStaysOutOfOperatingCountsAndSearch() throws {
        let data = Data(#"[{"id":"a:btc","name":"Alpha","group":"Paper","at":100000,"unit":"USD","operation":"running"},{"id":"b:eth","name":"Beta","group":"Archiv","at":100000,"unit":"USD","operation":"retired"}]"#.utf8)
        let rows = try JSONDecoder().decode([Account].self,from:data)
        let active = DashboardReview.scope(rows,archive:false)
        let archive = DashboardReview.scope(rows,archive:true)
        XCTAssertEqual(active.map(\.name),["Alpha"])
        XCTAssertEqual(archive.map(\.name),["Beta"])
        XCTAssertTrue(DashboardReview.matches(rows[0],search:"  BTC "))
        XCTAssertTrue(DashboardReview.matches(rows[0],search:"paper"))
        XCTAssertFalse(DashboardReview.matches(rows[0],search:"eth"))
        XCTAssertEqual(PaperList(active,now:rows[0].date,missing:[],operation:.stopped).visible.count,0)
        XCTAssertEqual(PaperList(archive,now:rows[0].date,missing:[],operation:.stopped).visible.count,1)
    }

    func testMissingExchangeRateUsesDollars() {
        for rate in [nil,0,-1,Double.infinity,Double.nan] as [Double?] {
            let currency = DashboardReview.displayRate(rate,euro:true)
            XCTAssertFalse(currency.euro)
            XCTAssertEqual(currency.factor,1)
        }
        XCTAssertEqual(DashboardReview.displayRate(0.9,euro:true).factor,0.9)
        XCTAssertFalse(DashboardReview.displayRate(0.9,euro:false).euro)
    }
}

final class DashboardSummaryTests: XCTestCase {
    func testOnlyCompleteHomeAccountsCanFold() {
        XCTAssertTrue(DashboardSummary.canFoldAccounts(allocation:false,complete:true,failed:false))
        XCTAssertFalse(DashboardSummary.canFoldAccounts(allocation:true,complete:true,failed:false))
        XCTAssertFalse(DashboardSummary.canFoldAccounts(allocation:false,complete:false,failed:false))
        XCTAssertFalse(DashboardSummary.canFoldAccounts(allocation:false,complete:true,failed:true))
    }

    func testShareNeedsVisibleCompleteAndValidInputs() {
        XCTAssertEqual(DashboardSummary.share(value:25,total:100,hidden:false),25)
        XCTAssertEqual(DashboardSummary.share(value:0,total:100,hidden:false),0)
        XCTAssertNil(DashboardSummary.share(value:25,total:100,hidden:true))
        XCTAssertNil(DashboardSummary.share(value:nil,total:100,hidden:false))
        XCTAssertNil(DashboardSummary.share(value:25,total:nil,hidden:false))
        XCTAssertNil(DashboardSummary.share(value:0,total:0,hidden:false))
        XCTAssertNil(DashboardSummary.share(value:.infinity,total:100,hidden:false))
        XCTAssertNil(DashboardSummary.share(value:101,total:100,hidden:false))
    }
}

final class DashboardTabsTests: XCTestCase {
    func testCandleSelectionKeepsGapsAndRespectsZoom() {
        let start = Date(timeIntervalSince1970:1798761600)
        let rows = [0.0,3600,10800].map { Candle(id:start.addingTimeInterval($0),open:2,high:4,low:1,close:3) }
        XCTAssertNil(DashboardTabs.candle(at:nil,in:rows,duration:3600))
        XCTAssertNil(DashboardTabs.candle(at:start.addingTimeInterval(7200),in:rows,duration:3600))
        XCTAssertEqual(DashboardTabs.candle(at:start.addingTimeInterval(3400),in:rows,duration:3600)?.id,rows[1].id)
        XCTAssertEqual(DashboardTabs.candle(at:start.addingTimeInterval(6000),in:[rows[0]],duration:21600)?.id,start)
    }
    func testSpotPerformanceUsesOpenAndRejectsBadQuotes() {
        XCTAssertEqual(DashboardTabs.move(open:100,close:125),25)
        XCTAssertEqual(DashboardTabs.move(open:100,close:75),-25)
        XCTAssertNil(DashboardTabs.move(open:0,close:10))
        XCTAssertNil(DashboardTabs.move(open:1,close:.infinity))
    }
    func testOperatingFilterResetsOnSecondTap() {
        XCTAssertEqual(DashboardTabs.toggle(nil,.running),.running)
        XCTAssertEqual(DashboardTabs.toggle(.running,.stopped),.stopped)
        XCTAssertNil(DashboardTabs.toggle(.gap,.gap))
    }
    func testHomeValuationDoesNotClaimFutureOrFailedUpdates() {
        let now = Date(timeIntervalSince1970:1798761600)
        XCTAssertNil(DashboardTabs.valuation(1798761601000,now:now,failed:false))
        XCTAssertNil(DashboardTabs.valuation(nil,now:now,failed:false))
        XCTAssertEqual(DashboardTabs.valuation(1798761600000,now:now,failed:false),"Bewertung · 01.01. 01:00 Wien")
        XCTAssertTrue(DashboardTabs.valuation(1798761600000,now:now,failed:true)?.contains("fehlgeschlagen") == true)
    }
}

final class Home3352Tests: XCTestCase {
    func testOnlyConcreteWalletAndStopActions() {
        XCTAssertNil(HomeActions.wallet(.current))
        XCTAssertNil(HomeActions.wallet(.unavailable))
        for status in [M5Wallet.expired,.credentials,.sync,.wallet,.stale] {
            XCTAssertNotNil(HomeActions.wallet(status))
        }
        XCTAssertFalse(HomeActions.needsProtectionReview(positions:nil,stops:0))
        XCTAssertFalse(HomeActions.needsProtectionReview(positions:0,stops:0))
        XCTAssertFalse(HomeActions.needsProtectionReview(positions:2,stops:2))
        XCTAssertTrue(HomeActions.needsProtectionReview(positions:2,stops:1))
    }

    func testOnlyFreshBoundPushIssues() throws {
        func state(_ verified: Bool, _ elsewhere: Bool) -> NativePushState {
            NativePushState(configured:true,registered:true,verified:verified,legacyEnabled:true,
                            preferences:[:],testExpiresAt:nil,retryAt:nil,activeElsewhere:elsewhere)
        }
        XCTAssertNil(HomeActions.pushIssue(nil,bound:true,age:1))
        XCTAssertNil(HomeActions.pushIssue(state(true,false),bound:true,age:1))
        XCTAssertNil(HomeActions.pushIssue(state(false,false),bound:false,age:1))
        XCTAssertNil(HomeActions.pushIssue(state(false,false),bound:true,age:300))
        XCTAssertNil(HomeActions.pushIssue(state(false,false),bound:true,age:-1))
        XCTAssertNotNil(HomeActions.pushIssue(state(false,false),bound:true,age:1))
        XCTAssertNotNil(HomeActions.pushIssue(state(true,true),bound:true,age:1))
        var failed = state(true,false)
        failed.deliveryError = "failed"
        XCTAssertNotNil(HomeActions.pushIssue(failed,bound:true,age:1))
    }
}

final class Home3349Tests: XCTestCase {
    func testViennaBoundaryAndStaleReference() throws {
        for day in ["2026-03-29T12:00:00Z","2026-10-25T12:00:00Z"] {
            let date = try XCTUnwrap(ISO8601DateFormatter().date(from:day))
            let midnight = DepotWindow.calendar.startOfDay(for:date).timeIntervalSince1970 * 1000
            let stale = DailyReturn(at:midnight-1800001,value:90)
            let after = DailyReturn(at:midnight+1,value:120)
            XCTAssertNil(HomeReference.close([stale,after],ending:date))
            let prior = DailyReturn(at:midnight-60000,value:110)
            XCTAssertEqual(HomeReference.close([stale,prior,after],ending:date)?.value,110)
            XCTAssertEqual(HomeReference.close([prior,DailyReturn(at:midnight,value:100),after],ending:date)?.value,100)
            let ticks = HomeReference.ticks(date.addingTimeInterval(-86400),date)
            XCTAssertEqual(ticks.count,3)
            XCTAssertEqual(Set(ticks).count,3)
        }
    }

    func testBTCUsesOnlyClosedHoursAndNoStaleSubstitute() throws {
        let data = Data(#"{"error":[],"result":{"XXBTZUSD":[[1798761600,"1","2","1","2","1","3",1],[1798765200,"2","4","2","4","3","2",1]]}}"#.utf8)
        let end = Date(timeIntervalSince1970:1798765200)
        let prices = try HomeBitcoin.decode(data,now:end)
        XCTAssertEqual(prices.count,1)
        XCTAssertNil(HomeBitcoin.price(prices,at:end.addingTimeInterval(-1)))
        XCTAssertEqual(HomeBitcoin.price(prices,at:end)?.value,2)
        XCTAssertNil(HomeBitcoin.price(prices,at:end.addingTimeInterval(3600)))
        XCTAssertTrue(Reader.allows(HomeBitcoin.url,authenticated:false,now:end))
        XCTAssertFalse(Reader.allows(HomeBitcoin.url,authenticated:true,now:end))
        XCTAssertFalse(Reader.allows(HomeBitcoin.url+"&extra=1",authenticated:false,now:end))
    }
}

final class RiskCenterTests: XCTestCase {
    let now = Date(timeIntervalSince1970:1_790_000_000)
    func sample(_ seconds: Double = 0, _ distances: [Double] = [8], full: Bool = true, count: Int? = 3) -> Depot.Risk {
        Depot.Risk(checked:(now.timeIntervalSince1970+seconds)*1000,count:count,full:full,
                   alerts:distances.map { Depot.Risk.Alert(symbol:"TEST",side:"LONG",distance:$0,kind:"position",mark:100,boundary:100-$0) })
    }
    func testPersonalLiquidationLimit() throws {
        XCTAssertEqual(LiquidationLimit.checked(0),5)
        XCTAssertEqual(LiquidationLimit.checked(11),5)
        var c = RiskCenter()
        c.ingest(sample(0,[5,8]),at:now,elapsedMS:1)
        XCTAssertEqual(c.projected(limit:5).status(now),.clear)
        XCTAssertNil(c.projected(limit:5).notice(at:now))
        XCTAssertEqual(c.projected(limit:7).unread,1)
        XCTAssertEqual(c.projected(limit:7).incidents.values.first?.count,1)
        XCTAssertEqual(c.projected(limit:10).incidents.values.first?.count,2)
        XCTAssertEqual(c.projected(limit:5).status(now.addingTimeInterval(1800)),.expired)
        c.ingest(sample(1,[4.999,7]),at:now.addingTimeInterval(1),elapsedMS:1)
        XCTAssertNotNil(c.projected(limit:5).notice(at:now.addingTimeInterval(1)))
        XCTAssertEqual(c.projected(limit:5).incidents.values.first?.count,1)
        c.ingest(sample(2,[6],full:false),at:now.addingTimeInterval(2),elapsedMS:1)
        XCTAssertEqual(c.projected(limit:5).status(now.addingTimeInterval(2)),.incomplete)
    }
    func testMissingAndExpired() {
        var c = RiskCenter()
        XCTAssertEqual(c.status(now),.unknown)
        c.ingest(sample(0,[]),at:now,elapsedMS:90)
        XCTAssertEqual(c.status(now),.clear)
        XCTAssertEqual(c.status(now.addingTimeInterval(1800)),.expired)
        XCTAssertEqual(c.status(now.addingTimeInterval(-1)),.expired)
    }
    func testPartialDoesNotClear() {
        var c = RiskCenter()
        c.ingest(sample(),at:now,elapsedMS:1)
        c.ingest(sample(1,[],full:false),at:now.addingTimeInterval(1),elapsedMS:1)
        XCTAssertEqual(c.status(now.addingTimeInterval(1)),.incomplete)
        XCTAssertEqual(c.incidents.count,1)
        c.ingest(sample(2,[]),at:now.addingTimeInterval(2),elapsedMS:1)
        XCTAssertTrue(c.incidents.isEmpty)
        XCTAssertTrue(c.changes.first?.action == .cleared)
    }
    func testEmptyIsNotGreen() {
        var c = RiskCenter()
        c.ingest(sample(0,[],count:0),at:now,elapsedMS:1)
        XCTAssertEqual(c.status(now),.incomplete)
    }
    func testDuplicateAndWorse() throws {
        var c = RiskCenter()
        c.ingest(sample(0,[9,8]),at:now,elapsedMS:12)
        let item = try XCTUnwrap(c.incidents.values.first)
        XCTAssertEqual(item.count,2)
        XCTAssertEqual(item.distance,8)
        c.acknowledge(item,now:now)
        c.ingest(sample(0,[8,9]),at:now,elapsedMS:2)
        XCTAssertEqual(c.unread,0)
        XCTAssertEqual(c.changes.count,2)
        XCTAssertEqual(c.status(now),.alert)
        c.ingest(sample(2,[7]),at:now.addingTimeInterval(2),elapsedMS:3)
        c.acknowledge(item,now:now.addingTimeInterval(2))
        XCTAssertEqual(c.unread,1)
    }
    func testRollback() {
        var c = RiskCenter()
        c.ingest(sample(),at:now,elapsedMS:1)
        XCTAssertFalse(c.ingest(sample(-1,[]),at:now,elapsedMS:1))
        XCTAssertEqual(c.status(now),.conflict)
        XCTAssertEqual(c.unread,1)
        XCTAssertTrue(c.ingest(sample(1,[]),at:now.addingTimeInterval(1),elapsedMS:1))
        XCTAssertEqual(c.status(now.addingTimeInterval(1)),.clear)
    }
    func testConflictAndFailure() {
        var c = RiskCenter()
        c.ingest(sample(),at:now,elapsedMS:2)
        XCTAssertFalse(c.ingest(sample(0,[]),at:now,elapsedMS:3))
        c.ingest(nil,at:now,elapsedMS:123)
        XCTAssertEqual(c.durationMS,123)
        XCTAssertEqual(c.status(now),.conflict)
        XCTAssertEqual(c.unread,1)
    }
    func testFutureData() {
        var c = RiskCenter()
        XCTAssertFalse(c.ingest(sample(1),at:now,elapsedMS:0))
        XCTAssertEqual(c.status(now),.unknown)
    }
    func testPrivateModeContinues() {
        var c = RiskCenter()
        let date = Gate.cutoff.addingTimeInterval(20)
        c.ingest(sample(date.timeIntervalSince(now)),at:date,elapsedMS:1)
        XCTAssertEqual(c.status(date),.alert)
    }
    func testHistoryLimit() {
        var c = RiskCenter()
        for i in 0..<72 {
            c.ingest(sample(Double(i),i%2 == 0 ? [8] : []),at:now.addingTimeInterval(Double(i)),elapsedMS:1)
        }
        XCTAssertEqual(c.changes.count,50)
    }
    let bar: Int64 = 1_789_999_200_000
    func event(_ stage: ReceiptTrace.Stage, _ delay: Int64, _ version:String = "one") -> ReceiptTrace.Event {
        .init(stage:stage,source:["archive","reader","producer","receiver"][stage.rawValue],
              revision:version,ms:bar+delay,uncertainty:1)
    }
    func testTrace() {
        for h in [120,240] {
            var t = ReceiptTrace(minutes:h,bar:bar)
            XCTAssertTrue(t.accept(event(.finalBar,10),now:now))
            XCTAssertFalse(t.accept(event(.finalBar,10),now:now))
            XCTAssertTrue(t.accept(event(.inputs,20),now:now))
            XCTAssertTrue(t.accept(event(.produced,30),now:now))
            XCTAssertNil(t.delay(at:now))
            XCTAssertTrue(t.accept(event(.received,40),now:now))
            XCTAssertEqual(t.delay(at:now),39...41)
            XCTAssertNil(t.delay(at:Gate.cutoff))
        }
    }
    func testConflictingTrace() {
        var t = ReceiptTrace(minutes:120,bar:bar)
        t.accept(event(.finalBar,10),now:now)
        XCTAssertFalse(t.accept(event(.inputs,50,"two"),now:now))
        XCTAssertTrue(t.invalid)
    }
    func testUnknownOrderAndOverlap() {
        var t = ReceiptTrace(minutes:240,bar:bar)
        XCTAssertFalse(t.accept(event(.received,50),now:now))
        var u = ReceiptTrace(minutes:240,bar:bar)
        u.accept(event(.finalBar,10),now:now)
        XCTAssertFalse(u.accept(event(.inputs,11),now:now))
    }
    func testCutoffAndOverflow() {
        var t = ReceiptTrace(minutes:240,bar:bar)
        XCTAssertFalse(t.accept(event(.finalBar,10),now:Gate.cutoff))
        var u = ReceiptTrace(minutes:240,bar:bar)
        XCTAssertFalse(u.accept(.init(stage:.finalBar,source:"archive",revision:"one",ms:bar,uncertainty:.max),now:now))
    }
}

extension RiskCenterTests {
    func testNoticeOnlyForCurrentUnseenRisk() throws {
        var c = RiskCenter()
        c.ingest(sample(),at:now,elapsedMS:5)
        let first = try XCTUnwrap(c.notice(at:now))
        c.ingest(sample(),at:now,elapsedMS:6)
        XCTAssertEqual(first,c.notice(at:now))
        XCTAssertNil(c.notice(at:now.addingTimeInterval(1800)))
        c.acknowledge(try XCTUnwrap(c.incidents.values.first),now:now)
        XCTAssertNil(c.notice(at:now))
        c.ingest(sample(1,[6]),at:now.addingTimeInterval(1),elapsedMS:5)
        XCTAssertNotEqual(first,c.notice(at:now.addingTimeInterval(1)))
        XCTAssertEqual(c.unread,1)
    }
    func testOfflineEnvelope() throws {
        let entries = [event(.finalBar,10),event(.inputs,20),event(.produced,30),event(.received,40)]
        func data(_ symbol:String,_ events:[ReceiptTrace.Event]) throws -> Data {
            try JSONEncoder().encode(ReceiptTrace.Batch(schema:1,instrument:symbol,minutes:120,bar:bar,events:events))
        }
        let good = try data("ALGO-USDT-SWAP",entries)
        XCTAssertEqual(ReceiptTrace.decodeOffline(good,now:now),39...41)
        XCTAssertNil(ReceiptTrace.decodeOffline(good,now:Gate.cutoff))
        XCTAssertNil(ReceiptTrace.decodeOffline(try data("BTC",entries),now:now))
        XCTAssertNil(ReceiptTrace.decodeOffline(try data("ALGO-USDT-SWAP",entries+[event(.inputs,50)]),now:now))
        XCTAssertNil(ReceiptTrace.decodeOffline(Data(),now:now))
    }
}

final class WorkAreaTests: XCTestCase {
    func testDepotViennaDSTAndEndExclusive() throws {
        let c = DepotWindow.calendar
        for (m,d,h) in [(3,29,23),(10,25,25)] {
            let start = try XCTUnwrap(c.date(from:DateComponents(year:2026,month:m,day:d)))
            let end = start.addingTimeInterval(Double(h)*3600)
            let day = DepotWindow(now:end.addingTimeInterval(3600),hours:-1,from:start,through:start)
            XCTAssertEqual(day.upper.timeIntervalSince(day.lower),Double(h)*3600-0.001,accuracy:0.0001)
            let rows = [start,end.addingTimeInterval(-1),end].map { DailyReturn(at:$0.timeIntervalSince1970*1000,value:100) }
            XCTAssertEqual(day.samples(rows).count,2)
            let today = DepotWindow(now:end,hours:0,from:start,through:start)
            XCTAssertEqual(today.samples(rows).count,1)
        }
    }
    func testDepotFlowsAndGaps() throws {
        let now = Date(timeIntervalSince1970:1798506000)
        let w = DepotWindow(now:now,hours:24,from:now,through:now)
        func row(_ ago:Double,_ value:Double,_ cash:Double?) -> DailyReturn {
            DailyReturn(at:(now.timeIntervalSince1970-ago)*1000,value:value,flow:cash)
        }
        let start = row(1800,100,10)
        let result = try XCTUnwrap(DepotPerformance([start,row(900,145,60),row(0,120,40)],window:w))
        XCTAssertEqual(result.flow.net,30)
        XCTAssertEqual(result.flow.change,-10)
        XCTAssertNil(DepotPerformance([start,row(900,145,nil),row(0,120,40)],window:w))
        XCTAssertNil(DepotPerformance([row(1801,100,10),row(0,120,40)],window:w))
        XCTAssertNil(DepotPerformance([start,row(-1,200,30)],window:w))
        XCTAssertNil(DepotPerformance([start,start],window:w))
    }
    func testExchangeStopExpiryAndSide() {
        let now = Date(timeIntervalSince1970:1798506000)
        let row = ConfirmedStop(symbol:"ABC",side:"SHORT",basis:"MARKPRICE",stop:99,entry:100,observed:now.timeIntervalSince1970*1000)
        XCTAssertTrue(row.profitSide)
        XCTAssertTrue(row.current(now))
        XCTAssertFalse(row.current(now.addingTimeInterval(300)))
        XCTAssertFalse(row.current(now.addingTimeInterval(-1)))
    }
    func testProtectedResultsAlwaysDenied() {
        for t in [Gate.cutoff.addingTimeInterval(-1), Gate.cutoff, Gate.earliestPlan] {
            for area in [Gate.Area.operations,.innovation,.research] {
                XCTAssertFalse(Gate.allows(.protectedResults,for:area,now:t))
            }
        }
    }
    func testNoCrossUse() {
        let t = Gate.cutoff.addingTimeInterval(-1)
        XCTAssertTrue(Gate.allows(.report,for:.research,now:t))
        XCTAssertFalse(Gate.allows(.report,for:.research,now:Gate.cutoff))
        XCTAssertFalse(Gate.allows(.report,for:.research,now:Gate.earliestPlan))
        XCTAssertTrue(Gate.allows(.privateDepot,for:.operations,now:Gate.cutoff))
        XCTAssertTrue(Gate.allows(.valuation,for:.operations,now:Gate.cutoff))
        XCTAssertTrue(Gate.allows(.localPlan,for:.innovation,now:Gate.cutoff))
        for area in [Gate.Area.innovation,.research] {
            XCTAssertFalse(Gate.allows(.privateDepot,for:area,now:t))
            XCTAssertFalse(Gate.allows(.valuation,for:area,now:t))
        }
        for area in [Gate.Area.innovation,.operations] {
            XCTAssertFalse(Gate.allows(.report,for:area,now:t))
        }
    }
    func testWindowIsFutureOnly() {
        let a = Gate.nextPlan(Gate.cutoff), b = Gate.nextMonth(a)
        XCTAssertEqual(ISO8601DateFormatter().string(from:a),"2027-02-01T00:00:00Z")
        XCTAssertTrue(Gate.validWindow(start:a,end:b,now:Gate.cutoff))
        XCTAssertFalse(Gate.validWindow(start:a.addingTimeInterval(-1),end:b,now:Gate.cutoff))
        XCTAssertFalse(Gate.validWindow(start:a,end:b,now:a))
        XCTAssertFalse(Gate.validWindow(start:a,end:a,now:Gate.cutoff))
        XCTAssertFalse(Gate.validWindow(start:b,end:a,now:Gate.cutoff))
    }
    func testRollingCutoverAndReceipts() {
        let t = Gate.cutoff
        let before = t.addingTimeInterval(-1)
        XCTAssertTrue(Gate.validWindow(start:t,end:Gate.nextMonth(t),now:before))
        XCTAssertFalse(Gate.validWindow(start:t,end:Gate.nextMonth(t),now:t))
        XCTAssertFalse(Gate.validWindow(start:t,end:t.addingTimeInterval(86400),now:before))
        XCTAssertFalse(Gate.monitoring(t,now:before))
        XCTAssertTrue(Gate.monitoring(t,now:t))
        XCTAssertFalse(Gate.monitoring(t.addingTimeInterval(1),now:t))
        let leap = Date(timeIntervalSince1970:1832976000)
        XCTAssertEqual(Gate.nextMonth(leap).timeIntervalSince(leap),29*86400)
        XCTAssertTrue(Gate.validWindow(start:leap,end:Gate.nextMonth(Gate.nextMonth(leap)),now:t))
        let forged = Gate.Release(scope:"test",version:"1",registration:"r",manifest:"m",report:"p",receipt:"x",start:t,end:Gate.nextMonth(t),reviewed:leap)
        XCTAssertFalse(Gate.released(forged,now:leap))
        XCTAssertFalse(Gate.allows(.monitoring,for:.research,now:t))
    }
    func testRevisionAfterNovemberRejected() {
        let k = Gate.developmentEnd, t = k.addingTimeInterval(-1)
        XCTAssertEqual(ISO8601DateFormatter().string(from:k),"2026-12-01T00:00:00Z")
        XCTAssertTrue(Gate.developmentInput(event:t,known:t,now:k))
        XCTAssertFalse(Gate.developmentInput(event:t,known:k,now:Gate.cutoff))
        XCTAssertFalse(Gate.developmentInput(event:k,known:k,now:k))
        XCTAssertFalse(Gate.developmentInput(event:t,known:t.addingTimeInterval(-1),now:k))
        XCTAssertFalse(Gate.developmentInput(event:t,known:t,now:t.addingTimeInterval(-1)))
    }
}

final class MarginTests: XCTestCase {
    let t = Date(timeIntervalSince1970:1790000000)
    func sample(_ second: Double,_ value: Double,_ token: String = "USDT") -> Depot.Margin {
        .init(observed:t.addingTimeInterval(second).timeIntervalSince1970*1000,
              rows:[.init(id:"fixture",token:token,category:"lite",value:value)])
    }
    func testHistory13() {
        var watch = MarginWatch()
        for i in 0...25 {
            let item = sample(Double(i),Double(i))
            let now = t.addingTimeInterval(Double(i))
            watch.ingest(item,now:now)
            watch.ingest(item,now:now)
        }
        XCTAssertEqual(watch.history.count,20)
        XCTAssertEqual(watch.history.first?.current,25)
        XCTAssertEqual(watch.history.last?.previous,5)
        watch.ingest(sample(925,50),now:t.addingTimeInterval(925))
        XCTAssertTrue(watch.history.isEmpty)
    }
    func testForegroundDeadline13() {
        var c = DepotCadence()
        XCTAssertTrue(c.begin(at:0,manual:false))
        XCTAssertEqual(c.nextPoll(at:3_000_000_000),15)
        XCTAssertEqual(c.nextPoll(at:118_000_000_000),2)
        XCTAssertEqual(c.nextPoll(at:120_000_000_000),1)
    }
    func testMissingZeroAndReplay() {
        var m = MarginWatch()
        m.ingest(sample(0,5),now:t)
        XCTAssertNil(m.event)
        m.ingest(nil,now:t)
        XCTAssertEqual(m.status(t),.unavailable)
        let now = t.addingTimeInterval(2)
        m.ingest(sample(2,0),now:now)
        let first = m.notice(now)
        XCTAssertNotNil(first)
        XCTAssertEqual(m.deltas.first?.previous,5)
        XCTAssertEqual(m.deltas.first?.current,0)
        m.ingest(sample(2,0),now:now)
        XCTAssertEqual(first,m.event)
        m.ingest(sample(2,9),now:now)
        XCTAssertEqual(m.status(now),.conflict)
        XCTAssertNil(m.notice(now))
        m.ingest(sample(3,10),now:t.addingTimeInterval(3))
        XCTAssertNil(m.event)
    }
    func testFreshnessAndIdentity() {
        var m = MarginWatch()
        m.ingest(sample(1,1),now:t)
        XCTAssertNil(m.stamp)
        m.ingest(sample(0,1),now:t)
        XCTAssertEqual(m.status(t.addingTimeInterval(900)),.stale)
        m.ingest(sample(900,2),now:t.addingTimeInterval(900))
        XCTAssertNil(m.event)
        m.ingest(sample(901,3,"BTC"),now:t.addingTimeInterval(901))
        XCTAssertNil(m.event)
        m.ingest(sample(900,2),now:t.addingTimeInterval(901))
        XCTAssertEqual(m.status(t.addingTimeInterval(901)),.conflict)
    }
    func testInvalidAndDuplicate() {
        var m = MarginWatch()
        let x = sample(0,2)
        m.ingest(.init(observed:x.observed,rows:x.rows+x.rows),now:t)
        XCTAssertNil(m.stamp)
        for value in [-1,Double.infinity,Double.nan] {
            m.ingest(sample(0,value),now:t)
            XCTAssertNil(m.stamp)
        }
    }
    func testWarningPreview() {
        var m = MarginWatch(), p = WarningPreview()
        let now = t.addingTimeInterval(1)
        m.ingest(sample(0,2),now:t)
        m.ingest(sample(1,3),now:now)
        func draft(_ bg:Bool,_ ok:Bool,_ valid:Bool) -> WarningPreview.Draft? {
            p.prepare(risk:RiskCenter(),margin:m,now:now,background:bg,authorized:ok,sessionValid:valid)
        }
        XCTAssertNil(draft(false,true,true))
        XCTAssertNil(draft(true,false,true))
        XCTAssertNil(draft(true,true,false))
        XCTAssertEqual(draft(true,true,true)?.body,"Bitte die Risikoübersicht prüfen.")
        XCTAssertNil(draft(true,true,true))
        m = MarginWatch()
        XCTAssertNil(draft(true,true,true))
    }
    func testProjectionDecode() throws {
        let data = Data(#"{"accounts":[],"history":[],"holdings":[],"pionexHistory":[],"margin":{"observed":1790000000000,"rows":[{"id":"fixture","token":"USD","category":"lite","value":2}]}}"#.utf8)
        XCTAssertEqual(try JSONDecoder().decode(Depot.self,from:data).margin?.rows.first?.value,2)
    }
}

extension MarginTests {
    func testCadence() {
        var c = DepotCadence()
        XCTAssertTrue(c.begin(at:0,manual:false))
        XCTAssertEqual(c.remaining(at:1),120)
        XCTAssertFalse(c.begin(at:119_999_999_999,manual:false))
        XCTAssertTrue(c.begin(at:120_000_000_000,manual:false))
        XCTAssertTrue(c.begin(at:121_000_000_000,manual:true))
        XCTAssertEqual(c.remaining(at:240_000_000_000),1)
        XCTAssertTrue(c.begin(at:241_000_000_000,manual:false))
    }
    func testExpiredBackgroundPreview() {
        var m = MarginWatch(), p = WarningPreview()
        m.ingest(sample(0,2),now:t)
        m.ingest(sample(1,4),now:t.addingTimeInterval(1))
        XCTAssertNil(p.prepare(risk:RiskCenter(),margin:m,now:t.addingTimeInterval(901),
                               background:true,authorized:true,sessionValid:true))
    }
}

final class PaperSnapshotTests: XCTestCase {
    let now = Date(timeIntervalSince1970:1790000000)
    func rows(_ group:String = "Paper", source:String = "compound", offset:Double = 0,
              missing:Bool = false, closed:Int = 1, uncertain:Bool = false) throws -> [PaperSnapshot] {
        let stamp = Int(now.timeIntervalSince1970*1000)
        let end = stamp + Int(offset*1000)
        let json = """
        {"at":\(stamp),"rows":[{"id":"a","name":"A","group":"\(group)","unit":"USDT","at":\(stamp),"net":5,"closed":\(closed),"initial":1000,"started":\(end-172800000),"through":\(end),"trades":[{"at":\(end),"net":-2,"fee":1,"funding":-0.1,"uncertain":\(uncertain)}]}]}
        """
        let r = try JSONDecoder().decode(Report.self,from:Data(json.utf8))
        return PaperSnapshot.collect([source:r],missing:missing ? [source] : [],now:now)
    }
    func testRealizedVersusReported() throws {
        let r = try XCTUnwrap(rows("Forward",source:"wld-breakout-forward").first)
        XCTAssertEqual(r.account.net,5)
        XCTAssertEqual(r.today?.net,-2)
        XCTAssertEqual(r.journal?.sum(\.funding),-0.1)
        XCTAssertNil(r.journal?.sum(\.slip))
        XCTAssertTrue(r.flags.contains("Tagesverlust"))
        XCTAssertTrue(r.flags.contains("Slippage unvollständig"))
    }
    func testStaleAndFuture() throws {
        let r = try XCTUnwrap(rows(offset:-86400,missing:true).first)
        XCTAssertNil(r.today)
        XCTAssertEqual(r.flags.count,2)
        XCTAssertNil(try rows(offset:1).first?.journal)
        XCTAssertNil(try rows(closed:2).first?.journal)
        XCTAssertTrue(try rows(uncertain:true).first!.flags.contains("Funding ungeprüft"))
    }
    func testSeparation() throws {
        for g in ["Demo","Archiv","Vergleich","Portfolio"] { XCTAssertTrue(try rows(g).isEmpty) }
        XCTAssertTrue(try rows(source:"research").isEmpty)
        let item = try XCTUnwrap(rows().first)
        let r = Report(at:item.account.at,rows:[item.account],messages:nil,alarmCount:nil)
        XCTAssertFalse(PaperSnapshot.collect(["compound":r],missing:[],now:Gate.cutoff).isEmpty)
        XCTAssertFalse(DepthReference.rows(at:Gate.cutoff).isEmpty)
    }
    func testECO200() {
        let r = DepthReference.rows(at:now)
        XCTAssertEqual(r.map(\.covered),[5,4])
        XCTAssertEqual(r[0].pairedMean,2.171770666,accuracy:1e-9)
        XCTAssertEqual(r[1].pairedMean,2.0392768675,accuracy:1e-9)
    }
}

extension PaperSnapshotTests {
    func testViennaDayBoundary() throws {
        let start = ReportingPeriod.day.start(for:now)
        let offset = start.timeIntervalSince(now)
        XCTAssertNotNil(try rows(offset:offset).first?.today)
        XCTAssertNil(try rows(offset:offset-1).first?.today)
        XCTAssertEqual(ISO8601DateFormatter().string(from:start).suffix(9),"22:00:00Z")
        let winter = Date(timeIntervalSince1970:1798200000)
        XCTAssertEqual(ISO8601DateFormatter().string(from:ReportingPeriod.day.start(for:winter)).suffix(9),"23:00:00Z")
    }
    func testAbsentValuesStayUnknown() throws {
        let json = #"{"at":1790000000000,"rows":[{"id":"test","name":"Test","unit":"USDT","at":1790000000000,"group":"Paper","equity":1020}]}"#
        let report = try JSONDecoder().decode(Report.self,from:Data(json.utf8))
        let rows = PaperSnapshot.collect(["A":report,"B":report],missing:[],now:now)
        XCTAssertEqual(Set(rows.map(\.id)).count,2)
        XCTAssertFalse(rows[0].hasCost)
        XCTAssertNil(rows[0].account.net)
        XCTAssertNil(rows[0].today)
        XCTAssertTrue(rows[0].flags.contains("Kosten offen"))
        XCTAssertTrue(PaperSnapshot.collect(["A":report],missing:[],now:now.addingTimeInterval(-1)).isEmpty)
    }
}

extension PaperSnapshotTests {
    func testStressContributions() throws {
        for shock in [1,3,5,10] {
            let b = try XCTUnwrap(SharedBudget(capital:"100",limit:"1",shock:shock,scenario:.manual,
                                               entries:["Z":"0,01","A":"0.01","B":"0.03"],available:["A","B","Z"]))
            XCTAssertEqual(b.contributions.map(\.id),["B","A","Z"])
            XCTAssertEqual(b.contributions.map(\.loss),[3,1,1].map { Int64($0*shock) })
            XCTAssertEqual(b.contributions.map(\.loss).reduce(0,+),b.selected.loss)
            XCTAssertEqual(b.contributions.compactMap(\.share),[60,20,20])
        }
    }
    func testNoInventedBreakdown() throws {
        let peak = try XCTUnwrap(SharedBudget(capital:"100",limit:"",shock:3,scenario:.peak,
                                              entries:["A":"10"],available:["A"]))
        XCTAssertTrue(peak.contributions.isEmpty)
        let zero = try XCTUnwrap(SharedBudget(capital:"100",limit:"",shock:10,scenario:.manual,
                                              entries:["A":"0"],available:["A"]))
        XCTAssertNil(try XCTUnwrap(zero.contributions.first).share)
        XCTAssertNil(SharedBudget(capital:"100",limit:"",shock:2,scenario:.manual,entries:["A":"1"],available:["A"]))
    }
    func testStressLadderUsesExactFractions() throws {
        for (raw,expected) in [("99.99",Int64(5)),("100",0),("100.01",-5)] {
            let b = try XCTUnwrap(SharedBudget(capital:"1000",limit:"5",shock:5,scenario:.manual,
                                               entries:["A":raw],available:["A"]))
            XCTAssertEqual(b.selected.balance,expected)
            XCTAssertEqual(b.ladder.map { $0.id },[1,3,5,10])
            XCTAssertEqual(b.ladder[2].loss,b.selected.loss)
            XCTAssertEqual(b.ladder.last?.loss,b.selected.loss*2)
        }
        XCTAssertEqual(SharedBudget.Stress.money(-5),"0,0005 USDT")
        XCTAssertEqual(SharedBudget.Stress.money(50005),"5,0005 USDT")
        XCTAssertEqual(SharedBudget.Stress.money(50000),"5,00 USDT")
    }
    func testPulseRejectsIncompleteEvidence() {
        func valid(_ phase:String, _ values:[Double]) -> Bool {
            MarketPulse(day:now.timeIntervalSince1970*1000,score:40,asof:"test",phase:phase,
                        count:30,checks:[false,false,false,false],values:values,dominance:nil,fear:nil)
                .usable(fetched:now,now:now,failed:false)
        }
        XCTAssertTrue(valid("range",[1,2,3,4]))
        XCTAssertFalse(valid("bull",[]))
        XCTAssertFalse(valid("bear",[1,2,3,.nan]))
        XCTAssertFalse(valid("unknown",[1,2,3,4]))
    }
    func testSharedBudgetReference() throws {
        let b = try XCTUnwrap(SharedBudget(capital:"10000",limit:"1000",shock:5,scenario:.peak,entries:[:],available:[]))
        XCTAssertEqual(b.required,1138.8715,accuracy:0.00001)
        XCTAssertEqual(b.uncovered,12777.43,accuracy:0.001)
        XCTAssertEqual(try XCTUnwrap(b.remaining),-138.8715,accuracy:0.00001)
    }
    func testNoSilentBudgetAssumptions() throws {
        for x in ["", "-1","1.000,00","NaN","100.009","1e3"] { XCTAssertNil(SharedBudget.amount(x)) }
        let selected = ["A":"10,50","B":"10.50"]
        func make(_ ids:Set<String>, _ cap:String = "1000", _ limit:String = "") -> SharedBudget? {
            SharedBudget(capital:cap,limit:limit,shock:1,scenario:.manual,entries:selected,available:ids)
        }
        XCTAssertNil(make(["A"]))
        XCTAssertNil(make(["A","B"],"0"))
        XCTAssertNil(make(["A","B"],"100","101"))
        let b = try XCTUnwrap(make(["A","B"]))
        XCTAssertEqual(b.gross,21)
        XCTAssertNil(b.remaining)
        XCTAssertEqual(b.required,0.21,accuracy:0.00001)
    }
    func testLossAnalysis() throws {
        let r = try XCTUnwrap(rows(uncertain:true).first)
        let e = try XCTUnwrap(BotEconomics(r))
        XCTAssertEqual(e.net,-2)
        XCTAssertEqual(e.losses,-2)
        XCTAssertEqual(e.gains,0)
        XCTAssertEqual(e.withoutBest,-2)
        XCTAssertEqual(e.feeStress,-3)
        XCTAssertTrue(e.provisional)
        XCTAssertNil(BotEconomics(try XCTUnwrap(rows(closed:2).first)))
    }
    func testPhaseSafety() throws {
        let pulse = MarketPulse(day:now.timeIntervalSince1970*1000,score:20,asof:"test",phase:"bear",
                                count:25,checks:[true,true,false,false],values:[-2,1,3,40],dominance:nil,fear:nil)
        let report = Report(pulse:pulse,at:pulse.day,rows:[],messages:nil,alarmCount:nil)
        let accounts = try rows()
        func review(_ date:Date,_ failed:Bool = false) -> MarketReview? {
            MarketReview(report:report,failed:failed,rows:accounts,now:date)
        }
        XCTAssertEqual(review(now)?.phase,"Bärenmarkt")
        XCTAssertTrue(review(now)?.flags.contains("Negative Tagesjournale · 1") == true)
        XCTAssertNil(review(now,true)?.phase)
        XCTAssertNil(review(now.addingTimeInterval(30*3600))?.phase)
        XCTAssertNil(review(now.addingTimeInterval(-1))?.phase)
        XCTAssertNil(review(Gate.cutoff)?.phase)
    }
}

#if canImport(SwiftUI) && canImport(UIKit)
import SwiftUI
import UIKit

extension PaperSnapshotTests {
    @MainActor func testExitComparisonRendering() throws {
        let start = 1796310000000.0
        let study = ShortExitStudy(start:start,through:start+86400000,total:2,pairs:[
            .init(id:start,control:30,trial:4,controlFee:1,trialFee:1,partial:true,riskUSDT:5,notional:200,closedAt:start),
            .init(id:start+3600000,control:0,trial:7,controlFee:0.5,trialFee:0.5,partial:true,riskUSDT:5,notional:200,closedAt:start+3600000)
        ])
        for width in [CGFloat(320),390,430] {
            for size in [DynamicTypeSize.large,.accessibility2] {
                for scheme in [ColorScheme.light,.dark] {
                    let card = ExitComparisonCard(study:study)
                        .environment(\.dynamicTypeSize,size)
                        .environment(\.colorScheme,scheme)
                        .environment(\.locale,Locale(identifier:"de_AT"))
                        .frame(width:width-32)
                    let image = try XCTUnwrap(ImageRenderer(content:card).uiImage)
                    XCTAssertGreaterThan(image.size.height,200)
                    XCTAssertLessThanOrEqual(image.size.width,width)
                    let capture = XCTAttachment(image:image)
                    capture.name = "BTC-Exit-\(Int(width))-\(size)-\(scheme)"
                    capture.lifetime = .keepAlways
                    add(capture)
                }
            }
        }
    }

    @MainActor func testStrategyPhaseHeatmapRendering() throws {
        let end = Int(Gate.utc.startOfDay(for:now).timeIntervalSince1970*1000)
        let day = end - 86400000
        let stamp = Int(now.timeIntervalSince1970*1000)
        let json = """
        {"at":\(stamp),"rows":[{"id":"Heat","name":"BTC · Testkonto","group":"Paper","unit":"USDT","at":\(stamp),"closed":3,"initial":1000,"started":\(day-86400000),"through":\(stamp),"trades":[
        {"side":"LONG","entryMS":\(day+7200000),"at":\(day+8100000),"net":42,"fee":2},
        {"side":"SHORT","entryMS":\(day+8500000),"at":\(day+9600000),"net":-20,"fee":1},
        {"at":\(end-1),"net":0}]}]}
        """
        let report = try JSONDecoder().decode(Report.self,from:Data(json.utf8))
        let rows = PaperSnapshot.collect(["fixture":report],missing:[],now:now)
        let phase = PhaseStamp(day:Double(day),known:Double(day+3600000),phase:"bear")
        let board = StrategyBoard(rows:rows,missing:[],now:now,days:1,metric:.net,stamps:[phase])
        let item = try XCTUnwrap(board.entries.first)
        XCTAssertEqual(item.breakdown.assigned,2)
        XCTAssertNotNil(item.breakdown.cell(side:"unknown",phase:"unknown"))
        for width in [CGFloat(320),430] {
            for size in [DynamicTypeSize.large,.accessibility2] {
                for scheme in [ColorScheme.light,.dark] {
                    let view = StrategyPhaseHeatmap(item:item) { _ in }
                        .environment(\.dynamicTypeSize,size)
                        .environment(\.colorScheme,scheme)
                        .environment(\.locale,Locale(identifier:"de_AT"))
                        .frame(width:width-32)
                    let image = try XCTUnwrap(ImageRenderer(content:view).uiImage)
                    XCTAssertGreaterThan(image.size.height,200)
                    XCTAssertLessThanOrEqual(image.size.width,width)
                }
            }
        }
    }

    @MainActor func testPhaseCardRendering() throws {
        let board = StrategyBoard(rows:[try ranked("BTC Strategie")],missing:[],now:now,days:28,metric:.net)
        let item = try XCTUnwrap(board.entries.first)
        for width in [CGFloat(320),390,430] {
            for size in [DynamicTypeSize.large,.accessibility2] {
                for scheme in [ColorScheme.light,.dark] {
                    let view = PhaseCard(item:item,choice:.all)
                        .environment(\.dynamicTypeSize,size)
                        .environment(\.colorScheme,scheme)
                        .frame(width:width-32)
                    let image = try XCTUnwrap(ImageRenderer(content:view).uiImage)
                    XCTAssertGreaterThan(image.size.height,100)
                    XCTAssertLessThanOrEqual(image.size.width,width)
                }
            }
        }
    }

    @MainActor func testStrategyOverviewRendering() throws {
        let board = StrategyBoard(rows:[try ranked("BTC"),try ranked("ETH",fees:false)],
                                  missing:[],now:now,days:28,metric:.net)
        XCTAssertEqual(board.entries.count,2)
        for width in [CGFloat(320),390,430] {
            for size in [DynamicTypeSize.large,.accessibility2] {
                for scheme in [ColorScheme.light,.dark] {
                    let view = StrategyOverview(board:board,filter:.constant(.incomplete))
                        .environment(\.dynamicTypeSize,size)
                        .environment(\.colorScheme,scheme)
                        .environment(\.locale,Locale(identifier:"de_AT"))
                        .frame(width:width-32)
                    let image = try XCTUnwrap(ImageRenderer(content:view).uiImage)
                    XCTAssertGreaterThan(image.size.height,80)
                    XCTAssertLessThanOrEqual(image.size.width,width)
                    let capture = XCTAttachment(image:image)
                    capture.name = "Strategiecheck-\(Int(width))-\(size)-\(scheme)"
                    capture.lifetime = .keepAlways
                    add(capture)
                }
            }
        }
    }

    @MainActor func testRankCardRendering() throws {
        let board = StrategyBoard(rows:[try ranked("BTC Trendfolge und Absicherung")],
                                  missing:[],now:now,days:28,metric:.net)
        let item = try XCTUnwrap(board.entries.first)
        for width in [CGFloat(320),390,430] {
            for size in [DynamicTypeSize.large,.accessibility2] {
                for scheme in [ColorScheme.light,.dark] {
                    let card = RankCard(item:item,place:1,metric:.stress)
                        .environment(\.dynamicTypeSize,size)
                        .environment(\.colorScheme,scheme)
                        .environment(\.locale,Locale(identifier:"de_AT"))
                        .frame(width:width-32)
                    let image = try XCTUnwrap(ImageRenderer(content:card).uiImage)
                    XCTAssertGreaterThan(image.size.height,120)
                    XCTAssertLessThanOrEqual(image.size.width,width)
                    let capture = XCTAttachment(image:image)
                    capture.name = "Rang-\(Int(width))-\(size)-\(scheme)"
                    capture.lifetime = .keepAlways
                    add(capture)
                }
            }
        }
    }
}

final class IPhoneBudgetAcceptance: XCTestCase {
    @MainActor func testBudgetRendering() throws {
        for width in [CGFloat(320),375,430] {
            for size in [DynamicTypeSize.large,.accessibility2] {
                let b = try XCTUnwrap(SharedBudget(capital:"10000",limit:"1000",shock:5,
                                                   scenario:.peak,entries:[:],available:[]))
                let view = BudgetResult(b:b)
                    .environment(\.dynamicTypeSize,size)
                    .environment(\.locale,Locale(identifier:"de_AT"))
                    .frame(width:width-32)
                let renderer = ImageRenderer(content:view)
                let image = try XCTUnwrap(renderer.uiImage)
                XCTAssertGreaterThan(image.size.height,60)
                XCTAssertLessThanOrEqual(image.size.width,width)
                let capture = XCTAttachment(image:image)
                capture.name = "Budget-\(Int(width))-\(size)"
                capture.lifetime = .keepAlways
                add(capture)
            }
        }
    }
    @MainActor func testLockedSessionClearsPaperRows() {
        let session = Session()
        session.reports["sample"] = Report(at:1790000000000,rows:[],messages:[],alarmCount:nil)
        session.lock()
        XCTAssertTrue(session.reports.isEmpty)
        XCTAssertFalse(session.valid)
    }
}
#endif

extension PaperSnapshotTests {
    func testMixedLedger() throws {
        let json = """
        {"at":1790000000000,"rows":[{"id":"test","name":"Test","unit":"USDT","at":1790000000000,
        "group":"Paper","initial":1000,"started":1789999990000,"through":1790000000000,"closed":3,
        "trades":[{"at":1789999991000,"net":12,"fee":1,"funding":0},
        {"at":1789999992000,"net":-4,"fee":1,"funding":0},{"at":1789999993000,"net":2,"funding":0}]}]}
        """
        let r = try JSONDecoder().decode(Report.self,from:Data(json.utf8))
        let item = try XCTUnwrap(PaperSnapshot.collect(["test":r],missing:[],now:now).first)
        let e = try XCTUnwrap(BotEconomics(item))
        XCTAssertEqual(e.net,10)
        XCTAssertEqual(e.gains,14)
        XCTAssertEqual(e.losses,-4)
        XCTAssertEqual(e.withoutBest,-2)
        XCTAssertNil(e.feeStress)
    }
}

extension PaperSnapshotTests {
    func wld(_ sides:[String], catchup:Bool = false) throws -> [PaperSnapshot] {
        let ms = now.timeIntervalSince1970*1000
        let rows:[[String:Any]] = sides.enumerated().map { i,side in
            let pos:[String:Any] = ["entry":10,"quantity":1,"stop":9,"target":12,"at":ms-(i==2 ? 2000:1000),"side":side,"catchup":catchup]
            return ["id":String(i),"name":String(i),"group":"Forward","unit":"USDT","at":ms,"open":1,"position":pos,"started":ms-3000]
        }
        let json = try JSONSerialization.data(withJSONObject:["at":ms,"rows":rows])
        let report = try JSONDecoder().decode(Report.self,from:json)
        return PaperSnapshot.collect(["wld-breakout-forward":report],missing:[],now:now)
    }
    private func hourly(_ factor:Double) -> [Candle] {
        let end = SpotLink.end(now)
        var price = 100.0
        return (0...72).map { i in
            let start = price
            price *= 1 + factor * (i.isMultiple(of:2) ? 0.01 : -0.02)
            return Candle(id:end.addingTimeInterval(Double(i-73)*3600),
                          open:start,high:max(start,price),low:min(start,price),close:price)
        }
    }
    private func week(_ flipAt:Int = 168) -> [Candle] {
        let end = SpotLink.end(now)
        var price = 100.0
        return (0..<168).map { i in
            let start = price
            let r = i.isMultiple(of:2) ? 0.01 : -0.02
            price *= 1 + (i >= flipAt ? -r : r)
            return Candle(id:end.addingTimeInterval(Double(i-168)*3600),
                          open:start,high:max(start,price),low:min(start,price),close:price)
        }
    }
    func testFollowingDayCannotChangeEarlierSignal() throws {
        let link = SpotLink(left:"BTC",right:"ETH",day:nil,threeDays:nil)
        let a = week()
        let rows = link.followUps(["BTC":a,"ETH":week(144)],missing:[],now:now)
        XCTAssertEqual(rows.map(\.id),[24,48,72].map { SpotLink.end(now).addingTimeInterval(-3600 * Double($0)) })
        XCTAssertEqual(rows.map(\.outcome),[.reversed,.held,.held])
        for row in rows {
            XCTAssertEqual(try XCTUnwrap(row.signal.day),1,accuracy:1e-10)
            XCTAssertEqual(try XCTUnwrap(row.signal.threeDays),1,accuracy:1e-10)
        }
        let negative = link.followUps(["BTC":a,"ETH":week(0)],missing:[],now:now)
        XCTAssertEqual(negative.map(\.outcome),[.held,.held,.held])
        XCTAssertTrue(negative.allSatisfy { $0.signal.direction == .opposite })
    }
    func testFollowWindowBoundariesAndMissingHours() {
        let link = SpotLink(left:"BTC",right:"ETH",day:nil,threeDays:nil)
        let a = week()
        func outcomes(_ b:[Candle]) -> [SpotLink.Follow.Outcome] {
            link.followUps(["BTC":a,"ETH":b],missing:[],now:now).map(\.outcome)
        }
        XCTAssertEqual(outcomes(Array(a.suffix(145))),[.held,.held,.held])
        XCTAssertEqual(outcomes(Array(a.suffix(144))),[.held,.held,.unknown])
        XCTAssertEqual(outcomes(Array(a.dropLast())),[.unknown,.held,.held])
        var b = a
        b.insert(a[150],at:150)
        XCTAssertEqual(outcomes(b),[.unknown,.held,.held])
        XCTAssertTrue(link.followUps(["BTC":a,"ETH":a],missing:["BTC"],now:now).isEmpty)
    }
    func testFollowThresholdAndNeutral() {
        func result(_ r:Double?,_ next:Double?) -> SpotLink.Follow.Outcome {
            let signal = SpotLink(left:"BTC",right:"ETH",day:r,threeDays:r)
            return SpotLink.Follow(id:now,signal:signal,next:next).outcome
        }
        XCTAssertEqual(result(0.75,0.75),.held)
        XCTAssertEqual(result(-0.75,0.75),.reversed)
        XCTAssertEqual(result(-0.75,-0.749),.faded)
        XCTAssertEqual(result(0.749,1),.neutral)
        XCTAssertEqual(result(nil,1),.unknown)
        XCTAssertEqual(result(1,nil),.unknown)
    }
    func testWeeklyUTCAndRemoval() throws {
        let start = try XCTUnwrap(ISO8601DateFormatter().date(from:"2026-10-05T00:00:00Z"))
        let end = start.addingTimeInterval(12*604800)
        func trade(_ week:Int,_ amount:Double) -> Trade {
            Trade(at:start.addingTimeInterval(Double(week)*604800).timeIntervalSince1970*1000,
                  net:amount,fee:0.5,funding:0,slip:0,uncertain:false)
        }
        let trades = [trade(-1,500),trade(12,600)] + [1,2,3,4,5,6,-4].enumerated().map { trade($0.offset,Double($0.element)) }
        let r = try XCTUnwrap(WeeklyReview(start:start.addingTimeInterval(-604800),end:end.addingTimeInterval(86400),trades:trades))
        XCTAssertEqual(r.weeks.first?.id,start)
        XCTAssertEqual(r.weeks.count,12)
        XCTAssertEqual(r.active,7)
        XCTAssertEqual(r.net,17)
        XCTAssertEqual(r.trimmed,-3)
        XCTAssertEqual(r.stressed,13.5)
        XCTAssertEqual(r.removed,5)
        let short = try XCTUnwrap(WeeklyReview(start:start.addingTimeInterval(1),end:end,trades:trades))
        XCTAssertEqual(short.weeks.count,11)
        XCTAssertEqual(short.net,16)
        XCTAssertNil(WeeklyReview(start:end.addingTimeInterval(-1),end:end,trades:[]))
        let mixed = try XCTUnwrap(WeeklyReview(start:start,end:end,trades:[trade(0,40),trade(0,-45),trade(1,1)]))
        XCTAssertEqual(mixed.trimmed,-5)
        XCTAssertEqual(mixed.removed,1)
    }
    func testWeeklyIncomplete() throws {
        let end = now
        let start = end.addingTimeInterval(-15*86400)
        let t = Trade(at:end.addingTimeInterval(-8*86400).timeIntervalSince1970*1000,net:1,
                      fee:nil,funding:nil,slip:nil,uncertain:true)
        let r = try XCTUnwrap(WeeklyReview(start:start,end:end,trades:[t]))
        XCTAssertTrue(r.provisional)
        XCTAssertNil(r.stressed)
        XCTAssertNil(r.trimmed)
        XCTAssertEqual(r.net,1)
        XCTAssertNil(WeeklyReview(start:start,end:end,trades:[])?.net)
    }
    func testRegimeExposure() throws {
        let rows = try wld(["LONG","LONG","SHORT"])
        let overlap = PaperOverlap.assess(rows,failed:false,now:now)
        XCTAssertEqual(PhaseExposure(overlap,phase:"bear")?.conflict,"Long im Bärenmarkt · 2")
        XCTAssertEqual(PhaseExposure(overlap,phase:"bull")?.conflict,"Short im Bullenmarkt · 1")
        XCTAssertNil(PhaseExposure(overlap,phase:"range")?.conflict)
        XCTAssertNil(PhaseExposure(overlap,phase:nil)?.conflict)
        XCTAssertNil(PhaseExposure(PaperOverlap.assess(rows,failed:false,now:now.addingTimeInterval(1800)),phase:"bear"))
        XCTAssertNil(PhaseExposure(PaperOverlap.assess(rows,failed:true,now:now),phase:"bear"))
        let gaps = PaperOverlap.assess(try wld(["LONG"],catchup:true),failed:false,now:now)
        XCTAssertEqual(PhaseExposure(gaps,phase:"bear")?.unresolved,1)
        XCTAssertNil(PhaseExposure(gaps,phase:"bear")?.conflict)
    }
    private func ranked(_ id:String, fees:Bool = true, same:Bool = false, change:Int = 50) throws -> PaperSnapshot {
        let stamp = Int(now.timeIntervalSince1970*1000)
        let end = Int(Gate.utc.startOfDay(for:now).timeIntervalSince1970*1000)
        let start = end - 28*86400000
        let fee = fees ? "2" : "null"
        let json = """
        {"at":\(stamp),"rows":[{"id":"\(id)","name":"\(id)","group":"Paper","unit":"USDT","at":\(stamp),"closed":5,"initial":900,"started":\(start-10000),"through":\(stamp),"trades":[
        {"at":\(start-1),"net":100},{"at":\(start),"net":100,"fee":2},
        {"at":\(start+(same ? 0 : 1)),"net":-220,"fee":2},
        {"at":\(end-1),"net":\(change),"fee":\(fee)},{"at":\(end),"net":5000}]}]}
        """
        let r = try JSONDecoder().decode(Report.self,from:Data(json.utf8))
        return try XCTUnwrap(PaperSnapshot.collect(["test":r],missing:[],now:now).first)
    }
    func testRankingBoundaries() throws {
        let a = try ranked("a")
        let board = StrategyBoard(rows:[a],missing:[],now:now,days:28,metric:.net)
        let item = try XCTUnwrap(board.entries.first)
        XCTAssertEqual(item.count,3)
        XCTAssertEqual(item.net,-7,accuracy:1e-10)
        XCTAssertEqual(item.drawdown,20,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(item.fees),0.6,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(item.stress),-7.6,accuracy:1e-10)
        XCTAssertEqual(item.trimmed,-17,accuracy:1e-10)
        XCTAssertTrue(item.uncertain)
        let merged = StrategyBoard(rows:[try ranked("c",same:true)],missing:[],now:now,days:28,metric:.drawdown)
        XCTAssertEqual(try XCTUnwrap(merged.entries.first).drawdown,12,accuracy:1e-10)
    }
    func testRankingCoverage() throws {
        let a = try ranked("a")
        let b = try ranked("b",fees:false,change:300)
        let c = try ranked("c")
        func list(_ m:StrategyBoard.Metric) -> [String] {
            StrategyBoard(rows:[c,b,a],missing:[],now:now,days:28,metric:m).entries.map(\.name)
        }
        XCTAssertEqual(list(.net),["b","a","c"])
        XCTAssertEqual(list(.stress),["a","c"])
        XCTAssertEqual(list(.fees),["a","c"])
        XCTAssertEqual(StrategyBoard(rows:[a,b],missing:[],now:now,days:84,metric:.net).excluded.count,2)
        XCTAssertTrue(StrategyBoard(rows:[a,a],missing:[],now:now,days:28,metric:.net).entries.isEmpty)
        XCTAssertTrue(StrategyBoard(rows:[a],missing:["test"],now:now,days:28,metric:.net).entries.isEmpty)
        XCTAssertTrue(StrategyBoard(rows:[a],missing:[],now:now,days:7,metric:.trimmed).entries.isEmpty)
    }
    func testSpotReturnsAndFailures() throws {
        let a = hourly(1), b = hourly(2), c = hourly(-1)
        let pairs = SpotLink.pairs(["BTC":a,"ETH":b,"SOL":c],missing:[],now:now)
        XCTAssertEqual(pairs.map(\.id),["BTC / ETH","BTC / SOL","BTC / XRP","ETH / SOL","ETH / XRP","SOL / XRP"])
        XCTAssertEqual(try XCTUnwrap(pairs[0].day),1,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(pairs[1].threeDays),-1,accuracy:1e-10)
        let failed = SpotLink.pairs(["BTC":a,"ETH":b,"SOL":c],missing:["ETH"],now:now)
        XCTAssertNil(failed[0].day)
        XCTAssertNotNil(failed[1].day)
        XCTAssertNil(failed[3].threeDays)
        XCTAssertNil(SpotLink.measure(a,hourly(0),hours:24,now:now))
    }
    func testSpotRequiresSynchronousClosedHours() {
        let a = hourly(1)
        var shifted = a
        shifted[1] = a[2]
        XCTAssertNil(SpotLink.measure(a,shifted,hours:72,now:now))
        XCTAssertNotNil(SpotLink.measure(a,shifted,hours:24,now:now))
        XCTAssertNil(SpotLink.measure(a,Array(a.suffix(24)),hours:24,now:now))
        XCTAssertNil(SpotLink.measure(a,a,hours:24,now:now.addingTimeInterval(3600)))
        XCTAssertNil(SpotLink.measure(a,a,hours:24,now:now.addingTimeInterval(-3600)))
        XCTAssertNil(SpotLink.measure(a,a,hours:0,now:now))
    }
    func testSpotDirectionDependsOnBothWindows() {
        let labels = ["a":" btc long ","b":"ETH LONG","c":"ETH SHORT"]
        func alerts(_ day:Double?,_ longer:Double?,_ size:Int64 = 10) -> [String] {
            SpotLink(left:"BTC",right:"ETH",day:day,threeDays:longer)
                .sharedRisks(groups:labels,amounts:["a":size,"b":12,"c":12])
        }
        XCTAssertEqual(alerts(0.75,0.75),["BTC LONG + ETH LONG"])
        XCTAssertEqual(alerts(-0.75,-0.75),["BTC LONG + ETH SHORT"])
        XCTAssertTrue(alerts(0.9,-0.9).isEmpty)
        XCTAssertTrue(alerts(0.9,nil).isEmpty)
        XCTAssertTrue(alerts(0.9,0.74).isEmpty)
        XCTAssertTrue(alerts(1,1,0).isEmpty)
    }
    func testSplitJointAndTotalLimits() throws {
        let b = try XCTUnwrap(SharedBudget(capital:"1000",limit:"25",shock:5,scenario:.manual,
            entries:["A":"300","B":"100","C":"250","D":"250"],available:["A","B","C","D"]))
        let plan = try XCTUnwrap(RiskSplit(budget:b,groups:["A":" btc ","B":"BTC","C":"ETH","D":"SOL"],capPercent:50))
        XCTAssertEqual(plan.capacity,50000)
        XCTAssertEqual(plan.groupLimit,25000)
        XCTAssertEqual(plan.members["BTC"],["A","B"])
        XCTAssertEqual(plan.planned,["A":12500,"B":4166,"C":16666,"D":16666])
        XCTAssertEqual(plan.used,49998)
        XCTAssertEqual(plan.loss,249990)
    }
    func testSplitMissingOrZero() throws {
        func build(_ limit:String) throws -> SharedBudget {
            try XCTUnwrap(SharedBudget(capital:"100",limit:limit,shock:3,scenario:.manual,
                entries:["A":"80"],available:["A"]))
        }
        let b = try build("100")
        XCTAssertNil(RiskSplit(budget:try build(""),groups:["A":"G"],capPercent:50))
        XCTAssertNil(RiskSplit(budget:b,groups:[:],capPercent:50))
        XCTAssertNil(RiskSplit(budget:b,groups:["A":" "],capPercent:50))
        XCTAssertNil(RiskSplit(budget:b,groups:["A":"G"],capPercent:101))
        XCTAssertEqual(RiskSplit(budget:try build("0"),groups:["A":"G"],capPercent:50)?.used,0)
        XCTAssertEqual(RiskSplit(budget:b,groups:["A":"G"],capPercent:100)?.used,8000)
        XCTAssertEqual(RiskSplit(budget:b,groups:["A":"G"],capPercent:50)?.used,5000)
    }
    func testSplitWLDMapping() throws {
        let items = try wld(["LONG","LONG","SHORT","?"])
        let report = try XCTUnwrap(PaperOverlap.assess(items,failed:false,now:now))
        XCTAssertEqual(report.groupByID.values.sorted(),["WLD LONG","WLD LONG","WLD SHORT"])
        XCTAssertEqual(report.groupByID["wld-breakout-forward/2"],"WLD SHORT")
        let delayed = try wld(["LONG"],catchup:true)
        XCTAssertTrue(try XCTUnwrap(PaperOverlap.assess(delayed,failed:false,now:now)).groupByID.isEmpty)
    }
    func testOverlapDirectionAndClock() throws {
        let items = try wld(["LONG","LONG","LONG","SHORT","?"])
        let found = try XCTUnwrap(PaperOverlap.assess(items,failed:false,now:now))
        XCTAssertEqual(found.sides.map { $0.names.count },[3,1])
        XCTAssertEqual(found.sides.first?.sameEntryCount,2)
        XCTAssertEqual(found.unknown,1)
        XCTAssertTrue(found.multiple)
        XCTAssertNil(PaperOverlap.assess(items,failed:true,now:now))
        XCTAssertNil(PaperOverlap.assess(items+items,failed:false,now:now))
        XCTAssertNil(PaperOverlap.assess(items,failed:false,now:now.addingTimeInterval(1800)))
        XCTAssertNil(PaperOverlap.assess(items,failed:false,now:Gate.cutoff))
    }
    func testOppositeAndCatchup() throws {
        let a = try wld(["LONG","SHORT"])
        XCTAssertEqual(PaperOverlap.assess(a,failed:false,now:now)?.multiple,false)
        let b = try wld(["LONG","LONG"],catchup:true)
        XCTAssertEqual(PaperOverlap.assess(b,failed:false,now:now)?.unknown,2)
        XCTAssertNil(PaperOverlap.assess(try rows(),failed:false,now:now))
    }
    func testExtraCosts() throws {
        let row = try XCTUnwrap(rows().first)
        XCTAssertNil(OperatingCosts(row,hosting:"",data:"0",ai:"0",other:"0"))
        let c = try XCTUnwrap(OperatingCosts(row,hosting:"0,60",data:"0.20",ai:"0",other:"0.20"))
        XCTAssertEqual(c.after,-3,accuracy:0.0001)
        XCTAssertTrue(c.uncertain)
        XCTAssertEqual(c.perClose,c.after)
    }
}

#if canImport(SwiftUI) && canImport(UIKit)
extension IPhoneBudgetAcceptance {
    @MainActor func testOverlapRendering() throws {
        let group = PaperOverlap.Side(id:"LONG",names:["Modell A","Modell B"],sameEntryCount:2)
        let report = PaperOverlap(sides:[group],unknown:1,outside:3,snapshot:Date(timeIntervalSince1970:1790000000))
        for width in [CGFloat(320),430] {
            for item in [nil,report] as [PaperOverlap?] {
                let view = OverlapPanel(report:item).environment(\.dynamicTypeSize,.accessibility2)
                    .frame(width:width-32)
                let renderer = ImageRenderer(content:view)
                let image = try XCTUnwrap(renderer.uiImage)
                XCTAssertGreaterThan(image.size.height,60)
                XCTAssertLessThanOrEqual(image.size.width,width)
                let capture = XCTAttachment(image:image)
                capture.name = "WLD-\(Int(width))-\(item == nil ? "unavailable" : "overlap")"
                capture.lifetime = .keepAlways
                add(capture)
            }
        }
    }
}
#endif

extension MeridianTests {
    func testBuild12PartialAndFX() throws {
        let t = Int(Date().timeIntervalSince1970*1000)-5000
        let now = Date(timeIntervalSince1970:Double(t)/1000)
        let raw = """
        {"private":true,"data":{"portfolio":{"manualVenueBalances":[{"venue":"OKX","valueUsd":84.01,"updatedAt":\(t),"source":"OKX_READ_API_ASSET_VALUATION"},{"venue":"Pionex","valueUsd":10,"updatedAt":"\(t)"}]}}}
        """
        let rate = """
        {"error":[],"result":{"ZEURZUSD":[["1.25","2",\(t/1000)]],"last":"123"}}
        """
        let d: Depot = try Catalog.call("depotProjection",[raw,"","","","",String(t),"","","",rate,""])
        XCTAssertNil(d.total(now))
        XCTAssertEqual(try XCTUnwrap(d.subtotal(now)),94.01,accuracy:0.001)
        XCTAssertEqual(d.rate(now,euro:true),0.8)
        XCTAssertNil(d.rate(now.addingTimeInterval(181),euro:true))
        XCTAssertNil(d.risk)
        XCTAssertEqual(d.rate(now,euro:false),1)
    }
    func testBuild12FallbackNeverClearsRisk() throws {
        let t = Int(Date().timeIntervalSince1970*1000)-5000
        let now = Date(timeIntervalSince1970:Double(t)/1000)
        let raw = """
        {"private":true,"data":{"pionexAccountSync":{"status":"OK"},"pionexAccount":{"readOnly":true,"source":"PIONEX_READ_API","positionsObservedAt":\(t),"snapshotAt":\(t),"futuresPositions":[{"positionId":"a","symbol":"BTC_USDT","source":"PIONEX_FUTURES_READ_API","side":"SHORT","markPrice":100,"liquidationPrice":108}]}}}
        """
        let d: Depot = try Catalog.call("depotProjection",[raw,"","","","",String(t)])
        XCTAssertEqual(d.currentFutures(now)?.rows.first?.distance,8)
        XCTAssertNil(d.currentFutures(now.addingTimeInterval(900)))
        XCTAssertEqual(d.risk?.alerts.first?.distance,8)
        XCTAssertEqual(d.risk?.full,false)
        XCTAssertNil(d.currentRisk(now.addingTimeInterval(900)))
        var center = RiskCenter()
        XCTAssertTrue(center.ingest(d.risk,at:now,elapsedMS:5))
        XCTAssertEqual(center.status(now),.alert)
        XCTAssertEqual(center.status(now.addingTimeInterval(900)),.expired)
    }
    func testBuild12PrivateAndPublicSeparation() {
        let now = Gate.cutoff.addingTimeInterval(10)
        XCTAssertTrue(Reader.allows(Reader.pionexURL, authenticated:true, now:now))
        XCTAssertFalse(Reader.allows(Reader.pionexURL, authenticated:false, now:now))
        for url in [Reader.krakenEUR,Reader.krakenUSD,Reader.krakenDirect] {
            XCTAssertTrue(Reader.allows(url,authenticated:false,now:now))
            XCTAssertFalse(Reader.allows(url,authenticated:true,now:now))
        }
    }
}

#if canImport(SwiftUI) && canImport(UIKit) && canImport(JavaScriptCore)
extension MeridianTests {
    func testNativeStudyComparison15() throws {
        let data = Data(#"{"as_of":1767225600000,"research":{"as_of":1767225600000,"rows":[{"phase":"stress","variant":"LS01","net":-1,"trades":0,"drawdown":0.05,"ex_best":-3},{"phase":"forward","variant":"LS010","net":9},{"phase":"holdout","variant":"LS01","net":0},{"phase":"train","variant":"LS01","net":40}]}}"#.utf8)
        let report = try Catalog.report("research", data)
        let matches = StudyPhase15.comparison(report.rows, name: "LS01")
        XCTAssertEqual(matches.map(\.group), ["holdout","stress"])
        XCTAssertNil(matches.first?.maxDD)
        XCTAssertEqual(matches.first?.net, 0)
        XCTAssertEqual(matches.last?.maxDD, 5)
        XCTAssertEqual(matches.last?.withoutBest, -3)
        XCTAssertEqual(matches.last?.closed, 0)
    }

    func testNativeOverview15() throws {
        let now = Date(timeIntervalSince1970: 1767225600)
        let raw = #"{"at":1767225600000,"rows":[{"id":"a","name":"A","group":"Paper","unit":"USDT","at":1767225600000,"open":2},{"id":"b","name":"B","group":"Paper","unit":"USDT","at":1767225600000},{"id":"c","name":"C","group":"Paper","unit":"USDT","at":1767225600000,"open":0}]}"#
        let r = try JSONDecoder().decode(Report.self, from: Data(raw.utf8))
        let info = PaperOverview15(reports: ["source":r,"research":r], missing:["source","BTC","research"], now:now)
        XCTAssertEqual(info.count, 3)
        XCTAssertEqual(info.withPositions, 1)
        XCTAssertEqual(info.unknownPositions, 1)
        XCTAssertEqual(info.missing, 1)
        XCTAssertEqual(info.review, 3)
        XCTAssertEqual(info.journals, 0)
        XCTAssertNil(info.overlap)
        XCTAssertEqual(PaperOverview15(reports:["source":r], missing:[], now:Gate.cutoff).count, 3)
    }

    func testNativePeerSearch15() throws {
        let raw = #"{"at":1767225600000,"rows":[{"id":"a","name":"Alpha","version":"R12","group":"V12","unit":"USDT","at":1767225600000,"netPct":3,"cohort":"x"},{"id":"b","name":"Beta","group":"V12","unit":"USDT","at":1767225600000,"netPct":2,"cohort":"x"}]}"#
        let records = ["v12-winners140":try JSONDecoder().decode(Report.self, from: Data(raw.utf8))]
        let now = Date(timeIntervalSince1970:1767225600)
        let groups = Comparison.available(records, missing:[], now:now)
        XCTAssertEqual(groups.filter { $0.containsName(" r12 ") }.first?.rows.count, 2)
        XCTAssertEqual(groups.filter { $0.containsName("BETA") }.count, 1)
        XCTAssertTrue(groups.filter { $0.containsName("unknown") }.isEmpty)
        XCTAssertTrue(Comparison.available(records, missing:["v12-winners140"], now:now).isEmpty)
        XCTAssertTrue(Comparison.available(records, missing:[], now:now.addingTimeInterval(86400)).isEmpty)
        XCTAssertTrue(Comparison.available(records, missing:[], now:Gate.cutoff).isEmpty)
    }
}

extension IPhoneBudgetAcceptance {
    @MainActor func testNativeMetricsRendering15() throws {
        let data = Data(#"{"id":"stress:LS01","name":"LS01","group":"stress","unit":"USDT","at":1767225600000,"net":-123.4,"closed":0,"maxDD":3.5,"withoutBest":-160.8}"#.utf8)
        let account = try JSONDecoder().decode(Account.self, from:data)
        for width in [CGFloat(320),390,430] {
            for size in [DynamicTypeSize.large,.accessibility2] {
                let view = StudyMetrics15(row:account)
                    .environment(\.dynamicTypeSize,size)
                    .environment(\.locale,Locale(identifier:"de_AT"))
                    .frame(width:width-68)
                let renderer = ImageRenderer(content:view)
                let image = try XCTUnwrap(renderer.uiImage)
                XCTAssertGreaterThan(image.size.height,60)
                XCTAssertLessThanOrEqual(image.size.width,width)
                let attachment = XCTAttachment(image:image)
                attachment.name = "Strategie-\(Int(width))-\(size)"
                attachment.lifetime = .keepAlways
                add(attachment)
            }
        }
    }
}
#endif

extension RiskCenterTests {
    func testLocalRiskSurvivesReplayedClear() {
        var c = RiskCenter()
        let f = Depot.Futures(observed:sample().checked,reported:1,rows:sample().alerts)
        c.ingest(sample(1,[]),at:now.addingTimeInterval(1),elapsedMS:5,futures:f)
        XCTAssertEqual(c.status(now.addingTimeInterval(1)),.alert)
        XCTAssertNotNil(c.notice(at:now.addingTimeInterval(1)))
        XCTAssertTrue(c.incidents.isEmpty)
        c.ingest(sample(1,[]),at:now.addingTimeInterval(900),elapsedMS:5)
        XCTAssertEqual(c.status(now.addingTimeInterval(900)),.incomplete)
        c.ingest(sample(901,[],full:false),at:now.addingTimeInterval(901),elapsedMS:5)
        XCTAssertEqual(c.status(now.addingTimeInterval(901)),.incomplete)
        c.ingest(sample(902,[]),at:now.addingTimeInterval(902),elapsedMS:5)
        XCTAssertEqual(c.status(now.addingTimeInterval(902)),.clear)
    }
    func testLocalThresholdAndEscalation() {
        var c = RiskCenter()
        func snapshot(_ sec: Double, _ value: Double) -> Depot.Futures {
            Depot.Futures(observed:sample(sec).checked,reported:1,rows:sample(sec,[value]).alerts)
        }
        for value in [11.0,10.0] {
            c.ingest(sample(0,[]),at:now,elapsedMS:0,futures:snapshot(0,value))
            XCTAssertEqual(c.status(now),.clear)
        }
        c.ingest(nil,at:now,elapsedMS:0,futures:snapshot(0,8))
        let first = c.notice(at:now)
        XCTAssertNotNil(first)
        c.ingest(nil,at:now,elapsedMS:0,futures:snapshot(0,8))
        XCTAssertEqual(first,c.notice(at:now))
        let later = now.addingTimeInterval(1)
        c.ingest(nil,at:later,elapsedMS:0,futures:snapshot(1,6))
        XCTAssertNotEqual(first,c.notice(at:later))
        c.ingest(sample(1,[6]),at:later,elapsedMS:0,futures:snapshot(1,6))
        XCTAssertNil(c.localWarning)
        XCTAssertEqual(c.unread,1)
    }
    func testHistoryGapBoundary() {
        let series = HistorySegments([0.0,1800000,3600001,5500000,5501000].map { DailyReturn(at:$0,value:1) })
        XCTAssertEqual(series.samples.map { $0.segment },[0,0,1,2,2])
        XCTAssertEqual(series.samples.map { $0.isolated },[false,false,true,false,false])
        XCTAssertTrue(series.hasBreak)
        XCTAssertFalse(HistorySegments([]).hasBreak)
    }
}

extension MeridianTests {
    func testStudyFilter19SeparatesPhaseSampleAndMissingMetrics() throws {
        let data = Data("""
        {"as_of":1767225600000,"research":{"as_of":1767225600000,"rows":[
          {"phase":"forward","variant":"Z","net":400,"trades":3,"drawdown":0.1,"ex_best":-1},
          {"phase":"forward","variant":"A","net":1,"trades":2,"drawdown":0,"ex_best":0},
          {"phase":"forward","variant":"B","net":10,"trades":1,"drawdown":0,"ex_best":0},
          {"phase":"forward","variant":"C","net":0},
          {"phase":"stress","variant":"Z","net":10,"trades":3,"drawdown":0,"ex_best":2}
        ]}}
        """.utf8)
        let rows = try Catalog.report("research", data).rows
        func names(_ filter: StudyFilter19, _ query: String = "") -> [String] {
            filter.rows(rows, phase: .forward, query: query).map(\.name)
        }
        XCTAssertEqual(names(.all), ["A","B","C","Z"])
        XCTAssertEqual(names(.nonPositive), ["A","Z"])
        XCTAssertEqual(names(.nonPositive, " z "), ["Z"])
        XCTAssertEqual(names(.noSample), ["B"])
        XCTAssertEqual(names(.incomplete), ["C"])
        XCTAssertTrue(StudyFilter19.nonPositive.rows(rows, phase: .stress, query: "").isEmpty)
        XCTAssertNil(StudyFilter19.caution(try XCTUnwrap(rows.last)))
    }

}

extension MeridianTests {
    func testAutomaticBiometricPromptRequiresUnlockedForegroundAndSavedAccess() {
        var attempt = AutomaticBiometricAttempt()
        XCTAssertFalse(attempt.claim(active:false,optedIn:true,idle:true,hasPasswordInput:false,available:true,stored:true))
        XCTAssertFalse(attempt.claim(active:true,optedIn:false,idle:true,hasPasswordInput:false,available:true,stored:true))
        XCTAssertFalse(attempt.claim(active:true,optedIn:true,idle:false,hasPasswordInput:false,available:true,stored:true))
        XCTAssertFalse(attempt.claim(active:true,optedIn:true,idle:true,hasPasswordInput:true,available:true,stored:true))
        XCTAssertFalse(attempt.claim(active:true,optedIn:true,idle:true,hasPasswordInput:false,available:false,stored:true))
        XCTAssertFalse(attempt.claim(active:true,optedIn:true,idle:true,hasPasswordInput:false,available:true,stored:false))
        XCTAssertFalse(attempt.attempted)
        XCTAssertTrue(attempt.claim(active:true,optedIn:true,idle:true,hasPasswordInput:false,available:true,stored:true))
        XCTAssertTrue(attempt.attempted)
    }

    func testAutomaticBiometryNeverLoopsAfterPromptOrSceneChange() {
        var attempt = AutomaticBiometricAttempt()
        XCTAssertTrue(attempt.claim(active:true,optedIn:true,idle:true,hasPasswordInput:false,available:true,stored:true))
        XCTAssertFalse(attempt.claim(active:false,optedIn:true,idle:true,hasPasswordInput:false,available:true,stored:true))
        XCTAssertFalse(attempt.claim(active:true,optedIn:true,idle:true,hasPasswordInput:false,available:true,stored:true))
        XCTAssertFalse(attempt.claim(active:true,optedIn:true,idle:true,hasPasswordInput:false,available:true,stored:true))
        // A newly locked login screen may unlock once again.
        var newScreen = AutomaticBiometricAttempt()
        XCTAssertTrue(newScreen.claim(active:true,optedIn:true,idle:true,hasPasswordInput:false,available:true,stored:true))
    }

    func testManualEntryOrCredentialRemovalSuppressesAutomaticPrompt() {
        var attempt = AutomaticBiometricAttempt()
        attempt.suppress()
        XCTAssertFalse(attempt.claim(active:true,optedIn:true,idle:true,hasPasswordInput:false,available:true,stored:true))
    }
}

final class StrategyResilienceTests: XCTestCase {
    private let day = 86400000.0
    private let lower = 1791244800000.0 // Tue 06 Oct 2026 UTC
    private func trade(_ offset: Int, _ net: Double, _ fee: Double? = 0,
                       side: String? = "LONG", late: Bool? = false) -> Trade {
        Trade(side:side,catchup:late,at:lower + Double(offset)*day,net:net,
              fee:fee,funding:0,slip:0,uncertain:false)
    }
    private func example() -> [Trade] {
        [trade(0,100,10),trade(1,-75,1),trade(7,80,8),trade(14,70,7),trade(21,60,6),
         trade(28,50,5),trade(35,40,4),trade(42,-30,3),trade(49,10,1)]
    }
    func testTradeAndBlockStressUseOnlyRemainingFees() throws {
        let r = StrategyResilience(example(),base:1000,lower:lower)
        let trades = try XCTUnwrap(r.trades), blocks = try XCTUnwrap(r.blocks)
        XCTAssertEqual(trades.removed,5)
        XCTAssertEqual(trades.remaining,4)
        XCTAssertEqual(trades.net,-5.5,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(trades.doubled),-6.4,accuracy:1e-10)
        XCTAssertEqual(blocks.removed,5)
        XCTAssertEqual(r.activeBlocks,8)
        XCTAssertEqual(blocks.net,0.5,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(blocks.doubled),-1,accuracy:1e-10)
    }
    func testSevenDayBlocksFollowWindowNotMonday() throws {
        let shifted = example().map { trade(Int(($0.at-lower)/day)+6,$0.net,$0.fee) }
        let r = StrategyResilience(shifted,base:1000,lower:lower+6*day)
        XCTAssertEqual(try XCTUnwrap(r.blocks).net,0.5,accuracy:1e-10)
    }
    func testSparseWindowAndOnlyPositiveExclusions() throws {
        let short = (0..<5).map { trade($0,1) }
        XCTAssertNil(StrategyResilience(short,base:100,lower:lower).trades)
        let sparse = (0..<6).map { trade($0,$0 == 0 ? 2 : -1) }
        let r = StrategyResilience(sparse,base:100,lower:lower)
        XCTAssertNil(r.blocks)
        XCTAssertEqual(r.trades?.removed,1)
        XCTAssertEqual(try XCTUnwrap(r.trades).net,-5,accuracy:1e-10)
    }
    func testNoLossRemovedAndNoCostsInvented() throws {
        for fee in [nil,-1.0,Double.infinity] {
            var rows = (0..<6).map { trade($0,-1) }
            rows.append(trade(8,-1,fee))
            let r = try XCTUnwrap(StrategyResilience(rows,base:100,lower:lower).trades)
            XCTAssertEqual(r.removed,0)
            XCTAssertNil(r.doubled)
            XCTAssertEqual(r.net,-7,accuracy:1e-10)
        }
    }
    func testEqualWinsKeepLatestAndUseOriginalNetOrder() throws {
        let rows = (0..<6).map { trade($0,10,Double($0+1)) }
        let r = try XCTUnwrap(StrategyResilience(rows,base:100,lower:lower).trades)
        XCTAssertEqual(try XCTUnwrap(r.doubled),4,accuracy:1e-10)
    }
    func testDirectionContributionsAndCatchUpAreIndependent() throws {
        let rows = [trade(0,5,1),trade(1,-7,1,side:"SHORT",late:true),trade(2,1,1,side:nil)]
        let r = StrategyResilience(rows,base:200,lower:lower)
        XCTAssertEqual(r.contributions.map(\.id),["LONG","SHORT","Offen"])
        for (row,expected) in zip(r.contributions,[2.5,-3.5,0.5]) {
            XCTAssertEqual(row.points,expected,accuracy:1e-10)
        }
        XCTAssertEqual(r.timely?.removed,1)
        XCTAssertEqual(try XCTUnwrap(r.timely).net,3,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(r.timely?.doubled),2,accuracy:1e-10)
        let unknown = StrategyResilience(rows+[trade(3,2,late:nil)],base:200,lower:lower)
        XCTAssertFalse(unknown.hasCatchupInfo)
        XCTAssertNil(unknown.timely)
        XCTAssertNil(StrategyResilience([trade(0,5,late:true)],base:200,lower:lower).timely)
    }
    func testCombinedRankingCoverageAndOpeningBalance() throws {
        let end = lower+14*day
        let now = Date(timeIntervalSince1970:end/1000+3600)
        let account = """
        {"at":\(end),"rows":[{"id":"s","name":"s","group":"Paper","unit":"USDT","at":\(end),
        "closed":8,"initial":900,"started":\(lower-1),"through":\(end),"trades":[
        {"at":\(lower-1),"net":100,"uncertain":true},
        {"at":\(lower),"net":100,"fee":7},{"at":\(lower+1),"net":80,"fee":6},
        {"at":\(lower+2),"net":70,"fee":5},{"at":\(lower+3),"net":60,"fee":4},
        {"at":\(lower+4),"net":50,"fee":3},{"at":\(end-1),"net":-20,"fee":2},
        {"at":\(end),"net":5000}]}]}
        """
        let data = try JSONDecoder().decode(Report.self,from:Data(account.utf8))
        let rows = PaperSnapshot.collect(["test":data],missing:[],now:now)
        let a = StrategyBoard(rows:rows,missing:[],now:now,days:14,metric:.combined)
        let entry = try XCTUnwrap(a.entries.first)
        XCTAssertTrue(entry.uncertainBase)
        XCTAssertEqual(try XCTUnwrap(entry.value(.combined)),-2.2,accuracy:1e-10)
        XCTAssertTrue(StrategyBoard(rows:rows,missing:[],now:now,days:7,metric:.combined)
            .excluded.first?.contains("sechs") == true)
        XCTAssertTrue(StrategyBoard(rows:rows,missing:["test"],now:now,days:14,metric:.combined).entries.isEmpty)
    }
    func testExitDisplayPrecision() {
        XCTAssertEqual(ShortExitStudy.amount(-8.88e-16), ShortExitStudy.amount(0))
        XCTAssertEqual(ShortExitStudy.displayed(-8.88e-16), 0)
        XCTAssertNotEqual(ShortExitStudy.amount(-0.00611172), ShortExitStudy.amount(-0.01222344))
        XCTAssertTrue(ShortExitStudy.amount(0.0001).hasPrefix("+"))
    }

    func testExitAttributionAndFees() throws {
        var p = ShortExitStudy.Pair(id:1,control:1,trial:2.25,controlFee:1,trialFee:0.5,partial:true)
        func study() -> ShortExitStudy { ShortExitStudy(start:1,through:2,total:1,pairs:[p]) }
        XCTAssertNil(study().attribution(doubled:false))
        XCTAssertNotNil(study().comparison(doubled:false))
        p.priceDelta = 1
        p.fundingDelta = -0.25
        let actual = try XCTUnwrap(study().attribution(doubled:false))
        XCTAssertEqual(actual.price,1)
        XCTAssertEqual(actual.fees,0.5)
        XCTAssertEqual(actual.funding,-0.25)
        let stress = try XCTUnwrap(study().attribution(doubled:true))
        XCTAssertEqual(stress.price,1)
        XCTAssertEqual(stress.fees,1)
        XCTAssertEqual(stress.funding,-0.25)
        p.fundingDelta = 0.25
        XCTAssertNil(study().attribution(doubled:true))
        p.priceDelta = .nan
        XCTAssertNil(study().attribution(doubled:false))
    }

    func testExitComparisonAndLeaveOneOut() throws {
        let pairs = [
            ShortExitStudy.Pair(id:1,control:30,trial:4,controlFee:1,trialFee:2,partial:true),
            ShortExitStudy.Pair(id:2,control:-1,trial:7,controlFee:1,trialFee:0.5,partial:true),
            ShortExitStudy.Pair(id:3,control:1,trial:1+1e-14,controlFee:1,trialFee:1,partial:false)
        ]
        let s = ShortExitStudy(start:1,through:3,total:4,pairs:pairs)
        let a = try XCTUnwrap(s.comparison(doubled:false))
        XCTAssertEqual([a.better,a.equal,a.worse],[1,1,1])
        XCTAssertEqual(a.difference,-18,accuracy:1e-10)
        XCTAssertTrue(a.changesSign)
        XCTAssertEqual(try XCTUnwrap(a.leaveOneOut?.lowerBound),-26,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(a.leaveOneOut?.upperBound),8,accuracy:1e-10)
        let b = try XCTUnwrap(s.comparison(doubled:true))
        XCTAssertEqual(a.impacts.map(\.id), [1,2,3])
        XCTAssertEqual(a.impacts[0].difference, -26)
        XCTAssertEqual(try XCTUnwrap(a.impacts.first?.without), 8, accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(b.impacts.first?.without), 8.5, accuracy:1e-10)
        XCTAssertEqual(b.impacts[0].difference, -27)
        XCTAssertFalse(b.impacts[2].partial)
        let single = ShortExitStudy(start:1,through:3,total:1,pairs:[pairs[0]])
        XCTAssertNil(try XCTUnwrap(single.comparison(doubled:false)).impacts[0].without)
        XCTAssertEqual(b.difference,-18.5,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(b.leaveOneOut?.upperBound),8.5,accuracy:1e-10)
    }
    func testExitComparisonRejectsDuplicateUnknownOrInvalidObservations() throws {
        let p = ShortExitStudy.Pair(id:1,control:1,trial:2,controlFee:0,trialFee:0,partial:true)
        func compare(_ pairs: [ShortExitStudy.Pair]) -> ShortExitStudy.Comparison? {
            ShortExitStudy(start:1,through:2,total:2,pairs:pairs).comparison(doubled:false)
        }
        XCTAssertNil(compare([]))
        XCTAssertNil(compare([p,p]))
        XCTAssertNil(compare([.init(id:3,control:1,trial:1,controlFee:0,trialFee:0,partial:false)]))
        XCTAssertNil(compare([.init(id:2,control:1,trial:2,controlFee:-1,trialFee:1,partial:true)]))
        XCTAssertNil(try XCTUnwrap(compare([p])).leaveOneOut)
    }
}

extension StrategyResilienceTests {
    private var boardNow: Date { Date(timeIntervalSince1970:(lower+84*day)/1000+3600) }

    private func snapshot(_ name: String, _ trades: [Trade], lag: Double = 0) throws -> PaperSnapshot {
        let end = lower+84*day
        let records = trades.map { t -> [String:Any] in
            var record: [String:Any] = ["at":t.at,"net":t.net]
            record["fee"] = t.fee
            record["funding"] = t.funding
            record["slip"] = t.slip
            record["uncertain"] = t.uncertain
            return record
        }
        let account: [String:Any] = [
            "id":name, "name":name, "group":"Paper", "unit":"USDT", "at":end,
            "initial":1000, "started":lower-day, "through":end-lag, "trades":records,
            "closed":records.count, "net":trades.reduce(0.0) { $0 + $1.net }
        ]
        let data = try JSONSerialization.data(withJSONObject:["at":end,"rows":[account]])
        let report = try JSONDecoder().decode(Report.self,from:data)
        return try XCTUnwrap(PaperSnapshot.collect(["fixture":report],missing:[],now:boardNow).first)
    }

    private func rankedEntry(_ trades: [Trade]) throws -> StrategyBoard.Entry {
        let row = try snapshot("test",trades)
        let board = StrategyBoard(rows:[row],missing:[],now:boardNow,days:84,metric:.net)
        return try XCTUnwrap(board.entries.first)
    }

    func testDiagnosisPriorityAndPercentageTolerance() throws {
        let cases: [([Trade],StrategyDiagnosis)] = [
            ([trade(0,-5,nil)], .incomplete),
            ([trade(0,-5,1)], .nonPositive),
            ([trade(0,-2),trade(7,2)], .nonPositive),
            ([trade(0,5e-8)], .nonPositive),  // 5e-9 percentage points on 1,000
            ([trade(0,1,1)], .feeSensitive),
            ([trade(0,1+5e-8,1)], .feeSensitive),
            ([trade(0,3),trade(7,-1)], .concentrated),
            ([trade(0,3),trade(7,5e-8)], .concentrated),
            ([trade(0,3),trade(7,2e-7)], .shortHistory)
        ]
        for (trades, expected) in cases {
            XCTAssertEqual(try rankedEntry(trades).diagnosis,expected,"\(trades)")
        }
    }

    func testDiagnosisDistinguishesTradesAndBlocks() throws {
        // The large winner shares a block with a loss. Dropping whole blocks leaves a gain.
        let byTrade = try rankedEntry(example().map { trade(Int(($0.at-lower)/day),$0.net) })
        XCTAssertEqual(try XCTUnwrap(byTrade.value(.combined)),-5.5,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(byTrade.value(.weekly)),0.5,accuracy:1e-10)
        XCTAssertEqual(byTrade.diagnosis,.concentrated)

        // Ten closes, but only five active blocks. The sixth survives at simple costs only.
        let five = (0..<5).flatMap { [trade(7*$0,10),trade(7*$0+1,10)] }
        let short = try rankedEntry(five)
        XCTAssertEqual(short.diagnosis,.shortHistory)
        XCTAssertNil(short.value(.weekly))
        let byBlock = try rankedEntry(five + [trade(35,1,1)])
        XCTAssertEqual(try XCTUnwrap(byBlock.value(.combined)),5,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(byBlock.value(.weekly)),0,accuracy:1e-10)
        XCTAssertEqual(byBlock.diagnosis,.concentrated)
        XCTAssertEqual(try rankedEntry(five + [trade(35,2,1)]).diagnosis,.positive)
    }

    func testWeeklyRejectsCostGapsEvenOutsideTheRetainedBlocks() throws {
        let complete = (1...6).map { trade(7*$0,10,1) }
        for offset in [-1,0] {
            let at = lower+Double(offset)*day
            let gaps = [
                trade(offset,100,nil), trade(offset,100,-1),
                Trade(at:at,net:100,fee:1,funding:nil,slip:0,uncertain:false),
                Trade(at:at,net:100,fee:1,funding:0,slip:nil,uncertain:false),
                Trade(at:at,net:100,fee:1,funding:0,slip:0,uncertain:true)
            ]
            for gap in gaps {
                let entry = try rankedEntry([gap]+complete)
                XCTAssertEqual(entry.diagnosis,.incomplete,"\(gap)")
                XCTAssertNil(entry.value(.weekly),"\(gap)")
            }
        }
        // The lower boundary is inclusive. A booking exactly at the upper one is outside.
        let row = try rankedEntry([trade(-1,1000)] + complete + [trade(84,-900,nil)])
        XCTAssertEqual(row.diagnosis,.positive)
        XCTAssertEqual(try XCTUnwrap(row.value(.weekly)),0.45,accuracy:1e-10)
    }

    func testWeeklySortAndCoverage() throws {
        let wins = (0..<6).map { trade(7*$0,10,1) }
        let a = try snapshot("a",wins), b = try snapshot("b",wins)
        let c = try snapshot("c",wins+[trade(42,8,1)])
        // Highest headline return, lowest stressed return after five blocks are removed.
        let loss = try snapshot("loss",(0..<5).map { trade(7*$0,100,1) } + [trade(35,-2,1)])
        let short = try snapshot("short",Array(wins.dropLast()))
        let gap = try snapshot("gap",wins+[trade(42,100,nil)])
        let stale = try snapshot("stale",wins,lag:1)
        let board = StrategyBoard(rows:[gap,b,loss,short,c,stale,a],missing:[],now:boardNow,
                                  days:84,metric:.weekly)
        XCTAssertEqual(board.entries.map(\.name),["c","a","b","loss"])
        XCTAssertEqual(board.excluded.count,3)
        XCTAssertEqual(try XCTUnwrap(board.entries.first?.value(.weekly)),1.6,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(board.entries.last?.value(.weekly)),-0.3,accuracy:1e-10)
        XCTAssertTrue(StrategyBoard(rows:[a],missing:["fixture"],now:boardNow,days:84,metric:.weekly)
            .entries.isEmpty)
    }
}

extension StrategyResilienceTests {
    private var hourMS: Double { day / 24 }

    private func phaseTrade(_ side: String?, _ entry: Double?, _ exit: Double, _ net: Double) -> Trade {
        var result = Trade(side:side,at:exit,net:net,fee:1,funding:0,slip:0,uncertain:false)
        result.entryMS = entry
        return result
    }

    func testPublicPhaseCacheKeepsFirstObservationAndSourceExpiry() throws {
        let name = "test." + UUID().uuidString
        let defaults = try XCTUnwrap(UserDefaults(suiteName:name))
        defer { defaults.removePersistentDomain(forName:name) }
        let pulse = MarketPulse(day:lower,score:45,asof:"2026-10-04",phase:"neutral",count:40,
                                checks:[true,false,true,false],values:[1,2,3,4],dominance:nil,fear:nil)
        let report = Report(pulse:pulse,at:lower+hourMS,rows:[],messages:nil,alarmCount:nil)
        for offset in [4.0,5.0] {
            PhaseStamp.record(report,now:Date(timeIntervalSince1970:(lower+offset*hourMS)/1000),defaults:defaults)
        }
        let stamps = PhaseStamp.cached(defaults)
        XCTAssertEqual(stamps.count,1)
        let first = try XCTUnwrap(stamps.first)
        XCTAssertEqual(first.normalized,"sideways")
        XCTAssertFalse(first.covers(lower+3*hourMS))
        XCTAssertTrue(first.covers(lower+4*hourMS+1))
        XCTAssertFalse(first.covers(lower+31*hourMS))
        XCTAssertTrue(PhaseStamp.archive.allSatisfy { $0.valid && $0.fetched != nil })
    }

    func testPhaseUsesOnlyInformationStrictlyBeforeEntry() throws {
        let first = lower+2*hourMS, second = lower+day+hourMS
        let stamps = [PhaseStamp(day:lower+day,known:second,phase:"bear"),
                      PhaseStamp(day:lower,known:first,phase:"bull")]
        // All exits occur after the second announcement. Its own timestamp is not eligible.
        let exit = second+hourMS
        let rows = [phaseTrade("LONG",first,exit,10), phaseTrade("LONG",first+1,exit,20),
                    phaseTrade("LONG",second,exit,30), phaseTrade("LONG",second+1,exit,40)]
        let report = PhaseBreakdown(trades:rows,base:1000,stamps:stamps)
        for (phase,count,net) in [("unknown",1,1.0),("bull",2,5.0),("bear",1,4.0),("all",4,10.0)] {
            let row = try XCTUnwrap(report.cell(side:"LONG",phase:phase))
            XCTAssertEqual(row.count,count)
            XCTAssertEqual(row.net,net,accuracy:1e-10)
        }
        XCTAssertNil(report.cell(side:"LONG",phase:"sideways"))
        XCTAssertNil(report.cell(side:"SHORT",phase:"all"))
    }

    func testBothPhaseExpiryClocksAreExclusive() throws {
        // Known at 01:00 expires first on receipt age. At 20:00 the UTC day limit wins.
        for (delay,expiry) in [(1,31),(20,48)] {
            let stamp = PhaseStamp(day:lower,known:lower+Double(delay)*hourMS,phase:"sideways")
            let edge = lower+Double(expiry)*hourMS
            let rows = [phaseTrade("SHORT",edge-1,edge+hourMS,15),
                        phaseTrade("SHORT",edge,edge+hourMS,-35)]
            let report = PhaseBreakdown(trades:rows,base:500,stamps:[stamp])
            let valid = try XCTUnwrap(report.cell(side:"SHORT",phase:"sideways"))
            let expired = try XCTUnwrap(report.cell(side:"SHORT",phase:"unknown"))
            XCTAssertEqual(valid.count,1)
            XCTAssertEqual(valid.net,3,accuracy:1e-10)
            XCTAssertEqual(expired.net,-7,accuracy:1e-10)
            XCTAssertEqual(expired.drawdown,7,accuracy:1e-10)
        }
    }

    func testPhaseMissingInputsRemainUnassigned() throws {
        let entry = lower+2*hourMS, exit = lower+4*hourMS
        let stamp = PhaseStamp(day:lower,known:lower+hourMS,phase:"bull")
        let rows = [phaseTrade(nil,entry,exit,5),phaseTrade("SHORT",nil,exit,-6)]
        let report = PhaseBreakdown(trades:rows,base:1000,stamps:[stamp])
        XCTAssertEqual(report.cell(side:"unknown",phase:"all")?.count,1)
        XCTAssertEqual(report.cell(side:"SHORT",phase:"unknown")?.count,1)
        XCTAssertNil(report.cell(side:"SHORT",phase:"bull"))
        let invalid = PhaseStamp(day:lower+1,known:lower+hourMS,phase:"bull")
        let conflict = PhaseStamp(day:lower,known:stamp.known,phase:"bear")
        for stamps in [[],[invalid],[stamp,conflict],[conflict,stamp]] {
            let unclassified = PhaseBreakdown(trades:[phaseTrade("LONG",entry,exit,-3)],base:1000,stamps:stamps)
            XCTAssertEqual(unclassified.cell(side:"LONG",phase:"unknown")?.count,1)
            XCTAssertNil(unclassified.cell(side:"LONG",phase:"bull"))
            XCTAssertNil(unclassified.cell(side:"LONG",phase:"bear"))
        }
        let reversed = PhaseBreakdown(trades:[phaseTrade("LONG",exit+1,exit,5)],base:1000,stamps:[stamp])
        XCTAssertEqual(reversed.cell(side:"LONG",phase:"unknown")?.count,1)
    }

    func testPhaseDrawdownNetsSameTimeClosesBeforeUpdatingPeak() throws {
        let entry = lower+2*hourMS
        let rows = [phaseTrade("LONG",entry,entry+1,100),phaseTrade("LONG",entry,entry+2,-400),
                    phaseTrade("SHORT",entry,entry+2,-800),phaseTrade("LONG",entry,entry+2,180),
                    phaseTrade("LONG",entry,entry+3,30)]
        let stamp = PhaseStamp(day:lower,known:lower+hourMS,phase:"bear")
        for trades in [rows,Array(rows.reversed())] {
            let report = PhaseBreakdown(trades:trades,base:1000,stamps:[stamp])
            // LONG balances 1000 → 1100 → 880 → 910. SHORT independently starts at 1000.
            let long = try XCTUnwrap(report.cell(side:"LONG",phase:"bear"))
            XCTAssertEqual(long.count,4)
            XCTAssertEqual(long.net,-9,accuracy:1e-10)
            XCTAssertEqual(long.drawdown,20,accuracy:1e-10)
            XCTAssertEqual(try XCTUnwrap(report.cell(side:"SHORT",phase:"all")).drawdown,80,accuracy:1e-10)
        }
    }

    func testPhaseDrawdownsAgainstAllOrderedBalancePairs() throws {
        let base = 1733.0
        let phases = ["bull","bear","sideways","unknown"]
        var stamps = [PhaseStamp]()
        var records = [(side:String,phase:String,trade:Trade)]()
        for (i,phase) in phases.enumerated() {
            let start = lower+Double(i*3)*day
            if phase != "unknown" {
                stamps.append(PhaseStamp(day:start,known:start+hourMS,phase:phase))
            }
            for (j,side) in ["LONG","SHORT"].enumerated() {
                for k in 0..<12 {
                    let cash = Double((i*37+j*71+k*53)%173-86)
                    let close = start+Double(3+k/2)*hourMS
                    records.append((side,phase,phaseTrade(side,start+2*hourMS,close,cash)))
                }
            }
        }
        let report = PhaseBreakdown(trades:records.map(\.trade),base:base,stamps:stamps)
        for side in ["LONG","SHORT"] {
            for phase in phases + ["all"] {
                let selected = records.filter { $0.side == side && (phase == "all" || $0.phase == phase) }
                let times = Set(selected.map { $0.trade.at }).sorted()
                let balances = [base] + times.map { time in
                    base + selected.filter { $0.trade.at <= time }.reduce(0.0) { $0+$1.trade.net }
                }
                var worst = 0.0
                for (i,peak) in balances.enumerated() {
                    for trough in balances.dropFirst(i) {
                        worst = max(worst,100*(peak-trough)/peak)
                    }
                }
                let cell = try XCTUnwrap(report.cell(side:side,phase:phase))
                XCTAssertEqual(cell.count,selected.count)
                XCTAssertEqual(cell.net,100*(try XCTUnwrap(balances.last)-base)/base,accuracy:1e-10)
                XCTAssertEqual(cell.drawdown,worst,accuracy:1e-10,"\(side) \(phase)")
            }
        }
    }
}

extension PaperSnapshotTests {
    // Synthetic balances. Vienna 29 Dec 22:23/22:30, 30 Dec 05:25/08:51.
    private var overnightHistory: [DailyReturn] {
        let start = 1798579380000.0
        return [(0,1000),(7,1010),(422,1030),(628,1060)].map { minute, value in
            DailyReturn(at:start+Double(minute)*60000,value:Double(value),flow:0)
        }
    }

    func testOvernightChartGuidesRetainOnlyRecordedBalances() throws {
        let points = overnightHistory
        let chart = HistorySegments(points)
        XCTAssertEqual(chart.samples.map(\.id),points.map(\.at))
        XCTAssertEqual(chart.samples.map(\.segment),[0,0,1,2])
        XCTAssertEqual(chart.samples.map(\.isolated),[false,false,true,true])
        XCTAssertEqual(chart.samples.map(\.bordersGap),[false,true,true,true])
        XCTAssertEqual(chart.gaps.map { $0.start.at },[points[1].at,points[2].at])
        XCTAssertEqual(chart.gaps.map { $0.end.at },[points[2].at,points[3].at])
        XCTAssertEqual(chart.gaps.map(\.duration),[24900,12360])
        XCTAssertEqual(chart.longestGap,24900)
        for gap in chart.gaps {
            let early = gap.start.date.addingTimeInterval(gap.duration/4)
            let late = gap.end.date.addingTimeInterval(-gap.duration/4)
            XCTAssertEqual(VenueSeries.nearest(early,in:points)?.at,gap.start.at)
            XCTAssertEqual(VenueSeries.nearest(late,in:points)?.at,gap.end.at)
        }
        let window = DepotWindow(now:points[3].date,hours:24,from:points[0].date,through:points[3].date)
        XCTAssertNotNil(FlowResult(points))
        XCTAssertNil(DepotPerformance(points,window:window))
    }

    func testChartGapGuidesBeginStrictlyAfterThirtyMinutes() {
        let points = [0.0,1800000,3600001,5400001].map { DailyReturn(at:$0,value:1000) }
        let chart = HistorySegments(points)
        XCTAssertEqual(chart.gaps.count,1)
        XCTAssertEqual(chart.longestGap,1800.001)
        XCTAssertEqual(chart.samples.map(\.bordersGap),[false,true,true,false])
        XCTAssertNil(HistorySegments(Array(points.prefix(2))).longestGap)
        XCTAssertNil(HistorySegments([points[0]]).longestGap)
        XCTAssertTrue(HistorySegments([]).gaps.isEmpty)
    }
}

#if canImport(SwiftUI) && canImport(UIKit)
extension PaperSnapshotTests {
    @MainActor func testVisualRiskLevels() throws {
        var row = Depot.Risk.Alert(symbol:"XRP",side:"SHORT",distance:4,kind:"position",mark:100,boundary:104,entry:102,boundStop:true)
        let sl = ConfirmedStop(symbol:"XRP",side:"SHORT",basis:"MARKPRICE",stop:101,entry:102,observed:0)
        XCTAssertEqual(RiskPlot.points(row,stops:[sl]).map { $0.1 },[100,101,102,104])
        XCTAssertEqual(RiskPlot.fraction(-1),0)
        XCTAssertEqual(RiskPlot.fraction(5),0.25)
        XCTAssertEqual(RiskPlot.fraction(42),1)
        let display = VStack {
            DistanceDial(row:row,limit:5)
            PriceRail(row:row,stops:[sl])
        }.frame(width:268)
        XCTAssertNotNil(ImageRenderer(content:display).uiImage)
        row.boundStop = false
        XCTAssertEqual(RiskPlot.points(row,stops:[sl]).count,3)
        row.entry = nil
        XCTAssertEqual(RiskPlot.points(row,stops:[sl]).count,2)
        let now = Date(timeIntervalSince1970:1798761600)
        let at = now.timeIntervalSince1970*1000
        var depot = Depot(accounts:[],history:[],holdings:[],pricedAt:at,fx:nil,fxUntil:nil,risk:nil,pionexHistory:[])
        depot.futures = Depot.Futures(observed:at,reported:1,rows:[row])
        XCTAssertEqual(RiskPlot.nearest(depot,now:now,failed:false)?.row.distance,4)
        XCTAssertEqual(RiskPlot.nearest(depot,now:now,failed:false)?.time,at)
        XCTAssertNil(RiskPlot.nearest(depot,now:now,failed:true))
        XCTAssertNil(RiskPlot.nearest(depot,now:now.addingTimeInterval(900),failed:false))
    }

    @MainActor func testMarketSwitchRendering() throws {
        for width in [CGFloat(320),390,430] {
            for size in [DynamicTypeSize.large,.accessibility2] {
                for scheme in [ColorScheme.light,.dark] {
                    let content = MarketSwitch(coin:.constant("XRP"),moves:["BTC":1.2,"ETH":-12.6,"XRP":2.5],trends:["BTC":[1,2,1.5],"ETH":[3,2,1],"XRP":[2,2,2]])
                        .frame(width:width-32)
                        .environment(\.dynamicTypeSize,size)
                        .environment(\.colorScheme,scheme)
                    let image = try XCTUnwrap(ImageRenderer(content:content).uiImage)
                    XCTAssertEqual(image.size.width,width-32,accuracy:1)
                    XCTAssertGreaterThanOrEqual(image.size.height,48)
                }
            }
        }
    }

    @MainActor func testCompactSpotCards() throws {
        let c = Candle(id:Date(timeIntervalSince1970:1798761600),open:98200,high:101250,low:95700,close:100025)
        for width in [CGFloat(320),390,430] {
            for size in [DynamicTypeSize.large,.accessibility2] {
                for scheme in [ColorScheme.light,.dark] {
                    let content = SpotReadout(first:c,last:c,selected:c,duration:3600,low:c.low,high:c.high)
                        .panel().frame(width:width-32)
                        .environment(\.dynamicTypeSize,size)
                        .environment(\.colorScheme,scheme)
                    let image = try XCTUnwrap(ImageRenderer(content:content).uiImage)
                    XCTAssertEqual(image.size.width,width-32,accuracy:1)
                    XCTAssertGreaterThan(image.size.height,80)
                    let capture = XCTAttachment(image:image)
                    capture.name = "Spot-\(Int(width))-\(size)-\(scheme)"
                    capture.lifetime = .keepAlways
                    add(capture)
                }
            }
        }
    }

    @MainActor func testOvernightWealthChartRendering() throws {
        let points = overnightHistory
        for size in [DynamicTypeSize.large,.accessibility2] {
            for scheme in [ColorScheme.light,.dark] {
                let chart = WealthChart(history:points,now:points[3].date,rate:1,euro:false,
                                        portfolio:true,archive:points)
                    .padding(16).frame(width:320)
                    .background(scheme == .dark ? Color.black : Color.white)
                    .environment(\.dynamicTypeSize,size)
                    .environment(\.colorScheme,scheme)
                    .environment(\.locale,Locale(identifier:"de_AT"))
                let image = try XCTUnwrap(ImageRenderer(content:chart).uiImage)
                XCTAssertEqual(image.size.width,320,accuracy:1)
                XCTAssertGreaterThan(image.size.height,250)
                let capture = XCTAttachment(image:image)
                capture.name = "Depot-Messpausen-320-\(size)-\(scheme)"
                capture.lifetime = .keepAlways
                add(capture)
            }
        }
    }
}
#endif

extension PaperSnapshotTests {
    func testStopSuggestionIsNeverAnOrder() throws {
        XCTAssertEqual(StopInput.suggestion(["BTC_USDT","SL: 0,00125 USDT"]), "0,00125")
        XCTAssertEqual(StopInput.suggestion(["Stop-Loss","123.45"]), "123.45")
        for lines in [["TP/SL: 100"],["SL 12%"],["SL: 0"],["SL 12","SL 15"],["Einstieg 1.50"],
                      ["SL: 10,123.45"],["SL: 1 000"],["SL: 1e4"],["SL: 123 / 456"]] {
            XCTAssertNil(StopInput.suggestion(lines))
        }
        let now = Date()
        let note = try XCTUnwrap(StopMemo.note(market:"abc_usdt",side:"SHORT",price:"0,00125",entry:"",liquidation:"",at:now,order:nil))
        XCTAssertEqual(note.market,"ABC_USDT")
        XCTAssertNil(note.buffer)
        XCTAssertNil(note.edge)
        XCTAssertNil(note.order)
        XCTAssertFalse(note.current(now.addingTimeInterval(86400)))
        XCTAssertEqual(try JSONDecoder().decode(StopMemo.self,from:JSONEncoder().encode(note)),note)
        XCTAssertNil(StopMemo.note(market:"ABC",side:"",price:"1",entry:"",liquidation:"",at:now,order:nil))
        XCTAssertNil(StopMemo.note(market:"ABC",side:"SHORT",price:"10",entry:"9",liquidation:"8",at:now,order:nil))
    }

    func testStopAvailabilityCannotReplaceMissingEvidence() {
        let now = Date(timeIntervalSince1970:1798502400)
        let at = now.timeIntervalSince1970*1000
        let probe = StopProbe(status:"TRIGGERS_WITHOUT_POSITION",at:at)
        var depot = Depot(stopProbe:probe,accounts:[],history:[],holdings:[],pricedAt:at,fx:nil,fxUntil:nil,risk:nil,pionexHistory:[])
        XCTAssertTrue(depot.activeStops(now,failed:false).isEmpty)
        XCTAssertNotNil(probe.message(now))
        XCTAssertNil(probe.message(now.addingTimeInterval(300)))
        let row = ConfirmedStop(symbol:"ABC",side:"LONG",basis:"LASTPRICE",stop:101,entry:100,observed:at)
        depot.verifiedStops = [row]
        XCTAssertTrue(depot.activeStops(now,failed:false).isEmpty)
        depot.stopProbe = nil
        XCTAssertEqual(depot.activeStops(now,failed:false).first?.stop,101)
        XCTAssertTrue(depot.activeStops(now,failed:true).isEmpty)
        XCTAssertTrue(depot.activeStops(now.addingTimeInterval(300),failed:false).isEmpty)
        depot.verifiedStops = [row,row]
        XCTAssertTrue(depot.activeStops(now,failed:false).isEmpty)
    }
}

#if canImport(SwiftUI) && canImport(UIKit)
extension PaperSnapshotTests {
    @MainActor func testLocalStopImageRecognition() throws {
        let renderer = UIGraphicsImageRenderer(size:CGSize(width:650,height:165))
        let image = renderer.image { context in
            UIColor.white.setFill()
            context.fill(CGRect(x:0,y:0,width:650,height:165))
            ("Stop Loss: 125" as NSString).draw(at:CGPoint(x:38,y:36),withAttributes:[
                .font:UIFont.systemFont(ofSize:68,weight:.medium),.foregroundColor:UIColor.black])
        }
        let bytes = try XCTUnwrap(image.pngData())
        XCTAssertEqual(StopPhoto.read(bytes),"125")
        XCTAssertNil(StopPhoto.read(Data([0,1,2])))
    }
}
#endif

extension MeridianTests {
    func testBackgroundWealthIsDisplayOnly() throws {
        let t = Int(Date().timeIntervalSince1970*1000)-5000
        let archive = """
        {"version":"WEALTH_USD_V1","source":"POSTGRES_MANUAL_LEDGER_MARKS","points":[{"at":\(t),"pionex":60,"ledger":10,"okx":5,"walletAt":\(t),"ledgerAt":\(t-90000000),"okxAt":\(t),"fxAt":\(t)}]}
        """
        func project(_ json: String) throws -> Depot {
            try Catalog.call("depotProjection",["{\"private\":true,\"data\":{}}",json,"","","",String(t)])
        }
        let d = try project(archive)
        XCTAssertEqual(d.history.first?.value,75)
        XCTAssertEqual(d.pionexHistory.first?.value,60)
        XCTAssertTrue(try project(archive.replacingOccurrences(of:"\"ledger\":10",with:"\"ledger\":null")).history.isEmpty)
        XCTAssertTrue(try project(archive.replacingOccurrences(of:"\"fxAt\":\(t)",with:"\"fxAt\":\(t-180000)")).history.isEmpty)
    }
}

extension StrategyResilienceTests {
    func testReplayGroupsSimultaneousClosesAndChecksBoundaries() throws {
        let trades = [trade(2,-1000),trade(0,-100),trade(-1,200),trade(1,-60),trade(0,220)]
        let replay = try XCTUnwrap(JournalReplay(trades,initial:1000,lower:lower,upper:lower+2*day))
        XCTAssertTrue(replay.agrees(count:3,net:5,drawdown:100*60.0/1320))
        XCTAssertFalse(replay.agrees(count:3,net:5,drawdown:5))
        XCTAssertFalse(replay.agrees(count:2,net:5,drawdown:100*60.0/1320))
        XCTAssertEqual(replay.lossDays,[Int(lower/day)+1])
        XCTAssertNil(JournalReplay(trades,initial:0,lower:lower,upper:lower+day))
    }
    func testSharedLossOnlyOnComparableDaysWithConfirmedCosts() throws {
        let a = try snapshot("A",[trade(0,-5),trade(1,-5),trade(2,-5),trade(3,-1)])
        let b = try snapshot("B",[trade(0,-5),trade(1,-7),trade(1,8),trade(2,-2)])
        let c = try snapshot("C",[trade(1,-10,nil),trade(2,-10)])
        let board = StrategyBoard(rows:[c,a,b],missing:[],now:boardNow,days:84,metric:.net)
        let loss = LossOverlap(board.entries)
        XCTAssertEqual(loss.accounts,2)
        XCTAssertEqual(loss.comparable,3)
        XCTAssertEqual(loss.shared,2)
        XCTAssertEqual(loss.worstDay,Int(lower/day)+2)
        XCTAssertEqual(loss.names,["A","B"])
        XCTAssertEqual(board.entries.first(where: { $0.name == "C" })?.replay.missingFees,1)
        XCTAssertNil(LossOverlap(Array(board.entries.prefix(1))).worstDay)
    }

    func testMismatchedJournalIsExcluded() throws {
        let row = try snapshot("A",[trade(0,12)])
        let other = try snapshot("B",[trade(0,-12)])
        let mixed = PaperSnapshot(source:row.source,account:row.account,journal:other.journal,today:nil,flags:[])
        let board = StrategyBoard(rows:[mixed],missing:[],now:boardNow,days:84,metric:.net)
        XCTAssertTrue(board.entries.isEmpty)
        XCTAssertTrue(board.excluded.first?.contains("Journalabgleich") == true)
    }
}

final class EqualRiskTests: XCTestCase {
    private let a = ShortExitStudy.Pair(id:1,control:20,trial:10,controlFee:2,trialFee:1,partial:true,riskUSDT:10,notional:300,closedAt:2)
    private let b = ShortExitStudy.Pair(id:3,control:-5,trial:-3,controlFee:1,trialFee:1,partial:false,riskUSDT:2.5,notional:100,closedAt:4)

    private func study(_ pairs: [ShortExitStudy.Pair]) -> ShortExitStudy {
        .init(start:1,through:5,total:pairs.count,pairs:pairs)
    }

    func testEqualRiskSortedAndStressed() throws {
        let s = study([b,a])
        let r = try XCTUnwrap(s.equalRisk(doubled:false))
        XCTAssertEqual(r.baseline.netPercent,0)
        XCTAssertEqual(r.candidate.netPercent,-0.1,accuracy:1e-10)
        XCTAssertEqual(r.baseline.drawdown,1000.0/1010,accuracy:1e-10)
        XCTAssertEqual(r.candidate.drawdown,600.0/1005,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(r.sensitivity).lowerBound,-0.5,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(r.sensitivity).upperBound,0.4,accuracy:1e-10)
        let stress = try XCTUnwrap(s.equalRisk(doubled:true))
        XCTAssertEqual(stress.baseline.netPercent,-0.3,accuracy:1e-10)
        XCTAssertEqual(stress.candidate.netPercent,-0.35,accuracy:1e-10)
        XCTAssertNil(study([a]).equalRisk(doubled:false)?.sensitivity)
    }

    func testEqualRiskIncompleteOrImpossible() {
        for value: Double? in [nil,0,-1,.infinity,.nan,0.001] {
            var broken = a
            broken.riskUSDT = value
            XCTAssertNil(study([broken,b]).equalRisk(doubled:false))
            XCTAssertNotNil(study([broken,b]).comparison(doubled:false))
        }
        var invalid = a
        invalid.closedAt = 3
        XCTAssertNil(study([invalid,b]).equalRisk(doubled:false))
        XCTAssertNil(study([a,a]).equalRisk(doubled:false))
        XCTAssertNil(ShortExitStudy(start:1,through:5,total:2,pairs:[a]).equalRisk(doubled:false))
        invalid = a
        invalid.notional = nil
        XCTAssertNil(study([invalid]).equalRisk(doubled:false))
    }
}

extension EqualRiskTests {
    func testMatchedEntryEvidence() throws {
        let js = try XCTUnwrap(JSContext())
        let source = try XCTUnwrap(Bundle.main.url(forResource:"Catalog",withExtension:"js"))
        js.evaluateScript(try String(contentsOf:source,encoding:.utf8))
        let result = js.evaluateScript("""
        (()=>{
          const start=1796929200000
          const d={terms:{version:"btc-directional-close-v1",engine:"a4bbe38d2c28fe56760864f7a67b5aff158de9d9",
            initialCashUSDT:1000,start,end:1799337600000},through:start+7200000,coveredHours:2,
            phase:"observing",pendingHours:0,sourceGaps:[],matchedAccounts:{},trades:{}}
          for(const id of ["original","quartile","directional"]){
            d.matchedAccounts[id]={equityUSDT:1002,realizedNetUSDT:2,maxDrawdown:0.01,
              fundingVerified:true,unverifiedFundingHours:[],openNetUSDT:0,openSide:0,closed:1}
            d.trades[id]=[{entryAt:start,exitAt:start+3600000,side:-1,lot:{entry:100,qty:5},netUSDT:2}]
          }
          const rows=matchedEntries(d)
          if(rows.length!==3||rows[2].netPercent!==0.2||rows[0].drawdown!==1||rows[1].shorts!==1)return false
          if(rows.some(r=>r.settlements[0].side!=="SHORT"||r.settlements[0].entryMS!==start||r.settlements[0].net!==2))return false
          for(const change of [x=>x.pendingHours++,x=>x.trades.original[0].netUSDT++,
            x=>x.matchedAccounts.quartile.fundingVerified=false,x=>x.trades.directional[0].lot.qty++]){
            const copy=JSON.parse(JSON.stringify(d))
            change(copy)
            if(matchedEntries(copy)!==null)return false
          }
          return true
        })()
        """)
        XCTAssertTrue(try XCTUnwrap(result).toBool())
    }
}

extension EqualRiskTests {
    func testExitPhaseUsesEntryAndNormalizedAmounts() throws {
        let stamps = [PhaseStamp(day:0,known:1,phase:"bear")]
        let result = try XCTUnwrap(study([b,a]).equalRisk(doubled:true))
        let baseline = PhaseBreakdown(trades:result.baseline.settlements,base:1000,stamps:stamps)
        let trial = PhaseBreakdown(trades:result.candidate.settlements,base:1000,stamps:stamps)
        XCTAssertEqual(baseline.assigned,1)
        XCTAssertEqual(try XCTUnwrap(baseline.cell(side:"SHORT",phase:"unknown")).net,0.9,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(baseline.cell(side:"SHORT",phase:"bear")).drawdown,1.2,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(trial.cell(side:"SHORT",phase:"bear")).net,-0.8,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(trial.cell(side:"SHORT",phase:"all")).net,result.candidate.netPercent,accuracy:1e-10)
        XCTAssertNil(trial.cell(side:"LONG",phase:"all"))
    }

    func testEntryPhasePreservesDirectionAndBookDrawdown() throws {
        let raw = """
        {"id":"original","start":1,"longs":1,"shorts":1,"netPercent":0.2,"drawdown":4,
        "settlements":[{"entryMS":2,"at":5,"side":"LONG","net":-3},{"entryMS":6,"at":7,"side":"SHORT","net":5}]}
        """
        let book = try JSONDecoder().decode(Report.EntryBook.self,from:Data(raw.utf8))
        let stamps = [PhaseStamp(day:0,known:1,phase:"bull"),PhaseStamp(day:0,known:3,phase:"bear")]
        let result = PhaseBreakdown(trades:book.settlements,base:1000,stamps:stamps)
        XCTAssertEqual(result.assigned,2)
        XCTAssertEqual(try XCTUnwrap(result.cell(side:"LONG",phase:"bull")).drawdown,0.3,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(result.cell(side:"SHORT",phase:"bear")).net,0.5,accuracy:1e-10)
        XCTAssertNil(result.cell(side:"LONG",phase:"bear"))
        XCTAssertEqual(book.drawdown,4)
    }
}

final class PairedStressTests: XCTestCase {
    let monday = 345600000.0, week = 604800000.0
    private func pair(_ end: Double, _ a: Double, _ b: Double, fee: Double = 0, size: Double = 100) -> ShortExitStudy.Pair {
        .init(id:end-1,control:a,trial:b,controlFee:fee,trialFee:fee,partial:true,riskUSDT:5,notional:size,closedAt:end)
    }
    private func study(_ pairs: [ShortExitStudy.Pair]) -> ShortExitStudy {
        .init(start:0,through:100,total:pairs.count,pairs:pairs)
    }

    func testSharedAndFrozenExclusions() throws {
        let s = study([pair(8,-5,-4),pair(6,9,20),pair(2,10,1,fee:8)])
        let left = try XCTUnwrap(s.stress(weeks:false,five:false,byCandidate:false,doubled:true))
        XCTAssertEqual(left.removed,[2])
        let kept = try XCTUnwrap(left.remainder)
        XCTAssertEqual(kept.baseline.netPercent,0.4,accuracy:1e-10)
        XCTAssertEqual(kept.candidate.netPercent,1.6,accuracy:1e-10)
        XCTAssertEqual(kept.baseline.drawdown,500.0/1009,accuracy:1e-10)
        XCTAssertEqual(kept.candidate.settlements.map(\.at),[6,8])
        let right = try XCTUnwrap(s.stress(weeks:false,five:false,byCandidate:true,doubled:false))
        XCTAssertEqual(right.removed,[6])
        XCTAssertEqual(try XCTUnwrap(right.remainder).candidate.netPercent,-0.3,accuracy:1e-10)
        XCTAssertNil(s.stress(weeks:false,five:true,byCandidate:true,doubled:false)?.remainder)
    }

    func testFullUTCWeeksAndNetting() throws {
        let end = monday+3*week
        let pairs = [pair(monday-5,90,90),pair(monday,20,20),pair(monday+20,-22,-22),
                     pair(monday+week,3,7),pair(monday+2*week,3,-2),pair(end,60,60)]
        let s = ShortExitStudy(start:monday-100,through:end+10,total:pairs.count,pairs:pairs)
        let result = try XCTUnwrap(s.stress(weeks:true,five:false,byCandidate:false,doubled:false))
        XCTAssertEqual(result.fullWeeks,3)
        XCTAssertEqual(result.removed,[monday+week])
        XCTAssertEqual(try XCTUnwrap(result.scope).baseline.settlements.count,4)
        XCTAssertEqual(try XCTUnwrap(result.remainder).baseline.netPercent,0.1,accuracy:1e-10)
        XCTAssertNil(s.stress(weeks:true,five:true,byCandidate:false,doubled:false)?.remainder)
        let full = ShortExitStudy(start:monday,through:monday+12*week,total:6,
            pairs:(0..<6).map { pair(monday+Double($0)*week+10,1,1) })
        let five = try XCTUnwrap(full.stress(weeks:true,five:true,byCandidate:false,doubled:false))
        XCTAssertEqual(five.removed.count,5)
        XCTAssertEqual(try XCTUnwrap(five.remainder).baseline.settlements.count,1)
    }

    func testNoLossPaddingOrInvalidRemainder() throws {
        let s = study([pair(2,2,2),pair(4,0,0),pair(6,-3,-3),pair(8,-1,-1),pair(10,-1,-1),pair(12,2,2)])
        let r = try XCTUnwrap(s.stress(weeks:false,five:true,byCandidate:true,doubled:false))
        XCTAssertEqual(r.removed,[2,12])
        XCTAssertEqual(try XCTUnwrap(r.remainder).candidate.netPercent,-0.5,accuracy:1e-10)
        for rows in [[pair(2,-1,-1)],[pair(2,5,4)],[pair(2,10,10),pair(4,-2,-2,size:1005)]] {
            let check = try XCTUnwrap(study(rows).stress(weeks:false,five:false,byCandidate:false,doubled:false))
            XCTAssertNil(check.remainder)
        }
        XCTAssertNil(study([pair(100,5,5)]).stress(weeks:false,five:false,byCandidate:false,doubled:false))
    }
}

extension StrategyResilienceTests {
    func testRankingLayersAndTradeoffs() {
        func p(_ id: String, _ net: Double, _ dd: Double, _ fee: Double, _ trimmed: Double) -> StrategyRanking.Profile {
            .init(id:id,name:id,detail:"Paper",count:5,net:net,drawdown:dd,fees:fee,stress:net-fee,trimmed:trimmed)
        }
        let rows = [p("A",5,2,1,3),p("B",5,2,1,3),p("C",4,1,1,3),
                    p("D",4,2,1,3),p("E",4,2,2,3),p("F",4,2,2,2)]
        let result = StrategyRanking(rows.reversed())
        XCTAssertEqual(result.rows.map(\.id),["A","B","C","D","E","F"])
        XCTAssertEqual(result.rows.map(\.tier),[1,1,1,2,3,4])
        XCTAssertEqual(result.rows.last?.superior,"E")
        XCTAssertEqual(StrategyRanking(rows).rows.map(\.tier),result.rows.map(\.tier))
        XCTAssertEqual(StrategyRanking([rows[0],rows[0],p("bad",.infinity,1,1,1)]).pending.count,3)
    }

    func testOverallRankingRequiresVerifiedAccounts() throws {
        let ok = try snapshot("OK",[trade(0,20,2),trade(7,-3,1)])
        let one = try snapshot("single",[trade(0,50,1)])
        let missing = try snapshot("fee",[trade(0,100,nil),trade(7,50,1)])
        let early = try snapshot("prior",[trade(-1,5,nil),trade(0,20),trade(7,30)])
        let lag = try snapshot("late",[trade(0,10),trade(1,20)],lag:1)
        let board = StrategyBoard(rows:[missing,lag,early,ok,one],missing:[],now:boardNow,days:84,metric:.net)
        let result = StrategyRanking(board:board)
        XCTAssertEqual(result.rows.map(\.id),[ok.id])
        XCTAssertEqual(result.pending.count,4)
        let p = try XCTUnwrap(result.rows.first?.profile)
        XCTAssertEqual(p.stress,1.4,accuracy:1e-10)
        XCTAssertEqual(p.trimmed,-0.3,accuracy:1e-10)
    }

    func testOverallBTCWindowAndCoverage() throws {
        let start = Date(timeIntervalSince1970:10), end = Date(timeIntervalSince1970:20)
        func pair(_ stamp: Double, _ a: Double, _ b: Double) -> ShortExitStudy.Pair {
            .init(id:stamp-1,control:a,trial:b,controlFee:1,trialFee:1,partial:true,riskUSDT:5,notional:100,closedAt:stamp)
        }
        let pairs = [pair(20000,100,0),pair(10000,-10,-2),pair(15000,-3,-3)]
        let study = ShortExitStudy(start:0,through:21000,total:3,pairs:pairs)
        let result = StrategyRanking.exits(study,start:start,end:end)
        XCTAssertEqual(result.rows.map(\.tier),[1,2])
        XCTAssertEqual(result.differentPairs,1)
        let p = try XCTUnwrap(result.rows.first?.profile)
        XCTAssertEqual(p.name,"Teilausstieg")
        XCTAssertEqual(p.count,2)
        XCTAssertEqual(p.net,-0.5,accuracy:1e-10)
        XCTAssertEqual(p.stress,-0.7,accuracy:1e-10)
        XCTAssertEqual(p.fees,0.2,accuracy:1e-10)
        XCTAssertEqual(p.trimmed,p.net)
        XCTAssertTrue(StrategyRanking.exits(study,start:start,end:end.addingTimeInterval(2)).rows.isEmpty)
        let gap = ShortExitStudy(start:0,through:21000,total:4,pairs:pairs)
        XCTAssertTrue(StrategyRanking.exits(gap,start:start,end:end).rows.isEmpty)
    }
}

#if canImport(SwiftUI) && canImport(UIKit)
extension StrategyResilienceTests {
    @MainActor func testOverallRendering() throws {
        let a = try snapshot("Basis",[trade(0,10,1),trade(1,-2,1)])
        let b = try snapshot("Kandidat",[trade(0,6,1),trade(1,-3,1)])
        let board = StrategyBoard(rows:[a,b],missing:[],now:boardNow,days:84,metric:.net)
        for size in [DynamicTypeSize.large,.accessibility2] {
            let view = VStack { OverallRanks(board:board,exits:nil) }
                .environment(\.dynamicTypeSize,size).frame(width:288)
            let image = try XCTUnwrap(ImageRenderer(content:view).uiImage)
            XCTAssertGreaterThan(image.size.height,200)
            XCTAssertLessThanOrEqual(image.size.width,288)
        }
    }
}
#endif

final class RankingEvidenceTests: XCTestCase {
    let day = 86400000.0
    private func sample(_ values: [Double]) throws -> RankingEvidence {
        try XCTUnwrap(RankingEvidence(values.enumerated().map { (Double($0.offset)*7*day,$0.element) },
            base:100,lower:0,upper:Double(values.count)*7*day))
    }
    func testExactTwoSidedSignTail() throws {
        XCTAssertNil(try sample([1,1,1,1,1,0]).signP)
        let six = try sample(Array(repeating:1.0,count:6))
        XCTAssertEqual(try XCTUnwrap(six.signP),0.03125,accuracy:1e-12)
        XCTAssertEqual(six.assessment,.consistent)
        let neg = try sample(Array(repeating:-1.0,count:12))
        XCTAssertEqual(try XCTUnwrap(neg.signP),0.00048828125,accuracy:1e-12)
        XCTAssertLessThan(neg.total,0)
        let mixed = try sample(Array(repeating:1.0,count:10)+[-1,-1])
        XCTAssertEqual(try XCTUnwrap(mixed.signP),0.03857421875,accuracy:1e-12)
        XCTAssertEqual(mixed.assessment,.mixed)
        let tie = try sample([1,-1,1,-1,1,-1])
        XCTAssertEqual(tie.signP,1)
        XCTAssertEqual(tie.assessment,.noDirection)
    }
    func testEmptyAndFlatBlocks() throws {
        let data = try XCTUnwrap(RankingEvidence([(0,2),(day,-2),(7*day,1),(7*day,1)],
            base:100,lower:0,upper:21*day))
        XCTAssertEqual(data.activeDays,3)
        XCTAssertEqual(data.flat,1)
        XCTAssertEqual(data.positive,1)
        XCTAssertEqual(data.empty,1)
        XCTAssertEqual(data.informative,1)
        XCTAssertEqual(data.withoutBlock,0...2)
        XCTAssertNil(data.signP)
        let empty = try XCTUnwrap(RankingEvidence([(0,1),(day,1)],base:100,lower:0,upper:14*day))
        XCTAssertNil(empty.withoutBlock)
        XCTAssertEqual(empty.assessment,.short)
    }
    func testBlockSensitivityAndGuards() throws {
        let rows: [(Double,Double)] = [(0,2),(day,2),(7*day,-1)]
        let result = try XCTUnwrap(RankingEvidence(rows,base:100,lower:0,upper:14*day))
        XCTAssertEqual(result.withoutOne,1...4)
        XCTAssertEqual(result.withoutBlock,(-1)...4)
        XCTAssertFalse(result.fragile(result.withoutOne))
        XCTAssertTrue(result.fragile(result.withoutBlock))
        XCTAssertEqual(result.assessment,.dependent)
        XCTAssertNil(RankingEvidence(rows,base:100,lower:0,upper:7*day))
        XCTAssertNil(RankingEvidence(rows,base:100,lower:0,upper:15*day))
        XCTAssertNil(RankingEvidence(rows,base:0,lower:0,upper:14*day))
        XCTAssertNil(RankingEvidence([(day,Double.nan)],base:100,lower:0,upper:7*day))
    }
    func testMatchedDifferenceOnlyOnce() throws {
        let residual = try sample([0.58,-1e-16])
        XCTAssertEqual(residual.withoutOne?.lowerBound,0)
        XCTAssertEqual(try sample([1e-16,-2e-16]).total,0)
        let pairs = [1.0,2,3,4].map { i in
            ShortExitStudy.Pair(id:i*day,control:-2,trial:i == 1 ? 3 : -2,
                controlFee:0,trialFee:0,partial:false,riskUSDT:5,notional:100,closedAt:i*day+1)
        }
        let study = ShortExitStudy(start:0,through:14*day,total:pairs.count,pairs:pairs)
        let ranking = StrategyRanking.exits(study,start:Date(timeIntervalSince1970:0),end:Date(timeIntervalSince1970:14*day/1000))
        let diff = try XCTUnwrap(ranking.pairedEvidence)
        XCTAssertEqual(diff.total,0.5,accuracy:1e-10)
        XCTAssertEqual(diff.withoutOne,0...0.5)
        XCTAssertEqual(diff.assessment,.dependent)
        XCTAssertEqual(diff.empty,1)
        XCTAssertEqual(ranking.rows.map(\.tier),[1,2])
        XCTAssertTrue(ranking.rows.allSatisfy { $0.profile.evidence != nil })
    }
}

final class ExitMonitorTests: XCTestCase {
    let day = ExitMonitor.day
    let today = 1798761600000.0 + 60*86400000
    func pair(_ t: Double, _ a: Double = 1, _ b: Double = 2, fee: Double = 0.1) -> ShortExitStudy.Pair {
        .init(id:t,control:a,trial:b,controlFee:0.1,trialFee:fee,partial:true,riskUSDT:5,notional:200,closedAt:t+100)
    }
    func history() -> [ShortExitStudy.Pair] {
        (0..<6).map { pair(today-day*Double(42-7*$0)+1000) }
    }
    func study(_ rows: [ShortExitStudy.Pair], _ through: Double) -> ShortExitStudy {
        .init(start:1796310000000,through:through,total:rows.count,pairs:rows)
    }
    func testDecisionGates() {
        func reason(_ rows: [ShortExitStudy.Pair]) -> ExitMonitor.Reason? {
            ExitMonitor.assess(study(rows,today),now:today+1)
        }
        let rows = history()
        XCTAssertEqual(reason(rows),.candidate)
        XCTAssertEqual(reason(Array(rows.dropFirst())),.coverage)
        var changed = rows
        changed[2] = pair(rows[2].id,2,1)
        XCTAssertEqual(reason(changed),.weekly)
        changed[2] = pair(rows[2].id,1,2,fee:2)
        XCTAssertEqual(reason(changed),.cost)
        changed = rows + [pair(today-1000,0,-0.5)]
        XCTAssertEqual(reason(changed),.drawdown)
        XCTAssertEqual(reason(rows + [pair(today-500,0,-30)]),.weekly)
        XCTAssertNil(ExitMonitor.assess(study(rows,today-1),now:today+1))
        XCTAssertNil(ExitMonitor.assess(study(rows,today+1),now:today))
    }

    func testFrozenChoiceNewEntriesAndMissingDays() throws {
        let suite = UUID().uuidString
        let db = try XCTUnwrap(UserDefaults(suiteName:suite))
        defer { db.removePersistentDomain(forName:suite) }
        func save(_ rows:[ShortExitStudy.Pair], _ stamp:Double) {
            let r = Report(shortExits:study(rows,stamp),at:stamp,rows:[],messages:nil,alarmCount:nil)
            ExitMonitor.record(r,now:Date(timeIntervalSince1970:stamp/1000),defaults:db)
        }
        let t = today+1000
        save(history(),t)
        save(Array(history().dropFirst()),t+500)
        let next = t+2*day
        let rows = history()+[pair(t),pair(t+2000,1,3,fee:0.3),pair(t+day,10,2),pair(next+2000,-2,-5)]
        save(Array(rows.dropLast()),next)
        let now = next+3000
        let log = try XCTUnwrap(ExitMonitor.load(now:now,defaults:db))
        XCTAssertEqual(log.map(\.reason),[.candidate,.weekly])
        let result = try XCTUnwrap(ExitMonitor.compare(study(rows,now),log:log,now:now))
        XCTAssertEqual(result.count,2)
        XCTAssertEqual(result.changed,1)
        XCTAssertEqual(result.missed,1)
        XCTAssertEqual(try XCTUnwrap(result.normal).delta,0.2,accuracy:1e-10)
        XCTAssertEqual(try XCTUnwrap(result.doubled).delta,0.18,accuracy:1e-10)
        XCTAssertNil(ExitMonitor.load(now:t,defaults:db))
        XCTAssertNil(ExitMonitor.compare(study(rows,now),log:log+log,now:now))
        db.set(Data("invalid".utf8),forKey:ExitMonitor.key)
        save(rows,now)
        XCTAssertNil(ExitMonitor.load(now:now,defaults:db))
    }

    func testNoRetroactivePerformance() throws {
        let stamp = today+1000
        let d = ExitMonitor.Decision(recorded:stamp,through:today,reason:.candidate)
        let result = try XCTUnwrap(ExitMonitor.compare(study(history(),today),log:[d],now:stamp))
        XCTAssertEqual(result.count,0)
        XCTAssertNil(result.normal)
        XCTAssertNil(result.doubled)
    }

    func testChangeNeedsTwoActiveWeeks() throws {
        let rows = [(0.0,12.0),(7*day,-5.0)]
        let r = try XCTUnwrap(RankingEvidence(rows,base:1000,lower:0,upper:14*day))
        XCTAssertTrue(try XCTUnwrap(r.change).weakened)
        XCTAssertEqual(try XCTUnwrap(r.change).recent,-0.5,accuracy:1e-9)
        XCTAssertNil(RankingEvidence(rows,base:1000,lower:0,upper:21*day)?.change)
    }
}

final class ServerExitMonitorTests: XCTestCase {
    private let sample = #"{"version":1,"mode":"shadow","at":1700000000000,"through":1699999000000,"since":1694000000000,"phase":"bear","choice":"partial","reason":"qualified","pairs":7,"switched":1,"missed":1,"net":1.8,"control":1.1,"dd":1,"controlDD":2,"stress":1.2,"controlStress":0.5,"metrics":{"quality":"ok","commonLossDays":1,"simultaneousPairs":2,"budget":"shared_cap","backtest":"unavailable","gapPP":null}}"#

    func testFreshnessAndComparison() throws {
        let r = try XCTUnwrap(try Catalog.report("exitMonitor",Data(sample.utf8)).exitMonitor)
        XCTAssertTrue(r.current(at:r.date.addingTimeInterval(10799)))
        XCTAssertFalse(r.current(at:r.date.addingTimeInterval(10800)))
        XCTAssertFalse(r.current(at:r.date.addingTimeInterval(-1)))
        XCTAssertEqual(r.choice,.partial)
        XCTAssertEqual(r.controlStress,0.5)
        XCTAssertEqual(r.metrics?.budget,.sharedCap)
        XCTAssertNil(r.metrics?.gapPP)
        let paused = #"{"version":1,"mode":"shadow","at":1700000000000,"through":0,"since":null,"phase":"unknown","choice":"paused","reason":"invalid","pairs":0,"switched":0,"missed":0,"net":null,"control":null,"dd":null,"controlDD":null,"stress":null,"controlStress":null,"metrics":null}"#
        let p = try XCTUnwrap(try Catalog.report("exitMonitor",Data(paused.utf8)).exitMonitor)
        XCTAssertEqual(p.choice,.paused)
        XCTAssertEqual(p.decisionStatus(at:p.date),.paused)
        XCTAssertNil(p.net)
    }

    func testRejectsInconsistentReports() throws {
        for (old,new) in [("shadow","live"),("qualified","history"),("bear","unknown"),
                          ("1699999000000","1700000000001"),(#""switched":1"#,#""switched":8"#),
                          (#""dd":1"#,#""dd":-1"#),("1.8","null"),("1.2","1.9"),
                          ("unavailable","matched"),(#""commonLossDays":1"#,#""commonLossDays":15"#)] {
            let input = sample.replacingOccurrences(of:old,with:new)
            XCTAssertThrowsError(try Catalog.report("exitMonitor",Data(input.utf8)),old)
        }
    }

    #if canImport(SwiftUI) && canImport(UIKit)
    @MainActor func testExitMonitorRendering() throws {
        let r = try XCTUnwrap(try Catalog.report("exitMonitor",Data(sample.utf8)).exitMonitor)
        for size in [DynamicTypeSize.large,.accessibility2] {
            let fresh = try monitor(adaptiveSample)
            for (report,now) in [(Optional(r),r.date),(fresh,fresh.date),(fresh,fresh.decisionUntil),
                                 (r,r.date.addingTimeInterval(10800)),(nil,r.date)] {
                let view = ExitMonitorCard(report:report,now:now)
                    .environment(\.dynamicTypeSize,size).frame(width:288)
                let image = try XCTUnwrap(ImageRenderer(content:view).uiImage)
                XCTAssertGreaterThan(image.size.height,100)
                XCTAssertLessThanOrEqual(image.size.width,288)
            }
        }
    }
    #endif
}

final class CoinHeatTests: XCTestCase {
    let end = Date(timeIntervalSince1970:1798639200)
    private func sample() -> [Candle] {
        (0..<168).map { i in
            let price = Double(100+i)
            return Candle(id:end.addingTimeInterval(Double(i-168)*3600),
                          open:price,high:price+1,low:price,close:price+1)
        }
    }

    private func activitySample() -> [Candle] {
        sample().map { Candle(id:$0.id,open:100,high:100,low:100,close:100,turnoverUSDT:50) }
    }
    func testHourlySpikeIgnoresOldOutlierAndNeedsClosedHour() throws {
        var rows = activitySample()
        rows[1] = Candle(id:rows[1].id,open:100,high:1000,low:100,close:1000,turnoverUSDT:1e9)
        rows[167] = Candle(id:rows[167].id,open:100,high:100,low:98,close:98,turnoverUSDT:100)
        let result = try XCTUnwrap(HourlyActivity(rows,now:end))
        XCTAssertTrue(result.priceSpike)
        XCTAssertEqual(result.move,-2,accuracy:1e-8)
        XCTAssertEqual(result.multiple,2)
        XCTAssertEqual(result.volumeSpike,true)
        XCTAssertNil(HourlyActivity(rows,now:end.addingTimeInterval(-1)))
        XCTAssertNil(HourlyActivity(rows,now:end.addingTimeInterval(3600)))
        rows[2] = rows[3]
        XCTAssertNil(HourlyActivity(rows,now:end))
    }
    func testHourlyMissingVolumeIsNotQuietVolume() throws {
        var rows = activitySample()
        let calm = try XCTUnwrap(HourlyActivity(rows,now:end))
        XCTAssertFalse(calm.priceSpike)
        XCTAssertEqual(calm.volumeSpike,false)
        rows[0].turnoverUSDT = nil
        XCTAssertNil(try XCTUnwrap(HourlyActivity(rows,now:end)).volumeSpike)
        for i in rows.indices { rows[i].turnoverUSDT = 0 }
        XCTAssertNil(try XCTUnwrap(HourlyActivity(rows,now:end)).multiple)
    }
    func testHourlyQuoteVolumeUsesVerifiedClose() throws {
        let start = Int64(end.timeIntervalSince1970 - 3600)*1000
        func decode(_ close:Int64,_ amount:String) throws -> Double? {
            let raw = Data("[[\(start),2,3,1,3,12,\(close),\"\(amount)\"]]".utf8)
            return try Candle.decode(raw,from:end.addingTimeInterval(-3600),to:end,now:end).first?.turnoverUSDT
        }
        XCTAssertEqual(try decode(start+3599999,"30"),30)
        XCTAssertNil(try decode(start+3600000,"30"))
        XCTAssertNil(try decode(start+3599999,"-1"))
    }

    func testMatchesChartWindows() throws {
        let week = try XCTUnwrap(CoinHeat(sample(),hours:168,now:end))
        XCTAssertEqual(week.tiles.count,7)
        XCTAssertEqual(week.tiles[0],24,accuracy:1e-8)
        XCTAssertEqual(week.total,168,accuracy:1e-8)
        let day = try XCTUnwrap(CoinHeat(sample(),hours:24,now:end.addingTimeInterval(3599)))
        XCTAssertEqual(day.tiles.count,6)
        XCTAssertEqual(day.tiles[5],400.0/264,accuracy:1e-8)
        XCTAssertEqual(day.total,2400.0/244,accuracy:1e-8)
    }

    func testRejectsMissingDelayedAndInvalidCandles() {
        var rows = sample()
        XCTAssertNil(CoinHeat(rows,hours:24,now:end.addingTimeInterval(3600)))
        XCTAssertNil(CoinHeat(rows,hours:24,now:end.addingTimeInterval(-1)))
        XCTAssertNil(CoinHeat(rows,hours:12,now:end))
        XCTAssertNil(CoinHeat(Array(rows.suffix(23)),hours:24,now:end))
        rows[153] = rows[152]
        XCTAssertNil(CoinHeat(rows,hours:24,now:end))
        rows[153] = Candle(id:sample()[153].id,open:0,high:2,low:0,close:1)
        XCTAssertNil(CoinHeat(rows,hours:24,now:end))
    }
}

final class MarketBoardTests: XCTestCase {
    let now = Date(timeIntervalSince1970:1798765200)
    private func ticker(_ code:String,_ last:String = "98",_ volume:Int = 100,_ lag:Int = 0) -> [String:Any] {
        let t = Int(now.timeIntervalSince1970)*1000 - lag*1000
        return ["symbol":code+"USDT","openPrice":"100","lastPrice":last,"quoteVolume":String(volume),
                "closeTime":t,"openTime":t-86400000,"count":20]
    }
    private func decode(_ rows:[[String:Any]]) throws -> MarketBoard {
        try MarketBoard(data:JSONSerialization.data(withJSONObject:rows),now:now)
    }
    func testLeadersByTurnoverBeforePerformance() throws {
        let board = try decode((1...51).map { ticker("C"+String($0),$0 == 1 ? "150" : "99",$0) })
        XCTAssertEqual(board.top.count,50)
        XCTAssertFalse(board.top.contains { $0.id == "C1" })
        XCTAssertTrue(board.top.contains { $0.id == "C51" })
    }
    func testNegativeMoveStillBeatsBTC() throws {
        let b = try decode([ticker("BTC","95"),ticker("ETH")])
        let eth = try XCTUnwrap(b.prices["ETH"])
        XCTAssertEqual(eth.move,-2,accuracy:1e-8)
        XCTAssertEqual(try XCTUnwrap(b.relative(eth)),3,accuracy:1e-8)
        let late = try decode([ticker("BTC","95",10,62),ticker("ETH")])
        XCTAssertNil(late.relative(eth))
        XCTAssertNil(b.current(now.addingTimeInterval(180)))
        XCTAssertEqual(late.current(now.addingTimeInterval(120))?.top.map(\.id),["ETH"])
    }
    func testBadRowsAndDuplicatePairsStayOut() throws {
        let b = try decode([ticker("BTC"),ticker("BTC"),ticker("X","nan"),ticker("ETH"),
                            ticker("OLD","99",20,180),ticker("ZERO","99",0),ticker("FUTURE","99",3,-5)])
        XCTAssertEqual(b.top.map(\.id),["ETH"])
        XCTAssertNil(b.relative(try XCTUnwrap(b.prices["ETH"])))
        XCTAssertThrowsError(try decode([ticker("X","0")]))
    }
    func testLedgerWeightsKeepUnpricedPairSeparate() throws {
        let b = try decode([ticker("BTC")])
        let wallet = [Depot.Holding(symbol:"USDT",quantity:"80",usd:80),
                      Depot.Holding(symbol:"BTC",quantity:"0.1",usd:20)]
        let result = b.wallet(wallet,total:100)
        XCTAssertEqual(result.first?.weight,0.8)
        XCTAssertNil(result.first?.quote)
        XCTAssertEqual(result.last?.quote?.id,"BTC")
        XCTAssertTrue(b.wallet(wallet,total:nil).isEmpty)
        XCTAssertTrue(b.wallet(wallet,total:120).isEmpty)
        XCTAssertTrue(b.wallet(wallet+wallet,total:200).isEmpty)
    }
}
extension MeridianTests {
    func testBoardEndpointPublicOnly() {
        let now = Date(timeIntervalSince1970:1798765200)
        XCTAssertTrue(Reader.allows(Reader.mapQuotes,authenticated:false,now:now))
        XCTAssertFalse(Reader.allows(Reader.mapQuotes,authenticated:true,now:now))
        XCTAssertFalse(Reader.allows(Reader.mapQuotes+"&symbol=BTCUSDT",authenticated:false,now:now))
    }
}

extension MarketBoardTests {
    func testRadarRecoveryAndRelativeStrength() throws {
        var rows = [ticker("BTC","102"),ticker("RED","94"),ticker("FLAT","100"),ticker("SLOW","101")]
        for n in 1...7 { rows.append(ticker("Q"+String(n),String(103+n))) }
        let radar = SpotRadar(try decode(rows))
        XCTAssertTrue(radar.recovery)
        XCTAssertEqual(radar.leaders.map(\.id),["Q7","Q6","Q5"])
        XCTAssertEqual(radar.watch.last?.id,"RED")
        XCTAssertFalse(SpotRadar(try decode(Array(rows.dropLast()))).recovery)
        rows[0] = ticker("BTC","99")
        XCTAssertFalse(SpotRadar(try decode(rows)).watch.contains { $0.id == "RED" })
        rows[0] = ticker("BTC","101",50,90)
        XCTAssertTrue(SpotRadar(try decode(rows)).watch.isEmpty)
    }
    func testFlowWindowAndValidity() throws {
        let start = Int64(SpotLink.end(now).timeIntervalSince1970)*1000 - 100800000
        var rows = [[Any]]()
        for i in 0..<28 {
            let at = start + Int64(i)*3600000
            let amount = i < 24 ? "100" : "200"
            rows.append([at,"100","110","95",i < 24 ? "100" : "104","1",at+3599999,amount])
        }
        func check() throws -> FlowCheck {
            try FlowCheck(JSONSerialization.data(withJSONObject:rows),symbol:"X",now:now)
        }
        let f = try check()
        XCTAssertEqual(f.ratio,2)
        XCTAssertEqual(f.change,4,accuracy:1e-8)
        XCTAssertEqual(f.previous,0)
        rows[0][7] = "-1"
        XCTAssertThrowsError(try check())
        rows[0][7] = "100"
        rows[1][6] = start
        XCTAssertThrowsError(try check())
        rows[1] = rows[0]
        XCTAssertThrowsError(try check())
        rows.removeLast()
        XCTAssertThrowsError(try check())
    }
    func testFlowScopeAndRetry() throws {
        let url = try XCTUnwrap(FlowCheck.path("SOL",now:now))
        XCTAssertTrue(FlowCheck.allows(url,now:now))
        XCTAssertFalse(FlowCheck.allows(url+"&other=1",now:now))
        XCTAssertNil(FlowCheck.path("X&other=1",now:now))
        XCTAssertFalse(FlowCheck.allows(url,now:now.addingTimeInterval(3600)))
        XCTAssertTrue(FlowCheck.retry(URLError(.timedOut)))
        XCTAssertFalse(FlowCheck.retry(URLError(.cancelled)))
        XCTAssertFalse(FlowCheck.retry(Failure.denied))
        XCTAssertFalse(FlowCheck.retry(Failure.invalid))
    }
}
extension MeridianTests {
    func testFlowRequestCannotCarryCredentials() throws {
        let now = Gate.cutoff.addingTimeInterval(900)
        let path = try XCTUnwrap(FlowCheck.path("ETH",now:now))
        XCTAssertTrue(Reader.allows(path,authenticated:false,now:now))
        XCTAssertFalse(Reader.allows(path,authenticated:true,now:now))
        XCTAssertFalse(Reader.allows(path + "&limit=500",authenticated:false,now:now))
    }
}

extension ServerExitMonitorTests {
    private var adaptiveSample: String {
        let mix = #"{"version":1,"state":"stable","previous":"bear","weight":25,"entries":10,"settled":10,"winScore":0.5,"base":1,"trial":2,"mixed":1.25,"reference":1,"drawdown":0.5,"stress":0.8}"#
        return String(sample.dropLast()).replacingOccurrences(of:#""pairs":7"#,with:#""pairs":10"#) + #","adaptive":"# + mix + "}"
    }

    private func monitor(_ input: String) throws -> ServerExitMonitor {
        try XCTUnwrap(try Catalog.report("exitMonitor",Data(input.utf8)).exitMonitor)
    }

    func testDecisionExpiresBeforeReport() throws {
        let r = try monitor(adaptiveSample)
        XCTAssertEqual(r.decisionStatus(at:r.date.addingTimeInterval(-0.001)),.invalid)
        XCTAssertEqual(r.decisionUntil,r.date.addingTimeInterval(7200))
        XCTAssertEqual(r.decisionStatus(at:r.decisionUntil.addingTimeInterval(-0.001)),.valid)
        XCTAssertTrue(r.current(at:r.decisionUntil))
        XCTAssertEqual(r.decisionStatus(at:r.decisionUntil),.expired)
        XCTAssertFalse(r.current(at:r.date.addingTimeInterval(10800)))
    }

    func testBtcCursorCanExpireFirst() throws {
        let r = try monitor(adaptiveSample.replacingOccurrences(of:"1699999000000",with:"1699992800000"))
        XCTAssertEqual(r.decisionUntil,r.date.addingTimeInterval(3600))
        XCTAssertEqual(r.decisionStatus(at:r.decisionUntil.addingTimeInterval(-0.001)),.valid)
        XCTAssertTrue(r.current(at:r.decisionUntil))
        XCTAssertEqual(r.decisionStatus(at:r.decisionUntil),.staleData)
    }

    func testDecisionRequiresPhaseMixAndConfirmedRisk() throws {
        let basis = adaptiveSample.replacingOccurrences(of:#""weight":25"#,with:#""weight":0"#)
        for raw in [sample, basis.replacingOccurrences(of:"shared_cap",with:"unavailable"),
                    basis.replacingOccurrences(of:#""ok""#,with:#""incomplete""#)] {
            let r = try monitor(raw)
            XCTAssertEqual(r.decisionStatus(at:r.date),.incomplete)
        }
        let unknown = try monitor(sample.replacingOccurrences(of:"partial",with:"basis")
            .replacingOccurrences(of:"qualified",with:"phase").replacingOccurrences(of:"bear",with:"unknown"))
        XCTAssertEqual(unknown.decisionStatus(at:unknown.date),.unknownPhase)
    }

    func testProgressUsesCurrentPhaseOnlyAndCannotOverrideWeight() throws {
        let input = adaptiveSample.replacingOccurrences(of:#""weight":25"#,with:#""weight":0"#)
        let ready = try monitor(input)
        XCTAssertEqual(ready.adaptive?.phaseProgress,1)
        XCTAssertEqual(ready.adaptive?.remainingPairs,0)
        XCTAssertEqual(ready.adaptive?.phaseAdvantage,true)
        XCTAssertEqual(ready.adaptive?.weight,0)
        XCTAssertEqual(ready.decisionStatus(at:ready.date),.valid)
        let early = try monitor(input.replacingOccurrences(of:#""entries":10"#,with:#""entries":3"#)
            .replacingOccurrences(of:#""winScore":0.5"#,with:#""winScore":null"#)
            .replacingOccurrences(of:#""trial":2"#,with:#""trial":1"#))
        XCTAssertEqual(early.adaptive?.phaseProgress,0.3)
        XCTAssertEqual(early.adaptive?.remainingPairs,7)
        XCTAssertEqual(early.adaptive?.phaseAdvantage,false)
        let empty = try monitor(input.replacingOccurrences(of:#""entries":10,"settled":10,"winScore":0.5,"base":1,"trial":2"#,
                                                      with:#""entries":0,"settled":10,"winScore":null,"base":null,"trial":null"#))
        XCTAssertEqual(empty.adaptive?.phaseProgress,0)
        XCTAssertEqual(empty.adaptive?.remainingPairs,10)
        XCTAssertNil(empty.adaptive?.phaseAdvantage)
    }

    func testAdaptiveMixValidation() throws {
        let input = adaptiveSample
        let r = try monitor(input)
        XCTAssertEqual(r.adaptive?.weight,25)
        XCTAssertEqual(r.adaptive?.mixed,1.25)
        for (old,new) in [("stable","changed"),("25,","50,"),("0.8}","2.8}"),("0.5,","1.5,")] {
            let bad = input.replacingOccurrences(of:old,with:new)
            XCTAssertThrowsError(try Catalog.report("exitMonitor",Data(bad.utf8)))
        }
    }
}

extension ServerExitMonitorTests {
    private func portfolioInput() throws -> String {
        var report = try XCTUnwrap(try JSONSerialization.jsonObject(with:Data(adaptiveSample.utf8)) as? [String:Any])
        let empty:[String:Any] = ["older":0,"recent":0,"mean":NSNull(),"stress":NSNull(),
            "olderMean":NSNull(),"recentMean":NSNull(),"recentStress":NSNull(),"drawdown":NSNull()]
        let positive:[String:Any] = ["older":5,"recent":5,"mean":1,"stress":0.9,
            "olderMean":1,"recentMean":1,"recentStress":0.9,"drawdown":0]
        let btc:[String:Any] = ["weight":25,"reason":"cap","bull":empty,"bear":positive,"sideways":empty]
        let wld:[String:Any] = ["weight":0,"reason":"sample","bull":empty,"bear":empty,"sideways":empty]
        let comparison:[String:Any] = ["count":10,"net":0,"stress":0,"equalNet":2.5,
            "equalStress":2.25,"drawdown":0,"equalDrawdown":0]
        let portfolio:[String:Any] = ["version":1,"through":1699992800000,"skipped":2,
            "reserve":75,"btc":btc,"wld":wld,"overlaps":2,"commonLossDays":1,"capped":true,
            "comparison":comparison]
        report["portfolio"]=portfolio
        return String(decoding:try JSONSerialization.data(withJSONObject:report),as:UTF8.self)
    }

    func testJointBudgetExpiresAtEarlierCursor() throws {
        let r = try monitor(portfolioInput())
        let p = try XCTUnwrap(r.portfolio)
        XCTAssertEqual(p.btc.weight,25)
        XCTAssertEqual(p.wld.reason,.sample)
        XCTAssertEqual(p.reserve,75)
        XCTAssertEqual(p.comparison?.equalStress,2.25)
        XCTAssertEqual(r.portfolioUntil,r.date.addingTimeInterval(3600))
        XCTAssertFalse(r.portfolioCurrent(at:r.date.addingTimeInterval(-1)))
        XCTAssertTrue(r.portfolioCurrent(at:r.portfolioUntil.addingTimeInterval(-0.001)))
        XCTAssertFalse(r.portfolioCurrent(at:r.portfolioUntil))
        XCTAssertEqual(r.decisionStatus(at:r.portfolioUntil),.valid)
        XCTAssertNil(try monitor(adaptiveSample).portfolio)
    }

    func testInvalidPortfolioIsIsolatedFromBtc() throws {
        let json = try portfolioInput()
        for (old,new) in [(#""reserve":75"#,#""reserve":0"#),(#""capped":true"#,#""capped":false"#),
                          (#""reason":"cap""#,#""reason":"eligible""#),(#""older":5"#,#""older":2"#),
                          (#""equalStress":2.25"#,#""equalStress":9"#),("1699992800000","1700000000001"),
                          (#""recentStress":0.9"#,#""recentStress":-1"#)] {
            let input=json.replacingOccurrences(of:old,with:new)
            XCTAssertNotEqual(json,input)
            let r=try monitor(input)
            XCTAssertNil(r.portfolio)
            XCTAssertFalse(r.portfolioCurrent(at:r.date))
            XCTAssertEqual(r.adaptive?.weight,25)
        }
    }

    @MainActor func testPortfolioCardSmallAndAccessible() throws {
        let r = try monitor(portfolioInput())
        for size in [DynamicTypeSize.large,.accessibility2] {
            for instant in [r.date,r.portfolioUntil] {
                let view = PortfolioCard(report:r,now:instant)
                    .environment(\.dynamicTypeSize,size).frame(width:288)
                XCTAssertNotNil(ImageRenderer(content:view).uiImage)
            }
        }
    }
}

extension CoinHeatTests {
    private struct MapInput {
        let now = Date(timeIntervalSince1970:1_790_000_000)
        let window: LiquidationMap.Window
        var rows: [[Any]] = []
        var points: [[String:Any]] = []
        init(hours: Int = 24, coin: String = "BTC") throws {
            window = try .init(coin:coin,hours:hours,now:now)
            for i in 0...hours+25 {
                let t = window.start + Int64(i)*3_600_000
                points.append(["timestamp":t,"symbol":coin+"USDT","sumOpenInterest":i<25 ? "1000" : "1015"])
                if i < hours+25 { rows.append([t,"100","100","100","100","0",t+3599999,"0",0,"0","0","0"]) }
            }
        }
        func map(at date: Date? = nil) throws -> LiquidationMap {
            try LiquidationMap.decode(window,marks:JSONSerialization.data(withJSONObject:rows),
                                      interest:JSONSerialization.data(withJSONObject:points),now:date ?? now)
        }
    }

    func testLiquidationHistoryPublicWindows() throws {
        for h in [24,168] {
            for coin in ["BTC","ETH","SOL","XRP"] {
                let input = try MapInput(hours:h,coin:coin)
                let map = try input.map()
                XCTAssertEqual(map.coin,coin)
                XCTAssertEqual(map.candles.count,h)
                XCTAssertEqual(map.candles.first?.id,map.through.addingTimeInterval(-3600*Double(h)))
                XCTAssertEqual(map.through,SpotLink.end(input.now))
                XCTAssertEqual(map.cells.count,h*6)
                for flag in [true,false] {
                    let url = try input.window.url(interest:flag)
                    XCTAssertEqual(url.host,"fapi.binance.com")
                    XCTAssertEqual(url.scheme,"https")
                    XCTAssertNil(url.user)
                    XCTAssertTrue(url.absoluteString.contains("symbol="+coin+"USDT"))
                    XCTAssertTrue(url.absoluteString.contains(flag ? "period=1h" : "interval=1h"))
                    XCTAssertTrue(url.absoluteString.contains("limit=\(h+(flag ? 26 : 25))&"))
                }
            }
        }
        XCTAssertThrowsError(try MapInput(hours:25))
        XCTAssertThrowsError(try MapInput(coin:"BTC&symbol=ETH"))
        XCTAssertThrowsError(try LiquidationMap.Window(coin:"SOL",hours:24,now:Date(timeIntervalSince1970:.infinity)))
    }

    func testLiquidationDecayTouchAndCausality() throws {
        var input = try MapInput()
        let map = try input.map()
        let head = map.cells.filter { $0.column == 0 }
        XCTAssertEqual(head.filter(\.long).count,3)
        XCTAssertEqual(head[0].price,90/0.995,accuracy:1e-8)
        XCTAssertEqual(head[0].intensity,0.5,accuracy:1e-8)
        XCTAssertEqual(head[5].price,110/1.005,accuracy:1e-8)
        XCTAssertTrue(map.cells.allSatisfy{ map.low < $0.price && $0.price < map.high })
        input.rows[26][3]="98"
        input.rows[27][2]="111"
        for j in 28..<input.points.count { input.points[j]["sumOpenInterest"]="507.5" }
        let changed = try input.map()
        XCTAssertEqual(changed.cells.filter{ $0.column == 0 }.map(\.price),head.map(\.price))
        XCTAssertEqual(changed.cells.filter{ $0.column == 1 }.count,5)
        let next = changed.cells.filter { $0.column == 2 }
        XCTAssertEqual(next.count,2)
        XCTAssertTrue(next.allSatisfy(\.long))
        XCTAssertEqual(next[0].intensity,0.25,accuracy:1e-8)
        for j in input.points.indices { input.points[j]["sumOpenInterest"]="1000" }
        let empty = try input.map()
        XCTAssertTrue(empty.cells.isEmpty)
        XCTAssertGreaterThan(empty.high,empty.low)
        input.points[49]["sumOpenInterest"]="1200"
        input.rows[48][2]="114"
        input.rows[48][3]="80"
        let late = try input.map()
        XCTAssertEqual(late.cells.count,6)
        XCTAssertTrue(late.cells.allSatisfy{ $0.column == 23 && $0.intensity == 1 })
    }

    func testLiquidationGapsClockAndInputChecks() throws {
        let input = try MapInput()
        var stale = input
        stale.points.removeLast()
        let prior = try stale.map()
        XCTAssertEqual(prior.through,SpotLink.end(input.now).addingTimeInterval(-3600))
        XCTAssertEqual(prior.candles.count,24)
        XCTAssertThrowsError(try stale.map(at:prior.through.addingTimeInterval(7200)))
        stale.points.removeLast()
        XCTAssertThrowsError(try stale.map())
        XCTAssertThrowsError(try input.map(at:SpotLink.end(input.now).addingTimeInterval(-1)))
        for mutate in [
            { (f: inout MapInput) in f.points.remove(at:3); return () },
            { (f: inout MapInput) in f.points[5]=f.points[4] },
            { (f: inout MapInput) in f.points[0]["symbol"]="ETHUSDT" },
            { (f: inout MapInput) in f.points[17]["sumOpenInterest"]="inf" },
            { (f: inout MapInput) in f.points[17]["sumOpenInterest"]="nan" },
            { (f: inout MapInput) in f.points[17]["sumOpenInterest"]="-10" },
            { (f: inout MapInput) in f.rows[8][1]="1e305" },
            { (f: inout MapInput) in f.rows[8][4]="NaN" },
            { (f: inout MapInput) in f.rows[8][6]=0 },
            { (f: inout MapInput) in f.rows[32][4]=true },
            { (f: inout MapInput) in f.rows[10][3]="101" }
        ] {
            var broken = input
            mutate(&broken)
            XCTAssertThrowsError(try broken.map())
        }
    }
}


final class PushReceiptTests: XCTestCase {
    func testM5WalletDoesNotTrustCachedPrices() {
        for (code, expected) in [("KEY_EXPIRED", M5Wallet.expired), ("FRESH", .current),
                                 ("WALLET_FAILED", .wallet), ("NO_TIME", .stale),
                                 ("SYNC_FAILED", .sync), ("NOT_CONFIGURED", .credentials),
                                 ("NEW_STATUS", .unavailable)] {
            XCTAssertEqual(M5Wallet.assess(code,priced:true,failed:false),expected)
            XCTAssertEqual(M5Wallet.assess(code,priced:true,failed:true),.unavailable)
        }
        XCTAssertEqual(M5Wallet.assess("FRESH",priced:false,failed:false),.stale)
        XCTAssertEqual(M5Wallet.assess(nil,priced:true,failed:false),.unavailable)
    }
    func testOnlyBoundDeviceIsConfirmed() throws {
        let legacy = #"{"configured":true,"registered":true,"verified":true,"preferences":{},"legacyEnabled":true}"#
        let account = try JSONDecoder().decode(NativePushState.self,from:Data(legacy.utf8))
        XCTAssertFalse(account.confirmed(bound:false))
        XCTAssertTrue(account.confirmed(bound:true))
        XCTAssertFalse(account.usable(bound:true,allowed:false,registrationFailed:false))
        XCTAssertFalse(account.usable(bound:true,allowed:true,registrationFailed:true))
        XCTAssertFalse(account.usable(bound:false,allowed:true,registrationFailed:false))
        XCTAssertTrue(account.usable(bound:true,allowed:true,registrationFailed:false))
        let pending = #"{"configured":true,"registered":true,"verified":false,"preferences":{},"legacyEnabled":true,"activeElsewhere":true,"testExpiresAt":1700000600000,"retryAt":1700000060000}"#
        let other = try JSONDecoder().decode(NativePushState.self,from:Data(pending.utf8))
        XCTAssertFalse(other.confirmed(bound:true))
        XCTAssertEqual(other.testExpiresAt,1700000600000)
        XCTAssertEqual(other.retryAt,1700000060000)
        var broken = account
        broken.deliveryError = "native_device_invalid"
        XCTAssertFalse(broken.confirmed(bound:true))
    }

    func testExplicitAcceptanceAndCode() throws {
        let receipt = Data(#"{"accepted":true,"legacyEnabled":true}"#.utf8)
        XCTAssertNoThrow(try PushResponse.check(202,data:receipt,test:true))
        XCTAssertThrowsError(try PushResponse.check(200,data:receipt,test:true))
        XCTAssertThrowsError(try PushResponse.check(202,data:receipt,test:false))
        XCTAssertThrowsError(try PushResponse.check(202,data:Data(#"{"accepted":false}"#.utf8),test:true))
        XCTAssertTrue(NativePushState.validCode("120456"))
        for invalid in ["", "12045", "1204567", "12 456", "a23456", "１２３４５６"] {
            XCTAssertFalse(NativePushState.validCode(invalid))
        }
    }

    func testPushFallbackAndRedactedErrors() throws {
        XCTAssertThrowsError(try PushResponse.check(404,data:Data(),test:false)) {
            XCTAssertEqual($0 as? PushResponse, .unsupported)
        }
        let denied = Data(#"{"error":"native_provider_denied"}"#.utf8)
        XCTAssertThrowsError(try PushResponse.check(503,data:denied,test:true)) {
            XCTAssertTrue(PushResponse.message($0).contains("Apple"))
        }
        let untrusted = Data(#"{"error":"private test detail"}"#.utf8)
        XCTAssertThrowsError(try PushResponse.check(503,data:untrusted,test:true)) {
            XCTAssertFalse(PushResponse.message($0).contains("private test detail"))
        }
    }
}


extension RiskCenterTests {
    func testOnlyIsolatedFuturesLiteGapsCanStayInAlerts() {
        let now = Date(timeIntervalSince1970:1780000000)
        let at = now.timeIntervalSince1970*1000
        var center = RiskCenter()
        var risk = Depot.Risk(checked:at,count:12,full:false,alerts:[])
        risk.liteGap = .init(total:1,checked:0,reason:"LITE_SYMBOL",listsUntil:nil)
        risk.onlyLiteMissing = true
        risk.openCount = 1
        XCTAssertTrue(center.ingest(risk,at:now,elapsedMS:1))
        XCTAssertTrue(center.isLiteInfo(risk,now:now))
        XCTAssertEqual(center.status(now),.incomplete)
        XCTAssertFalse(center.isLiteInfo(risk,now:now.addingTimeInterval(1800)))
        risk.openCount = 2
        XCTAssertFalse(center.isLiteInfo(risk,now:now))
        risk.openCount = 1
        risk.onlyLiteMissing = nil
        XCTAssertFalse(center.isLiteInfo(risk,now:now))
        risk.onlyLiteMissing = true
        let hazard = Depot.Risk(checked:at-1000,count:12,full:false,alerts:[.init(symbol:"BTC",side:"LONG",distance:3,kind:"position",mark:100,boundary:97)])
        var other = RiskCenter()
        XCTAssertTrue(other.ingest(hazard,at:now,elapsedMS:1))
        XCTAssertTrue(other.ingest(risk,at:now,elapsedMS:1))
        XCTAssertFalse(other.isLiteInfo(risk,now:now))
    }
}

#if canImport(SwiftUI) && canImport(UIKit)
extension CoinHeatTests {
    @MainActor func testLiquidationChartRendering() throws {
        for hours in [24,168] {
            var fixture = try MapInput(hours:hours)
            for i in fixture.rows.indices {
                let open = 48_000 + 820 * sin(Double(i) / 5)
                let close = 48_000 + 820 * sin(Double(i+1) / 5)
                fixture.rows[i][1] = String(open)
                fixture.rows[i][2] = String(max(open,close) + 60)
                fixture.rows[i][3] = String(min(open,close) - 60)
                fixture.rows[i][4] = String(close)
                fixture.points[i+1]["sumOpenInterest"] = String(1000 + (i*7) % 46)
            }
            let map = try fixture.map()
            XCTAssertTrue(map.cells.contains { $0.long })
            XCTAssertTrue(map.cells.contains { !$0.long })
            for width in [CGFloat(320),390] {
                for scheme in [ColorScheme.light,.dark] {
                    let chart = LiquidationChart(map:map)
                        .padding(.horizontal,16)
                        .frame(width:width)
                        .background(scheme == .dark ? Color.black : Color.white)
                        .environment(\.dynamicTypeSize,width == 320 ? .accessibility2 : .large)
                        .environment(\.colorScheme,scheme)
                        .environment(\.locale,Locale(identifier:"de_AT"))
                    let image = try XCTUnwrap(ImageRenderer(content:chart).uiImage)
                    XCTAssertEqual(image.size.width,width,accuracy:1)
                    XCTAssertGreaterThan(image.size.height,100)
                    let capture = XCTAttachment(image:image)
                    capture.name = "Liquidationszonen-\(hours)h-\(Int(width))-\(scheme)"
                    capture.lifetime = .keepAlways
                    add(capture)
                }
            }
        }
    }
}
#endif

final class QF50BudgetTests: XCTestCase {
    private let t = Date(timeIntervalSince1970: 1_798_000_000)
    private func sample(_ arm: QF50Budget.Arm, _ gross: Double, age: Double = 0) -> QF50Budget.Sample {
        .init(arm: arm, gross: gross, observedAt: t.addingTimeInterval(-age))
    }

    func testSharedLimitAndFlatArm() {
        let both = [sample(.algo120, 600), sample(.algo240, 400, age: 60)]
        XCTAssertEqual(QF50Budget.assess(both + [sample(.wld, 0)], asOf: t, maxAge: 60), .withinLimit)
        XCTAssertEqual(QF50Budget.assess(both + [sample(.wld, 1)], asOf: t, maxAge: 60), .overLimit)
    }

    func testIncompleteDuplicateInvalidOrStale() {
        let pair = [sample(.algo120, 800), sample(.algo240, 800)]
        XCTAssertEqual(QF50Budget.assess(pair, asOf: t, maxAge: 60), .unknown)
        for bad in [sample(.algo120, 0), sample(.wld, .nan), sample(.wld, -1), sample(.wld, .infinity),
                    sample(.wld, 0, age: 61), sample(.wld, 0, age: -1)] {
            XCTAssertEqual(QF50Budget.assess(pair + [bad], asOf: t, maxAge: 60), .unknown)
        }
    }
}

final class QF60RiskTests: XCTestCase {
    private let t = Date(timeIntervalSince1970: 1_798_000_000)
    private func sample(_ arm: QF60RiskMonitor.Arm, _ gross: Decimal = 0, _ pnl: Decimal = 0,
                        lot: String? = nil, offset: Double = 0) -> QF60RiskMonitor.Sample {
        .init(arm: arm, lot: lot, gross: gross, openPnL: pnl, observedAt: t.addingTimeInterval(offset))
    }

    func testSharedLotAndGrossBoundary() {
        var monitor = QF60RiskMonitor()
        let algo = [sample(.algo120, 80, lot: "A"), sample(.algo240, 80, lot: "A")]
        let wld = sample(.wld, Decimal(2181) / 100, lot: "B")
        XCTAssertEqual(monitor.assess(algo + [wld], asOf: t, maxAge: 60), .withinBudget)
        XCTAssertEqual(monitor.assess(algo + [sample(.wld, 22, lot: "B")], asOf: t, maxAge: 60), .overBudget)
        let duplicate = [algo[0], sample(.algo240, 80, lot: "C"), wld]
        XCTAssertEqual(monitor.assess(duplicate, asOf: t, maxAge: 60), .sharedLotConflict)
    }

    func testLossByAssetAndAcrossAssets() {
        for (x, y, z) in [(-6, -4, 5), (1, 1, -10), (-5, 1, -6)] {
            var monitor = QF60RiskMonitor()
            let samples = [sample(.algo120, 60, Decimal(x), lot: "A"), sample(.algo240, 60, Decimal(y), lot: "A"),
                           sample(.wld, 60, Decimal(z), lot: "B")]
            XCTAssertEqual(monitor.assess(samples, asOf: t, maxAge: 60), .lossLocked)
        }
    }

    func testLossPersistsUntilFreshCompleteFlatSnapshot() {
        var monitor = QF60RiskMonitor()
        let loss = [sample(.algo120, 100, -11, lot: "A"), sample(.algo240), sample(.wld)]
        let now = t.addingTimeInterval(1)
        XCTAssertEqual(monitor.assess(loss, asOf: t, maxAge: 60), .lossLocked)
        let oldFlat = QF60RiskMonitor.Arm.allCases.map { sample($0, offset: -1) }
        XCTAssertEqual(monitor.assess(oldFlat, asOf: now, maxAge: 60), .unknown)
        XCTAssertEqual(monitor.assess([], asOf: now, maxAge: 60), .unknown)
        XCTAssertTrue(monitor.lossLocked)
        let remaining = [sample(.algo120), sample(.algo240), sample(.wld, 50, 1, lot: "B")]
        XCTAssertEqual(monitor.assess(remaining, asOf: t, maxAge: 60), .lossLocked)
        let flat = QF60RiskMonitor.Arm.allCases.map { sample($0, offset: 1) }
        XCTAssertEqual(monitor.assess(flat, asOf: now, maxAge: 60), .withinBudget)
        XCTAssertFalse(monitor.lossLocked)
    }

    func testInvalidSnapshots() {
        var monitor = QF60RiskMonitor()
        let arms = [sample(.algo120), sample(.algo240)]
        for bad in [sample(.algo120), sample(.wld, -1), sample(.wld, 0, 1), sample(.wld, 10),
                    sample(.wld, 10, .nan, lot: "B"), sample(.wld, offset: -1)] {
            XCTAssertEqual(monitor.assess(arms + [bad], asOf: t, maxAge: 60), .unknown)
        }
        let flat = arms + [sample(.wld)]
        for offset in [-1.0, 61.0] {
            XCTAssertEqual(monitor.assess(flat, asOf: t.addingTimeInterval(offset), maxAge: 60), .unknown)
        }
    }
}

final class TS90EvidenceTests: XCTestCase {
    func testBudgetBoundary() {
        XCTAssertEqual(TS90Evidence.budgetStatus(peak: 1000, limit: 1000), "Im Nominalrahmen")
        XCTAssertEqual(TS90Evidence.budgetStatus(peak: 2000, limit: 1000), "Budget überschritten")
    }
    func testInvalidCoverage() {
        for x: Double? in [nil, -1.0, Double.nan, Double.infinity] {
            XCTAssertEqual(TS90Evidence.budgetStatus(peak: x, limit: 1000), "Belegung unbekannt")
        }
        XCTAssertEqual(TS90Evidence.budgetStatus(peak: 0, limit: 0), "Belegung unbekannt")
    }
}

final class PaperListTests: XCTestCase {
    func testArchiveFilterAndScheduleAge() throws {
        let data = Data(#"[{"id":"cubrik:test","name":"Demo","group":"Demo","at":100000,"unit":"USD","scheduleNote":"active"},{"id":"early","name":"Early","group":"Archiv","at":100000,"unit":"USD","operation":"retired","open":3}]"#.utf8)
        let rows = try JSONDecoder().decode([Account].self,from:data)
        let now = rows[0].date
        let all = PaperList(rows,now:now,missing:[],operation:nil)
        XCTAssertEqual(all.visible.count,1)
        XCTAssertEqual(all.archived.count,1)
        XCTAssertEqual(all.counts[.stopped],1)
        XCTAssertEqual(all.counts[.unknown],1)
        let stopped = PaperList(rows,now:now,missing:[],operation:.stopped)
        XCTAssertEqual(stopped.visible.first?.id,"early")
        XCTAssertTrue(stopped.archived.isEmpty)
        XCTAssertNotNil(rows[0].recordedSchedule(at:now,missing:[]))
        XCTAssertNil(rows[0].recordedSchedule(at:now,missing:["cubrik"]))
        XCTAssertNil(rows[0].recordedSchedule(at:now.addingTimeInterval(86400),missing:[]))
        XCTAssertNil(rows[0].recordedSchedule(at:now.addingTimeInterval(-1),missing:[]))
        XCTAssertEqual(PaperList([],now:now,missing:[],operation:nil).counts.count,0)
    }
}

final class QF70PortfolioTests: XCTestCase {
    private let t = Date(timeIntervalSince1970: 1_798_000_000)

    private func snapshot(_ a: Decimal, _ b: Decimal, _ w: Decimal,
                          loss: Decimal = 0, offset: Double = 0,
                          secondLot: String = "A") -> [QF60RiskMonitor.Sample] {
        let time = t.addingTimeInterval(offset)
        return [
            .init(arm: .algo120, lot: a == 0 ? nil : "A", gross: a, openPnL: loss, observedAt: time),
            .init(arm: .algo240, lot: b == 0 ? nil : secondLot, gross: b, openPnL: 0, observedAt: time),
            .init(arm: .wld, lot: w == 0 ? nil : "W", gross: w, openPnL: 0, observedAt: time)
        ]
    }

    func testOneBudgetAcrossAllSlices() throws {
        var portfolio = QF70Portfolio()
        let result = try XCTUnwrap(portfolio.evaluate(snapshot(25, 50, 25, loss: -2), asOf: t, maxAge: 60))
        XCTAssertEqual(result.status, .withinBudget)
        XCTAssertEqual(result.gross, 100)
        XCTAssertEqual(result.pnl, -2)
        XCTAssertEqual(result.remaining, Decimal(45) / 10)
    }

    func testBlockedAndUnavailableHaveNoSpendableBudget() throws {
        var portfolio = QF70Portfolio()
        let split = snapshot(50, 50, 0, secondLot: "B")
        let conflict = try XCTUnwrap(portfolio.evaluate(split, asOf: t, maxAge: 60))
        XCTAssertEqual(conflict.status, .sharedLotConflict)
        XCTAssertEqual(conflict.remaining, 0)
        XCTAssertNil(portfolio.evaluate([], asOf: t, maxAge: 60))
        let stale = snapshot(0, 0, 0, offset: -61)
        XCTAssertNil(portfolio.evaluate(stale, asOf: t, maxAge: 60))
        let excess = try XCTUnwrap(portfolio.evaluate(snapshot(100, 100, 0), asOf: t, maxAge: 60))
        XCTAssertEqual(excess.status, .overBudget)
        XCTAssertEqual(excess.remaining, 0)
    }

    func testLossLockSurvivesMissingDataUntilAllFlat() throws {
        var portfolio = QF70Portfolio()
        let loss = try XCTUnwrap(portfolio.evaluate(snapshot(50, 50, 0, loss: -10), asOf: t, maxAge: 60))
        XCTAssertEqual(loss.status, .lossLocked)
        XCTAssertNil(portfolio.evaluate([], asOf: t, maxAge: 60))
        let next = t.addingTimeInterval(1)
        let active = try XCTUnwrap(portfolio.evaluate(snapshot(0, 0, 25, offset: 1), asOf: next, maxAge: 60))
        XCTAssertEqual(active.remaining, 0)
        let flat = try XCTUnwrap(portfolio.evaluate(snapshot(0, 0, 0, offset: 2), asOf: t.addingTimeInterval(2), maxAge: 60))
        XCTAssertEqual(flat.remaining, 10)
    }
}

final class QF80MonitorTests: XCTestCase {
    private let t = Date(timeIntervalSince1970: 1_799_020_800)
    private func check(_ monitor: inout QF80Monitor, _ status: QF60RiskMonitor.Status,
                       minute: Int = 0, complete: Bool = true, gap: Bool = false,
                       marketOffset: Double = 0, paperOffset: Double = 0,
                       riskOffset: Double = 0) -> QF80Monitor.Decision {
        let stamp = t.addingTimeInterval(Double(minute) * 60)
        let risk = QF70Portfolio.Summary(status: status, observedAt: stamp.addingTimeInterval(riskOffset),
                                         gross: 100, remaining: 0, pnl: -10)
        return monitor.evaluate(complete: complete, marketAt: stamp.addingTimeInterval(marketOffset),
                                paperAt: stamp.addingTimeInterval(paperOffset), gap: gap, risk: risk,
                                now: stamp.addingTimeInterval(10), maxAge: 60)
    }

    func testSuppressUnreliableSamples() {
        var m = QF80Monitor()
        XCTAssertEqual(check(&m, .lossLocked, complete: false), .incomplete)
        XCTAssertEqual(check(&m, .lossLocked, gap: true), .gap)
        XCTAssertEqual(check(&m, .lossLocked, marketOffset: -51), .stale)
        XCTAssertEqual(check(&m, .lossLocked, paperOffset: 11), .stale)
        XCTAssertEqual(check(&m, .lossLocked, riskOffset: -51), .stale)
        XCTAssertEqual(check(&m, .lossLocked, paperOffset: -1), .unpaired)
        XCTAssertEqual(check(&m, .unknown), .unavailable)
        XCTAssertEqual(m.evaluate(complete: true, marketAt: t, paperAt: nil, gap: false,
                                  risk: nil, now: t, maxAge: 60), .unavailable)
        XCTAssertEqual(check(&m, .lossLocked), .candidate(.lossLocked))
    }

    func testNoRearmFromInvalidOrReplayedMinute() {
        var m = QF80Monitor()
        XCTAssertEqual(check(&m, .overBudget), .candidate(.overBudget))
        XCTAssertEqual(check(&m, .withinBudget), .duplicate)
        XCTAssertEqual(check(&m, .withinBudget, minute: 1, gap: true), .gap)
        XCTAssertEqual(check(&m, .overBudget, minute: 2), .duplicate)
        XCTAssertEqual(check(&m, .withinBudget, minute: 1), .outOfOrder)
        XCTAssertEqual(check(&m, .overBudget, minute: 3), .duplicate)
        XCTAssertEqual(check(&m, .withinBudget, minute: 4), .clear)
        XCTAssertEqual(check(&m, .overBudget, minute: 5), .candidate(.overBudget))
    }

    func testDistinctRiskEventsInSameEpisode() {
        var m = QF80Monitor()
        XCTAssertEqual(check(&m, .sharedLotConflict), .candidate(.sharedLotConflict))
        XCTAssertEqual(check(&m, .lossLocked, minute: 1), .candidate(.lossLocked))
        XCTAssertEqual(check(&m, .sharedLotConflict, minute: 2), .duplicate)
    }
}

extension MeridianTests {
    @MainActor func testPaperCalendarViennaAndSelection() throws {
        let raw = #"{"id":"Short","name":"BTC","group":"Paper","unit":"USDT","at":1767315600000,"through":1767315600000,"started":1767225600000,"initial":1000,"trades":[{"at":1767308399000,"net":20},{"at":1767308400000,"net":-10}]}"#
        let row = try JSONDecoder().decode(Account.self,from:Data(raw.utf8))
        let all = try XCTUnwrap(ClosedPeriod(row,period:.all))
        let m = PaperMonth(all,selection:nil)
        XCTAssertEqual(m.days.compactMap { $0.net },[20,-10])
        XCTAssertEqual(m.padding,3)
        XCTAssertTrue(m.days.allSatisfy { $0.partial })
        XCTAssertNil(m.previous)
        XCTAssertNil(m.next)
        XCTAssertEqual(PaperMonth.factor(all.trades),2)
        XCTAssertNil(PaperMonth.factor(Array(all.trades.prefix(1))))
        XCTAssertEqual(PaperMonth.today(all,now:row.date),-10)
        XCTAssertNil(PaperMonth.today(all,now:row.date.addingTimeInterval(86400)))
        for width in [CGFloat(288),358,398] {
            let card = PaperCalendarView(ledger:all,unit:"USDT").frame(width:width)
            XCTAssertNotNil(ImageRenderer(content:card).uiImage)
        }
    }

    func testPaperOrderFilters() throws {
        let raw = #"[{"id":"a","name":"A","group":"V12","unit":"USDT","at":100000,"closed":2,"netPct":8,"maxDD":10},{"id":"b","name":"B","group":"V12","unit":"USDT","at":100000,"closed":11,"netPct":4,"maxDD":2},{"id":"c","name":"C","group":"V12","unit":"USDT","at":100000,"closed":31,"netPct":2},{"id":"d","name":"D","group":"V12","unit":"USDT","at":100000,"closed":45,"netPct":20,"operation":"retired"}]"#
        let rows = try JSONDecoder().decode([Account].self,from:Data(raw.utf8))
        XCTAssertEqual(PaperOrder.net.sorted(rows,minimum:10).map(\.id),["b","c"])
        XCTAssertEqual(PaperOrder.risk.sorted(rows,minimum:0).map(\.id),["b","a"])
        XCTAssertEqual(PaperOrder.trades.sorted(rows,minimum:0).map(\.id),["c","b","a"])
    }
}

extension MeridianTests {
    func testSharedHoursNoLookAhead() {
        let start = 1767225600000.0
        func sample(_ minute:Int,_ value:Double) -> DailyReturn { DailyReturn(at:start+Double(minute)*60000,value:value) }
        let prices = [sample(0,100),sample(60,110),sample(120,98),sample(180,115)]
        let history = [sample(1,7),sample(50,200),sample(61,1),sample(90,1),sample(119,180),sample(180,220)]
        let result = HourlyComparison.match(history,prices)
        XCTAssertEqual(result.count,3)
        XCTAssertEqual(result.first?.portfolio,0)
        XCTAssertEqual(result[1].portfolio,-10,accuracy:0.0001)
        XCTAssertEqual(result[1].bitcoin,(98.0/110.0-1)*100,accuracy:0.0001)
        XCTAssertEqual(result.last?.segment,1)
        let gap = HourlyComparison.match(history,[prices[1],prices[3]])
        XCTAssertEqual(gap.last?.segment,1)
        XCTAssertEqual(HourlyComparison.missingHours(gap),1)
        XCTAssertEqual(HourlyComparison.missingHours(result),0)
        XCTAssertEqual(result.first?.snapshot,history[1].date)
        XCTAssertNil(HourlyComparison.selected(gap,at:prices[2].date))
        XCTAssertEqual(HourlyComparison.selected(gap,at:prices[3].date)?.id,prices[3].date)
        XCTAssertTrue(HourlyComparison.match([sample(44,100)],prices).isEmpty)
        let boundary = HourlyComparison.match([sample(45,100)],prices)
        XCTAssertEqual(boundary.first?.snapshot,sample(45,100).date)
        XCTAssertEqual(HourlyComparison.missingHours(boundary),0)
        XCTAssertEqual(HourlyComparison.missingHours([]),0)
        XCTAssertTrue(HourlyComparison.match(history,prices+prices).isEmpty)
    }
    func testMarketLightQuality() {
        let now = Date(timeIntervalSince1970:1767225600)
        for (phase,light) in [("bull",MarketLight.bull),("range",.sideways),("bear",.bear)] {
            let pulse = MarketPulse(day:now.timeIntervalSince1970*1000,score:42,asof:"2025-12-31",phase:phase,count:50,checks:[true,true,false,false],values:[1,2,3,4],dominance:nil,fear:nil)
            XCTAssertEqual(MarketLight(pulse,fetched:now,now:now,failed:false),light)
            XCTAssertNil(MarketLight(pulse,fetched:now,now:now,failed:true))
            XCTAssertNil(MarketLight(pulse,fetched:now,now:now.addingTimeInterval(31*3600),failed:false))
        }
    }
    func testPublicWidgetCloses() throws {
        let hour = 1767225600
        var rows = [[Any]]()
        for i in 0...25 {
            let stamp = hour-(25-i)*3600
            rows.append([stamp,"","","",String(100+i),"","",0])
        }
        let now = Date(timeIntervalSince1970:Double(hour+15))
        func data() throws -> Data {
            try JSONSerialization.data(withJSONObject:["error":[],"result":["XXBTZUSD":rows]] as [String:Any])
        }
        let quote = try XCTUnwrap(PublicQuote(data(),now:now))
        XCTAssertEqual(quote.usd,124)
        XCTAssertEqual(quote.change,24,accuracy:0.0001)
        XCTAssertNil(try PublicQuote(data(),now:now.addingTimeInterval(3600)))
        rows[25][0] = hour+3600
        XCTAssertNil(try PublicQuote(data(),now:now))
        rows[25][0] = hour
        rows[10][0] = hour
        XCTAssertNil(try PublicQuote(data(),now:now))
    }
}

extension MeridianTests {
    func testObservedPhaseConflictAndFuture() {
        let h = PhaseStamp.hour
        let observations = [PhaseStamp(day:0,known:h,phase:"bear"),
                            PhaseStamp(day:0,known:h,phase:"bull"),
                            PhaseStamp(day:0,known:2*h,phase:"range"),
                            PhaseStamp(day:0,known:3*h,phase:"bear")]
        let history = ObservedPhase.history(observations,through:2*h)
        XCTAssertEqual(history.map(\.name),["unknown","sideways"])
    }

    func testPriorPhaseUsesSnapshotBeforeHour() {
        let h = PhaseStamp.hour
        let rows = [DailyReturn(at:0.75*h,value:100),DailyReturn(at:1.25*h,value:103),
                    DailyReturn(at:1.75*h,value:110),DailyReturn(at:2.25*h,value:116),
                    DailyReturn(at:2.75*h,value:99)]
        let history = ObservedPhase.history([PhaseStamp(day:0,known:0.5*h,phase:"bear"),
                                             PhaseStamp(day:0,known:0.75*h,phase:"bull")],through:3*h)
        let result = PhaseChanges(rows,history:history,through:3*h)
        XCTAssertEqual(result.changes["bear"]?.mean ?? 0,10,accuracy:0.00001)
        XCTAssertEqual(result.changes["bull"]?.mean ?? 0,-10,accuracy:0.00001)
        XCTAssertTrue(PhaseChanges(rows,history:history,through:2*h).changes.isEmpty)
    }

    func testExpiredPhaseAndBrokenHistory() {
        let h = PhaseStamp.hour
        let rows = [DailyReturn(at:31*h,value:100),DailyReturn(at:31.5*h,value:103),
                    DailyReturn(at:32*h,value:110),DailyReturn(at:33*h,value:93)]
        let history = ObservedPhase.history([PhaseStamp(day:0,known:h,phase:"bear")],through:33*h)
        let result = PhaseChanges(rows,history:history,through:33*h)
        XCTAssertEqual(result.changes["unknown"]?.count,1)
        XCTAssertNil(result.changes["bear"])
        XCTAssertEqual(result.skipped,1)
        XCTAssertTrue(PhaseChanges(rows+rows,history:history,through:33*h).changes.isEmpty)
    }

    func testRiskPriorityUsesCurrentThreshold() {
        let alerts = [5.0,2.0,1.0,Double.nan].map {
            Depot.Risk.Alert(symbol:"BTC",side:"LONG",distance:$0,kind:"position",mark:100,boundary:100-$0)
        }
        let result = RiskPriority(alerts,threshold:5)
        XCTAssertEqual(result?.count,2)
        XCTAssertEqual(result?.nearest.distance,1)
        XCTAssertNil(RiskPriority(alerts,threshold:1))
    }
}

extension MeridianTests {
    private func pairedHour(_ hour:Int,_ depot:Double,_ btc:Double,_ segment:Int = 0) -> HourlyComparison {
        let date = Date(timeIntervalSince1970:Double(hour)*3600)
        return HourlyComparison(id:date,portfolio:depot,bitcoin:btc,segment:segment,snapshot:date.addingTimeInterval(-600))
    }

    func testMatchedPhaseRebasesReturnsAndUsesEarlierSnapshot() throws {
        let stamp = 3000000.0
        let history = [ObservedPhase(id:stamp-1,name:"bear",expires:stamp+1),
                       ObservedPhase(id:stamp,name:"bull",expires:stamp+4000000)]
        let result = MatchedPhaseStats([pairedHour(1,0,0),pairedHour(2,20,-20),pairedHour(3,8,-12)],history:history)
        XCTAssertEqual(result.pairs,2)
        XCTAssertEqual(try XCTUnwrap(result.changes["bear"]).portfolio.mean,20,accuracy:0.00001)
        let bull = try XCTUnwrap(result.changes["bull"])
        XCTAssertEqual(bull.portfolio.mean,-10,accuracy:0.00001)
        XCTAssertEqual(bull.bitcoin.mean,10,accuracy:0.00001)
        XCTAssertEqual(result.portfolioLoss,10,accuracy:0.00001)
        XCTAssertEqual(result.bitcoinLoss,20,accuracy:0.00001)
    }

    func testMatchedDrawdownResetsAcrossBothGapKinds() {
        let rows = [pairedHour(1,0,0),pairedHour(2,100,50),pairedHour(3,0,0,1),
                    pairedHour(4,-5,-6,1),pairedHour(6,-50,-50,1),pairedHour(7,-55,-51,1)]
        let result = MatchedPhaseStats(rows,history:[])
        XCTAssertEqual(result.changes["unknown"]?.bitcoin.count,3)
        XCTAssertEqual(result.portfolioLoss,10,accuracy:0.00001)
        XCTAssertEqual(result.bitcoinLoss,6,accuracy:0.00001)
    }

    func testMatchedDrawdownUsesRunningHighAndExpiredPhase() {
        let history = [ObservedPhase(id:1,name:"bull",expires:3000000)]
        let result = MatchedPhaseStats([pairedHour(1,0,0),pairedHour(2,-10,10),pairedHour(3,-19,21)],history:history)
        XCTAssertNil(result.changes["bull"])
        XCTAssertEqual(result.changes["unknown"]?.portfolio.count,2)
        XCTAssertEqual(result.portfolioLoss,19,accuracy:0.00001)
        XCTAssertEqual(result.bitcoinLoss,0)
    }

    func testMatchedComparisonRequiresTwoUsableCloses() {
        let rows = [pairedHour(1,0,0),pairedHour(2,-100,0),pairedHour(3,0,0),pairedHour(5,1,1)]
        XCTAssertEqual(MatchedPhaseStats(rows,history:[]).pairs,0)
    }
}

extension MeridianTests {
    func testRiskTrailDeduplicatesAndRejectsBackfill() {
        var trail = CockpitRisk()
        for stamp in [3.0,3.0,2.0,Double.nan] {
            trail.record(.init(id:stamp,distance:4,instrument:"A",source:"S"))
        }
        trail.record(nil)
        trail.record(.init(id:4,distance:.infinity,instrument:"A",source:"S"))
        XCTAssertEqual(trail.points.map(\.id),[3.0])
    }

    func testRiskTrailBoundedAndSigned() {
        var trail = CockpitRisk()
        for i in 1...61 {
            trail.record(.init(id:Double(i),distance:0-Double(i),instrument:"B",source:"S"))
        }
        XCTAssertEqual(trail.points.count,60)
        XCTAssertEqual(trail.points.first?.id,2)
        XCTAssertEqual(trail.points.last?.distance,-61)
    }

    func testRelativePerformanceAfterGap() throws {
        let rows = [pairedHour(1,0,0),pairedHour(4,20,-20,1),pairedHour(5,32,-24,1)]
        XCTAssertEqual(try XCTUnwrap(CockpitRisk.lead(rows)),15,accuracy:0.00001)
        XCTAssertNil(CockpitRisk.lead(Array(rows.prefix(2))))
    }

    func testRelativePerformanceUnknown() {
        XCTAssertNil(CockpitRisk.lead([]))
        XCTAssertNil(CockpitRisk.lead([pairedHour(1,-100,1),pairedHour(2,0,0)]))
        XCTAssertNil(CockpitRisk.lead([pairedHour(1,0,0),pairedHour(2,.nan,0)]))
    }
}
