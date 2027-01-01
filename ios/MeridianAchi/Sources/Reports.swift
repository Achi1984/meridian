import Foundation
import JavaScriptCore

enum Failure: Error { case invalid, locked, denied }

enum Gate {
    static let cutoff = Date(timeIntervalSince1970: 1798761600)
    enum Area { case research, innovation, operations }
    enum Input { case monitoring, report, privateDepot, valuation, localPlan, protectedResults }
    static func allows(_ input: Input, for area: Area, now: Date) -> Bool {
        switch (area,input) {
        case (.operations,.monitoring), (.operations,.privateDepot), (.operations,.valuation), (.innovation,.localPlan):
            return true
        case (.research,.report):
            return now < cutoff
        default:
            return false
        }
    }
    static func depotOnly(at now: Date) -> Bool {
        !now.timeIntervalSince1970.isFinite || now.timeIntervalSince1970 < 1577836800
    }
    // Calendar eligibility only. This never grants access to results.
    static let earliestPlan = cutoff
    static var utc: Calendar {
        var c = Calendar(identifier: .gregorian)
        c.timeZone = TimeZone(secondsFromGMT:0)!
        return c
    }
    static func monthStart(_ date: Date) -> Date {
        utc.dateInterval(of:.month,for:date)!.start
    }
    static func nextMonth(_ date: Date) -> Date {
        utc.dateInterval(of:.month,for:date)!.end
    }
    static func nextPlan(_ now: Date) -> Date { max(cutoff,nextMonth(now)) }
    // Only reviewed, immutable report bindings can ever enter this catalogue.
    // No registry endpoint or reviewed post-cutover receipts exist in this build.
    struct Release: Equatable {
        let scope, version, registration, manifest, report, receipt: String
        let start, end, reviewed: Date
    }
    private static let reviewedReleases: [Release] = []
    static func releaseCount(at now: Date) -> Int {
        reviewedReleases.filter { released($0,now:now) }.count
    }
    static func released(_ record: Release, now: Date) -> Bool {
        reviewedReleases.contains(record) && record.scope != "M19.183" &&
        record.start >= cutoff && record.start < record.end &&
        record.start == monthStart(record.start) && record.end == monthStart(record.end) &&
        record.end <= record.reviewed && record.reviewed <= now
    }
    static let developmentEnd = Date(timeIntervalSince1970:1796083200) // 2026-12-01 exclusive
    static func validWindow(start: Date, end: Date, now: Date) -> Bool {
        allows(.localPlan,for:.innovation,now:now) &&
        start >= earliestPlan && start > now && end > start &&
        end <= Date.distantFuture && now.timeIntervalSince1970.isFinite &&
        start == monthStart(start) && end == monthStart(end)
    }
    static func developmentInput(event: Date, known: Date, now: Date) -> Bool {
        permits(event,now:now) && known >= event && known <= now && known < developmentEnd
    }
    static func deadline(from now: Date) -> Date {
        let end = now.addingTimeInterval(900)
        return now < cutoff ? min(end,cutoff) : end
    }
    static func depotDate(_ date: Date, now: Date) -> Bool {
        date >= Date(timeIntervalSince1970:1577836800) && date <= now
    }
    static func monitoring(_ date: Date, now: Date = Date()) -> Bool {
        !depotOnly(at:now) && depotDate(date,now:now)
    }
    // Historical offline evidence is never extended by the monitoring clock.
    static func permits(_ date: Date, now: Date = Date()) -> Bool {
        date >= Date(timeIntervalSince1970: 1577836800) && date <= now && date < cutoff
    }
}

/// Public barometer only. known is the later publication/observation time, not the candle date.
struct PhaseStamp: Codable, Equatable {
    let day, known: Double
    let phase: String
    var fetched: Double? = nil
    static let hour = 3600000.0
    var normalized: String? {
        switch phase {
        case "bull", "bear": return phase
        case "neutral", "range", "sideways": return "sideways"
        default: return nil
        }
    }
    var valid: Bool {
        day >= 0 && day.truncatingRemainder(dividingBy:24*Self.hour) == 0 &&
        (fetched ?? known) >= day && (fetched ?? known) <= known && known < day + 48*Self.hour && normalized != nil
    }
    func covers(_ entry: Double) -> Bool {
        valid && known < entry && entry < day + 48*Self.hour && entry < (fetched ?? known) + 30*Self.hour
    }

    // Only public observations. No accounts, trades, credentials or retrospective re-labelling.
    static let cacheKey = "meridian.publicPulse.v1"
    static func cached(_ defaults: UserDefaults = .standard) -> [Self] {
        guard let data = defaults.data(forKey:cacheKey), data.count < 150000,
              let rows = try? JSONDecoder().decode([Self].self,from:data) else { return [] }
        return rows.filter(\.valid)
    }
    static func record(_ report: Report, now: Date, defaults: UserDefaults = .standard) {
        guard let pulse = report.pulse, pulse.usable(fetched:report.date,now:now,failed:false) else { return }
        let stamp = Self(day:pulse.day,known:now.timeIntervalSince1970*1000,phase:pulse.phase,fetched:report.at)
        guard stamp.valid else { return }
        var rows = cached(defaults).filter { $0.day >= stamp.day-180*24*hour && $0.known <= stamp.known }
        if let prior = rows.last, prior.day > stamp.day ||
            (prior.day == stamp.day && prior.phase == stamp.phase && prior.fetched == stamp.fetched) { return }
        rows.append(stamp)
        if let data = try? JSONEncoder().encode(Array(rows.suffix(512))) {
            defaults.set(data,forKey:cacheKey)
        }
    }

    // Archived publications from v12-market126, keyed by Git commit, not by today's regime.
    static let archive: [Self] = [
        PhaseStamp(day:1797811200000,known:1797875106000,phase:"bear",fetched:1797875089193), // 9f554e9adbd5
        PhaseStamp(day:1797811200000,known:1797875910000,phase:"bear",fetched:1797875893758), // a29a5f50a6f1
        PhaseStamp(day:1797897600000,known:1797902762000,phase:"bear",fetched:1797902746234), // aa0471071c6f
        PhaseStamp(day:1797897600000,known:1797945980000,phase:"bear",fetched:1797945961265), // 8dab73e165cd
        PhaseStamp(day:1797984000000,known:1797989115000,phase:"bear",fetched:1797989097619), // b836aadcf385
        PhaseStamp(day:1797984000000,known:1798032366000,phase:"bear",fetched:1798032348850), // db1f663e6691
        PhaseStamp(day:1798070400000,known:1798075638000,phase:"bear",fetched:1798075617242), // c14476abb7f1
        PhaseStamp(day:1798070400000,known:1798118716000,phase:"bear",fetched:1798118696440), // a8712532ca55
        PhaseStamp(day:1798156800000,known:1798161927000,phase:"bear",fetched:1798161907492), // 42ce83734f05
        PhaseStamp(day:1798156800000,known:1798205144000,phase:"bear",fetched:1798205129501), // 472b12cfdbe4
        PhaseStamp(day:1798243200000,known:1798248337000,phase:"bear",fetched:1798248306336), // ee9e1720c23d
        PhaseStamp(day:1798243200000,known:1798291516000,phase:"bear",fetched:1798291496795), // 9168abf80092
        PhaseStamp(day:1798329600000,known:1798334743000,phase:"bear",fetched:1798334728572), // bb622b605595
        PhaseStamp(day:1798329600000,known:1798377925000,phase:"bear",fetched:1798377910491), // 9c58a89479e7
        PhaseStamp(day:1798416000000,known:1798421163000,phase:"bear",fetched:1798421146929), // 0b60df97f980
        PhaseStamp(day:1798416000000,known:1798464470000,phase:"bear",fetched:1798464439370), // cf7ab78dd824
        PhaseStamp(day:1798502400000,known:1798508184000,phase:"bear",fetched:1798508158364), // 9459e6d91af7
        PhaseStamp(day:1798502400000,known:1798550744000,phase:"bear",fetched:1798550727662), // 681f620ed537
        PhaseStamp(day:1798588800000,known:1798593922000,phase:"bear",fetched:1798593907130), // 990a857297ab
    ]
}

/// Realized contributions on the same opening capital, never compounded across accounts.
struct PhaseBreakdown {
    struct Cell {
        let count: Int
        let net, drawdown: Double
    }
    private var cells: [String:[String:Cell]] = [:]
    let total, assigned: Int
    func cell(side: String, phase: String) -> Cell? { cells[phase]?[side] }

    init(trades: [Trade], base: Double, stamps: [PhaseStamp]) {
        total = trades.count
        var assignedCount = 0
        let history = stamps.filter(\.valid).sorted { $0.known < $1.known }
        var groups = [String:[String:[Trade]]]()
        for trade in trades {
            let side = trade.side.flatMap { ["LONG","SHORT"].contains($0) ? $0 : nil } ?? "unknown"
            var phase = "unknown"
            if let entry = trade.entryMS, entry <= trade.at,
               let last = history.last(where:{ $0.known < entry }), last.covers(entry),
               !history.contains(where:{ $0.known == last.known && $0.normalized != last.normalized }),
               let label = last.normalized {
                phase = label
                assignedCount += 1
            }
            groups["all",default:[:]][side,default:[]].append(trade)
            groups[phase,default:[:]][side,default:[]].append(trade)
        }
        assigned = assignedCount
        guard base.isFinite, base > 0 else { return }
        for (phase, sides) in groups {
            for (side, subset) in sides {
                let ordered = subset.sorted { $0.at < $1.at }
                var peak = base, loss = 0.0, sum = 0.0
                for (i,t) in ordered.enumerated() {
                    sum += t.net
                    if i+1 < ordered.count && ordered[i+1].at == t.at { continue }
                    let equity = base + sum
                    peak = max(peak,equity)
                    loss = max(loss,(peak-equity)/peak*100)
                }
                let net = sum/base*100
                if net.isFinite && loss.isFinite && peak.isFinite {
                    cells[phase,default:[:]][side] = Cell(count:ordered.count,net:net,drawdown:loss)
                }
            }
        }
    }
}

struct Trade: Decodable {
    var side: String? = nil
    var catchup: Bool? = nil
    let at: Double
    let net: Double
    let fee, funding, slip: Double?
    let uncertain: Bool?
    var entryMS: Double? = nil
}

struct DailyReturn: Codable, Identifiable {
    var flow: Double?
    init(at:Double,value:Double,flow:Double? = nil) {
        self.at = at
        self.value = value
        self.flow = flow
    }
    let at, value: Double
    var id: Double { at }
    var date: Date { Date(timeIntervalSince1970: at / 1000) }
}

struct PaperPosition: Decodable {
    let side: String
    let entry, quantity, stop, target, at: Double
    let unrealized: Double?
    let catchup: Bool
}

enum PaperOperation: String, CaseIterable {
    case observing = "Beobachtet"
    case running = "Läuft"
    case bars = "Kerzen verarbeitet"
    case paused = "Pausiert"
    case stopped = "Gestoppt"
    case gap = "Daten prüfen"
    case unknown = "Unbekannt"
    static func assess(_ flag: String?, age: TimeInterval, failed: Bool) -> Self {
        guard age.isFinite, age >= 0 else { return .gap }
        if flag == "retired" { return .stopped }
        guard !failed, age < 86400, flag != "gap" else { return .gap }
        guard let flag else { return .unknown }
        // Never extend a transient source status from an old cached observation.
        guard age < 3600 else { return .gap }
        switch flag {
        case "observing": return .observing
        case "running": return .running
        case "bars": return .bars
        case "paused": return .paused
        case "stopped": return .stopped
        default: return .unknown
        }
    }
}

struct PaperList {
    let visible, archived: [Account]
    let counts: [PaperOperation:Int]
    init(_ accounts: [Account], now: Date, missing: [String], operation: PaperOperation?) {
        let pairs = accounts.map { ($0, $0.operationAt(now,missing:missing)) }
        counts = pairs.reduce(into: [PaperOperation:Int]()) { total, pair in
            total[pair.1,default:0] += 1
        }
        if let operation {
            visible = pairs.filter { $0.1 == operation }.map { $0.0 }
            archived = []
        } else {
            visible = accounts.filter { $0.group != "Archiv" }
            archived = accounts.filter { $0.group == "Archiv" }
        }
    }
}

struct Account: Identifiable, Decodable {
    var operation: String? = nil
    var scheduleNote: String? = nil
    func recordedSchedule(at now: Date, missing: [String]) -> String? {
        guard id.hasPrefix("cubrik:"), operationAt(now,missing:missing) != .gap else { return nil }
        switch scheduleNote {
        case "paused": return "Demo-Bericht · pausiert"
        case "active": return "Demo-Bericht · aktiv"
        default: return nil
        }
    }
    func operationAt(_ now: Date, missing: [String]) -> PaperOperation {
        let key = id.split(separator:":").first.map(String.init) ?? id
        return .assess(operation, age:now.timeIntervalSince(date), failed:missing.contains(key))
    }
    var withoutBest: Double? = nil
    var position: PaperPosition? = nil
    let id, name, group, unit: String
    let note: String?
    let at: Double
    let net, equity, peak, through: Double?
    let open, closed: Int?
    let trades: [Trade]?
    let daily: [DailyReturn]?
    let costPct: Double?
    let initial, started, reportedCost, maxDD, netPct: Double?
    let cohort, version: String?
    var date: Date { Date(timeIntervalSince1970: at / 1000) }
    var drawdown: Double? {
        guard let equity, let peak, peak > 0 else { return nil }
        return 100 * (1 - equity / peak)
    }
}

struct MarketPulse: Decodable {
    let day, score: Double
    let asof, phase: String
    let count: Int
    let checks: [Bool]
    let values: [Double]
    let dominance, fear: Double?
    var passed: Int { checks.filter { $0 }.count }
    func usable(fetched: Date, now: Date, failed: Bool) -> Bool {
        !failed && Gate.monitoring(fetched,now:now) &&
        Gate.monitoring(Date(timeIntervalSince1970:day/1000),now:fetched) &&
        !stale(fetched:fetched,now:now) && checks.count == 4 && values.count == 4 &&
        values.allSatisfy { $0.isFinite } && (0...100).contains(score) &&
        ["bull","bear","neutral","sideways","range"].contains(phase)
    }
    var recovery: String {
        switch passed {
        case 4: return "Alle vier Erholungskriterien erfüllt"
        case 0: return "Kein Erholungskriterium erfüllt"
        default: return "Erholung uneindeutig · \(passed) von 4 Kriterien erfüllt"
        }
    }
    var title: String {
        switch phase {
        case "bear": return "Bärenmarkt"
        case "bull": return "Bullenmarkt"
        case "neutral", "sideways", "range": return "Seitwärts"
        default: return "Phase unklar"
        }
    }
    func stale(fetched: Date, now: Date) -> Bool {
        now.timeIntervalSince(fetched) >= 30 * 3600 ||
        now.timeIntervalSince1970 - day / 1000 >= 48 * 3600
    }
}

struct ServerExitMonitor: Decodable {
    struct Adaptive: Decodable {
        enum State: String, Decodable { case pending, stable, changed }
        let state: State
        let previous: Phase?
        let weight: Int?
        let entries, settled: Int
        let winScore, base, trial, mixed, reference, drawdown, stress: Double?

        private static let minimumPairs = 10
        private var countedPairs: Int { min(Self.minimumPairs,max(0,entries)) }
        var remainingPairs: Int { Self.minimumPairs - countedPairs }
        var phaseProgress: Double { Double(countedPairs) / Double(Self.minimumPairs) }
        // Only the normal-cost comparison is published per phase. The server
        // remains the sole source of the weight, including the fee stress test.
        var phaseAdvantage: Bool? {
            guard entries > 0, let base, let trial, base.isFinite, trial.isFinite else { return nil }
            return trial > max(base,0)
        }
    }
    var adaptive: Adaptive? = nil
    struct Segment: Decodable {
        let older, recent: Int
        let olderMean, recentMean, recentStress, mean, stress, drawdown: Double?
    }
    struct Sleeve: Decodable {
        enum Reason: String, Decodable { case sample, loss, cost, decline, phase, cap, eligible }
        let reason: Reason
        let weight: Int
        let bull, bear, sideways: Segment
    }
    struct Portfolio: Decodable {
        struct Comparison: Decodable {
            let count: Int
            let net, stress, drawdown, equalNet, equalStress, equalDrawdown: Double
        }
        let version, reserve, skipped, overlaps, commonLossDays: Int
        let through: Double
        let capped: Bool
        let btc, wld: Sleeve
        let comparison: Comparison?
    }
    var portfolio: Portfolio? = nil

    var portfolioUntil: Date {
        guard let p = portfolio else { return decisionUntil }
        let cursor = Date(timeIntervalSince1970:p.through/1000)
        return min(decisionUntil,cursor.addingTimeInterval(Self.dataLifetime))
    }

    // Display the validated server result only. Never assign a local fallback.
    func portfolioCurrent(at now: Date) -> Bool {
        guard decisionStatus(at:now) == .valid, let p = portfolio, p.version == 1,
              p.through <= through, p.through > 0, now < portfolioUntil,
              [0,25,50].contains(p.btc.weight), [0,25,50].contains(p.wld.weight),
              p.reserve == 100 - p.btc.weight - p.wld.weight else { return false }
        let shared = p.overlaps > 0 || p.commonLossDays > 0 || metrics?.budget == .sharedCap
        return p.capped == shared && (!shared || max(p.btc.weight,p.wld.weight) <= 25)
    }

    enum Choice: String, Decodable { case basis, partial, paused }
    enum Phase: String, Decodable { case bear, bull, sideways, unknown }
    enum Reason: String, Decodable {
        case history, coverage, weekly, cost, drawdown, phase, qualified, stale, invalid
    }
    struct Metrics: Decodable {
        enum Quality: String, Decodable { case ok, incomplete }
        enum Budget: String, Decodable { case sharedCap = "shared_cap", hold, unavailable }
        enum Backtest: String, Decodable { case matched, unavailable }
        let quality: Quality
        let budget: Budget
        let backtest: Backtest
        let commonLossDays, simultaneousPairs: Int?
        let gapPP: Double?
    }
    let at, through: Double
    let since: Double?
    let phase: Phase
    let choice: Choice
    let reason: Reason
    let pairs, switched, missed: Int
    let net, control, dd, controlDD, stress, controlStress: Double?
    let metrics: Metrics?
    var date: Date { Date(timeIntervalSince1970:at/1000) }
    private var dataDate: Date { Date(timeIntervalSince1970:through/1000) }
    private static let reportLifetime: TimeInterval = 3*3600
    private static let decisionLifetime: TimeInterval = 2*3600
    private static let dataLifetime: TimeInterval = 3*3600

