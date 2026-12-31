import Foundation

/// Session-only read model. Pionex does not supply stable position IDs.
/// One incident groups all alerts of the same symbol, side and kind.
struct RiskCenter {
    struct Key: Hashable {
        let symbol, side, kind: String
    }
    struct Incident: Identifiable {
        let id: Key
        let distance: Double
        let count: Int
        let checked: Double
        var seen: Bool
    }
    struct Change: Identifiable {
        enum Action: String {
            case opened = "Neue Warnung"
            case worse = "Risiko gestiegen"
            case seen = "Gelesen"
            case cleared = "Nicht mehr gemeldet"
            case unavailable = "Prüfung offen"
            case recovered = "Prüfung wieder verfügbar"
        }
        let id = UUID()
        let key: Key?
        let action: Action
        let at: Date
    }
    enum Status { case unknown, incomplete, expired, alert, clear, conflict }
    private(set) var changes: [Change] = []
    private(set) var incidents: [Key:Incident] = [:]
    private(set) var checked: Double?
    private(set) var received: Date?
    private(set) var durationMS: Int?
    private(set) var complete = false
    private(set) var available = false
    private(set) var conflict = false
    private var lastGroups: [Key:[Double]] = [:]
    private var lastCount: Int?
    private var lastFull = false
    private var localOnly = false

    // A server snapshot may omit an independently observed hazard. Never
    // manufacture server incidents, position IDs or counts from local rows.
    struct LocalWarning {
        let at, distance: Double
        let noticeID: UUID
        func fresh(_ now: Date) -> Bool {
            let age = now.timeIntervalSince1970 * 1000 - at
            return age >= 0 && age < 900_000
        }
    }
    private(set) var localWarning: LocalWarning?
    private mutating func observe(_ futures: Depot.Futures?, at now: Date) {
        guard let futures,
              Gate.depotDate(Date(timeIntervalSince1970:futures.observed/1000), now:now),
              now.timeIntervalSince1970 * 1000 - futures.observed < 900_000,
              let worst = futures.rows.map(\.distance).filter({ $0.isFinite && $0 < 10 }).min(),
              futures.observed >= (localWarning?.at ?? 0) else { return }
        let previous = localWarning
        let repeatID = previous.flatMap { $0.fresh(now) && worst >= $0.distance ? $0.noticeID : nil }
        localWarning = LocalWarning(at:futures.observed, distance:worst, noticeID:repeatID ?? UUID())
    }
    var unread: Int { incidents.values.filter { !$0.seen }.count }

    // Generic foreground notice only. Reading a notice does not resolve an incident.
    func notice(at now: Date) -> UUID? {
        guard status(now) == .alert else { return nil }
        let localID = localWarning.flatMap { $0.fresh(now) ? $0.noticeID : nil }
        if let localID { return localID }
        return changes.first { change in
            guard change.action == .opened || change.action == .worse,
                  let key = change.key, let current = incidents[key] else { return false }
            return !current.seen && current.checked == checked
        }?.id
    }
    func status(_ now: Date) -> Status {
        if let localWarning {
            if localWarning.fresh(now) { return .alert }
            if reportStatus(now) == .clear { return .incomplete }
        }
        return reportStatus(now)
    }
    func reportStatus(_ now: Date) -> Status {
        if conflict { return .conflict }
        guard available, let checked else { return .unknown }
        let age = now.timeIntervalSince1970 * 1000 - checked
        guard age >= 0, age < (localOnly ? 900_000 : 1_800_000) else { return .expired }
        if incidents.values.contains(where: { $0.checked == checked }) { return .alert }
        return complete ? .clear : .incomplete
    }
    func confirmed(_ item: Incident, now: Date) -> Bool {
        reportStatus(now) == .alert && item.checked == checked
    }
    private mutating func record(_ action: Change.Action, _ key: Key?, _ at: Date) {
        changes.insert(Change(key: key, action: action, at: at), at: 0)
        if changes.count > 50 { changes.removeLast() }
    }
    mutating func acknowledge(_ item: Incident, now: Date) {
        guard var current = incidents[item.id], current.checked == item.checked,
              !current.seen, confirmed(current, now: now) else { return }
        current.seen = true
        incidents[item.id] = current
        record(.seen, item.id, now)
    }

