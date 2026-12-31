import SwiftUI
import LocalAuthentication
import Security
import CryptoKit

enum Vault {
    static var query: [String:Any] {
        [kSecClass as String:kSecClassGenericPassword,
         kSecAttrService as String:"at.meridianachi.readonly",
         kSecAttrAccount as String:"dashboard"]
    }
    static var biometryAvailable: Bool {
        LAContext().canEvaluatePolicy(.deviceOwnerAuthenticationWithBiometrics,error:nil)
    }
    // Metadata-only query; never prompt or retrieve the password to decide whether to offer auto-login.
    static func hasStoredAccess() -> Bool {
        let context = LAContext()
        context.interactionNotAllowed = true
        var item = query
        item[kSecUseAuthenticationContext as String] = context
        item[kSecReturnAttributes as String] = true
        var metadata: CFTypeRef?
        let status = SecItemCopyMatching(item as CFDictionary,&metadata)
        return status == errSecSuccess || status == errSecInteractionNotAllowed
    }
    static func remove() -> Bool {
        let status = SecItemDelete(query as CFDictionary)
        return status == errSecSuccess || status == errSecItemNotFound
    }
    static func save(_ password: String) -> Bool {
        var item = query
        guard biometryAvailable,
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

// A fresh locked login screen can claim at most one automatic prompt. Any
// manual interaction consumes that opportunity; LA's inactive/active cycle never retries it.
struct AutomaticBiometricAttempt {
    private(set) var attempted = false
    mutating func claim(active: Bool, optedIn: Bool, idle: Bool, hasPasswordInput: Bool,
                        available: Bool, stored: Bool) -> Bool {
        guard !attempted,active,optedIn,idle,!hasPasswordInput,available,stored else { return false }
        attempted = true
        return true
    }
    mutating func suppress() { attempted = true }
}

enum RefreshPolicy {
    static func fullReload(lastFull: Date?, now: Date = Date()) -> Bool {
        guard let lastFull else { return true }
        return now.timeIntervalSince(lastFull) >= 600
    }
}

// Render only a local allowlist. The server response may contain sensitive details.
enum PushResponse: Error, Equatable {
    case unsupported, invalid, refused(String)
    struct Acceptance: Decodable {
        let accepted: Bool
    }
    static func check(_ status: Int, data: Data, test: Bool) throws {
        if status == 404 { throw unsupported }
        if status == 401 || status == 403 { throw Failure.denied }
        if test && status == 202 {
            guard (try? JSONDecoder().decode(Acceptance.self, from: data))?.accepted == true else { throw invalid }
            return
        }
        if !test && status == 200 { return }
        guard !(200...299).contains(status) else { throw invalid }
        let code = (try? JSONDecoder().decode([String:String].self, from: data))?["error"]
        throw refused(description(code ?? "", status: status))
    }
    static func description(_ code: String, status: Int = 0) -> String {
        switch code {
        case "native_device_invalid", "invalid_device":
            return "Apple erkennt dieses Gerät nicht. App neu öffnen und erneut verbinden."
        case "native_provider_denied":
            return "Apple lehnt den Push-Dienst ab. APNs-Schlüssel und App-ID am Server prüfen."
        case "native_provider_busy", "native_transport_failed":
            return "Der Server erreicht Apple gerade nicht. Später erneut testen."
        case "native_test_failed":
            return "Der Server konnte den Test nicht an Apple übergeben."
        case "native_store_unavailable":
            return "Der Server kann die Registrierung gerade nicht speichern oder lesen."
        case "native_not_configured": return "Der Push-Dienst ist am Server nicht eingerichtet."
        case "native_not_registered": return "Dieses iPhone bitte neu verbinden."
        case "test_rate_limited": return "Bitte eine Minute zwischen zwei Tests warten."
        case "confirmation_failed": return "Der Code stimmt nicht. Bitte die neueste Nachricht prüfen."
        case "invalid_or_expired_test": return "Der Code ist ungültig oder abgelaufen. Einen neuen Test senden."
        default: return status == 429 ? "Bitte kurz warten und erneut versuchen." : "Der Push-Dienst ist nicht verfügbar."
        }
    }
    static func message(_ error: Error) -> String {
        if case Failure.denied = error { return "Lesezugang abgelaufen. Bitte erneut anmelden." }
        if case PushResponse.refused(let text) = error { return text }
        if case PushResponse.unsupported = error { return "Der Server unterstützt diese Push-Funktion noch nicht." }
        if error is URLError { return "Server nicht erreichbar. Internetverbindung prüfen." }
        return "Ungültige Antwort vom Push-Dienst. Bitte Status erneut prüfen."
    }
}

@MainActor final class Session: ObservableObject {
    @Published private(set) var series = VenueSeries()
    func setStopMemo(_ memo: StopMemo?) {
        guard valid, !hidden else { return }
        series.stopMemo = memo
        if let archive, !storageIssue {
            do { try archive.save(series) } catch { storageIssue = true }
        }
    }
    private var archive: DeviceHistory?
    private var month = ""
    @Published private(set) var storageIssue = false
    func clearLocalHistory() {
        do {
            try archive?.remove()
            series = VenueSeries()
            marginWatch = MarginWatch()
            storageIssue = archive == nil
        } catch { storageIssue = true }
    }
    @Published private(set) var marginWatch = MarginWatch()
    @Published private var sourceCenter = RiskCenter()
    @Published private(set) var liquidationPct = LiquidationLimit.checked(UserDefaults.standard.integer(forKey:LiquidationLimit.key))
    var riskCenter: RiskCenter { sourceCenter.projected(limit:liquidationPct) }
    func saveLimit(_ value:Int) {
        liquidationPct = LiquidationLimit.checked(value)
        UserDefaults.standard.set(liquidationPct,forKey:LiquidationLimit.key)
    }
    func acknowledge(_ incident: RiskCenter.Incident) {
        guard valid else { return }
        sourceCenter.acknowledge(incident,now:Date())
    }
    @Published private(set) var depot: Depot?
    @Published private(set) var depotBusy = false
    @Published private(set) var depotFailed = false
    private var readSecret: String?

    // Explicit, owner-authenticated notification requests, never an order endpoint.
    func nativePush(_ action:String,token:String?=nil,code:String?=nil,limit:Int?=nil) async throws -> Data {
        guard valid, let secret=readSecret, ["threshold","status","register","test","confirm","unsubscribe"].contains(action),
              !secret.isEmpty,secret.count<=4096,!secret.contains("://"),
              secret.rangeOfCharacter(from:.controlCharacters)==nil,
              let url=URL(string:"https://\(Reader.gateway)/api/private/native-push/\(action)") else { throw Failure.denied }
        let id=generation
        var req=URLRequest(url:url,cachePolicy:.reloadIgnoringLocalCacheData,timeoutInterval:15)
        req.setValue("Bearer "+secret,forHTTPHeaderField:"Authorization")
        req.setValue("application/json",forHTTPHeaderField:"Accept")
        if action != "status" || token != nil {
            guard let token,token.count>=32,token.count<=512,token.count%2==0,
                  token.utf8.allSatisfy({ (48...57).contains($0)||(97...102).contains($0) }) else { throw Failure.invalid }
            req.httpMethod="POST"
            req.setValue("application/json",forHTTPHeaderField:"Content-Type")
            var body=["token":token]
            if let code,action=="confirm" { body["code"]=code }
            if action == "threshold" {
                guard let limit, LiquidationLimit.range.contains(limit) else { throw Failure.invalid }
                req.httpBody = try JSONSerialization.data(withJSONObject:["token":token,"liquidationPct":limit] as [String:Any])
            } else { req.httpBody=try JSONEncoder().encode(body) }
        }
        let (data,response)=try await Reader.session.data(for:req)
        guard generation == id, valid else { throw Failure.denied }
        guard let http = response as? HTTPURLResponse, data.count <= 8192 else { throw Failure.invalid }
        try PushResponse.check(http.statusCode, data: data, test: action == "test")
        return data
    }
    private(set) var cadence = DepotCadence()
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
    var allAccounts: [Account] {
        reports.filter { $0.key != "research" }.values.flatMap { $0.rows }
            .sorted { $0.name.localizedStandardCompare($1.name) == .orderedAscending }
    }
    var accounts: [Account] { allAccounts.filter { $0.group != "Archiv" } }
    var archivedAccounts: [Account] { allAccounts.filter { $0.group == "Archiv" } }
    var short: Account? { reports["compound"]?.rows.first { $0.id == "Short" } }
    private(set) var depotOnly = Gate.depotOnly(at:Date())
    var valid: Bool { opened && Date() < expires && depotOnly == Gate.depotOnly(at:Date()) }
    func star(_ id: String) {
        if favorites.contains(id) { favorites.remove(id) } else { favorites.insert(id) }
        UserDefaults.standard.set(Array(favorites), forKey: "favoriteIDs")
    }
    @Published private(set) var board: MarketBoard?
    @Published private(set) var boardBusy = false
    @Published private(set) var boardFailed = false
    @Published private(set) var flow: FlowCheck?
    @Published private(set) var checking: String?
    @Published private(set) var flowError: String?
    private var lastProbe: Date?
    func inspectFlow(_ symbol: String) async {
        let now = Date()
        guard valid, !hidden, !depotOnly, checking == nil, !boardBusy,
              let snapshot = board?.current(now), SpotRadar(snapshot).watch.contains(where: { $0.id == symbol }),
              let path = FlowCheck.path(symbol,now:now) else { return }
        if now.timeIntervalSince(lastProbe ?? .distantPast) < 5 {
            flowError = "Bitte fünf Sekunden zwischen Abrufen lassen."
            return
        }
        let id = generation
        lastProbe = now
        checking = symbol
        flow = nil
        flowError = nil
        defer { if generation == id { checking = nil } }
        do {
            let raw = try await Reader.publicRadar(path)
            guard generation == id, valid, !hidden, board?.fetched == snapshot.fetched else { return }
            flow = try FlowCheck(raw,symbol:symbol,now:Date())
        } catch {
            if generation == id { flowError = "Für " + symbol + " fehlen geprüfte Stundenwerte." }
        }
    }
    private var boardRequest: Date?
    func loadBoard() async {
        guard valid, !hidden, !depotOnly, !boardBusy, checking == nil,
              Date().timeIntervalSince(boardRequest ?? .distantPast) >= 60 else { return }
        let id = generation
        flow = nil; flowError = nil
        boardBusy = true
        boardRequest = Date()
        boardFailed = false
        defer { if generation == id { boardBusy = false } }
        do {
            let data = try await Reader.publicRadar(Reader.mapQuotes)
            let parsed = try await MarketBoard.parse(data)
            guard generation == id, valid, !hidden, !depotOnly else { return }
            board = parsed
        } catch {
            if generation == id { board = nil; boardFailed = true }
        }
    }
    func boardReady(_ now: Date) -> Bool {
        !boardBusy && checking == nil && now.timeIntervalSince(boardRequest ?? .distantPast) >= 60
    }
    func lock() {
        generation = UUID()
        checking = nil; flow = nil; flowError = nil; lastProbe = nil
        board = nil; boardBusy = false; boardFailed = false; boardRequest = nil
        marginWatch = MarginWatch()
        sourceCenter = RiskCenter()
        archive = nil; month = ""; storageIssue = false
        series = VenueSeries(); readSecret = nil; depot = nil; depotBusy = false; depotFailed = false; cadence = DepotCadence()
        expiry?.cancel()
        opened = false
        busy = false
        reports = [:]; market = [:]; missing = []; last = nil; lastFull = nil; error = ""
    }
    func login(_ text: String?, save: Bool) async {
        guard !busy, !opened else { return }
        busy = true; error = ""
        let id = generation
        do {
            let password: String
            if let text { password = text.trimmingCharacters(in: .whitespacesAndNewlines) }
            else { password = try await Vault.unlock() }
            guard id == generation else { return }
            try await Reader.verify(password)
            guard id == generation else { return }
            if save && !Vault.save(password) { error = "Biometrie konnte nicht eingerichtet werden." }
            let loginTime = Date()
            depotOnly = Gate.depotOnly(at:loginTime)
            expires = Gate.deadline(from:loginTime)
            expiry = Task { [weak self] in
                guard let deadline = self?.expires else { return }
                try? await Task.sleep(nanoseconds: UInt64(max(0,deadline.timeIntervalSinceNow)*1e9))
                if !Task.isCancelled && self?.generation == id { self?.lock() }
            }
            do {
                let store = try DeviceHistory.open(secret:password)
                archive = store
                series = try store.load(now:Date())
            } catch { storageIssue = true }
            readSecret = password
            opened = true; busy = false
            Task { await self.refreshDepot(force: true, loginID: id) }
            await refresh(force: true)
        } catch {
            if id == generation {
                busy = false
                self.error = text == nil ? "Biometrische Anmeldung nicht bestätigt. Erneut versuchen oder Meridian-Passwort verwenden; Verbindung prüfen." : "Anmeldung nicht bestätigt. Bitte Lesezugang und Verbindung prüfen."
            }
        }
    }
    func refreshDepot(force: Bool = false, loginID: UUID? = nil) async {
        if let loginID, loginID != generation { return }
        guard valid, let secret = readSecret, !depotBusy,
              cadence.begin(at:DispatchTime.now().uptimeNanoseconds,manual:force) else { return }
        let id = generation
        let started = DispatchTime.now().uptimeNanoseconds
        func elapsed() -> Int {
            Int((DispatchTime.now().uptimeNanoseconds - started) / 1_000_000)
        }
        depotBusy = true
        defer { if generation == id { depotBusy = false } }
        do {
            if month.isEmpty && depot != nil {
                let result = await Reader.optionalText(Reader.monthURL,secret:secret)
                guard valid, id == generation else { return }
                month = result
            }
            let next = try await Reader.depot(secret, month:month)
            guard valid, id == generation else { return }
            let receivedAt = Date()
            marginWatch.ingest(next.margin,now:receivedAt)
            guard sourceCenter.ingest(next.risk,at:receivedAt,elapsedMS:elapsed(),futures:next.currentFutures(receivedAt)) else {
                depot = nil
                depotFailed = true
                return
            }
            series.record(next,now:receivedAt)
            if !storageIssue {
                do { try archive?.save(series) } catch { storageIssue = true }
            }
            depot = next
            depotFailed = false
        } catch {
            guard id == generation else { return }
            if case Failure.denied = error { lock(); return }
            marginWatch.ingest(nil,now:Date())
            sourceCenter.ingest(nil,at:Date(),elapsedMS:elapsed())
            depotFailed = true
            depot = nil
        }
    }
    func refresh(force: Bool = false) async {
        guard valid else { if opened { lock() }; return }
        guard !depotOnly, !Gate.depotOnly(at:Date()) else { return }
        guard !busy, force || Date().timeIntervalSince(last ?? .distantPast) >= 30 else { return }
        let id = generation
        busy = true
        defer { if generation == id { busy = false } }
        guard let paths: [String:String] = try? Catalog.call("endpoints", []) else {
            error = "Quellenkatalog fehlt."; return
        }
        let full = last == nil || force || RefreshPolicy.fullReload(lastFull: lastFull)
        let core = ["barometer","compound","exitMonitor","watch","server","v12-winners140","v12-volume176","wld-breakout-forward"]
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
                    if key == "barometer" { PhaseStamp.record(report,now:Date()) }
                    reports[key] = report
                    failed.remove(key)
                } else { failed.insert(key) }
            }
        }
        guard valid, generation == id else { return }
        let end = SpotLink.end(Date())
        await withTaskGroup(of:(String,[Candle]?).self) { group in
            for coin in SpotLink.coins {
                if market[coin]?.last?.id == end.addingTimeInterval(-3600) {
                    failed.remove(coin)
                    continue
                }
                market[coin] = nil
                group.addTask { (coin,try? await Reader.candles(coin,end:end)) }
            }
            for await (coin,result) in group {
                guard valid, generation == id else { group.cancelAll(); return }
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

struct DeviceHistory {
    let url: URL
    let key: SymmetricKey
    static func open(secret:String) throws -> DeviceHistory {
        let q:[String:Any] = [kSecClass as String:kSecClassGenericPassword,
            kSecAttrService as String:"at.meridianachi.history.v1", kSecAttrAccount as String:"device"]
        var read = q
        read[kSecReturnData as String] = true
        var item: CFTypeRef?
        let status = SecItemCopyMatching(read as CFDictionary,&item)
        let master: SymmetricKey
        if status == errSecItemNotFound {
            master = SymmetricKey(size:.bits256)
            var add = q
            add[kSecValueData as String] = master.withUnsafeBytes { Data($0) }
            add[kSecAttrAccessible as String] = kSecAttrAccessibleWhenUnlockedThisDeviceOnly
            guard SecItemAdd(add as CFDictionary,nil) == errSecSuccess else { throw Failure.locked }
        } else {
            guard status == errSecSuccess, let bytes = item as? Data, bytes.count == 32 else { throw Failure.locked }
            master = SymmetricKey(data:bytes)
        }
        let base = try FileManager.default.url(for:.applicationSupportDirectory,in:.userDomainMask,appropriateFor:nil,create:true)
        var folder = base.appendingPathComponent("VenueHistory",isDirectory:true)
        try FileManager.default.createDirectory(at:folder,withIntermediateDirectories:true)
        var flags = URLResourceValues()
        flags.isExcludedFromBackup = true
        try folder.setResourceValues(flags)
        let info = Data(secret.utf8)
        let key = HKDF<SHA256>.deriveKey(inputKeyMaterial:master,salt:Data("history.v1".utf8),info:info,outputByteCount:32)
        let file = HMAC<SHA256>.authenticationCode(for:info,using:master).map { String(format:"%02x",$0) }.joined()
        return DeviceHistory(url:folder.appendingPathComponent(file),key:key)
    }
    func save(_ history:VenueSeries) throws {
        let box = try AES.GCM.seal(JSONEncoder().encode(history),using:key)
        guard let data = box.combined else { throw Failure.invalid }
        try data.write(to:url,options:[.atomic,.completeFileProtection])
    }
    func load(now:Date) throws -> VenueSeries {
        guard FileManager.default.fileExists(atPath:url.path) else { return VenueSeries() }
        let box = try AES.GCM.SealedBox(combined:Data(contentsOf:url))
        var state = try JSONDecoder().decode(VenueSeries.self,from:AES.GCM.open(box,using:key))
        state.prune(now:now)
        return state
    }
    func remove() throws {
        if FileManager.default.fileExists(atPath:url.path) { try FileManager.default.removeItem(at:url) }
    }
}