    var reportUntil: Date { date.addingTimeInterval(Self.reportLifetime) }

    func current(at now: Date) -> Bool {
        Gate.monitoring(date,now:now) && now < reportUntil
    }

    enum DecisionStatus: Equatable {
        case valid, expired, staleData, paused, unknownPhase, incomplete, invalid
    }
    // Exclusive upper bound for displaying the simulated mix as current.
    var decisionUntil: Date {
        min(date.addingTimeInterval(Self.decisionLifetime), dataDate.addingTimeInterval(Self.dataLifetime))
    }
    func decisionStatus(at now: Date) -> DecisionStatus {
        guard Gate.monitoring(date,now:now) else { return .invalid }
        guard now < date.addingTimeInterval(Self.decisionLifetime) else { return .expired }
        guard choice != .paused else { return .paused }
        guard Gate.monitoring(dataDate,now:date) else { return .invalid }
        guard now < decisionUntil else { return .staleData }
        guard phase != .unknown else { return .unknownPhase }
        guard let metrics, metrics.quality == .ok, metrics.budget != .unavailable,
              metrics.commonLossDays != nil, metrics.simultaneousPairs != nil,
              adaptive?.weight != nil else { return .incomplete }
        return .valid
    }
}

struct Report: Decodable {
    var exitMonitor: ServerExitMonitor? = nil
    struct EntryBook: Decodable, Identifiable {
        let id: String
        let start, netPercent, drawdown: Double
        let longs, shorts: Int
        let settlements: [Trade]
        var title: String {
            switch id {
            case "original": return "Basis"
            case "quartile": return "Äußeres Kursviertel"
            case "directional": return "Kerzenrichtung"
            default: return "Unbekannt"
            }
        }
    }
    var entryBooks: [EntryBook]? = nil
    var shortExits: ShortExitStudy? = nil
    var pulse: MarketPulse? = nil
    let at: Double
    let rows: [Account]
    let messages: [String]?
    let alarmCount: Int?
    var date: Date { Date(timeIntervalSince1970: at / 1000) }
}

struct Candle: Identifiable {
    let id: Date
    let open, high, low, close: Double
    var turnoverUSDT: Double? = nil
    static func decode(_ data: Data, from: Date, to: Date, now: Date = Date()) throws -> [Candle] {
        guard Gate.monitoring(from,now:now), Gate.monitoring(to,now:now), to > from,
              let rows = try JSONSerialization.jsonObject(with: data) as? [[Any]],
              rows.count * 3600 == Int(to.timeIntervalSince(from)) else { throw Failure.invalid }
        return try rows.enumerated().map { index, row in
            guard row.count >= 5, let raw = row[0] as? NSNumber else { throw Failure.invalid }
            let date = Date(timeIntervalSince1970: raw.doubleValue / 1000)
            let v = row[1...4].compactMap { Double(String(describing: $0)) }
            guard date == from.addingTimeInterval(Double(index * 3600)), v.count == 4,
                  v.allSatisfy({ $0.isFinite && $0 > 0 }),
                  v[1] >= max(v[0],v[3]), v[2] <= min(v[0],v[3]) else { throw Failure.invalid }
            var candle = Candle(id: date, open: v[0], high: v[1], low: v[2], close: v[3])
            // Binance spot quote volume is field 7. A valid OHLC alone can still drive the chart.
            if row.count >= 8, let closeTime = row[6] as? NSNumber,
               closeTime.doubleValue == date.timeIntervalSince1970*1000 + 3599999,
               let rawVolume = row[7] as? String, let value = Double(rawVolume),
               value.isFinite, value >= 0 {
                candle.turnoverUSDT = value
            }
            return candle
        }
    }
}

// Create each context on the calling thread. Only bundled code is evaluated.
enum Catalog {
    static func call<T: Decodable>(_ name: String, _ arguments: [String]) throws -> T {
        guard let url = Bundle.main.url(forResource: "Catalog", withExtension: "js"),
              let js = JSContext() else { throw Failure.invalid }
        js.evaluateScript(try String(contentsOf: url, encoding: .utf8))
        guard js.exception == nil, let fn = js.objectForKeyedSubscript(name),
              let value = fn.call(withArguments: arguments), js.exception == nil,
              let text = value.toString() else { throw Failure.invalid }
        return try JSONDecoder().decode(T.self, from: Data(text.utf8))
    }
    static func report(_ key: String, _ data: Data) throws -> Report {
        guard let body = String(data: data, encoding: .utf8) else { throw Failure.invalid }
        let r: Report = try call("decodeReport", [key, body])
        guard (key != "research" || Gate.permits(r.date)), Gate.monitoring(r.date), r.rows.allSatisfy({ Gate.monitoring($0.date) }) else { throw Failure.invalid }
        return r
    }
}

final class RedirectBlock: NSObject, URLSessionTaskDelegate, @unchecked Sendable {
    func urlSession(_ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil)
    }
}

enum Reader {
    static let gateway = "p01--achi-meridian--ttvk44grdlp7.code.run"
    static let session: URLSession = {
        let c = URLSessionConfiguration.ephemeral
        c.urlCache = nil
        c.httpCookieStorage = nil
        c.urlCredentialStorage = nil
        c.timeoutIntervalForResource = 22
        c.httpMaximumConnectionsPerHost = 4
        return URLSession(configuration: c, delegate: RedirectBlock(), delegateQueue: nil)
    }()
    static let krakenUSD = "https://api.kraken.com/0/public/Trades?pair=USDTUSD&count=1"
    static let krakenEUR = "https://api.kraken.com/0/public/Trades?pair=USDTEUR&count=1"
    static let krakenDirect = "https://api.kraken.com/0/public/Trades?pair=EURUSD&count=1"
    static let pionexURL = "https://\(gateway)/api/private/pionex-history?range=1w"
    static let usdQuote = "https://api.exchange.coinbase.com/products/USDT-USD/ticker"
    static let eurQuote = "https://api.exchange.coinbase.com/products/USDT-EUR/ticker"
    static let ledgerQuotes = "https://data-api.binance.vision/api/v3/ticker/price"
    static let mapQuotes = "https://data-api.binance.vision/api/v3/ticker/24hr?type=MINI"
    private static let monitoringPaths: Set<String> = {
        let paths: [String:String] = (try? Catalog.call("endpoints",["1798761600000"])) ?? [:]
        return Set(paths.values)
    }()
    static func allows(_ path:String, authenticated:Bool, now:Date) -> Bool {
        if authenticated {
            return Gate.allows(.privateDepot,for:.operations,now:now) &&
                [dashboardURL,historyURL,monthURL,pionexURL].contains(path)
        }
        if path == HomeBitcoin.url { return Gate.monitoring(now,now:now) && Gate.allows(.monitoring,for:.operations,now:now) }
        if path.hasPrefix(FlowCheck.base) { return FlowCheck.allows(path,now:now) }
        if path.hasPrefix("https://data-api.binance.vision/api/v3/ticker/24hr") {
            return path == mapQuotes && !Gate.depotOnly(at:now) && Gate.allows(.monitoring,for:.operations,now:now)
        }
        if [usdQuote,eurQuote,ledgerQuotes,krakenUSD,krakenEUR,krakenDirect].contains(path) {
            return Gate.allows(.valuation,for:.operations,now:now)
        }
        if path.hasPrefix("https://api.kraken.com/") || path == pionexURL { return false }
        if now < Gate.cutoff { return Gate.allows(.report,for:.research,now:now) }
        guard Gate.allows(.monitoring,for:.operations,now:now), !Gate.depotOnly(at:now) else { return false }
        if monitoringPaths.contains(path) { return true }
        // Only the three exact, closed hourly chart queries constructed below.
        guard let q = URLComponents(string:path)?.queryItems, q.count == 5,
              let a = q[3].value.flatMap({ Int64($0) }), let b = q[4].value.flatMap({ Int64($0) }),
              a >= 1577836800000, b > a, Double(b) < now.timeIntervalSince1970*1000,
              b-a == 168*3600000-1, a % 3600000 == 0 else { return false }
        return SpotLink.coins.contains { symbol in
            path == "https://api.binance.com/api/v3/klines?interval=1h&limit=168&symbol=\(symbol)USDT&startTime=\(a)&endTime=\(b)"
        }
    }
    static func read(_ path: String, password: String? = nil, verification: Bool = false) async throws -> Data {
        guard let url = URL(string: path), url.scheme == "https",
              [gateway,"api.kraken.com","raw.githubusercontent.com","api.binance.com","api.exchange.coinbase.com","data-api.binance.vision"].contains(url.host ?? ""),
              url.user == nil, url.password == nil else { throw Failure.locked }
        var req = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 14)
        req.httpMethod = "GET"
        if let password {
            guard allows(path,authenticated:true,now:Date()), (!verification || path == historyURL),
                  !password.isEmpty, password.count <= 4096,
                  !password.contains("://"), password.rangeOfCharacter(from: .controlCharacters) == nil else { throw Failure.denied }
            req.setValue("Bearer " + password, forHTTPHeaderField: "Authorization")
            let chart = !verification && (path == historyURL || path == monthURL)
            req.setValue(chart ? "application/vnd.meridian.wealth-v1+json" : accept(verification:verification), forHTTPHeaderField: "Accept")
        }
        guard allows(path,authenticated:password != nil,now:Date()) else { throw Failure.locked }
        let (data, response) = try await session.data(for: req)
        guard let http = response as? HTTPURLResponse else { throw Failure.invalid }
        if [401,403].contains(http.statusCode) { throw Failure.denied }
        guard http.statusCode == 200, allows(path,authenticated:password != nil,now:Date()),
              data.count <= (password == nil ? 8_388_608 : (path == dashboardURL ? 2_097_152 : 3_145_728)) else { throw Failure.invalid }
        return data
    }
    static func publicRadar(_ url:String) async throws -> Data {
        guard url == mapQuotes || FlowCheck.allows(url,now:Date()) else { throw Failure.locked }
        do { return try await read(url) }
        catch {
            guard FlowCheck.retry(error) else { throw error }
            try await Task.sleep(nanoseconds:2_000_000_000)
            try Task.checkCancellation()
            return try await read(url)
        }
    }
    static func accept(verification: Bool) -> String {
        verification ? "application/vnd.meridian.access+json" : "application/json"
    }
    static func verify(_ value: String) async throws {
        let data = try await read(historyURL,password:value,verification:true)
        struct Access: Decodable { let verified: Bool }
        guard try JSONDecoder().decode(Access.self,from:data).verified else { throw Failure.invalid }
    }
    static func load(_ key: String, _ path: String) async throws -> Report {
        guard !Gate.depotOnly(at:Date()) else { throw Failure.locked }
        let data = try await read(path)
        guard !Gate.depotOnly(at:Date()) else { throw Failure.locked }
        try Task.checkCancellation()
        return try Catalog.report(key, data)
    }
    static func candles(_ symbol: String, end: Date) async throws -> [Candle] {
        let start = end.addingTimeInterval(-168 * 3600)
        guard !Gate.depotOnly(at:Date()), Gate.monitoring(end), SpotLink.coins.contains(symbol) else { throw Failure.invalid }
        let data = try await read("https://api.binance.com/api/v3/klines?interval=1h&limit=168&symbol=\(symbol)USDT&startTime=\(Int(start.timeIntervalSince1970)*1000)&endTime=\(Int(end.timeIntervalSince1970)*1000-1)")
        return try Candle.decode(data, from: start, to: end)
    }
}

extension Report {
    var alarms: [String] { Array((messages ?? []).prefix(max(0, alarmCount ?? 0))) }
    var notes: [String] { Array((messages ?? []).dropFirst(max(0, alarmCount ?? 0))) }
    func olderThanDay(at now: Date) -> Bool { now.timeIntervalSince(date) >= 86400 }
}

extension Report {
    func warnings(for accountID: String) -> [String] {
        let prefix: String
        switch accountID {
        case "cubrik:mt-multi-asset": prefix = "MT"
        case "cubrik:d2-donchian": prefix = "D2"
        default: return []
        }
        return (messages ?? []).filter { message in
            var text = message.trimmingCharacters(in: .whitespacesAndNewlines)
            if text.hasPrefix("Ledger:") {
                text = String(text.dropFirst(7)).trimmingCharacters(in: .whitespacesAndNewlines)
            }
            return text.hasPrefix(prefix + ":") || text.hasPrefix(prefix + " ")
        }
    }
}

struct BalancePoint: Identifiable {
    let id: Int
    let time: Date
    let balance: Double
}

extension Account {
    var balances: [BalancePoint] {
        guard let initial, let started, let trades else { return [] }
        var balance = initial
        var points = [BalancePoint(id: 0, time: Date(timeIntervalSince1970: started / 1000), balance: balance)]
        for trade in trades.sorted(by: { $0.at < $1.at }) {
            balance += trade.net
            points.append(BalancePoint(id: points.count, time: Date(timeIntervalSince1970: trade.at / 1000), balance: balance))
        }
        return points
    }
    var closedFees: Double? {
        guard let trades, !trades.isEmpty, trades.allSatisfy({ $0.fee != nil }) else { return nil }
        return trades.compactMap(\.fee).reduce(0,+)
    }
    var closedDrawdown: Double? {
        guard let initial, initial > 0, balances.count > 1 else { return nil }
        var high = initial
        var worst = 0.0
        for p in balances {
            high = max(high, p.balance)
            worst = max(worst, 100 * (high - p.balance) / high)
        }
        return worst
    }
}

struct Comparison: Identifiable {
    let id: String
    let rows: [Account]
    static func matched(_ report: Report?, now: Date = Date()) -> [Comparison] {
        guard let report, !report.olderThanDay(at: now) else { return [] }
        var groups = [String:[Account]]()
        for row in report.rows {
            guard let key = row.cohort, row.netPct != nil, row.group == "V12",
                  now.timeIntervalSince(row.date) < 86400, row.date <= now else { continue }
            groups[key, default: []].append(row)
        }
        return groups.compactMap { key, items -> Comparison? in
            guard items.count > 1 else { return nil }
            let sorted = items.sorted {
                if $0.netPct == $1.netPct { return $0.id < $1.id }
                return ($0.netPct ?? 0) > ($1.netPct ?? 0)
            }
            return Comparison(id: key, rows: sorted)
        }.sorted { $0.id < $1.id }
    }
}

enum ReportingPeriod: String, CaseIterable {
    case day = "Tag", week = "Woche", month = "Monat", all = "Gesamt"
    func start(for end: Date) -> Date {
        var calendar = Calendar(identifier: .iso8601)
        calendar.timeZone = TimeZone(identifier: "Europe/Vienna")!
        switch self {
        case .day: return calendar.startOfDay(for: end)
        case .week: return calendar.dateInterval(of: .weekOfYear, for: end)!.start
        case .month: return calendar.dateInterval(of: .month, for: end)!.start
        case .all: return .distantPast
        }
    }
}

struct ClosedPeriod {
    let start, end: Date
    let partial: Bool
    let trades: [Trade]
    let points: [BalancePoint]
    var wins: Int { trades.filter { $0.net > 0 }.count }
    var winRate: Double? { trades.isEmpty ? nil : 100 * Double(wins) / Double(trades.count) }
    func selected(_ date: Date?) -> BalancePoint? {
        guard let date else { return nil }
        return points.last { $0.time <= date } ?? points.first
    }
    var net: Double { trades.reduce(0) { $0 + $1.net } }
    var percent: Double? {
        guard let base = points.first?.balance, base > 0 else { return nil }
        return 100 * net / base
    }
    func sum(_ field: KeyPath<Trade, Double?>) -> Double? {
        let values = trades.compactMap { $0[keyPath: field] }
        return values.count == trades.count ? values.reduce(0, +) : nil
    }
    var drawdown: Double? {
        guard var peak = points.first?.balance, peak > 0 else { return nil }
        var dd = 0.0
        for p in points {
            peak = max(peak, p.balance)
            dd = max(dd, 100 * (peak - p.balance) / peak)
        }
        return dd
    }
    init?(_ account: Account, period: ReportingPeriod) {
        guard let initial = account.initial, let started = account.started,
              let through = account.through, let records = account.trades,
              account.closed == nil || account.closed == records.count,
              through >= started, through <= account.at, Gate.monitoring(account.date) else { return nil }
        let until = Date(timeIntervalSince1970: through/1000)
        let requested = period.start(for: until)
        let since = Date(timeIntervalSince1970: started/1000)
        let lower = max(since, requested)
        var balance = initial
        var rows = [Trade]()
        var values = [BalancePoint]()
        for t in records.sorted(by: { $0.at < $1.at }) {
            guard t.at >= started, t.at <= through else { return nil }
            let time = Date(timeIntervalSince1970: t.at/1000)
            if time >= lower {
                if values.isEmpty { values.append(BalancePoint(id: 0, time: lower, balance: balance)) }
                rows.append(t)
                values.append(BalancePoint(id: values.count, time: time, balance: balance + t.net))
            }
            balance += t.net
        }
        if values.isEmpty { values.append(BalancePoint(id: 0, time: lower, balance: balance)) }
        if values.last?.time != until { values.append(BalancePoint(id: values.count, time: until, balance: balance)) }
        start = lower
        end = until
        partial = period != .all && since > requested
        trades = rows
        points = values
    }
}

// Candidate for a future notification provider. No registration or delivery.
struct WatchNotice {
    let title = "Meridian Achi"
    let body = "Neue Warnung im Wächterbericht. Details in der App öffnen."
    init?(previous: Report?, current: Report, now: Date) {
        guard let previous, let count = current.alarmCount, count > 0,
              previous.alarmCount != nil, current.at > previous.at,
              Gate.monitoring(current.date, now: now),
              !current.olderThanDay(at: now),
              !Set(current.alarms).subtracting(previous.alarms).isEmpty else { return nil }
    }
}

