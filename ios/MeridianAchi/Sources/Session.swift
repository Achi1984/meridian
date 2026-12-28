import SwiftUI
import LocalAuthentication
import Security

enum Vault {
    static var query: [String:Any] {
        [kSecClass as String:kSecClassGenericPassword,
         kSecAttrService as String:"at.meridianachi.readonly",
         kSecAttrAccount as String:"dashboard"]
    }
    static func remove() -> Bool {
        let status = SecItemDelete(query as CFDictionary)
        return status == errSecSuccess || status == errSecItemNotFound
    }
    static func save(_ password: String) -> Bool {
        var item = query
        guard LAContext().canEvaluatePolicy(.deviceOwnerAuthenticationWithBiometrics, error: nil),
              let control = SecAccessControlCreateWithFlags(nil, kSecAttrAccessibleWhenPasscodeSetThisDeviceOnly,
                                                            .biometryCurrentSet, nil), remove() else { return false }
        item[kSecAttrAccessControl as String] = control
        item[kSecValueData as String] = Data(password.utf8)
        return SecItemAdd(item as CFDictionary, nil) == errSecSuccess
    }
    static func unlock() async throws -> String {
        try await Task.detached(priority: .userInitiated) {
            var item = query
            let context = LAContext()
            context.localizedReason = "Meridian-Lesezugang entsperren"
            item[kSecUseAuthenticationContext as String] = context
            item[kSecReturnData as String] = true
            var value: CFTypeRef?
            guard SecItemCopyMatching(item as CFDictionary, &value) == errSecSuccess,
                  let bytes = value as? Data, let text = String(data: bytes, encoding: .utf8) else { throw Failure.denied }
            return text
        }.value
    }
}

enum RefreshPolicy {
    static func fullReload(lastFull: Date?, now: Date = Date()) -> Bool {
        guard let lastFull else { return true }
        return now.timeIntervalSince(lastFull) >= 600
    }
}

@MainActor final class Session: ObservableObject {
    private(set) var series = VenueSeries()
    @Published private(set) var depot: Depot?
    @Published private(set) var depotBusy = false
    @Published private(set) var depotFailed = false
    private var readSecret: String?
    private var depotAttempt = Date.distantPast
    @Published var opened = false
    @Published var busy = false
    @Published var error = ""
    @Published var reports: [String:Report] = [:]
    @Published var market: [String:[Candle]] = [:]
    @Published var missing: [String] = []
    @Published var hidden = false
    @Published var last: Date?
    @Published var favorites = Set(UserDefaults.standard.stringArray(forKey: "favoriteIDs") ?? [])
    private var lastFull: Date?
    private var expires = Date.distantPast
    private var generation = UUID()
    private var expiry: Task<Void,Never>?
    var accounts: [Account] {
        reports.filter { $0.key != "research" }.values.flatMap { $0.rows }
            .sorted { $0.name.localizedStandardCompare($1.name) == .orderedAscending }
    }
    var short: Account? { reports["compound"]?.rows.first { $0.id == "Short" } }
    var valid: Bool { opened && Date() < expires && Date() < Gate.cutoff }
    func star(_ id: String) {
        if favorites.contains(id) { favorites.remove(id) } else { favorites.insert(id) }
        UserDefaults.standard.set(Array(favorites), forKey: "favoriteIDs")
    }
    func lock() {
        generation = UUID()
        series = VenueSeries(); readSecret = nil; depot = nil; depotBusy = false; depotFailed = false; depotAttempt = .distantPast
        expiry?.cancel()
        opened = false
        busy = false
        reports = [:]; market = [:]; missing = []; last = nil; lastFull = nil; error = ""
    }
    func login(_ text: String?, save: Bool) async {
        guard !busy, !opened else { return }
        guard Date() < Gate.cutoff else { error = "2027 ist gesperrt."; return }
        busy = true; error = ""
        let id = generation
        do {
            let password: String
            if let text { password = text.trimmingCharacters(in: .whitespacesAndNewlines) }
            else { password = try await Vault.unlock() }
            guard id == generation else { return }
            let history = try await Reader.verify(password)
            guard id == generation else { return }
            guard Date() < Gate.cutoff else { lock(); error = "2027 ist gesperrt."; return }
            if save && !Vault.save(password) { error = "Biometrie konnte nicht eingerichtet werden." }
            expires = min(Date().addingTimeInterval(900), Gate.cutoff)
            expiry = Task { [weak self] in
                guard let deadline = self?.expires else { return }
                try? await Task.sleep(nanoseconds: UInt64(max(0,deadline.timeIntervalSinceNow)*1e9))
                if !Task.isCancelled && self?.generation == id { self?.lock() }
            }
            readSecret = password
            opened = true; busy = false
            Task { await self.refreshDepot(force: true, history: history, loginID: id) }
            await refresh(force: true)
        } catch {
            if id == generation {
                busy = false
                self.error = "Anmeldung nicht bestätigt. Bitte Lesezugang und Verbindung prüfen."
            }
        }
    }
    func refreshDepot(force: Bool = false, history: String? = nil, loginID: UUID? = nil) async {
        if let loginID, loginID != generation { return }
        guard valid, let secret = readSecret, !depotBusy,
              force || Date().timeIntervalSince(depotAttempt) >= 120 else { return }
        let id = generation
        depotAttempt = Date()
        depotBusy = true
        defer { if generation == id { depotBusy = false } }
        do {
            let next = try await Reader.depot(secret, history: history)
            guard valid, id == generation else { return }
            series.record(next,now:Date())
            depot = next
            depotFailed = false
        } catch {
            guard id == generation else { return }
            if case Failure.denied = error { lock(); return }
            depotFailed = true
            depot = nil
        }
    }
    func refresh(force: Bool = false) async {
        guard valid else { if opened { lock() }; return }
        guard !busy, force || Date().timeIntervalSince(last ?? .distantPast) >= 30 else { return }
        let id = generation
        busy = true
        defer { if generation == id { busy = false } }
        guard let paths: [String:String] = try? Catalog.call("endpoints", []) else {
            error = "Quellenkatalog fehlt."; return
        }
        let full = last == nil || force || RefreshPolicy.fullReload(lastFull: lastFull)
        let core = ["barometer","compound","watch","server","v12-winners140","v12-volume176","wld-breakout-forward"]
        let keys = paths.keys.filter { full || core.contains($0) || reports[$0] == nil || missing.contains($0) }
        var failed = Set(missing)
        await withTaskGroup(of: (String,Report?).self) { group in
            for key in keys {
                let path = paths[key]!
                group.addTask { (key, try? await Reader.load(key, path)) }
            }
            for await (key,report) in group {
                guard valid, generation == id else { group.cancelAll(); return }
                if let report, report.at >= (reports[key]?.at ?? 0) {
                    reports[key] = report
                    failed.remove(key)
                } else { failed.insert(key) }
            }
        }
        guard valid, generation == id else { return }
        if let through = short?.through {
            let end = Date(timeIntervalSince1970: through/1000)
            for coin in ["BTC","ETH"] {
                if market[coin]?.last?.id == end.addingTimeInterval(-3600) { continue }
                market[coin] = nil
                let result = try? await Reader.candles(coin, end: end)
                guard valid, generation == id else { return }
                market[coin] = result
                if result == nil { failed.insert(coin) } else { failed.remove(coin) }
            }
        }
        guard !Task.isCancelled, valid, generation == id else { return }
        if full { lastFull = Date() }
        missing = failed.sorted()
        last = Date()
    }
}