    /// False means the response must not replace the displayed depot.
    @discardableResult
    mutating func ingest(_ risk: Depot.Risk?, at now: Date, elapsedMS: Int,
                         futures: Depot.Futures? = nil) -> Bool {
        let priorCheck = checked
        let priorWarning = localWarning
        observe(futures,at:now)
        durationMS = max(0,elapsedMS)
        let wasAvailable = available
        available = false
        complete = false
        guard let risk, Gate.depotDate(Date(timeIntervalSince1970:risk.checked/1000), now:now),
              now.timeIntervalSince1970*1000 - risk.checked < (risk.local == true ? 900_000 : 1_800_000) else {
            if wasAvailable { record(.unavailable,nil,now) }
            return risk == nil
        }
        var groups: [Key:[Double]] = [:]
        for x in risk.alerts {
            guard x.distance.isFinite, x.distance < 10, !x.symbol.isEmpty else { return false }
            let key = Key(symbol:x.symbol,side:x.side,kind:x.kind)
            groups[key,default:[]].append(x.distance)
        }
        groups = groups.mapValues { $0.sorted() }
        if let prior = checked, risk.checked <= prior {
            guard risk.checked == prior, groups == lastGroups, risk.count == lastCount,
                  risk.full == lastFull, !conflict else {
                if !conflict { record(.unavailable,nil,now) }
                conflict = true
                return false
            }
        }
        if checked != nil && !wasAvailable { record(.recovered,nil,now) }
        conflict = false
        localOnly = risk.local == true
        checked = risk.checked
        lastGroups = groups
        lastCount = risk.count
        lastFull = risk.full
        received = now
        available = true
        complete = risk.full && (risk.count ?? 0) >= max(1,risk.alerts.count)
        // A replay of the same "OK" report must not turn green when local rows expire.
        if let warning = localWarning {
            let corroborated = futures.map { snapshot in
                snapshot.observed == warning.at && risk.checked >= snapshot.observed &&
                snapshot.rows.filter { $0.distance < 10 }.allSatisfy { row in
                    let key = Key(symbol:row.symbol,side:row.side,kind:row.kind)
                    return groups[key]?.first.map { $0 <= row.distance } ?? false
                } && snapshot.rows.contains { $0.distance == warning.distance }
            } ?? false
            let newerClear = complete && !localOnly && risk.checked > max(priorCheck ?? 0, warning.at) &&
                futures?.rows.contains(where: { $0.distance < 10 }) != true
            if newerClear || (corroborated && (priorWarning == nil || risk.checked > (priorCheck ?? 0))) {
                localWarning = nil
            }
        }
        if localWarning != nil { complete = false }
        if complete {
            for key in Array(incidents.keys) where groups[key] == nil {
                incidents.removeValue(forKey:key)
                record(.cleared,key,now)
            }
        }
        for (key,values) in groups {
            guard let worst = values.first else { continue }
            let previous = incidents[key]
            let worse = previous.map { worst < $0.distance || values.count > $0.count } ?? false
            if previous == nil || worse { record(worse ? .worse : .opened,key,now) }
            incidents[key] = Incident(id:key,distance:worst,count:values.count,checked:risk.checked,
                                      seen:!worse && (previous?.seen ?? false))
        }
        return true
    }
}