struct Depot: Decodable {
    var stopProbe: StopProbe? = nil
    var verifiedStops: [ConfirmedStop]? = nil
    func activeStops(_ now:Date, failed:Bool) -> [ConfirmedStop] {
        guard !failed, stopProbe == nil else { return [] }
        let rows = verifiedStops ?? []
        let counts = Dictionary(grouping:rows,by:\.id)
        return rows.filter { $0.current(now) && counts[$0.id]?.count == 1 }
    }
    struct Venue: Decodable, Identifiable {
        let name: String
        let at, until, usd: Double?
        var id: String { name }
        func value(_ now: Date) -> Double? {
            guard let at, Gate.depotDate(Date(timeIntervalSince1970:at/1000),now:now), let until, now.timeIntervalSince1970 * 1000 < until else { return nil }
            return usd
        }
    }
    struct Holding: Decodable {
        let symbol, quantity: String
        let usd: Double?
    }
    struct Risk: Decodable {
        struct Alert: Decodable {
            let symbol, side: String
            let distance: Double
            let kind: String
            let mark, boundary: Double
            var entry: Double? = nil
            var boundStop: Bool? = nil
        }
        struct LiteGap: Decodable {
            let total, checked: Int
            let reason: String?
            let listsUntil: Double?
            func explanation(_ now: Date) -> String {
                switch reason {
                case "LITE_SYMBOL":
                    if let listsUntil, now.timeIntervalSince1970 * 1000 < listsUntil {
                        return "Kontrakt unbestätigt. Beim Abgleich fehlten die Bot-Liste und die Positionsliste im Kontodetail."
                    }
                    return "Kontrakt nicht bestätigt."
                case "LITE_ID": return "Zuordnung nicht eindeutig."
                case "LITE_SIDE": return "Handelsrichtung nicht bestätigt."
                case "LITE_BOUND": return "Liquidationspreis fehlt oder ist widersprüchlich."
                case "LITE_MARK": return "Kein bestätigter aktueller Markpreis."
                default: return "Risikodaten unvollständig."
                }
            }
        }
        var openCount: Int? = nil
        var liteGap: LiteGap? = nil
        var onlyLiteMissing: Bool? = nil
        var local: Bool? = nil
        let checked: Double
        let count: Int?
        let full: Bool
        let alerts: [Alert]
    }
    var usdSource: String? = nil
    var fxSource: String? = nil
    var pionexSource: String? = nil
    var syncNote: String? = nil
    var syncAt: Double? = nil
    var attemptAt: Double? = nil
    var healthCode: String? = nil
    var monitorAt: Double? = nil
    var monitorNote: String? = nil
    var openWarnings: Int? = nil
    func subtotal(_ now: Date) -> Double? {
        let values = accounts.compactMap { $0.value(now) }
        guard !values.isEmpty, values.count < 3 else { return nil }
        return values.reduce(0,+)
    }
    let accounts: [Venue]
    let history: [DailyReturn]
    let holdings: [Holding]
    let pricedAt, fx, fxUntil: Double?
    struct Margin: Decodable {
        struct Row: Decodable, Equatable {
            let id, token, category: String
            let value: Double
        }
        let observed: Double
        let rows: [Row]
    }
    struct Futures: Decodable {
        let observed: Double
        let reported: Int
        let rows: [Risk.Alert]
    }
    var futures: Futures? = nil
    func currentFutures(_ now: Date) -> Futures? {
        guard let futures, futures.reported >= futures.rows.count, futures.reported <= 500,
              Gate.depotDate(Date(timeIntervalSince1970:futures.observed/1000),now:now),
              now.timeIntervalSince1970*1000 - futures.observed < 900000 else { return nil }
        return futures
    }
    var margin: Margin? = nil
    let risk: Risk?
    let pionexHistory: [DailyReturn]
    func onlyLiteGap(_ center:RiskCenter, now:Date, failed:Bool) -> Bool {
        guard !failed,openWarnings == 0,let risk = currentRisk(now),risk.checked == center.checked,
              currentFutures(now)?.rows.contains(where:{ $0.distance < 10 }) != true else { return false }
        return center.isLiteInfo(risk,now:now)
    }
    func currentRisk(_ now: Date) -> Risk? {
        guard let risk, Gate.depotDate(Date(timeIntervalSince1970:risk.checked/1000),now:now), now.timeIntervalSince1970*1000 - risk.checked < (risk.local == true ? 900000 : 1800000) else { return nil }
        return risk
    }
    func total(_ now: Date) -> Double? {
        let values = accounts.compactMap { $0.value(now) }
        guard values.count == 3 else { return nil }
        return values.reduce(0,+)
    }
    func rate(_ now: Date, euro: Bool) -> Double? {
        guard euro else { return 1 }
        guard let fxUntil, now.timeIntervalSince1970*1000 < fxUntil else { return nil }
        return fx
    }
}

extension Reader {
    static var historyURL: String { "https://\(gateway)/api/private/portfolio-history?range=1w" }
    static var monthURL: String { "https://\(gateway)/api/private/portfolio-history?range=1m" }
    static var dashboardURL: String { "https://\(gateway)/api/private/dashboard" }
    static func optionalText(_ url: String, secret: String? = nil) async -> String {
        guard let data = try? await read(url, password: secret) else { return "" }
        return String(data: data, encoding: .utf8) ?? ""
    }
    static func depot(_ password: String, month: String) async throws -> Depot {
        let stamp = String(Int(Date().timeIntervalSince1970 * 1000))
        async let usd = optionalText(usdQuote)
        async let eur = optionalText(eurQuote)
        async let prices = optionalText(ledgerQuotes)
        async let kUSD = optionalText(krakenUSD)
        async let kEUR = optionalText(krakenEUR)
        async let direct = optionalText(krakenDirect)
        async let venue = optionalText(pionexURL,secret:password)
        let data = try await read(dashboardURL, password: password)
        guard let body = String(data: data, encoding: .utf8) else { throw Failure.invalid }
        let archive: String
        do {
            archive = String(decoding:try await read(historyURL,password:password),as:UTF8.self)
        } catch Failure.denied { throw Failure.denied }
        catch { archive = "" }
        let arguments = await [body, archive, prices, usd, eur, stamp, month, kUSD, kEUR, direct, venue]
        try Task.checkCancellation()
        return try Catalog.call("depotProjection", arguments)
    }
}


// An owner annotation is not exchange evidence. Never feed this into RiskCenter.
struct StopProbe: Decodable {
    let status: String
    let at: Double
    func message(_ now: Date) -> String? {
        let age = now.timeIntervalSince1970*1000 - at
        guard age >= 0, age < 300000 else { return nil }
        switch status {
        case "TRIGGERS_WITHOUT_POSITION": return "Pionex meldet Trigger, aber keine zugehörige Position. Der SL ist nicht zuordenbar."
        case "NO_ACTIVE_TRIGGERS": return "Die API meldet keine aktiven Positionstrigger. Futures Lite bitte direkt prüfen."
        case "STALE", "NO_FRESH_POSITION_TIME": return "Der Zeitstempel der Position oder des Triggers ist nicht aktuell."
        case "INCOMPLETE": return "Die Triggerliste ist unvollständig oder mehrdeutig."
        case "NO_MATCH": return "Kein Vollausstieg lässt sich eindeutig zuordnen."
        case "UNAVAILABLE": return "Die Triggerabfrage ist derzeit nicht verfügbar."
        default: return nil
        }
    }
}

