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
    var unread: Int { incidents.values.filter { !$0.seen }.count }

    // Generic foreground notice only. Reading a notice does not resolve an incident.
    func notice(at now: Date) -> UUID? {
        guard status(now) == .alert else { return nil }
        return changes.first { change in
            guard change.action == .opened || change.action == .worse,
                  let key = change.key, let current = incidents[key] else { return false }
            return !current.seen && current.checked == checked
        }?.id
    }
    func status(_ now: Date) -> Status {
        if conflict { return .conflict }
        guard available, let checked else { return .unknown }
        let age = now.timeIntervalSince1970 * 1000 - checked
        guard age >= 0, age < 1_800_000 else { return .expired }
        if incidents.values.contains(where: { $0.checked == checked }) { return .alert }
        return complete ? .clear : .incomplete
    }
    func confirmed(_ item: Incident, now: Date) -> Bool {
        status(now) == .alert && item.checked == checked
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
    mutating func ingest(_ risk: Depot.Risk?, at now: Date, elapsedMS: Int) -> Bool {
        durationMS = max(0,elapsedMS)
        let wasAvailable = available
        available = false
        complete = false
        guard let risk, Gate.depotDate(Date(timeIntervalSince1970:risk.checked/1000), now:now),
              now.timeIntervalSince1970*1000 - risk.checked < 1_800_000 else {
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
        checked = risk.checked
        lastGroups = groups
        lastCount = risk.count
        lastFull = risk.full
        received = now
        available = true
        complete = risk.full && (risk.count ?? 0) >= max(1,risk.alerts.count)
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