/// Offline timing contract. No network, signal generation or device clock reads.
struct ReceiptTrace {
    enum Stage: Int, Codable { case finalBar, inputs, produced, received }
    struct Event: Equatable, Codable {
        let stage: Stage
        let source: String
        let revision: String
        let ms, uncertainty: Int64
    }
    let minutes: Int
    let bar: Int64
    private(set) var events: [Event] = []
    private(set) var invalid = false
    init(minutes: Int, bar: Int64) { self.minutes = minutes; self.bar = bar }
    @discardableResult
    mutating func accept(_ e: Event, now: Date) -> Bool {
        let cutoff = Int64(Gate.cutoff.timeIntervalSince1970)*1000
        guard !invalid, Gate.permits(now,now:now), [120,240].contains(minutes),
              bar >= 1_577_836_800_000, bar < cutoff, bar % 900_000 == 0,
              e.ms >= bar, e.ms < cutoff, e.uncertainty >= 0,
              e.uncertainty <= e.ms-bar, e.uncertainty < cutoff-e.ms,
              Double(e.ms+e.uncertainty) <= now.timeIntervalSince1970*1000,
              !e.revision.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty,
              e.source == ["archive","reader","producer","receiver"][e.stage.rawValue]
        else { invalid = true; return false }
        let index = e.stage.rawValue
        if index < events.count && events[index] == e { return false }
        guard index == events.count,
              events.last.map({ $0.revision == e.revision && $0.ms+$0.uncertainty <= e.ms-e.uncertainty }) ?? true
        else { invalid = true; return false }
        events.append(e)
        return true
    }
    func delay(at now: Date) -> ClosedRange<Int64>? {
        guard !invalid, Gate.permits(now,now:now), let e = events.last, e.stage == .received,
              Double(e.ms+e.uncertainty) <= now.timeIntervalSince1970*1000 else { return nil }
        return (e.ms-e.uncertainty-bar)...(e.ms+e.uncertainty-bar)
    }
}

extension ReceiptTrace {
    struct Batch: Codable {
        let schema: Int
        let instrument: String
        let minutes: Int
        let bar: Int64
        let events: [Event]
    }
    /// Reject the whole envelope on conflicts. No import from the app or the network.
    static func decodeOffline(_ data: Data, now: Date) -> ClosedRange<Int64>? {
        guard Gate.permits(now,now:now), data.count <= 16_384,
              let batch = try? JSONDecoder().decode(Batch.self,from:data),
              batch.schema == 1, batch.instrument == "ALGO-USDT-SWAP" else { return nil }
        var trace = ReceiptTrace(minutes:batch.minutes,bar:batch.bar)
        for e in batch.events {
            trace.accept(e,now:now)
            if trace.invalid { return nil }
        }
        return trace.delay(at:now)
    }
}

// No durable position identifiers, credentials or amounts in notification payloads.
struct MarginWatch {
    enum State { case unavailable, conflict, stale, empty, current }
    struct Delta: Identifiable {
        let id = UUID()
        let at: Double
        let token: String
        let previous, current: Double
    }
    private var baseline: [String:Depot.Margin.Row] = [:]
    private(set) var stamp: Double?
    private(set) var history: [Delta] = []
    private(set) var deltas: [Delta] = []
    private(set) var changedAt: Double?
    private(set) var event: UUID?
    private var conflict = false
    private var available = false
    var count: Int { baseline.count }

    func status(_ now: Date) -> State {
        if conflict { return .conflict }
        guard available, let stamp else { return .unavailable }
        let age = now.timeIntervalSince1970*1000 - stamp
        guard age >= 0, age < 900000 else { return .stale }
        return baseline.isEmpty ? .empty : .current
    }
    func notice(_ now: Date) -> UUID? {
        guard status(now) == .current, let changedAt,
              now.timeIntervalSince1970*1000 - changedAt < 900000 else { return nil }
        return event
    }
    mutating func ingest(_ input: Depot.Margin?, now: Date) {
        available = false
        guard let input, input.rows.count <= 500,
              Gate.depotDate(Date(timeIntervalSince1970:input.observed/1000),now:now),
              now.timeIntervalSince1970*1000 - input.observed < 900000 else { return }
        var rows: [String:Depot.Margin.Row] = [:]
        for row in input.rows {
            guard !row.id.isEmpty, !row.token.isEmpty, !row.category.isEmpty,
                  row.value.isFinite, row.value >= 0, rows[row.id] == nil else { return }
            rows[row.id] = row
        }
        if let stamp, input.observed <= stamp {
            if input.observed != stamp || rows != baseline { conflict = true }
            available = !conflict
            return
        }
        // A contradictory baseline or a long gap requires fresh initialization.
        if conflict || input.observed - (stamp ?? input.observed) >= 900000 {
            baseline = [:]
            event = nil
            changedAt = nil
            deltas = []
            history.removeAll()
        }
        let changes = input.rows.compactMap { row -> Delta? in
            guard let old = baseline[row.id], old.token == row.token,
                  old.category == row.category, old.value != row.value else { return nil }
            return Delta(at:input.observed,token:row.token,previous:old.value,current:row.value)
        }
        if !changes.isEmpty {
            history = Array((changes + history).prefix(20))
            deltas = changes
            event = UUID()
            changedAt = input.observed
        }
        baseline = rows
        stamp = input.observed
        conflict = false
        available = true
    }
}