enum StopInput {
    static func price(_ raw: String) -> Double? {
        let text = raw.trimmingCharacters(in:.whitespacesAndNewlines)
        guard text.range(of:#"^[0-9]{1,12}([.,][0-9]{1,12})?$"#,options:.regularExpression) != nil,
              let value = Double(text.replacingOccurrences(of:",",with:".")),
              value.isFinite, value > 0, value < 1e12 else { return nil }
        return value
    }
    static func display(_ value: Double) -> String {
        value.formatted(.number.locale(Locale(identifier:"de_AT")).grouping(.never).precision(.fractionLength(0...12)))
    }
    // A possible price only. Ignore unrelated numbers, percent returns and TP/SL pairs.
    static func suggestion(_ lines: [String]) -> String? {
        let label = #"(?i)^\s*(?:SL|Stop[\s-]*Loss)(?:\s*[- ]?\s*(?:Preis|Price|Trigger))?\s*[:：]?\s*"#
        let amount = #"^([0-9]+(?:[.,][0-9]+)?)\s*(?:USDT|USD)?$"#
        var labels = 0, prices = [String]()
        for (i,line) in lines.enumerated() {
            guard let match = line.range(of:label,options:.regularExpression) else { continue }
            labels += 1
            var tail = String(line[match.upperBound...]).trimmingCharacters(in:.whitespacesAndNewlines)
            if tail.isEmpty && i+1 < lines.count { tail = lines[i+1].trimmingCharacters(in:.whitespacesAndNewlines) }
            guard tail.range(of:amount,options:.regularExpression) != nil else { continue }
            let value = String(tail.prefix { $0.isNumber || $0 == "," || $0 == "." })
            guard price(value) != nil else { continue }
            prices.append(value)
        }
        return labels == 1 && prices.count == 1 ? prices.first : nil
    }
}

struct StopMemo: Codable, Equatable {
    let market: String
    let short: Bool
    let entry: Double?
    let stop: Double
    let liquidation: Double?
    let at: Date
    let order: String?
    var edge: Double? { entry.map { short ? $0-stop : stop-$0 } }
    var buffer: Double? { liquidation.map { short ? $0-stop : stop-$0 } }
    static func note(market:String, side:String, price:String, entry:String, liquidation:String, at:Date, order:String?) -> Self? {
        let symbol = market.trimmingCharacters(in:.whitespacesAndNewlines).uppercased()
        guard symbol.range(of:#"^[A-Z0-9][A-Z0-9_/-]{0,27}$"#,options:.regularExpression) != nil,
              ["LONG","SHORT"].contains(side), let sl = StopInput.price(price) else { return nil }
        let open = StopInput.price(entry), liq = StopInput.price(liquidation)
        guard (entry.isEmpty || open != nil), (liquidation.isEmpty || liq != nil) else { return nil }
        let short = side == "SHORT"
        if let liq {
            guard short ? liq > max(open ?? sl,sl) : liq < min(open ?? sl,sl) else { return nil }
        }
        return Self(market:symbol,short:short,entry:open,stop:sl,liquidation:liq,at:at,order:order)
    }
    static func parse(_ line:String, at:Date, order:String?) -> StopMemo? {
        let v = line.uppercased().split(whereSeparator:{ $0.isWhitespace }).map(String.init)
        guard v.count == 5, !v[0].isEmpty, v[0].count <= 28,
              v[0].utf8.allSatisfy({ (65...90).contains($0) || (48...57).contains($0) || $0 == 45 || $0 == 95 }),
              v[1] == "SHORT" || v[1] == "LONG" else { return nil }
        let prices = v.dropFirst(2).compactMap { part -> Double? in
            guard part.utf8.allSatisfy({ (48...57).contains($0) || $0 == 46 || $0 == 44 }),
                  let n = Double(part.replacingOccurrences(of:",",with:".")), n.isFinite, n > 0, n < 1e12 else { return nil }
            return n
        }
        guard prices.count == 3 else { return nil }
        let m = StopMemo(market:v[0],short:v[1]=="SHORT",entry:prices[0],stop:prices[1],liquidation:prices[2],at:at,order:order)
        guard let edge = m.edge, let buffer = m.buffer, edge > 0, buffer > edge else { return nil }
        return m
    }
    func current(_ now:Date) -> Bool { now >= at && now.timeIntervalSince(at) < 86400 }
    static func singleID(_ snapshot:Depot.Margin?, now:Date) -> String? {
        guard let snapshot, snapshot.rows.count == 1, let row = snapshot.rows.first, !row.id.isEmpty,
              snapshot.observed <= now.timeIntervalSince1970*1000,
              now.timeIntervalSince1970*1000-snapshot.observed < 900000 else { return nil }
        return row.id
    }
    func matches(_ snapshot:Depot.Margin?, now:Date) -> Bool {
        guard let order, current(now) else { return false }
        return Self.singleID(snapshot,now:now) == order
    }
}

struct VenueSeries: Codable {
    var stopMemo: StopMemo? = nil
    mutating func prune(now:Date) {
        if stopMemo?.current(now) == false { stopMemo = nil }
        for name in Array(data.keys) {
            data[name] = data[name]?.filter {
                Gate.depotDate($0.date,now:now) && now.timeIntervalSince($0.date) <= 30*86400 && $0.value.isFinite && $0.value >= 0
            }
        }
    }
    func combined(_ name:String, archive:[DailyReturn]) -> [DailyReturn] {
        let local = points(name)
        guard !archive.isEmpty else { return local }
        var values = Dictionary(uniqueKeysWithValues:local.map { ($0.at,$0) })
        for item in archive { values[item.at] = item }
        return values.values.sorted { $0.at < $1.at }
    }
    // Each portfolio point is one complete valuation. Never join asynchronous
    // venue series or infer cash flows from balance changes.
    static let portfolioKey = "complete-portfolio-v1"
    func portfolio(_ archive: [DailyReturn], now: Date) -> [DailyReturn] {
        let local = points(Self.portfolioKey)
        let valid = archive.filter { Gate.depotDate($0.date,now:now) && $0.value.isFinite && $0.value >= 0 }
        // Prefer authoritative samples in the same minute, including transfer data.
        var byMinute = [Int:DailyReturn]()
        for point in local + valid where Gate.depotDate(point.date,now:now) && now.timeIntervalSince(point.date) <= 30*86400 {
            byMinute[Int(point.at / 60000)] = point
        }
        return byMinute.values.sorted { $0.at < $1.at }
    }
    private var data: [String:[DailyReturn]] = [:]
    mutating func record(_ depot: Depot, now: Date) {
        prune(now:now)
        if let id = stopMemo?.order, let snapshot = depot.margin, !snapshot.rows.contains(where:{ $0.id == id }) { stopMemo = nil }
        if depot.accounts.count == 3, Set(depot.accounts.map(\.name)) == Set(["Pionex","Ledger","OKX"]),
           depot.accounts.allSatisfy({ ($0.value(now) ?? -1) >= 0 }),
           let total = depot.total(now), total.isFinite,
           let stamp = depot.pricedAt, Gate.depotDate(Date(timeIntervalSince1970:stamp/1000),now:now),
           now.timeIntervalSince1970*1000 - stamp < 180000 {
            var values = data[Self.portfolioKey] ?? []
            if stamp > (values.last?.at ?? 0) {
                if let last = values.last, Int(last.at/60000) == Int(stamp/60000) { values.removeLast() }
                values.append(DailyReturn(at:stamp,value:total))
                data[Self.portfolioKey] = Array(values.suffix(43200))
            }
        }
        for row in depot.accounts {
            guard let usd = row.value(now), usd.isFinite, usd >= 0,
                  let at = row.name == "Ledger" ? depot.pricedAt : row.at,
                  Gate.depotDate(Date(timeIntervalSince1970:at/1000),now:now) else { continue }
            var list = data[row.name] ?? []
            if let last = list.last, at <= last.at { continue }
            list.append(DailyReturn(at:at,value:usd))
            data[row.name] = Array(list.suffix(24000))
        }
    }
    func points(_ name: String) -> [DailyReturn] { data[name] ?? [] }
    static func nearest(_ date: Date?, in points: [DailyReturn]) -> DailyReturn? {
        guard let date else { return nil }
        return points.min { abs($0.date.timeIntervalSince(date)) < abs($1.date.timeIntervalSince(date)) }
    }
}

enum RiskLight: String, Codable {
    case red, amber, green
    init(_ risk: Depot.Risk?) {
        guard let risk else { self = .amber; return }
        if !risk.alerts.isEmpty { self = .red }
        else if risk.full && (risk.count ?? 0) > 0 { self = .green }
        else { self = .amber }
    }
    var title: String {
        switch self {
        case .red: return "Abstand unter 10 %"
        case .amber: return "Prüfung offen"
        case .green: return "Kein Alarm gemeldet"
        }
    }
}

/// Calendar windows are operational depot views, independent of research cutoffs.
struct DepotWindow {
    static var calendar: Calendar {
        var c = Calendar(identifier:.gregorian)
        c.timeZone = TimeZone(identifier:"Europe/Vienna")!
        return c
    }
    let lower, upper: Date
    let now: Date
    init(now: Date, hours: Int, from: Date, through: Date) {
        self.now = now
        let cal = Self.calendar
        let floor = now.addingTimeInterval(-30 * 86400)
        if hours == -1 {
            let start = min(from,through), end = max(from,through)
            lower = max(floor,cal.startOfDay(for:start))
            upper = min(now,cal.date(byAdding:.day,value:1,to:cal.startOfDay(for:end))!.addingTimeInterval(-0.001))
        } else {
            lower = hours == 0 ? cal.startOfDay(for:now) : now.addingTimeInterval(-Double(min(720,max(1,hours)))*3600)
            upper = now
        }
    }
    func samples(_ history:[DailyReturn]) -> [DailyReturn] {
        history.filter { $0.date >= lower && $0.date <= upper && Gate.depotDate($0.date,now:now) && $0.value.isFinite && $0.value >= 0 }
    }
    func partial(_ first:Date,_ last:Date) -> Bool {
        first.timeIntervalSince(lower) > 1800 || upper.timeIntervalSince(last) > 1800
    }
}

/// Use only the server's own verified observations for flow adjustment.
/// Never treat local iPhone samples as deposits or as proof of zero transfers.
struct DepotPerformance {
    let first, last: Date
    let flow: FlowResult
    init?(_ archive:[DailyReturn], window:DepotWindow) {
        let points = window.samples(archive)
        guard let start = points.first, let end = points.last,
              !HistorySegments(points).hasBreak, let result = FlowResult(points) else { return nil }
        first = start.date
        last = end.date
        flow = result
    }
}

struct ConfirmedStop: Decodable, Identifiable {
    let symbol, side, basis: String
    let stop, entry, observed: Double
    var id: String { symbol + "|" + side }
    func current(_ now:Date) -> Bool {
        let elapsed = now.timeIntervalSince1970*1000 - observed
        return elapsed >= 0 && elapsed < 300000 && stop.isFinite && entry.isFinite &&
               stop > 0 && entry > 0 && ["LONG","SHORT"].contains(side) &&
               ["MARKPRICE","LASTPRICE"].contains(basis)
    }
    var profitSide: Bool { side == "SHORT" ? stop < entry : stop > entry }
}

struct FlowResult {
    let net, change: Double
    let percent: Double?
    init?(_ samples: [DailyReturn]) {
        guard let first = samples.first, let last = samples.last, last.at > first.at,
              let initial = first.flow, let final = last.flow else { return nil }
        var previous = first
        var capital = first.value
        for item in samples.dropFirst() {
            guard item.at > previous.at, let flow = item.flow, let before = previous.flow else { return nil }
            // Modified Dietz estimate using the first observation of each net flow.
            capital += (flow-before) * ((last.at-item.at)/(last.at-first.at))
            previous = item
        }
        net = final-initial
        change = last.value-first.value-net
        guard net.isFinite, change.isFinite, capital.isFinite else { return nil }
        let result = capital > 0 ? 100*change/capital : Double.nan
        percent = result.isFinite ? result : nil
    }
}

// Read-only diagnostics. Never sum accounts across strategies or currencies.
struct PaperSnapshot: Identifiable {
    let source: String
    let account: Account
    let journal: ClosedPeriod?
    let today: ClosedPeriod?
    let flags: [String]
    var id: String { source + "/" + account.id }
    var hasCost: Bool {
        account.reportedCost != nil || account.costPct != nil ||
        (journal?.trades.isEmpty == false && journal?.sum(\.fee) != nil)
    }
    static func collect(_ reports: [String:Report], missing: [String], now: Date) -> [Self] {
        guard !Gate.depotOnly(at:now) else { return [] }
        let start = ReportingPeriod.day.start(for:now)
        var list = [Self]()
        for (key,report) in reports where key != "research" && Gate.monitoring(report.date,now:now) {
            for a in report.rows where ["Paper","V12","Server","Forward"].contains(a.group)
                && Gate.monitoring(a.date,now:report.date) {
                let ledger = ClosedPeriod(a,period:.all)
                let day = ClosedPeriod(a,period:.day)
                let current = day.flatMap { $0.end >= start ? $0 : nil }
                var warnings = [String]()
                if missing.contains(key) { warnings.append("Letzter Abruf fehlgeschlagen") }
                if now.timeIntervalSince(ledger?.end ?? a.date) >= 86400 { warnings.append("Stand mindestens 24 h alt") }
                if a.net == nil { warnings.append("Ergebnis fehlt") }
                if a.trades != nil && ledger == nil { warnings.append("Journal widersprüchlich") }
                if let ledger, !ledger.trades.isEmpty {
                    if ledger.trades.contains(where:{ $0.uncertain == true || $0.funding == nil }) {
                        warnings.append("Funding ungeprüft")
                    }
                    if ledger.sum(\.fee) == nil { warnings.append("Gebühren unvollständig") }
                    if key == "wld-breakout-forward" && ledger.sum(\.slip) == nil { warnings.append("Slippage unvollständig") }
                } else if a.reportedCost == nil && a.costPct == nil {
                    warnings.append("Kosten offen")
                }
                if let current, current.net < 0 { warnings.append("Tagesverlust") }
                list.append(Self(source:key,account:a,journal:ledger,today:current,flags:warnings))
            }
        }
        return list.sorted { $0.id < $1.id }
    }
}

// Fixed ECO200 summaries, 2026-12-28. Static and paired observations are distinct.
struct DepthReference: Identifiable {
    let id, covered, expected, low, median, high: Int
    let immediate, doubledFee, fees, spread, depth, funding: Double
    var pairedMean: Double { (fees + spread + depth + funding) / Double(covered) }
    static func rows(at now: Date) -> [Self] {
        guard !Gate.depotOnly(at:now) else { return [] }
        return [
            Self(id:120,covered:5,expected:6,low:3,median:6,high:8,immediate:2.171774010,
                 doubledFee:3.570048020,fees:7.039416230,spread:0.75865,depth:2.96140,funding:0.099387100),
            Self(id:240,covered:4,expected:5,low:2,median:5,high:8,immediate:2.031464665,
                 doubledFee:3.429379330,fees:5.648057030,spread:0.43270,depth:1.97290,funding:0.103450440)
        ]
    }
}

// Scenario amounts are independent of account balances. No trading interface.
struct SharedBudget {
    enum Scenario: String, CaseIterable {
        case peak = "V12-Spitze", manual = "Eigene Werte"
    }
    static func amount(_ raw: String) -> Double? {
        let text = raw.trimmingCharacters(in:.whitespaces)
        guard text.range(of:"^[0-9]{1,10}([.,][0-9]{1,2})?$",options:.regularExpression) != nil
        else { return nil }
        return Double(text.replacingOccurrences(of:",",with:"."))
    }
    let capital, gross, shock: Double
    let limit: Double?
    private let grossCents: Int64
    struct Contribution: Identifiable {
        let id: String
        let loss: Int64
        let share: Double?
    }
    let contributions: [Contribution]
    struct Stress: Identifiable {
        let id: Int
        let loss: Int64
        let balance: Int64?
        static func money(_ units: Int64) -> String {
            let digits = String(10000 + units.magnitude % 10000).dropFirst()
            let fraction = units % 100 == 0 ? digits.prefix(2) : digits
            return String(units.magnitude / 10000) + "," + fraction + " USDT"
        }
    }
    private func stress(_ percent: Int) -> Stress {
        let loss = grossCents * Int64(percent)
        return Stress(id:percent,loss:loss,balance:limit.map { Int64(($0*100).rounded())*100 - loss })
    }
    var ladder: [Stress] { [1,3,5,10].map { stress($0) } }
    var selected: Stress { stress(Int(shock)) }
    var required: Double { Double(selected.loss)/10000 }
    var exposure: Double { gross / capital * 100 }
    var uncovered: Double { max(0,gross-capital) }
    var remaining: Double? { selected.balance.map { Double($0)/10000 } }
    init?(capital: String, limit: String, shock: Int, scenario: Scenario,
          entries: [String:String], available: Set<String>) {
        guard let base = Self.amount(capital), base > 0, [1,3,5,10].contains(shock) else { return nil }
        if limit.isEmpty { self.limit = nil }
        else {
            guard let cap = Self.amount(limit), cap <= base else { return nil }
            self.limit = cap
        }
        self.capital = base
        self.shock = Double(shock)
        switch scenario {
        case .peak:
            grossCents = 2277743
            contributions = []
        case .manual:
            guard !entries.isEmpty, Set(entries.keys).isSubset(of:available) else { return nil }
            var cents: Int64 = 0
            var parts = [(String,Int64)]()
            for (id,raw) in entries {
                guard let amount = Self.amount(raw) else { return nil }
                let part = Int64((amount*100).rounded())
                parts.append((id,part))
                let next = cents.addingReportingOverflow(part)
                guard !next.overflow else { return nil }
                cents = next.partialValue
            }
            guard cents <= Int64.max / 10 else { return nil }
            grossCents = cents
            contributions = parts.map { id,part in
                Contribution(id:id,loss:part * Int64(shock),
                             share:cents > 0 ? 100 * Double(part) / Double(cents) : nil)
            }.sorted { lhs,rhs in
                lhs.loss == rhs.loss ? lhs.id < rhs.id : lhs.loss > rhs.loss
            }
        }
        gross = Double(grossCents)/100
    }
}

struct BotEconomics {
    let count: Int
    let net, losses, gains, worst, average, withoutBest: Double
    let feeStress: Double?
    let provisional: Bool
    init?(_ row: PaperSnapshot) {
        guard let ledger = row.journal, !ledger.trades.isEmpty,
              ledger.trades.allSatisfy({ $0.net.isFinite }), ledger.net.isFinite else { return nil }
        let amounts = ledger.trades.map(\.net)
        count = amounts.count
        net = ledger.net
        losses = amounts.filter { $0 < 0 }.reduce(0,+)
        gains = amounts.filter { $0 > 0 }.reduce(0,+)
        worst = amounts.min() ?? 0
        average = ledger.net / Double(amounts.count)
        withoutBest = ledger.net - max(0,amounts.max() ?? 0)
        provisional = ledger.trades.contains { $0.uncertain == true || $0.funding == nil }
        // Only a sensitivity of reported net to one additional fee charge.
        if ledger.trades.allSatisfy({ ($0.fee ?? -1) >= 0 }), let total = ledger.sum(\.fee), total.isFinite {
            feeStress = ledger.net - total
        } else { feeStress = nil }
    }
}

struct MarketReview {
    var regime: String? = nil
    let phase: String?
    let flags: [String]
    init?(report: Report?, failed: Bool, rows: [PaperSnapshot], now: Date) {
        guard !Gate.depotOnly(at:now) else { return nil }
        var issues = [String]()
        if let report, let p = report.pulse, p.usable(fetched:report.date,now:now,failed:failed) {
            regime = p.phase
            phase = p.title
            if p.phase == "bear" { issues.append("Bärenmarkt laut Tagesbericht") }
            if p.passed < 4 { issues.append("Erholungskriterien erfüllt · " + String(p.passed) + "/4") }
        } else {
            phase = nil
            issues.append("Marktphase fehlt oder ist veraltet")
        }
        let losses = rows.filter { ($0.today?.net ?? 0) < 0 }.count
        let absent = rows.filter { $0.today == nil }.count
        if rows.isEmpty { issues.append("Keine Paperberichte verfügbar") }
        if losses > 0 { issues.append("Negative Tagesjournale · " + String(losses)) }
        if absent > 0 { issues.append("Ohne heutiges Journal · " + String(absent)) }
        flags = issues
    }
}

// WLD is the only adapter that binds an instrument and side to an open paper row.
struct PaperOverlap {
    struct Side: Identifiable {
        let id: String
        let names: [String]
        let sameEntryCount: Int
    }
    var groupByID: [String:String] = [:]
    let sides: [Side]
    let unknown, outside: Int
    let snapshot: Date
    var multiple: Bool { sides.contains { $0.names.count > 1 } }
    static func assess(_ rows:[PaperSnapshot], failed:Bool, now:Date) -> Self? {
        guard !Gate.depotOnly(at:now), !failed else { return nil }
        let wld = rows.filter { $0.source == "wld-breakout-forward" }
        guard let first = wld.first, Set(wld.map(\.id)).count == wld.count,
              wld.allSatisfy({ $0.account.at == first.account.at }),
              Gate.monitoring(first.account.date,now:now),
              now.timeIntervalSince(first.account.date) < 1800 else { return nil }
        var groups = [String:[(String,Double)]]()
        var labels = [String:String]()
        var gaps = 0
        for row in wld {
            let a = row.account
            if a.open == 0 && a.position == nil { continue }
            guard a.open == 1, let p = a.position, !p.catchup,
                  ["SHORT","LONG"].contains(p.side), p.quantity > 0, p.entry > 0,
                  Gate.monitoring(Date(timeIntervalSince1970:p.at/1000),now:a.date),
                  let start = a.started, p.at >= start else { gaps += 1; continue }
            labels[row.id] = "WLD " + p.side
            groups[p.side,default:[]].append((a.name,p.at))
        }
        let sides = groups.keys.sorted().map { key -> Side in
            let members = groups[key] ?? []
            let biggest = Dictionary(grouping:members,by:{ $0.1 }).values.map(\.count).max() ?? 0
            return Side(id:key,names:members.map { $0.0 }.sorted(),sameEntryCount:biggest)
        }
        return Self(groupByID:labels,sides:sides,unknown:gaps,outside:rows.count-wld.count,snapshot:first.account.date)
    }
}

struct OperatingCosts {
    let extra, after, perClose: Double
    let uncertain: Bool
    init?(_ row: PaperSnapshot, hosting:String, data:String, ai:String, other:String) {
        guard row.account.unit == "USDT", let e = BotEconomics(row),
              let h = SharedBudget.amount(hosting), let d = SharedBudget.amount(data),
              let a = SharedBudget.amount(ai), let o = SharedBudget.amount(other) else { return nil }
        extra = h + d + a + o
        after = e.net - extra
        perClose = after / Double(e.count)
        uncertain = e.provisional || row.journal?.sum(\.fee) == nil || row.journal?.sum(\.slip) == nil
    }
}

// Counts describe report rows, not independent bots or additive balances.
struct PaperOverview15 {
    let count: Int
    let withPositions: Int
    let unknownPositions: Int
    let review: Int
    let missing: Int
    let journals: Int
    let overlap: PaperOverlap?
    let groups: Int

    init(reports: [String:Report], missing: [String], now: Date) {
        let failures = missing.filter { !["research","barometer","watch","BTC","ETH","SOL","XRP"].contains($0) }
        let rows = PaperSnapshot.collect(reports, missing: failures, now: now)
        count = rows.count
        withPositions = rows.filter { ($0.account.open ?? 0) > 0 }.count
        unknownPositions = rows.filter { ($0.account.open ?? -1) < 0 }.count
        review = rows.filter { !$0.flags.isEmpty }.count
        self.missing = Set(failures).count
        journals = rows.filter { $0.today != nil }.count
        overlap = PaperOverlap.assess(rows, failed: failures.contains("wld-breakout-forward"), now: now)
        groups = Comparison.available(reports, missing: missing, now: now).count
    }
}

extension Comparison {
    static func available(_ reports: [String:Report], missing: [String], now: Date) -> [Comparison] {
        let key = "v12-winners140"
        guard !Gate.depotOnly(at: now), !missing.contains(key), let report = reports[key],
              Gate.monitoring(report.date, now: now) else { return [] }
        return matched(report, now: now)
    }

    func containsName(_ query: String) -> Bool {
        let term = query.trimmingCharacters(in: .whitespacesAndNewlines)
        return term.isEmpty || rows.contains {
            $0.name.localizedCaseInsensitiveContains(term) || ($0.version ?? "").localizedCaseInsensitiveContains(term)
        }
    }
}

enum StudyPhase15: String, CaseIterable {
    case forward, holdout, stress
    var title: String {
        switch self {
        case .forward: return "Vorwärts"
        case .holdout: return "Prüfzeitraum"
        case .stress: return "Stress"
        }
    }
    static func comparison(_ rows: [Account], name: String) -> [Account] {
        allCases.flatMap { phase in rows.filter { $0.name == name && $0.group == phase.rawValue } }
    }
}

// Research rows expose a report timestamp, not a common investment window.
// Treat ex_best as a separate closed-trade diagnostic, never as net minus a trade.
enum StudyFilter19: String, CaseIterable {
    case all = "Alle Varianten"
    case incomplete = "Kennzahlen fehlen"
    case noSample = "Höchstens ein Abschluss"
    case nonPositive = "Ohne besten Trade nicht positiv"

    func includes(_ row: Account) -> Bool {
        switch self {
        case .all: return true
        case .incomplete:
            return row.closed == nil || row.net == nil || row.maxDD == nil || row.withoutBest == nil
        case .noSample:
            return row.closed.map { $0 <= 1 } ?? false
        case .nonPositive:
            guard let count = row.closed, count > 1, let rest = row.withoutBest else { return false }
            return rest <= 0
        }
    }

    func rows(_ accounts: [Account], phase: StudyPhase15, query: String) -> [Account] {
        let term = query.trimmingCharacters(in: .whitespacesAndNewlines)
        return accounts.filter {
            $0.group == phase.rawValue && includes($0) &&
            (term.isEmpty || $0.name.localizedCaseInsensitiveContains(term))
        }.sorted { $0.name < $1.name }
    }

    static func caution(_ row: Account) -> String? {
        if noSample.includes(row) { return "Zu wenige Abschlüsse für den Vergleich ohne besten Trade." }
        if nonPositive.includes(row) { return "Ohne besten Trade bleibt kein Gewinn aus den Abschlüssen." }
        if incomplete.includes(row) { return "Einzelne Kennzahlen fehlen." }
        return nil
    }
}


// A display break is not a claim about whether an exchange was online.
struct HistorySegments {
    struct Gap {
        let start, end: DailyReturn
        var duration: TimeInterval { (end.at-start.at)/1000 }
    }
    struct Sample: Identifiable {
        let point: DailyReturn
        let segment: Int
        let isolated, bordersGap: Bool
        var id: Double { point.at }
    }
    let samples: [Sample]
    let gaps: [Gap]
    var hasBreak: Bool { !gaps.isEmpty }
    var longestGap: TimeInterval? { gaps.lazy.map(\.duration).max() }

    init(_ points: [DailyReturn]) {
        let limit = 30.0 * 60 * 1000
        var breaks = [Gap]()
        samples = points.indices.map { i in
            let before = i > 0 && points[i].at - points[i-1].at > limit
            let after = i+1 < points.count && points[i+1].at - points[i].at > limit
            if before { breaks.append(Gap(start:points[i-1],end:points[i])) }
            return Sample(point:points[i], segment:breaks.count,
                          isolated:(i == 0 || before) && (i+1 == points.count || after),
                          bordersGap:before || after)
        }
        gaps = breaks
    }
}

// Offline scenario only. Unused cents stay in reserve after each proportional cut.
struct RiskSplit {
    let capacity, groupLimit, used, loss: Int64
    let planned: [String:Int64]
    let members: [String:[String]]
    let original: [String:Int64]

    private static func scale(_ value:Int64, total:Int64, ceiling:Int64) -> Int64 {
        guard total > ceiling else { return value }
        return total.dividingFullWidth(value.multipliedFullWidth(by:ceiling)).quotient
    }

    init?(budget:SharedBudget, groups:[String:String], capPercent:Int) {
        guard let limit = budget.limit, (1...100).contains(capPercent),
              !budget.contributions.isEmpty else { return nil }
        let shock = Int64(budget.shock)
        let maximum = min(Int64((budget.capital*100).rounded()),Int64((limit*100).rounded())*100/shock)
        let cap = maximum * Int64(capPercent) / 100
        var buckets = [String:[String]]()
        var raw = [String:Int64]()
        for item in budget.contributions {
            guard let group = groups[item.id]?.trimmingCharacters(in:.whitespacesAndNewlines).uppercased(),
                  !group.isEmpty else { return nil }
            buckets[group,default:[]].append(item.id)
            raw[item.id] = item.loss / shock
        }
        var partial = [String:Int64]()
        for ids in buckets.values {
            let sum = ids.reduce(Int64(0)) { $0 + raw[$1,default:0] }
            for id in ids {
                partial[id] = Self.scale(raw[id,default:0],total:sum,ceiling:cap)
            }
        }
        let total = partial.values.reduce(0,+)
        let output = partial.mapValues { Self.scale($0,total:total,ceiling:maximum) }
        capacity = maximum
        groupLimit = cap
        original = raw
        members = buckets
        planned = output
        used = output.values.reduce(0,+)
        loss = used * shock
    }
}

// Descriptive spot co-movement, never a trading signal or an order input.
struct SpotLink: Identifiable {
    static let coins = ["BTC","ETH","SOL","XRP"]
    let left, right: String
    let day, threeDays: Double?
    var id: String { left + " / " + right }
    static func end(_ now:Date) -> Date {
        Date(timeIntervalSince1970:floor(now.timeIntervalSince1970 / 3600) * 3600)
    }
    static func measure(_ a:[Candle], _ b:[Candle], hours:Int, now:Date) -> Double? {
        let until = end(now)
        guard [24,72].contains(hours), Gate.monitoring(until,now:now),
              a.count > hours, b.count > hours else { return nil }
        func centered(_ bars:[Candle]) -> [Double]? {
            let tail = bars.suffix(hours + 1)
            var values = [Double]()
            var previous: Double?
            for (i,c) in tail.enumerated() {
                guard c.id == until.addingTimeInterval(-3600 * Double(hours + 1 - i)),
                      c.close.isFinite, c.close > 0 else { return nil }
                if let p = previous { values.append(c.close / p - 1) }
                previous = c.close
            }
            let mean = values.reduce(0,+) / Double(hours)
            return values.map { $0 - mean }
        }
        guard let x = centered(a), let y = centered(b) else { return nil }
        var xx = 0.0, yy = 0.0, xy = 0.0
        for i in x.indices {
            xx += x[i]*x[i]
            yy += y[i]*y[i]
            xy += x[i]*y[i]
        }
        guard xx.isFinite, yy.isFinite, xx > 1e-24, yy > 1e-24 else { return nil }
        let r = xy / (sqrt(xx) * sqrt(yy))
        return r.isFinite ? min(1,max(-1,r)) : nil
    }
    static func pairs(_ market:[String:[Candle]], missing:[String], now:Date) -> [Self] {
        coins.indices.flatMap { i in
            coins.dropFirst(i+1).map { right in
                let left = coins[i]
                func value(_ h:Int) -> Double? {
                    guard !missing.contains(left), !missing.contains(right),
                          let a = market[left], let b = market[right] else { return nil }
                    return measure(a,b,hours:h,now:now)
                }
                return Self(left:left,right:right,day:value(24),threeDays:value(72))
            }
        }
    }
}

extension SpotLink {
    enum Direction { case together, opposite }
    static let threshold = 0.75
    var direction: Direction? {
        guard let day, let threeDays else { return nil }
        if day >= Self.threshold && threeDays >= Self.threshold { return .together }
        if day <= -Self.threshold && threeDays <= -Self.threshold { return .opposite }
        return nil
    }
    func sharedRisks(groups:[String:String], amounts:[String:Int64]) -> [String] {
        guard let direction else { return [] }
        let labels = Set(groups.compactMap { id,label -> String? in
            guard (amounts[id] ?? 0) > 0 else { return nil }
            return label.trimmingCharacters(in:.whitespacesAndNewlines).uppercased()
        })
        return ["LONG","SHORT"].compactMap { side in
            let other = direction == .together ? side : (side == "LONG" ? "SHORT" : "LONG")
            let a = left + " " + side, b = right + " " + other
            return labels.contains(a) && labels.contains(b) ? a + " + " + b : nil
        }
    }
}

extension SpotLink {
    struct Follow: Identifiable {
        let id: Date
        let signal: SpotLink
        let next: Double?
        enum Outcome { case unknown, neutral, held, faded, reversed }
        var outcome: Outcome {
            guard signal.day != nil, signal.threeDays != nil else { return .unknown }
            guard let direction = signal.direction else { return .neutral }
            guard let next else { return .unknown }
            let aligned = direction == .together ? next : -next
            if aligned >= SpotLink.threshold { return .held }
            return aligned <= -SpotLink.threshold ? .reversed : .faded
        }
    }

    // Only the closing price at the boundary is shared. No return crosses it.
    func followUps(_ market:[String:[Candle]], missing:[String], now:Date) -> [Follow] {
        let end = Self.end(now)
        guard Gate.monitoring(end,now:now), !missing.contains(left), !missing.contains(right),
              let a = market[left], let b = market[right] else { return [] }
        return [24,48,72].map { hours in
            let at = end.addingTimeInterval(-3600 * Double(hours))
            let after = at.addingTimeInterval(86400)
            func value(_ count:Int, _ until:Date) -> Double? {
                let start = until.addingTimeInterval(-3600 * Double(count + 1))
                func window(_ bars:[Candle]) -> [Candle] {
                    bars.filter { $0.id >= start && $0.id < until }
                }
                let x = window(a), y = window(b)
                guard x.count == count + 1, y.count == x.count else { return nil }
                return Self.measure(x,y,hours:count,now:until)
            }
            let signal = Self(left:left,right:right,day:value(24,at),threeDays:value(72,at))
            return Follow(id:at,signal:signal,next:value(24,after))
        }
    }
}

struct WeeklyReview {
    struct Week: Identifiable {
        let id: Date
        let net: Double
        let count: Int
    }
    let weeks: [Week]
    let net, stressed, trimmed: Double?
    let removed: Int
    let provisional: Bool
    var active: Int { weeks.filter { $0.count > 0 }.count }
    init?(start: Date, end: Date, trades: [Trade]) {
        var calendar = Calendar(identifier:.iso8601)
        calendar.timeZone = TimeZone(secondsFromGMT:0)!
        guard start <= end, let until = calendar.dateInterval(of:.weekOfYear,for:end)?.start else { return nil }
        let span = 604800.0
        let dates = (1...12).map { until.addingTimeInterval(-Double($0)*span) }.filter { $0 >= start }
        guard let first = dates.last else { return nil }
        let selected = trades.filter { $0.at >= first.timeIntervalSince1970*1000 && $0.at < until.timeIntervalSince1970*1000 }
        let indexed = Dictionary(grouping:selected) { Int(floor(($0.at/1000-first.timeIntervalSince1970)/span)) }
        let result = dates.reversed().enumerated().map { index,date -> Week in
            let rows = indexed[index] ?? []
            return Week(id:date,net:rows.reduce(0){ $0+$1.net },count:rows.count)
        }
        let total = result.reduce(0){ $0+$1.net }
        guard result.allSatisfy({ $0.net.isFinite }), total.isFinite else { return nil }
        weeks = result
        net = selected.isEmpty ? nil : total
        let winners = result.filter { $0.net > 0 }.sorted {
            $0.net == $1.net ? $0.id < $1.id : $0.net > $1.net
        }
        let excluded = Set(winners.prefix(5).map(\.id))
        removed = excluded.count
        let rest = result.filter { !excluded.contains($0.id) && $0.count > 0 }
        let after = rest.reduce(0){ $0+$1.net }
        trimmed = rest.isEmpty || !after.isFinite ? nil : after
        let fees = selected.compactMap(\.fee)
        let stress = total - fees.reduce(0,+)
        stressed = !selected.isEmpty && fees.count == selected.count &&
            fees.allSatisfy { $0 >= 0 } && stress.isFinite ? stress : nil
        provisional = selected.contains { $0.uncertain == true || $0.funding == nil || $0.slip == nil }
    }
}

struct PhaseExposure {
    let longs, shorts, unresolved, outside: Int
    let conflict: String?
    init?(_ overlap:PaperOverlap?, phase:String?) {
        guard let overlap else { return nil }
        let long = overlap.groupByID.values.filter { $0 == "WLD LONG" }.count
        let short = overlap.groupByID.values.filter { $0 == "WLD SHORT" }.count
        longs = long
        shorts = short
        unresolved = overlap.unknown
        outside = overlap.outside
        switch phase {
        case "bear" where long > 0: conflict = "Long im Bärenmarkt · \(long)"
        case "bull" where short > 0: conflict = "Short im Bullenmarkt · \(short)"
        default: conflict = nil
        }
    }
}

// Fixed quantities and opening balance. Omitting closes is a sensitivity
// calculation, not a resimulation of exposure or opportunities.
struct StrategyResilience {
    struct Result {
        let removed, remaining: Int
        let net: Double
        let doubled: Double?
    }
    struct Direction: Identifiable {
        let id: String
        let count: Int
        let points: Double
    }
    let trades, blocks, timely: Result?
    let activeBlocks: Int
    let contributions: [Direction]
    let hasCatchupInfo: Bool

    init(_ records: [Trade], base: Double, lower: Double) {
        let rows = Array(records.indices)
        let grouped = Dictionary(grouping:rows) { floor((records[$0].at-lower)/604800000) }
        activeBlocks = grouped.count
        func remainder(_ skipped: Set<Int>, units: Int) -> Result? {
            let kept = rows.filter { !skipped.contains($0) }.map { records[$0] }
            let net = kept.reduce(0) { $0 + $1.net } / base * 100
            guard !kept.isEmpty, net.isFinite else { return nil }
            let stress = net - kept.compactMap(\.fee).reduce(0,+) / base * 100
            let priced = kept.allSatisfy { ($0.fee ?? -1) >= 0 } && stress.isFinite
            return Result(removed:units,remaining:kept.count,net:net,doubled:priced ? stress : nil)
        }
        // Never fill missing winners with losses. Equal gains are resolved by
        // earlier close, then original journal order (stable Swift sort).
        func excluding(_ sets: [[Int]]) -> Result? {
            guard sets.count >= 6 else { return nil }
            let totals = sets.map { group in group.reduce(0.0) { $0 + records[$1].net } }
            guard totals.allSatisfy(\.isFinite) else { return nil }
            let best = totals.indices.filter { totals[$0] > 0 }.sorted {
                totals[$0] == totals[$1] ? $0 < $1 : totals[$0] > totals[$1]
            }.prefix(5)
            return remainder(Set(best.flatMap { sets[$0] }),units:best.count)
        }
        trades = excluding(rows.map { [$0] })
        blocks = excluding(grouped.keys.sorted().compactMap { grouped[$0] })
        hasCatchupInfo = records.allSatisfy { $0.catchup != nil }
        let delayed = Set(rows.filter { records[$0].catchup == true })
        timely = hasCatchupInfo ? remainder(delayed,units:delayed.count) : nil
        contributions = ["LONG","SHORT","Offen"].compactMap { direction in
            let subset = records.filter { trade in
                switch trade.side {
                case "LONG","SHORT": return trade.side == direction
                default: return direction == "Offen"
                }
            }
            let value = subset.reduce(0) { $0 + $1.net } / base * 100
            guard !subset.isEmpty, value.isFinite else { return nil }
            return Direction(id:direction,count:subset.count,points:value)
        }
    }
}

// Read-only paper comparison. The adapter verifies the control against the
// primary ledger, reprices all legs and withholds funding gaps from both arms.
struct ShortExitStudy: Decodable {
    // Normalize only display values. All reconciliations use the original amounts.
    static func displayed(_ value: Double) -> Double {
        abs(value) < 0.00005 ? 0 : value
    }
    static func amount(_ value: Double) -> String {
        let rounded = displayed(value)
        let digits = rounded.formatted(.number.locale(Locale(identifier:"de_AT")).precision(.fractionLength(4)))
        return (rounded > 0 ? "+" : "") + digits + " USDT"
    }

    struct Pair: Decodable, Identifiable {
        let id, control, trial, controlFee, trialFee: Double
        let partial: Bool
        var priceDelta: Double? = nil
        var fundingDelta: Double? = nil
        var riskUSDT: Double? = nil
        var notional: Double? = nil
        var closedAt: Double? = nil
    }
    struct Path {
        private(set) var settlements = [Trade]()
        private(set) var equity = 1000.0
        private var high = 1000.0
        private(set) var drawdown = 0.0
        var netPercent: Double { (equity - 1000) / 10 }
        mutating func record(_ pnl: Double, entry: Double, end: Double) -> Bool {
            equity += pnl
            guard equity.isFinite, equity > 0 else { return false }
            settlements.append(Trade(side:"SHORT",at:end,net:pnl,fee:nil,funding:nil,slip:nil,uncertain:false,entryMS:entry))
            high = max(high,equity)
            drawdown = max(drawdown,100 * ((high-equity)/high))
            return true
        }
    }

    struct MatchedResult {
        let baseline, candidate: Path
        let sensitivity: ClosedRange<Double>?
        var delta: Double { candidate.netPercent - baseline.netPercent }
    }

    // Fixed planned loss including stop slippage and fees. Stress the same quantities.
    // Only observe equity when both exits have settled. Never drop an unverified pair.
    func equalRisk(doubled: Bool) -> MatchedResult? {
        guard total == pairs.count, comparison(doubled:doubled) != nil else { return nil }
        var a = Path(), b = Path(), changes = [Double]()
        var previous: Double?
        for p in pairs.sorted(by:{ $0.id < $1.id }) {
            guard let risk = p.riskUSDT, risk.isFinite, risk > 0,
                  let value = p.notional, value.isFinite, value > 0,
                  let end = p.closedAt, end.isFinite, end >= p.id, end <= through,
                  previous.map({ $0 < p.id }) ?? true else { return nil }
            previous = end
            let factor = 5 / risk
            let exposure = value * factor
            guard exposure > 0, exposure <= min(a.equity,b.equity) else { return nil }
            let left = (p.control - (doubled ? p.controlFee : 0)) * factor
            let right = (p.trial - (doubled ? p.trialFee : 0)) * factor
            guard a.record(left,entry:p.id,end:end), b.record(right,entry:p.id,end:end) else { return nil }
            changes.append((right-left)/10)
        }
        let rest = changes.map { b.netPercent - a.netPercent - $0 }
        guard rest.allSatisfy(\.isFinite), let lo = rest.min(), let hi = rest.max() else { return nil }
        return MatchedResult(baseline:a,candidate:b,sensitivity:total > 1 ? lo...hi : nil)
    }

    struct Stress {
        let fullWeeks: Int
        let scope: MatchedResult?
        let removed: [Double]
        let remainder: MatchedResult?
    }

    // Monday 00:00 UTC. Epoch zero was a Thursday. Cursor is the first unprocessed bar.
    func stress(weeks: Bool, five: Bool, byCandidate: Bool, doubled: Bool) -> Stress? {
        guard start.isFinite, through.isFinite, start >= 0, through <= 8.64e15,
              let normal = equalRisk(doubled:false),
              !doubled || equalRisk(doubled:true) != nil else { return nil }
        let week = 604800000.0, monday = 345600000.0
        let first = ceil((start-monday)/week)*week+monday
        let until = floor((through-monday)/week)*week+monday
        let count = max(0,Int((until-first)/week))
        let rows = (byCandidate ? normal.candidate : normal.baseline).settlements
        guard rows.allSatisfy({ $0.at < through }) else { return nil }
        let ordered = pairs.sorted { $0.id < $1.id }
        let indices = rows.indices.filter { !weeks || (rows[$0].at >= first && rows[$0].at < until) }
        func key(_ i: Int) -> Double {
            weeks ? floor((rows[i].at-monday)/week)*week+monday : rows[i].at
        }
        func result(skipping: Set<Double>) -> MatchedResult? {
            let kept = indices.filter { !skipping.contains(key($0)) }.map { ordered[$0] }
            return ShortExitStudy(start:start,through:through,total:kept.count,pairs:kept).equalRisk(doubled:doubled)
        }
        let scope = result(skipping:[])
        let totals = Dictionary(grouping:indices,by:key).mapValues { group in
            group.reduce(0.0) { $0 + rows[$1].net }
        }
        guard totals.values.allSatisfy(\.isFinite) else { return nil }
        let eligible = !five || (weeks ? count >= 12 : indices.count >= 6)
        let winners = totals.filter { $0.value > 1e-8 }.sorted {
            $0.value == $1.value ? $0.key < $1.key : $0.value > $1.value
        }
        let removed = winners.prefix(eligible ? (five ? 5 : 1) : 0).map(\.key)
        let rest = removed.isEmpty || scope == nil ? nil : result(skipping:Set(removed))
        return Stress(fullWeeks:count,scope:scope,removed:removed,remainder:rest)
    }

    struct Attribution {
        let price, fees, funding: Double
    }

    // Older reports may contain valid net totals without a breakdown.
    func attribution(doubled: Bool) -> Attribution? {
        guard let result = comparison(doubled:doubled) else { return nil }
        var price = 0.0, fees = 0.0, funding = 0.0
        for pair in pairs {
            guard let p = pair.priceDelta, let f = pair.fundingDelta else { return nil }
            let saved = pair.controlFee - pair.trialFee
            guard abs(p + saved + f - (pair.trial - pair.control)) <= 1e-8 else { return nil }
            price += p
            fees += doubled ? 2 * saved : saved
            funding += f
        }
        guard abs(price + fees + funding - result.difference) <= 1e-8 else { return nil }
        return Attribution(price:price,fees:fees,funding:funding)
    }

    struct Impact: Identifiable {
        let id, difference: Double
        let without: Double?
        let partial: Bool
    }
    struct Comparison {
        let impacts: [Impact]
        let control, trial, difference: Double
        let better, equal, worse: Int
        let leaveOneOut: ClosedRange<Double>?
        var changesSign: Bool {
            guard let span = leaveOneOut else { return false }
            return min(difference,span.lowerBound) < -1e-8 && max(difference,span.upperBound) > 1e-8
        }
    }
    let start, through: Double
    let total: Int
    let pairs: [Pair]
    func comparison(doubled: Bool) -> Comparison? {
        guard total >= pairs.count, !pairs.isEmpty, Set(pairs.map(\.id)).count == pairs.count else { return nil }
        var a = 0.0, b = 0.0, changes = [Double]()
        for p in pairs {
            guard p.id >= start, p.id <= through, p.controlFee.isFinite, p.trialFee.isFinite,
                  p.controlFee >= 0, p.trialFee >= 0 else { return nil }
            let control = p.control - (doubled ? p.controlFee : 0)
            let trial = p.trial - (doubled ? p.trialFee : 0)
            a += control
            b += trial
            changes.append(trial-control)
        }
        let diff = b-a
        let rest = changes.map { diff-$0 }
        guard a.isFinite, b.isFinite, diff.isFinite, rest.allSatisfy(\.isFinite),
              let low = rest.min(), let high = rest.max() else { return nil }
        let better = changes.filter { $0 > 1e-8 }.count, worse = changes.filter { $0 < -1e-8 }.count
        let impacts = pairs.indices.map { i in
            Impact(id:pairs[i].id, difference:changes[i], without:pairs.count > 1 ? rest[i] : nil,
                   partial:pairs[i].partial)
        }.sorted { lhs, rhs in
            if abs(lhs.difference) == abs(rhs.difference) { return lhs.id < rhs.id }
            return abs(lhs.difference) > abs(rhs.difference)
        }
        return Comparison(impacts:impacts,control:a,trial:b,difference:diff,better:better,equal:pairs.count-better-worse,
                          worse:worse,leaveOneOut:pairs.count > 1 ? low...high : nil)
    }
}

// Operational diagnostics only. Categories never change bot settings or rank.
enum StrategyDiagnosis: String, CaseIterable {
    case incomplete = "Kosten ungeklärt"
    case nonPositive = "Netto nicht positiv"
    case feeSensitive = "Gebührenkritisch"
    case concentrated = "Gewinne konzentriert"
    case shortHistory = "Kurzer Verlauf"
    case positive = "Im Stresstest positiv"
}

// Independent arithmetic over reported closures, not an exchange-fill audit.
struct JournalReplay {
    let count: Int
    let net, drawdown: Double
    let activeDays, lossDays: Set<Int>
    let missingFees, missingFunding, missingSlip, unknownSide: Int