// Offline preview only. No authorization prompt, notification framework or transport.
struct WarningPreview {
    struct Draft: Equatable {
        let id: UUID
        let title = "Meridian"
        let body = "Bitte die Risikoübersicht prüfen."
    }
    private var lastRisk: UUID?
    private var lastMargin: UUID?
    mutating func prepare(risk: RiskCenter, margin: MarginWatch, now: Date,
                          background: Bool, authorized: Bool, sessionValid: Bool) -> Draft? {
        guard background, authorized, sessionValid else { return nil }
        let r = risk.notice(at:now), m = margin.notice(now)
        guard (r != nil && r != lastRisk) || (m != nil && m != lastMargin) else { return nil }
        if let r { lastRisk = r }
        if let m { lastMargin = m }
        return Draft(id:UUID())
    }
}

struct DepotCadence {
    private var last: UInt64?
    static let spacing: UInt64 = 120_000_000_000
    func nextPoll(at uptime: UInt64) -> Int {
        min(15, max(1, remaining(at:uptime)))
    }
    func remaining(at uptime: UInt64) -> Int {
        guard let last, uptime >= last else { return 0 }
        let elapsed = uptime - last
        guard elapsed < Self.spacing else { return 0 }
        return Int((Self.spacing - elapsed + 999_999_999) / 1_000_000_000)
    }
    mutating func begin(at uptime: UInt64, manual: Bool) -> Bool {
        guard manual || remaining(at:uptime) == 0 else { return false }
        last = uptime
        return true
    }
}

#if canImport(UserNotifications)
import UserNotifications
extension WarningPreview.Draft {
    // No add(), permission request, sound, badge or sensitive metadata.
    func localRequest() -> UNNotificationRequest {
        let content = UNMutableNotificationContent()
        content.title = title
        content.body = body
        return UNNotificationRequest(identifier:id.uuidString,content:content,trigger:nil)
    }
}
#endif

extension RiskCenter {
    // De-emphasize a known coverage gap only. Never change status or acknowledge an incident.
    func isLiteInfo(_ risk:Depot.Risk, now:Date) -> Bool {
        guard status(now) == .incomplete, localWarning == nil, incidents.isEmpty, risk.checked == checked,
              risk.onlyLiteMissing == true, risk.local != true, !risk.full, risk.alerts.isEmpty,
              (risk.count ?? 0) > 0, let gap = risk.liteGap, gap.reason != nil,
              gap.total > gap.checked, risk.openCount == gap.total - gap.checked else { return false }
        return true
    }
}

enum LiquidationLimit {
    static let key = "alerts.liquidationPct"
    static let standard = 5
    static let range = 1...10
    static func checked(_ value: Int) -> Int { range.contains(value) ? value : standard }
}

extension RiskCenter {
    // Keep the 10% source snapshot intact for replay, coverage and acknowledgments.
    func projected(limit: Int) -> Self {
        let bound = Double(LiquidationLimit.checked(limit))
        var view = self
        view.incidents = incidents.filter { $0.value.distance < bound }
        for (key,item) in view.incidents where item.checked == checked {
            if let values = lastGroups[key] {
                view.incidents[key] = Incident(id:key,distance:item.distance,
                    count:values.filter { $0 < bound }.count,checked:item.checked,seen:item.seen)
            }
        }
        if let localWarning, localWarning.distance >= bound { view.localWarning = nil }
        return view
    }
}