    init?(_ records: [Trade], initial: Double, lower: Double, upper: Double) {
        guard lower.isFinite, upper.isFinite, lower < upper, initial.isFinite, initial > 0,
              records.allSatisfy({ $0.at.isFinite && $0.net.isFinite }) else { return nil }
        var opening = initial
        var bookings = [Double:Double]()
        var n = 0, fees = 0, funding = 0, slip = 0, side = 0
        for t in records where t.at < upper {
            if t.at < lower { opening += t.net; continue }
            bookings[t.at,default:0] += t.net
            n += 1
            if !((t.fee ?? -1) >= 0) { fees += 1 }
            if t.funding == nil { funding += 1 }
            if t.slip == nil { slip += 1 }
            if t.side != "LONG" && t.side != "SHORT" { side += 1 }
        }
        guard n > 0, opening.isFinite, opening > 0 else { return nil }
        var balance = opening, high = opening, worst = 0.0
        var daily = [Int:Double]()
        for stamp in bookings.keys.sorted() {
            guard let change = bookings[stamp], let day = Int(exactly:floor(stamp/86400000)) else { return nil }
            balance += change
            daily[day,default:0] += change
            guard balance.isFinite, daily[day]?.isFinite == true else { return nil }
            high = max(high,balance)
            worst = max(worst,1-balance/high)
        }
        net = (balance/opening-1)*100
        drawdown = worst*100
        guard net.isFinite, drawdown.isFinite else { return nil }
        count = n
        activeDays = Set(daily.keys)
        lossDays = Set(daily.filter { $0.value < -1e-10 * opening }.keys)
        missingFees = fees
        missingFunding = funding
        missingSlip = slip
        unknownSide = side
    }

    func agrees(count: Int, net: Double, drawdown: Double) -> Bool {
        self.count == count && abs(self.net-net) <= 1e-8 && abs(self.drawdown-drawdown) <= 1e-8
    }
}

struct LossOverlap {
    let accounts, comparable, shared: Int
    let worstDay: Int?
    let names: [String]
    init(_ entries: [StrategyBoard.Entry]) {
        let eligible = entries.filter { $0.completeCosts }
        accounts = eligible.count
        var activity = [Int:Int](), losses = [Int:[String]]()
        for item in eligible {
            for day in item.replay.activeDays { activity[day,default:0] += 1 }
            for day in item.replay.lossDays { losses[day,default:[]].append(item.name) }
        }
        comparable = activity.values.filter { $0 >= 2 }.count
        let together = losses.filter { $0.value.count >= 2 }
        shared = together.count
        let peak = together.max { a,b in
            a.value.count == b.value.count ? a.key < b.key : a.value.count < b.value.count
        }
        worstDay = peak?.key
        names = peak?.value.sorted() ?? []
    }
}

// Fixed, non-overlapping UTC blocks from the selected window start.
// Inputs are booked PnL, or the within-pair difference, never open estimates.
struct RankingEvidence {
    let days, activeDays, positive, negative, flat, empty: Int
    let total: Double
    let withoutOne, withoutBlock: ClosedRange<Double>?
    struct Change {
        let prior, recent: Double
        var weakened: Bool { recent < prior - 1e-8 }
    }
    let change: Change?
    private static let epsilon = 1e-8
    var informative: Int { positive + negative }
    var blocks: Int { days / 7 }

    enum Assessment: String {
        case noDirection = "Kein eindeutiges Vorzeichen"
        case dependent = "Ergebnis hängt an einem Abschluss oder Block"
        case short = "Zu wenig Daten"
        case mixed = "Uneinheitliche Richtung"
        case consistent = "Alle gewerteten Blöcke gleichgerichtet"
    }

    private static func sign(_ value: Double) -> Int {
        value > epsilon ? 1 : (value < -epsilon ? -1 : 0)
    }
    func fragile(_ range: ClosedRange<Double>?) -> Bool {
        guard let range, Self.sign(total) != 0 else { return false }
        return Self.sign(range.lowerBound) != Self.sign(total) || Self.sign(range.upperBound) != Self.sign(total)
    }
    var assessment: Assessment {
        if Self.sign(total) == 0 { return .noDirection }
        if fragile(withoutOne) || fragile(withoutBlock) { return .dependent }
        if informative < 6 { return .short }
        return positive == 0 || negative == 0 ? .consistent : .mixed
    }

    // Exact two-sided binomial tail under fair independent signs. With fewer
    // than six nonzero blocks even unanimity cannot get below 0.05.
    var signP: Double? {
        let n = informative
        guard n >= 6 else { return nil }
        var term = 1.0 / Double(1 << n), tail = term
        for k in 0..<min(positive,negative) {
            term *= Double(n-k)/Double(k+1)
            tail += term
        }
        return min(1,2*tail)
    }

    init?(_ rows: [(at: Double, net: Double)], base: Double, lower: Double, upper: Double) {
        let day = 86400000.0
        guard let length = Int(exactly:(upper-lower)/day), (7...84).contains(length),
              length % 7 == 0, lower.truncatingRemainder(dividingBy:day) == 0,
              base.isFinite, base > 0, !rows.isEmpty else { return nil }
        var dates = Set<Int>(), sums = [Int:Double](), values = [Double]()
        for row in rows {
            guard row.at >= lower, row.at < upper else { return nil }
            let index = Int((row.at-lower)/day), percent = row.net/base*100
            guard percent.isFinite else { return nil }
            dates.insert(index)
            sums[index/7,default:0] += percent
            values.append(percent)
        }
        let net = values.reduce(0,+)
        guard net.isFinite, sums.values.allSatisfy(\.isFinite) else { return nil }
        func span(_ amounts: [Double]) -> ClosedRange<Double>? {
            guard amounts.count > 1, let low = amounts.min(), let high = amounts.max(),
                  (net-high).isFinite, (net-low).isFinite else { return nil }
            func clean(_ x: Double) -> Double { Self.sign(x) == 0 ? 0 : x }
            return clean(net-high)...clean(net-low)
        }
        total = Self.sign(net) == 0 ? 0 : net
        days = length
        activeDays = dates.count
        positive = sums.values.filter { Self.sign($0) > 0 }.count
        negative = sums.values.filter { Self.sign($0) < 0 }.count
        flat = sums.count-positive-negative
        empty = length/7-sums.count
        if let previous = sums[length/7-2], let current = sums[length/7-1] {
            change = Change(prior:previous,recent:current)
        } else {
            change = nil
        }
        withoutOne = span(values)
        withoutBlock = span(Array(sums.values))
    }
}

struct StrategyBoard {
    enum Metric: String, CaseIterable {
        case net = "Nettorendite", drawdown = "Max. Drawdown", fees = "Gebühren",
             stress = "Doppelte Gebühren", trimmed = "Ohne Top-Gewinn",
             combined = "Bis zu 5 Gewinne entfernt · 2× Gebühren",
             weekly = "Ohne Top-Wochen · 2× Gebühren"
        var ascending: Bool { self == .drawdown || self == .fees }
    }
    struct Entry: Identifiable {
        let id, name, source: String
        let count: Int
        let net, drawdown, trimmed: Double
        let fees, stress: Double?
        let uncertain: Bool
        let curve: [Double]
        let resilience: StrategyResilience
        let breakdown: PhaseBreakdown
        let uncertainBase: Bool
        let evidence: RankingEvidence?
        let replay: JournalReplay
        var completeCosts: Bool {
            !uncertainBase && !uncertain && fees != nil && stress != nil
        }

        // Exclude floating point noise in percentage points, without rounding returns.
        private var diagnosisAndReason: (StrategyDiagnosis, String) {
            let epsilon = 1e-8
            guard completeCosts, let stressed = stress else {
                return (.incomplete, uncertainBase ? "Die Kosten vor Fensterbeginn sind nicht vollständig belegt."
                        : "Gebühren, Funding oder Slippage sind nicht vollständig bestätigt.")
            }
            if net <= epsilon { return (.nonPositive, "Die abgeschlossenen Trades liefern keinen positiven Nettobeitrag.") }
            if stressed <= epsilon { return (.feeSensitive, "Mit doppelten Gebühren bleibt kein Gewinn.") }
            if count > 1 && trimmed <= epsilon {
                return (.concentrated, "Ohne den besten Abschluss bleibt kein Gewinn.")
            }
            if let trades = resilience.trades, let result = trades.doubled, result <= epsilon {
                return (.concentrated, "Ohne die besten Gewinntrades und mit doppelten Gebühren bleibt kein Gewinn.")
            }
            if let blocks = resilience.blocks, let result = blocks.doubled, result <= epsilon {
                return (.concentrated, "Ohne die stärksten Gewinnwochen und mit doppelten Gebühren bleibt kein Gewinn.")
            }
            if resilience.activeBlocks < 6 {
                return (.shortHistory, "Es fehlen noch aktive 7-Tage-Blöcke für den Wochenvergleich.")
            }
            guard resilience.trades?.doubled != nil, resilience.blocks?.doubled != nil else {
                return (.incomplete, "Kein vollständiger Stresstest berechenbar.")
            }
            return (.positive, "Bei doppelten Gebühren bleiben beide Tests positiv, einmal ohne die besten Trades und einmal ohne die besten Wochen.")
        }
        var diagnosis: StrategyDiagnosis { diagnosisAndReason.0 }
        var diagnosisReason: String { diagnosisAndReason.1 }

        func value(_ metric: Metric) -> Double? {
            switch metric {
            case .net: return net
            case .drawdown: return drawdown
            case .fees: return fees
            case .stress: return stress
            case .trimmed: return count > 1 ? trimmed : nil
            case .combined: return resilience.trades?.doubled
            case .weekly: return completeCosts ? resilience.blocks?.doubled : nil
            }
        }
        init?(_ row: PaperSnapshot, start: Date, end: Date, stamps: [PhaseStamp] = []) {
            guard let ledger = row.journal, ledger.start <= start, ledger.end >= end,
                  let initial = row.account.initial, initial.isFinite, initial > 0 else { return nil }
            let lower = start.timeIntervalSince1970*1000, upper = end.timeIntervalSince1970*1000
            let base = ledger.trades.prefix { $0.at < lower }.reduce(initial) { $0 + $1.net }
            let trades = ledger.trades.filter { $0.at >= lower && $0.at < upper }
            guard base.isFinite, base > 0, !trades.isEmpty else { return nil }
            var peak = base, dd = 0.0, sum = 0.0
            var path = [0.0]
            for (i,t) in trades.enumerated() {
                sum += t.net
                if i+1 < trades.count && trades[i+1].at == t.at { continue }
                let equity = base + sum
                guard equity.isFinite else { return nil }
                peak = max(peak,equity)
                dd = max(dd, (peak-equity)/peak*100)
                path.append(sum/base*100)
            }
            guard dd.isFinite, path.allSatisfy({ $0.isFinite }) else { return nil }
            let reduced = (sum-max(0,trades.map(\.net).max() ?? 0))/base*100
            guard reduced.isFinite else { return nil }
            id = row.id
            name = row.account.name
            source = row.source + " · " + row.account.unit
            count = trades.count
            net = sum/base*100
            drawdown = dd
            trimmed = reduced
            guard let check = JournalReplay(row.account.trades ?? [],initial:initial,lower:lower,upper:upper),
                  check.agrees(count:trades.count,net:sum/base*100,drawdown:dd) else { return nil }
            evidence = RankingEvidence(trades.map { ($0.at,$0.net) },base:base,lower:lower,upper:upper)
            replay = check
            let charge = trades.compactMap(\.fee).reduce(0,+)/base*100
            if trades.allSatisfy({ ($0.fee ?? -1) >= 0 }), charge.isFinite, (net-charge).isFinite {
                fees = charge
                stress = net-charge
            } else { fees = nil; stress = nil }
            uncertain = trades.contains { $0.funding == nil || $0.uncertain == true || $0.slip == nil }
            uncertainBase = ledger.trades.prefix { $0.at < lower }.contains {
                $0.uncertain == true || $0.funding == nil || $0.slip == nil || ($0.fee ?? -1) < 0
            }
            breakdown = PhaseBreakdown(trades:trades,base:base,stamps:stamps)
            resilience = StrategyResilience(trades,base:base,lower:lower)
            curve = path
        }
    }
    let entries: [Entry]
    let excluded: [String]
    let start, end: Date
    init(rows:[PaperSnapshot], missing:[String], now:Date, days:Int, metric:Metric, stamps:[PhaseStamp] = []) {
        let until = Gate.utc.startOfDay(for:now)
        let from = until.addingTimeInterval(-86400*Double(days))
        start = from
        end = until
        let counts = Dictionary(grouping:rows,by:\.id)
        var valid = [Entry](), gaps = [String]()
        for row in rows {
            let reason: String
            if missing.contains(row.source) { reason = "Abruf fehlgeschlagen" }
            else if counts[row.id]?.count != 1 { reason = "Doppelte Kennung" }
            else if let item = Entry(row,start:from,end:until,stamps:stamps) {
                if item.value(metric) != nil { valid.append(item); continue }
                if metric == .weekly {
                    reason = item.resilience.activeBlocks < 6 ? "Weniger als sechs aktive 7-Tage-Blöcke" : "Kosten nicht vollständig prüfbar"
                } else if metric == .combined && item.count < 6 { reason = "Weniger als sechs Abschlüsse" }
                else { reason = metric == .trimmed ? "Nur ein Abschluss" : "Gebühren fehlen oder sind ungültig" }
            } else if let j = row.journal, j.start > from || j.end < until {
                reason = "Zeitraum unvollständig"
            } else if let j = row.journal, j.trades.contains(where:{
                $0.at >= from.timeIntervalSince1970*1000 && $0.at < until.timeIntervalSince1970*1000
            }) {
                reason = "Startwert oder Journalabgleich nicht bestätigt"
            } else { reason = "Kein auswertbarer Abschluss oder Startwert" }
            gaps.append(row.account.name + " · " + row.source + " · " + reason)
        }
        excluded = gaps
        entries = valid.sorted {
            let a = $0.value(metric) ?? 0, b = $1.value(metric) ?? 0
            if a == b { return $0.id < $1.id }
            return metric.ascending ? a < b : a > b
        }
    }
}

// Compare only like populations. The layer is the longest chain of strictly
// dominating profiles, never an investment grade or a strategy promotion.
struct StrategyRanking {
    struct Profile: Identifiable {
        let id, name, detail: String
        let count: Int
        let net, drawdown, fees, stress, trimmed: Double
        var evidence: RankingEvidence? = nil
        var valid: Bool {
            count >= 2 && fees >= 0 && drawdown >= 0 &&
            [net,drawdown,fees,stress,trimmed].allSatisfy { $0.isFinite && ($0*1e8).isFinite }
        }
        // Quantization avoids non-transitive pairwise epsilon comparisons.
        var criteria: [Double] {
            [net,-drawdown,-fees,stress,trimmed].map { ($0*1e8).rounded() }
        }
        func dominates(_ other: Self) -> Bool {
            let lhs = criteria, rhs = other.criteria
            return lhs != rhs && zip(lhs,rhs).allSatisfy { $0.0 >= $0.1 }
        }
    }
    struct Row: Identifiable {
        let profile: Profile
        let tier: Int
        let superior: String?
        var id: String { profile.id }
    }
    let rows: [Row]
    let pending: [String]

    let differentPairs: Int?
    let pairedEvidence: RankingEvidence?

    init(_ profiles: [Profile], pending: [String] = [], differentPairs: Int? = nil, pairedEvidence: RankingEvidence? = nil) {
        self.pairedEvidence = pairedEvidence
        self.differentPairs = differentPairs
        let unique = Dictionary(grouping:profiles,by:\.id)
        var gaps = pending
        let valid = profiles.filter {
            guard $0.valid, unique[$0.id]?.count == 1 else {
                gaps.append($0.name + " · Kennung oder Kennzahlen nicht eindeutig prüfbar")
                return false
            }
            return true
        }.sorted {
            let a = $0.criteria, b = $1.criteria
            return a == b ? $0.id < $1.id : b.lexicographicallyPrecedes(a)
        }
        var ranked = [Row]()
        for item in valid {
            let best = ranked.filter { $0.profile.dominates(item) }.max { $0.tier < $1.tier }
            ranked.append(Row(profile:item,tier:(best?.tier ?? 0)+1,superior:best?.profile.name))
        }
        rows = ranked.sorted {
            if $0.tier != $1.tier { return $0.tier < $1.tier }
            if $0.profile.name != $1.profile.name { return $0.profile.name < $1.profile.name }
            return $0.id < $1.id
        }
        self.pending = gaps.sorted()
    }

    init(board: StrategyBoard) {
        var gaps = board.excluded
        var values = [Profile]()
        for item in board.entries {
            let label = item.name + " · " + item.source
            guard item.completeCosts, let fees = item.fees, let stress = item.stress else {
                gaps.append(label + " · " + item.diagnosisReason)
                continue
            }
            guard item.count >= 2 else {
                gaps.append(label + " · nur ein Abschluss")
                continue
            }
            values.append(Profile(id:item.id,name:item.name,detail:item.source,count:item.count,
                net:item.net,drawdown:item.drawdown,fees:fees,stress:stress,trimmed:item.trimmed,evidence:item.evidence))
        }
        self.init(values,pending:gaps)
    }

    static func exits(_ study: ShortExitStudy, start: Date, end: Date) -> Self {
        let lower = start.timeIntervalSince1970*1000, upper = end.timeIntervalSince1970*1000
        guard study.start <= lower, lower < upper, study.through >= upper else {
            return Self([],pending:["BTC · Zeitraum nicht vollständig abgedeckt"])
        }
        guard study.total == study.pairs.count, study.equalRisk(doubled:false) != nil,
              study.pairs.allSatisfy({ ($0.closedAt ?? .infinity) < study.through }) else {
            return Self([],pending:["BTC · Paarabgleich, Risiko oder Kosten unvollständig"])
        }
        let pairs = study.pairs.filter { pair in
            guard let end = pair.closedAt else { return false }
            return lower <= end && end < upper
        }
        guard pairs.count >= 2 else {
            return Self([],pending:["BTC · weniger als zwei vollständige Paare"])
        }
        let slice = ShortExitStudy(start:study.start,through:upper,total:pairs.count,pairs:pairs)
        guard let normal = slice.equalRisk(doubled:false), let doubled = slice.equalRisk(doubled:true) else {
            return Self([],pending:["BTC · Mengen im Vergleichsfenster nicht finanzierbar"])
        }
        func profile(_ name: String, _ path: ShortExitStudy.Path, _ stress: ShortExitStudy.Path) -> Profile {
            let best = max(0,path.settlements.map(\.net).max() ?? 0)
            return Profile(id:name,name:name,detail:"BTC Short",count:pairs.count,
                net:path.netPercent,drawdown:path.drawdown,fees:max(0,path.netPercent-stress.netPercent),
                stress:stress.netPercent,trimmed:path.netPercent-best/10,
                evidence:RankingEvidence(path.settlements.map { ($0.at,$0.net) },base:1000,lower:lower,upper:upper))
        }
        let differences = zip(normal.baseline.settlements,normal.candidate.settlements).map {
            (at:$0.0.at, net:$0.1.net - $0.0.net)
        }
        let changed = differences.filter { abs($0.net) > 1e-8 }.count
        return Self([profile("Bisher",normal.baseline,doubled.baseline),
                     profile("Teilausstieg",normal.candidate,doubled.candidate)],differentPairs:changed,
                    pairedEvidence:RankingEvidence(differences,base:1000,lower:lower,upper:upper))
    }
}

// Local observation of the two published BTC paper exits only. No strategy
// parameters, credentials, balances or fills are persisted. Decisions expire
// at UTC midnight. A refresh never fills in a missed decision retrospectively.
struct ExitMonitor {
    static let key = "meridian.publicExitMonitor.v1"
    static let day = 86400000.0
    static let horizon = 42*day
    static let epsilon = 1e-8

    enum Reason: String, Codable {
        case history, coverage, weekly, cost, drawdown, candidate
        var title: String {
            switch self {
            case .history: return "Noch keine 42 vollständigen Tage"
            case .coverage: return "Mindestens ein Wochenblock ohne Paarabschluss"
            case .weekly: return "Kein durchgehender Vorteil in allen sechs Blöcken"
            case .cost: return "Vorteil oder Gewinn im Gebührenstress nicht stabil"
            case .drawdown: return "Größerer Rückgang beim Teilausstieg"
            case .candidate: return "Alle Vergleichsbedingungen erfüllt"
            }
        }
    }
    struct Decision: Codable, Equatable {
        let recorded, through: Double
        let reason: Reason
        var start: Double { floor(recorded/day)*day }
        var valid: Bool {
            recorded.isFinite && recorded >= 1796310000000 && recorded <= 8.64e15 &&
            through >= start && through <= recorded && recorded-through < day &&
            (reason != .candidate || start-horizon >= 1796310000000)
        }
    }

    static func assess(_ study: ShortExitStudy, now: Double) -> Reason? {
        let end = floor(now/day)*day, lower = end-horizon
        guard now.isFinite, study.start == 1796310000000, study.through >= end, study.through <= now,
              study.total == study.pairs.count, study.equalRisk(doubled:false) != nil,
              study.pairs.allSatisfy({ ($0.closedAt ?? .infinity) < study.through }) else { return nil }
        guard study.start <= lower else { return .history }
        let rows = study.pairs.filter { ($0.closedAt ?? 0) >= lower && ($0.closedAt ?? 0) < end }
        guard rows.count >= 6 else { return .coverage }
        let slice = ShortExitStudy(start:study.start,through:end,total:rows.count,pairs:rows)
        for stress in [false,true] {
            guard let result = slice.equalRisk(doubled:stress) else { return nil }
            let differences = zip(result.baseline.settlements,result.candidate.settlements)
                .map { (at:$0.0.at,net:$0.1.net-$0.0.net) }
            guard let evidence = RankingEvidence(differences,base:1000,lower:lower,upper:end) else { return nil }
            guard evidence.empty == 0 else { return .coverage }
            guard evidence.positive == 6 else { return stress ? .cost : .weekly }
            guard let low = result.sensitivity?.lowerBound, low > epsilon,
                  result.candidate.netPercent > epsilon else { return .cost }
            guard result.candidate.drawdown <= result.baseline.drawdown + epsilon else { return .drawdown }
        }
        return .candidate
    }

    static func load(now: Double, defaults: UserDefaults = .standard) -> [Decision]? {
        guard let raw = defaults.data(forKey:key) else { return [] }
        guard let log = try? JSONDecoder().decode([Decision].self,from:raw), log.count <= 180,
              log.allSatisfy({ $0.valid && $0.recorded <= now }),
              zip(log,log.dropFirst()).allSatisfy({ $0.start < $1.start }) else { return nil }
        return log.filter { $0.start > floor(now/day)*day-180*day }
    }

    static func record(_ report: Report, now: Date, defaults: UserDefaults = .standard) {
        let stamp = now.timeIntervalSince1970*1000
        guard Gate.monitoring(report.date,now:now), let study = report.shortExits,
              study.through <= report.at, var log = load(now:stamp,defaults:defaults),
              log.last?.start != floor(stamp/day)*day,
              let reason = assess(study,now:stamp) else { return }
        let next = Decision(recorded:stamp,through:study.through,reason:reason)
        guard next.valid else { return }
        log.append(next)
        if let data = try? JSONEncoder().encode(log) { defaults.set(data,forKey:key) }
    }

    struct Result {
        let count, changed, missed: Int
        let normal, doubled: ShortExitStudy.MatchedResult?
    }

    // Only matched entries after the recorded observation, using the same
    // quantity and capital check as the reference. Reconcile from the report.
    static func compare(_ study: ShortExitStudy, log: [Decision], now: Double) -> Result? {
        guard let first = log.first, log.count <= 180,
              log.allSatisfy({ $0.valid && $0.recorded <= now && $0.through <= study.through }),
              Set(log.map(\.start)).count == log.count, first.start == log.map(\.start).min(),
              assess(study,now:now) != nil else { return nil }
        let days = Dictionary(uniqueKeysWithValues:log.map { ($0.start,$0) })
        var rows = [ShortExitStudy.Pair](), missed = 0, changed = 0
        for p in study.pairs where p.id > first.recorded {
            guard let decision = days[floor(p.id/day)*day], decision.recorded < p.id else {
                missed += 1
                continue
            }
            if decision.reason == .candidate {
                rows.append(p)
                changed += 1
            } else {
                rows.append(.init(id:p.id,control:p.control,trial:p.control,controlFee:p.controlFee,
                                  trialFee:p.controlFee,partial:false,riskUSDT:p.riskUSDT,
                                  notional:p.notional,closedAt:p.closedAt))
            }
        }
        let slice = ShortExitStudy(start:study.start,through:study.through,total:rows.count,pairs:rows)
        let normal = slice.equalRisk(doubled:false), doubled = slice.equalRisk(doubled:true)
        guard rows.isEmpty || (normal != nil && doubled != nil) else { return nil }
        return Result(count:rows.count,changed:changed,missed:missed,normal:normal,doubled:doubled)
    }
}

// Spot returns use the same complete hourly candles as the selected chart.
struct CoinHeat {
    let total: Double
    let tiles: [Double]
    let bars: [Candle]

    init?(_ source: [Candle], hours: Int, now: Date) {
        let end = SpotLink.end(now)
        guard [24,168].contains(hours), source.count >= hours,
              Gate.monitoring(end,now:now) else { return nil }
        let rows = Array(source.suffix(hours))
        for (i,c) in rows.enumerated() {
            guard c.id == end.addingTimeInterval(Double(i-hours)*3600),
                  [c.open,c.high,c.low,c.close].allSatisfy({ $0.isFinite && $0 > 0 }),
                  c.high >= max(c.open,c.close), c.low <= min(c.open,c.close) else { return nil }
        }
        let width = hours == 24 ? 4 : 24
        let changes = stride(from:0,to:hours,by:width).map { i in
            (rows[i+width-1].close / rows[i].open - 1) * 100
        }
        let result = (rows[hours-1].close / rows[0].open - 1) * 100
        guard result.isFinite, changes.allSatisfy({ $0.isFinite }) else { return nil }
        total = result
        tiles = changes
        bars = rows
    }
}

// Operational display only. Thresholds never include the hour being evaluated.
struct HourlyActivity {
    let move: Double
    let priceSpike: Bool
    var multiple: Double? = nil
    var volumeSpike: Bool? = nil

    private static func reference(_ values: [Double]) -> (median:Double, limit:Double) {
        // Exactly 167 observations, hence an odd count.
        let middle = values.count / 2
        let median = values.sorted()[middle]
        let mad = values.map { abs($0 - median) }.sorted()[middle]
        return (median, median + 4 * mad)
    }

    init?(_ source: [Candle], now: Date) {
        guard let rows = CoinHeat(source,hours:168,now:now)?.bars, let last = rows.last else { return nil }
        let history = rows.dropLast()
        let moves = history.map { abs(($0.close / $0.open - 1) * 100) }
        let change = (last.close / last.open - 1) * 100
        guard change.isFinite, moves.allSatisfy({ $0.isFinite }) else { return nil }
        let limit = Self.reference(moves).limit
        guard limit.isFinite else { return nil }
        move = change
        priceSpike = abs(change) >= max(1,limit)

        let amounts = history.compactMap(\.turnoverUSDT)
        guard amounts.count == history.count, amounts.allSatisfy({ $0.isFinite && $0 >= 0 }),
              let latest = last.turnoverUSDT, latest.isFinite, latest >= 0 else { return }
        let ref = Self.reference(amounts)
        guard ref.median > 0, ref.limit.isFinite, (latest / ref.median).isFinite else { return }
        multiple = latest / ref.median
        volumeSpike = latest >= ref.limit && latest / ref.median >= 2
    }
}

struct MarketBoard {
    struct Quote: Identifiable {
        let id: String
        let move, turnover: Double
        let close: Date
    }
    struct Tile: Identifiable {
        let id: String
        let quote: Quote?
        let weight: Double?
    }
    private struct Raw: Decodable {
        let symbol, openPrice, lastPrice, quoteVolume: String
        let openTime, closeTime: Int64
        let count: Int
    }
    let fetched: Date
    let prices: [String:Quote]

    init(data: Data, now: Date) throws {
        let rows = try JSONDecoder().decode([Raw].self,from:data)
        guard !Gate.depotOnly(at:now), rows.count <= 10000 else { throw Failure.invalid }
        var result = [String:Quote]()
        var seen = Set<String>()
        for r in rows where r.symbol.hasSuffix("USDT") {
            let code = String(r.symbol.dropLast(4))
            guard !code.isEmpty, code.count <= 24, code.allSatisfy({ $0.isLetter || $0.isNumber }),
                  seen.insert(code).inserted else { result[code] = nil; continue }
            let close = Date(timeIntervalSince1970:Double(r.closeTime)/1000)
            let span = close.timeIntervalSince1970 - Double(r.openTime)/1000
            guard (0..<180).contains(now.timeIntervalSince(close)), abs(span-86400) <= 60,
                  r.count > 0, let volume = Double(r.quoteVolume), volume.isFinite, volume > 0,
                  let open = Double(r.openPrice), let last = Double(r.lastPrice),
                  open.isFinite, open > 0, last.isFinite, last > 0 else { continue }
            let move = (last/open-1)*100
            guard move.isFinite else { continue }
            result[code] = Quote(id:code,move:move,turnover:volume,close:close)
        }
        guard !result.isEmpty else { throw Failure.invalid }
        prices = result
        fetched = now
    }

    private init(fetched: Date, prices: [String:Quote]) {
        self.fetched = fetched
        self.prices = prices
    }
    func current(_ now: Date) -> MarketBoard? {
        guard (0..<180).contains(now.timeIntervalSince(fetched)) else { return nil }
        let rows = prices.filter { (0..<180).contains(now.timeIntervalSince($0.value.close)) }
        return rows.isEmpty ? nil : MarketBoard(fetched:fetched,prices:rows)
    }
    static func parse(_ data: Data) async throws -> MarketBoard {
        try MarketBoard(data:data,now:Date())
    }
    func relative(_ quote: Quote) -> Double? {
        guard let btc = prices["BTC"], abs(btc.close.timeIntervalSince(quote.close)) <= 60 else { return nil }
        return quote.move - btc.move
    }
    var top: [Tile] {
        let leaders = prices.values.sorted {
            $0.turnover == $1.turnover ? $0.id < $1.id : $0.turnover > $1.turnover
        }.prefix(50)
        return leaders.sorted {
            $0.move == $1.move ? $0.id < $1.id : $0.move > $1.move
        }.map { Tile(id:$0.id,quote:$0,weight:nil) }
    }
    func wallet(_ holdings: [Depot.Holding], total: Double?) -> [Tile] {
        guard let total, total.isFinite, total > 0,
              Set(holdings.map(\.symbol)).count == holdings.count,
              holdings.allSatisfy({ ($0.usd ?? -1) >= 0 }),
              abs(holdings.compactMap(\.usd).reduce(0,+)-total) < 0.000001 * total else { return [] }
        return holdings.compactMap { h -> Tile? in
            guard let usd = h.usd, usd > 0 else { return nil }
            return Tile(id:h.symbol,quote:prices[h.symbol],weight:usd/total)
        }.sorted { ($0.weight ?? 0) > ($1.weight ?? 0) }
    }
}

// Descriptive snapshots only. No account IDs, position sizes or order interface.
struct SpotRadar {
    struct Row: Identifiable {
        let id: String
        let move, advantage: Double
    }
    let leaders, laggards: [Row]
    let compared, rising: Int
    let btc: Double?
    var recovery: Bool { (btc ?? 0) > 0 && compared >= 10 && rising * 2 > compared }
    init(_ board: MarketBoard) {
        let rows = board.top.compactMap { tile -> Row? in
            guard tile.id != "BTC", let q = tile.quote, let lead = board.relative(q) else { return nil }
            return Row(id:q.id,move:q.move,advantage:lead)
        }
        btc = board.prices["BTC"]?.move
        compared = rows.count
        rising = rows.filter { $0.move > 0 }.count
        leaders = Array(rows.filter { $0.move > 0 && $0.advantage > 0 }.prefix(3))
        laggards = Array(rows.reversed().filter { $0.move < 0 && $0.advantage < 0 }.prefix(3))
    }
    var watch: [Row] { leaders + (recovery ? laggards : []) }
}

struct FlowCheck {
    let symbol: String
    let end: Date
    let change, previous, ratio: Double
    static let base = "https://data-api.binance.vision/api/v3/klines"
    static func path(_ symbol:String, now:Date) -> String? {
        guard Gate.monitoring(now,now:now), (1...24).contains(symbol.utf8.count),
              symbol.utf8.allSatisfy({ (65...90).contains($0) || (48...57).contains($0) }),
              now.timeIntervalSince1970 < 4102444800 else { return nil }
        let t = Int64(SpotLink.end(now).timeIntervalSince1970)*1000
        return base+"?interval=1h&limit=28&symbol=\(symbol)USDT&startTime=\(t-100800000)&endTime=\(t-1)"
    }
    static func allows(_ url:String, now:Date) -> Bool {
        guard let pair = URLComponents(string:url)?.queryItems?.first(where: { $0.name == "symbol" })?.value,
              pair.hasSuffix("USDT") else { return false }
        return path(String(pair.dropLast(4)),now:now) == url
    }
    static func retry(_ error: Error) -> Bool {
        guard let e = error as? URLError else { return false }
        return [.timedOut,.networkConnectionLost,.cannotConnectToHost].contains(e.code)
    }
    init(_ data:Data,symbol:String,now:Date) throws {
        let end = SpotLink.end(now)
        let start = end.addingTimeInterval(-28*3600)
        let bars = try Candle.decode(data,from:start,to:end,now:now)
        guard bars.count == 28, let raw = try JSONSerialization.jsonObject(with:data) as? [[Any]] else { throw Failure.invalid }
        var values = [Double]()
        for (i,r) in raw.enumerated() {
            guard r.count >= 8, let close = r[6] as? NSNumber,
                  close.doubleValue == bars[i].id.timeIntervalSince1970*1000 + 3599999,
                  let amount = r[7] as? String, let volume = Double(amount),
                  volume.isFinite, volume >= 0 else { throw Failure.invalid }
            values.append(volume)
        }
        let baseline = values.prefix(24).reduce(0,+)/6
        let recent = values.suffix(4).reduce(0,+)
        let change = (bars[27].close/bars[24].open-1)*100
        let previous = (bars[23].close/bars[20].open-1)*100
        guard baseline.isFinite, baseline > 0, (recent/baseline).isFinite,
              change.isFinite, previous.isFinite else { throw Failure.invalid }
        self.symbol = symbol
        self.end = end
        self.change = change
        self.previous = previous
        self.ratio = recent/baseline
    }
}

// Public USD-M mark prices and open interest. This model never receives an
// account, a Pionex position or a stop. Its cells are illustrative scenarios.
struct LiquidationMap {
    struct Cell {
        let column: Int
        let price, intensity: Double
        let long: Bool
    }
    let coin: String
    let hours: Int
    let through: Date
    let candles: [Candle]
    let cells: [Cell]
    let low, high: Double

    // Request one spare completed hour in case the most recent OI observation
    // has not yet been published. The 24-hour warm-up is never displayed.
    struct Window {
        let coin: String
        let hours: Int
        let end: Int64
        var start: Int64 { end - Int64(hours + 25) * 3_600_000 }
        init(coin: String, hours: Int, now: Date) throws {
            guard SpotLink.coins.contains(coin), [24,168].contains(hours),
                  now.timeIntervalSince1970.isFinite, now.timeIntervalSince1970 < 4_102_444_800,
                  Gate.monitoring(now.addingTimeInterval(-Double(hours + 25)*3600), now:now),
                  Gate.allows(.monitoring,for:.operations,now:now) else { throw Failure.invalid }
            self.coin = coin
            self.hours = hours
            end = Int64(SpotLink.end(now).timeIntervalSince1970) * 1000
        }
        func url(interest: Bool) throws -> URL {
            let resource = interest ? "/futures/data/openInterestHist" : "/fapi/v1/markPriceKlines"
            let period = interest ? "period" : "interval"
            let count = hours + (interest ? 26 : 25)
            let last = interest ? end : end - 1
            let query = "?symbol=\(coin)USDT&\(period)=1h&limit=\(count)&startTime=\(start)&endTime=\(last)"
            guard let url = URL(string:"https://fapi.binance.com" + resource + query) else { throw Failure.invalid }
            return url
        }
    }

    #if canImport(JavaScriptCore)
    static func load(coin: String, hours: Int, now: Date) async throws -> LiquidationMap {
        let window = try Window(coin:coin,hours:hours,now:now)
        guard now <= Date(), Date().timeIntervalSince(now) < 3600 else { throw Failure.invalid }
        async let marks = Reader.liquidationSeries(window,interest:false)
        async let interest = Reader.liquidationSeries(window,interest:true)
        let pair = try await (marks,interest)
        try Task.checkCancellation()
        return try decode(window,marks:pair.0,interest:pair.1,now:Date())
    }
    #endif

    private struct Observation: Decodable {
        let symbol, sumOpenInterest: String
        let timestamp: Int64
    }

    static func decode(_ w: Window, marks: Data, interest: Data, now: Date) throws -> LiquidationMap {
        guard marks.count <= 262144, interest.count <= 262144,
              let rows = try JSONSerialization.jsonObject(with:marks) as? [[Any]],
              (w.hours+24...w.hours+25).contains(rows.count) else { throw Failure.invalid }
        let points = try JSONDecoder().decode([Observation].self,from:interest)
        guard (w.hours+25...w.hours+26).contains(points.count) else { throw Failure.invalid }
        let first = Date(timeIntervalSince1970:Double(w.start)/1000)
        let last = first.addingTimeInterval(Double(rows.count)*3600)
        for (index,row) in rows.enumerated() {
            guard row.count == 12, row[1...4].allSatisfy({ $0 is String }),
                  let close = row[6] as? NSNumber,
                  close.doubleValue == Double(w.start + Int64(index+1)*3_600_000-1)
            else { throw Failure.invalid }
        }
        let bars = try Candle.decode(marks,from:first,to:last,now:now)
        guard bars.allSatisfy({ $0.low >= 1e-10 && $0.high <= 1e12 }) else { throw Failure.invalid }
        var levels: [Double] = []
        for (i,p) in points.enumerated() {
            guard p.symbol == w.coin+"USDT", p.timestamp == w.start + Int64(i)*3_600_000,
                  Double(p.timestamp) <= now.timeIntervalSince1970*1000,
                  let amount = Double(p.sumOpenInterest), amount.isFinite, (1e-10...1e18).contains(amount)
            else { throw Failure.invalid }
            levels.append(amount)
        }
        let n = min(levels.count-1,bars.count)
        let through = first.addingTimeInterval(Double(n)*3600)
        guard Gate.monitoring(through,now:now), now.timeIntervalSince(through) < 7200 else { throw Failure.invalid }
        let visible = Array(bars[(n-w.hours)..<n])
        var cells: [Cell] = []
        var active: [Zone] = []
        let begin = n-w.hours-24
        let baseline = levels[begin]
        for i in begin..<n {
            let bar = bars[i]
            // Only older cohorts were exposed during this candle. New interest
            // becomes knowable at its close, never at its open.
            active.removeAll { $0.long ? bar.low <= $0.price : bar.high >= $0.price }
            let delta = levels[i+1]-levels[i]
            if delta < 0 {
                let fraction = levels[i+1]/levels[i]
                for j in active.indices { active[j].size *= fraction }
            } else if delta > 0 {
                // Both counterparties, same three hypothetical isolated leverage
                // levels per side. 0.5% maintenance, no extra collateral or fees.
                for leverage in [10.0,25.0,50.0] {
                    let down = bar.close * (1-1/leverage) / 0.995
                    let up = bar.close * (1+1/leverage) / 1.005
                    active.append(Zone(price:down,long:true,size:delta/3))
                    active.append(Zone(price:up,long:false,size:delta/3))
                }
            }
            if i >= n-w.hours {
                cells += column(active,index:i-(n-w.hours),baseline:baseline)
            }
        }
        let minimum = min(visible.map(\.low).min()!,cells.map(\.price).min() ?? .infinity)
        let maximum = max(visible.map(\.high).max()!,cells.map(\.price).max() ?? 0)
        let pad = max((maximum-minimum)*0.035,maximum*0.003)
        return LiquidationMap(coin:w.coin,hours:w.hours,through:through,candles:visible,
                              cells:cells,low:max(0,minimum-pad),high:maximum+pad)
    }

    private struct Zone {
        let price: Double
        let long: Bool
        var size: Double
    }
    // Fixed logarithmic 0.3% bins independent of all later prices. The initial
    // OI sets a constant intensity scale, so reductions remain visible.
    private static func column(_ active: [Zone], index: Int, baseline: Double) -> [Cell] {
        var result: [Cell] = []
        for side in [true,false] {
            var bins: [Int:(amount:Double,value:Double)] = [:]
            for z in active where z.long == side && z.size > 1e-24 {
                let key = Int(floor(log(z.price)/log(1.003)))
                let old = bins[key] ?? (0,0)
                bins[key] = (old.0+z.size,old.1+z.price*z.size)
            }
            for key in bins.keys.sorted() {
                guard let b = bins[key] else { continue }
                result.append(Cell(column:index, price:b.value/b.amount,
                                   intensity:min(1,100*b.amount/baseline),long:side))
            }
        }
        return result
    }
}

extension Reader {
    // No password parameter. Restrict host, symbol, time span and response size
    // independently of the credential-bearing Reader.read path.
    static func liquidationSeries(_ window: LiquidationMap.Window, interest: Bool) async throws -> Data {
        try Task.checkCancellation()
        let url = try window.url(interest:interest)
        let request = URLRequest(url:url,cachePolicy:.reloadIgnoringLocalCacheData,timeoutInterval:14)
        let (bytes,response) = try await session.bytes(for:request)
        guard let http = response as? HTTPURLResponse, http.url == url,
              http.statusCode == 200, http.expectedContentLength <= 262144 else { throw Failure.invalid }
        var data = Data()
        for try await byte in bytes {
            guard data.count < 262144 else { throw Failure.invalid }
            data.append(byte)
        }
        return data
    }
}

enum PaperOrder: String, CaseIterable {
    case net = "Netto", risk = "Rückgang", trades = "Abschlüsse"
    func metric(_ a:Account) -> Double? {
        switch self {
        case .net: return a.netPct
        case .risk: return a.maxDD.map { abs($0) }
        case .trades: return a.closed.map { Double($0) }
        }
    }
    func sorted(_ rows:[Account], minimum:Int) -> [Account] {
        rows.filter { ($0.closed ?? 0) >= minimum && metric($0)?.isFinite == true &&
            $0.operation != "retired" && $0.operation != "stopped" && $0.group == "V12"
        }.sorted { a,b in
            guard let x = metric(a), let y = metric(b), x != y else { return a.id < b.id }
            return self == .risk ? x < y : x > y
        }
    }
}

struct PaperMonth {
    static var calendar:Calendar {
        var c = Calendar(identifier:.gregorian)
        c.timeZone = TimeZone(identifier:"Europe/Vienna")!
        c.locale = Locale(identifier:"de_AT")
        c.firstWeekday = 2
        return c
    }
    struct Day: Identifiable {
        let id:Date
        let partial:Bool
        let trades:[Trade]
        var net:Double? { trades.isEmpty ? nil : trades.reduce(0){ $0 + $1.net } }
    }
    let first:Date
    let padding:Int
    let days:[Day]
    let previous, next:Date?
    init(_ ledger:ClosedPeriod, selection:Date?) {
        let c = Self.calendar
        let focus = min(ledger.end,max(ledger.start,selection ?? ledger.end))
        let month = c.dateInterval(of:.month,for:focus)!
        first = month.start
        padding = (c.component(.weekday,from:month.start)+5)%7
        previous = ledger.start < month.start ? month.start.addingTimeInterval(-1) : nil
        next = ledger.end >= month.end ? month.end : nil
        let grouped = Dictionary(grouping:ledger.trades) { c.startOfDay(for:Date(timeIntervalSince1970:$0.at/1000)) }
        days = (0..<c.range(of:.day,in:.month,for:focus)!.count).compactMap { offset in
            guard let day = c.date(byAdding:.day,value:offset,to:month.start),
                  let end = c.date(byAdding:.day,value:1,to:day),
                  day <= ledger.end, end > ledger.start else { return nil }
            return Day(id:day,partial:day < ledger.start || end > ledger.end,trades:grouped[day] ?? [])
        }
    }
    static func today(_ ledger:ClosedPeriod, now:Date) -> Double? {
        guard ledger.end <= now, calendar.isDate(ledger.end,inSameDayAs:now) else { return nil }
        return ledger.trades.filter { $0.at >= calendar.startOfDay(for:now).timeIntervalSince1970*1000 }.reduce(0){ $0 + $1.net }
    }
    static func factor(_ trades:[Trade]) -> Double? {
        let loss = trades.reduce(0.0){ $0 - min($1.net,0) }
        let gain = trades.reduce(0.0){ $0 + max($1.net,0) }
        guard loss > 0, loss.isFinite, (gain/loss).isFinite else { return nil }
        return gain/loss
    }
}

enum MarketLight:Int {
    case bear, sideways, bull
    init?(_ pulse: MarketPulse, fetched:Date, now:Date, failed:Bool) {
        guard pulse.usable(fetched:fetched,now:now,failed:failed) else { return nil }
        switch pulse.phase {
        case "bull": self = .bull
        case "bear": self = .bear
        default: self = .sideways
        }
    }
}

struct HourlyComparison: Identifiable {
    let id:Date
    let portfolio, bitcoin:Double
    let segment:Int
    let snapshot:Date

    // Count only absent UTC closes between observed endpoints, not segment boundaries.
    static func missingHours(_ rows:[Self]) -> Int {
        guard let first = rows.first, let last = rows.last else { return 0 }
        return max(0,Int(last.id.timeIntervalSince(first.id)/3600) + 1 - rows.count)
    }

    static func selected(_ rows:[Self], at time:Date?) -> Self? {
        guard let time else { return rows.last }
        guard let right = rows.firstIndex(where:{ $0.id >= time }) else { return nil }
        if rows[right].id == time { return rows[right] }
        guard right > 0, rows[right-1].segment == rows[right].segment else { return nil }
        return time.timeIntervalSince(rows[right-1].id) < rows[right].id.timeIntervalSince(time) ? rows[right-1] : rows[right]
    }
    static func match(_ samples:[DailyReturn], _ closes:[DailyReturn]) -> [Self] {
        let series = HistorySegments(samples).samples
        var output = [Self]()
        var index = 0, part = 0, lastSegment = -1
        var base:(Double,Double)?
        guard zip(samples,samples.dropFirst()).allSatisfy({ $0.0.at < $0.1.at }),
              zip(closes,closes.dropFirst()).allSatisfy({ $0.0.at < $0.1.at }) else { return [] }
        for close in closes {
            while index < series.count && series[index].point.at <= close.at { index += 1 }
            guard index > 0 else { continue }
            let sample = series[index-1], point = sample.point
            guard close.at.truncatingRemainder(dividingBy:3600000) == 0,
                  close.at-point.at <= 900000, point.value.isFinite, point.value > 0,
                  close.value.isFinite, close.value > 0 else { continue }
            if base == nil { base = (point.value,close.value) }
            guard let base else { continue }
            let p = (point.value/base.0-1)*100, b = (close.value/base.1-1)*100
            guard p.isFinite, b.isFinite else { continue }
            if let last = output.last, sample.segment != lastSegment || close.date.timeIntervalSince(last.id) != 3600 { part += 1 }
            output.append(Self(id:close.date,portfolio:p,bitcoin:b,segment:part,snapshot:point.date))
            lastSegment = sample.segment
        }
        return output
    }
}

// Read-only evidence. The time of observation is distinct from the UTC day it describes.
struct ObservedPhase: Identifiable {
    let id: Double
    let name: String
    let expires: Double
    static func history(_ stamps: [PhaseStamp], through end: Double) -> [Self] {
        let groups = Dictionary(grouping: stamps.filter { $0.valid && $0.known <= end }, by: \.known)
        return groups.keys.sorted().compactMap { time -> Self? in
            guard let group = groups[time] else { return nil }
            let phases = Set(group.compactMap { $0.normalized })
            let expiry = group.map { min($0.day + 48 * PhaseStamp.hour, ($0.fetched ?? $0.known) + 30 * PhaseStamp.hour) }.min() ?? time
            return Self(id:time, name:phases.count == 1 ? (phases.first ?? "unknown") : "unknown", expires:expiry)
        }
    }
}

struct PhaseChanges {
    struct Result {
        var count = 0
        var mean = 0.0
        mutating func record(_ change: Double) {
            count += 1
            mean += (change - mean) / Double(count)
        }
    }
    private(set) var changes = [String:Result]()
    private(set) var skipped = 0
    init(_ samples:[DailyReturn], history:[ObservedPhase], through end:Double) {
        guard samples.allSatisfy({ $0.at.isFinite && $0.at <= end && $0.value.isFinite && $0.value > 0 }),
              zip(samples,samples.dropFirst()).allSatisfy({ $0.0.at < $0.1.at }) else { return }
        let hour = PhaseStamp.hour
        var closes = [Double:HistorySegments.Sample]()
        for sample in HistorySegments(samples).samples {
            let close = (sample.point.at/hour).rounded(.up)*hour
            if close <= end && close-sample.point.at <= 900000 { closes[close] = sample }
        }
        let times = closes.keys.sorted()
        var index = 0
        for (start,finish) in zip(times,times.dropFirst()) {
            guard finish-start == hour, let a = closes[start], let b = closes[finish],
                  a.segment == b.segment else { skipped += 1; continue }
            while index < history.count && history[index].id < a.point.at { index += 1 }
            let prior = index > 0 ? history[index-1] : nil
            let key = (prior?.expires ?? 0) > a.point.at ? (prior?.name ?? "unknown") : "unknown"
            let change = (b.point.value/a.point.value - 1) * 100
            guard change.isFinite else { skipped += 1; continue }
            changes[key, default:Result()].record(change)
        }
    }
}

struct RiskPriority {
    let count: Int
    let nearest: Depot.Risk.Alert
    init?(_ alerts:[Depot.Risk.Alert], threshold:Int) {
        let active = alerts.filter { $0.distance.isFinite && $0.distance < Double(threshold) }
        guard let closest = active.min(by:{ $0.distance < $1.distance }) else { return nil }
        count = active.count
        nearest = closest
    }
}

// The chart is rebased to zero percent. Restore its 100-based levels before
// computing returns. Only adjacent matched closes can form a comparable pair.
struct MatchedPhaseStats {
    struct Pair {
        var portfolio = PhaseChanges.Result()
        var bitcoin = PhaseChanges.Result()
    }
    private(set) var changes = [String:Pair]()
    private(set) var portfolioLoss = 0.0
    private(set) var bitcoinLoss = 0.0
    private(set) var pairs = 0

    init(_ rows:[HourlyComparison], history:[ObservedPhase]) {
        var portfolioHigh = 0.0
        var bitcoinHigh = 0.0
        var index = 0
        for (a,b) in zip(rows,rows.dropFirst()) {
            let p = a.portfolio + 100, q = b.portfolio + 100
            let x = a.bitcoin + 100, y = b.bitcoin + 100
            let dp = (q / p - 1) * 100
            let db = (y / x - 1) * 100
            guard a.segment == b.segment, b.id.timeIntervalSince(a.id) == 3600,
                  [p,q,x,y].allSatisfy({ $0.isFinite && $0 > 0 }),
                  dp.isFinite, db.isFinite else {
                portfolioHigh = 0
                bitcoinHigh = 0
                continue
            }
            portfolioHigh = max(portfolioHigh,max(p,q))
            bitcoinHigh = max(bitcoinHigh,max(x,y))
            portfolioLoss = max(portfolioLoss,(1-q/portfolioHigh)*100)
            bitcoinLoss = max(bitcoinLoss,(1-y/bitcoinHigh)*100)
            let start = a.snapshot.timeIntervalSince1970 * 1000
            while index < history.count && history[index].id < start { index += 1 }
            let prior = index > 0 ? history[index-1] : nil
            let key = (prior?.expires ?? 0) > start ? (prior?.name ?? "unknown") : "unknown"
            changes[key,default:Pair()].portfolio.record(dp)
            changes[key,default:Pair()].bitcoin.record(db)
            pairs += 1
        }
    }
}

// Local to the visible cockpit. Distances are observations, never interpolated.
struct CockpitRisk {
    struct Point: Identifiable, Equatable {
        let id: Double
        let distance: Double
        let instrument: String
        let source: String
        var date: Date { Date(timeIntervalSince1970:id/1000) }
    }
    private(set) var points = [Point]()
    mutating func record(_ point:Point?) {
        guard let point, point.id.isFinite, point.id > 0, point.distance.isFinite else { return }
        if let last = points.last {
            guard last.id <= point.id else { return }
            if last.id == point.id { points.removeLast() }
        }
        points.append(point)
        if points.count > 60 { points.removeFirst(points.count-60) }
    }

    // Percentage-point difference over the final continuous set of matched closes.
    static func lead(_ rows:[HourlyComparison]) -> Double? {
        guard let end = rows.last else { return nil }
        let start = (rows.lastIndex(where:{ $0.segment != end.segment }) ?? -1) + 1
        guard start < rows.count - 1 else { return nil }
        let first = rows[start]
        let levels = [first.portfolio,first.bitcoin,end.portfolio,end.bitcoin].map { 100 + $0 }
        guard levels.allSatisfy({ $0.isFinite && $0 > 0 }) else { return nil }
        let value = 100 * (levels[2]/levels[0] - levels[3]/levels[1])
        return value.isFinite ? value : nil
    }
}
