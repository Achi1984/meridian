import PhotosUI
import Vision
import SwiftUI
import Charts
import UIKit
import UserNotifications

private func adaptive(_ dark: UIColor, _ light: UIColor) -> Color {
    Color(uiColor: UIColor { $0.userInterfaceStyle == .dark ? dark : light })
}

private let mint = adaptive(UIColor(red:0.32,green:0.92,blue:0.74,alpha:1),UIColor(red:0,green:0.40,blue:0.33,alpha:1))
private let coral = adaptive(.systemPink,UIColor(red:0.76,green:0.09,blue:0.19,alpha:1))
private let navy = adaptive(UIColor(red:0.037,green:0.065,blue:0.105,alpha:1),.systemGroupedBackground)
private let vienna = TimeZone(identifier: "Europe/Vienna")!
private func number(_ value: Double?, _ unit: String = "", signed: Bool = false) -> String {
    guard let value else { return "–" }
    let text = value.formatted(.number.locale(Locale(identifier: "de_DE")).precision(.fractionLength(2)))
    return (signed && value > 0 ? "+" : "") + text + (unit.isEmpty ? "" : " " + unit)
}
private func dateText(_ date: Date) -> String {
    let f = DateFormatter()
    f.locale = Locale(identifier: "de_AT")
    f.timeZone = vienna
    f.dateFormat = "dd.MM. HH:mm"
    return f.string(from: date)
}
private func tone(_ x: Double?) -> Color {
    guard let x, x != 0 else { return .secondary }
    return x > 0 ? mint : coral
}
private struct DashboardSurface: ViewModifier {
    let emphasized: Bool
    @Environment(\.colorSchemeContrast) private var contrast
    func body(content: Content) -> some View {
        let shape = RoundedRectangle(cornerRadius:18,style:.continuous)
        let border: Color = emphasized ? mint : .primary
        let strength: Double = contrast == .increased ? 0.48 : (emphasized ? 0.24 : 0.09)
        content.padding(.horizontal,14).padding(.vertical,12)
            .background {
                ZStack {
                    shape.fill(adaptive(UIColor(red:0.060,green:0.102,blue:0.152,alpha:1),.white))
                    if emphasized {
                        shape.fill(LinearGradient(colors:[mint.opacity(0.13),Color.indigo.opacity(0.06),.clear],
                                                  startPoint:.topLeading,endPoint:.bottomTrailing))
                    }
                }.allowsHitTesting(false)
            }
            .overlay(shape.strokeBorder(border.opacity(strength),lineWidth:1).allowsHitTesting(false))
    }
}
extension View {
    func accentPanel() -> some View { modifier(DashboardSurface(emphasized:true)) }
    func panel() -> some View { modifier(DashboardSurface(emphasized:false)) }
}

enum DashboardSummary {
    static func canFoldAccounts(allocation: Bool, complete: Bool, failed: Bool) -> Bool {
        !allocation && complete && !failed
    }
    static func share(value: Double?, total: Double?, hidden: Bool) -> Double? {
        guard !hidden, let value, let total, total.isFinite, value.isFinite,
              total > 0, value >= 0, value <= total else { return nil }
        return value / total * 100
    }
}

struct SummaryMetric: View {
    let label: String
    let value: String
    var tint: Color = .primary
    var body: some View {
        VStack(alignment:.leading,spacing:2) {
            Text(label).font(.caption).foregroundStyle(.secondary)
            Text(value).font(.system(.subheadline,design:.rounded,weight:.semibold))
                .monospacedDigit().foregroundStyle(tint)
        }.fixedSize(horizontal:false,vertical:true)
            .frame(maxWidth:.infinity,alignment:.leading)
            .accessibilityElement(children:.combine)
    }
}

@main struct MeridianAchi: App {
    @UIApplicationDelegateAdaptor(NativePushDevice.self) private var pushDevice
    @StateObject private var session = Session()
    @Environment(\.scenePhase) private var phase
    var body: some Scene {
        WindowGroup {
            ZStack {
                navy.ignoresSafeArea()
                if session.valid { Dashboard() } else { Login() }
                if phase != .active { navy.ignoresSafeArea().overlay(Brand()) }
            }
            .environmentObject(session)
            .environmentObject(pushDevice)
            .tint(mint)
            .onChange(of: phase) { _, value in
                if value == .active && session.opened && !session.valid { session.lock() }
                if value == .active && session.valid { Task { await session.refreshDepot(); await session.refresh() } }
            }
            .task(id: phase) {
                guard phase == .active else { return }
                while !Task.isCancelled {
                    let delay = session.valid && !session.depotBusy ? session.cadence.nextPoll(at:DispatchTime.now().uptimeNanoseconds) : 15
                    do { try await Task.sleep(for: .seconds(delay)) } catch { return }
                    if session.opened && !session.valid { session.lock() }
                    if session.valid { await session.refreshDepot() }
                    if session.valid && !session.depotOnly && Date().timeIntervalSince(session.last ?? .distantPast) >= 300 {
                        await session.refresh()
                    }
                }
            }
        }
    }
}

struct Brand: View {
    var body: some View {
        HStack(spacing: 9) {
            HStack(alignment: .bottom, spacing: 2) {
                ForEach(0..<5, id: \.self) { i in
                    let heights: [CGFloat] = [11,14,10,12,15]
                    RoundedRectangle(cornerRadius: 1.3)
                        .frame(width: 5, height: heights[i])
                        .background(Rectangle().frame(width: 1.4, height: heights[i]+7))
                        .foregroundStyle(i.isMultiple(of: 2) ? mint : coral)
                        .padding(.bottom, CGFloat([2,8,5,12,16][i]))
                }
            }.accessibilityHidden(true)
            HStack(spacing: 5) { Text("Meridian"); Text("Achi").foregroundStyle(mint) }
                .font(.title3.bold()).minimumScaleFactor(0.75).lineLimit(1)
        }
    }
}
struct Login: View {
    @EnvironmentObject var s: Session
    @Environment(\.scenePhase) private var phase
    @AppStorage("automaticBiometricLogin") private var save = true
    @State private var biometryAvailable = Vault.biometryAvailable
    @State private var automatic = AutomaticBiometricAttempt()
    @State private var password = ""
    @State private var notice = ""

    private func autoUnlock() {
        guard phase == .active,!automatic.attempted,save,!s.busy,!s.opened,password.isEmpty else { return }
        biometryAvailable = Vault.biometryAvailable
        guard biometryAvailable else { return }
        guard automatic.claim(active:true,optedIn:save,idle:!s.busy && !s.opened,hasPasswordInput:!password.isEmpty,
                              available:biometryAvailable,stored:Vault.hasStoredAccess()) else { return }
        // Keep this independent of scene-phase task cancellation: the system biometric
        // prompt can briefly make the scene inactive.
        Task { await s.login(nil,save:false) }
    }
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                Brand().padding(.top, 70)
                Text("Willkommen zurück").font(.largeTitle.bold())
                Text("Dein persönlicher Lesezugang").foregroundStyle(.secondary)
                SecureField("Meridian-Passwort", text: $password)
                    .textContentType(.password).textInputAutocapitalization(.never).panel()
                    .onChange(of:password) { _, value in
                        if !value.isEmpty { automatic.suppress() }
                    }
                Toggle("Automatisch mit Face ID oder Touch ID anmelden", isOn: $save)
                    .disabled(!biometryAvailable || s.busy)
                    .onChange(of:save) { _, enabled in
                        if !enabled { automatic.suppress() }
                    }
                Text(biometryAvailable
                     ? "Nach der ersten Passwort-Anmeldung wird der Zugang auf Wunsch im geschützten Schlüsselbund dieses Geräts gespeichert. Bei gesperrter Sitzung startet die Biometrie automatisch. Automatische Sperre nach 15 Minuten."
                     : "Biometrie ist derzeit nicht verfügbar. Melde dich mit deinem Meridian-Passwort an.")
                    .font(.footnote).foregroundStyle(.secondary)
                Button {
                    automatic.suppress()
                    let value = password
                    password = ""
                    Task { await s.login(value,save:save && biometryAvailable) }
                } label: {
                    Text("Öffnen").fontWeight(.bold).frame(maxWidth: .infinity).padding(.vertical,7)
                }.buttonStyle(.borderedProminent).foregroundStyle(navy).disabled(password.isEmpty || s.busy)
                Button {
                    automatic.suppress()
                    Task { await s.login(nil,save:false) }
                } label: {
                    Label("Biometrisch entsperren",systemImage: "faceid")
                }.disabled(s.busy || !biometryAvailable)
                Button("Gespeicherten Zugang entfernen") {
                    automatic.suppress()
                    if Vault.remove() {
                        save = false
                        notice = "Zugang entfernt; automatische Anmeldung deaktiviert."
                    } else { notice = "Entfernen fehlgeschlagen." }
                }.font(.footnote).disabled(s.busy)
                if s.busy { ProgressView() }
                Text(s.error.isEmpty ? notice : s.error).foregroundStyle(.orange)
            }.padding(24)
        }
        .background(LinearGradient(colors: [mint.opacity(0.11),navy], startPoint: .topTrailing,endPoint: .center))
        .onChange(of:phase,initial:true) { _, value in
            if value == .active {
                biometryAvailable = Vault.biometryAvailable
                autoUnlock()
            }
        }
    }
}

struct Dashboard: View {
    @State private var dismissedRisk: UUID?
    @State private var dismissedMargin: UUID?
    @State private var openRisk = false
    @Environment(\.scenePhase) private var dashboardPhase
    @EnvironmentObject var s: Session
    var body: some View {
        TabView {
            page("Home", "house.fill") { Home() }
            page("Depot", "wallet.pass.fill") { WealthView(allocation: true) }
            if !s.depotOnly {
                page("Märkte", "chart.xyaxis.line") { Market(showBoard:true) }
                page("Bots", "cpu") {
                    Bots()
                }
            }
            page("Alerts", "bell") { Alerts() }.badge(s.hidden ? 0 : s.riskCenter.unread)
        }
        .safeAreaInset(edge:.top,spacing:0) {
            TimelineView(.periodic(from:.now,by:15)) { context in
                let risk = s.riskCenter.notice(at:context.date)
                let margin = s.marginWatch.notice(context.date)
                if (risk != nil && risk != dismissedRisk) || (margin != nil && margin != dismissedMargin) {
                    HStack {
                        Button {
                            dismissedRisk = risk
                            dismissedMargin = margin
                            openRisk = true
                        } label: {
                            Label("Risikowarnung prüfen",systemImage:"exclamationmark.triangle.fill")
                                .font(.subheadline.bold()).frame(maxWidth:.infinity,alignment:.leading)
                        }
                        Button {
                            dismissedRisk = risk
                            dismissedMargin = margin
                        } label: {
                            Image(systemName:"xmark").frame(width:44,height:44)
                        }.accessibilityLabel("Hinweis ausblenden")
                    }
                    .foregroundStyle(coral).padding(.horizontal,16).background(.regularMaterial)
                }
            }
        }
        .sheet(isPresented:$openRisk) {
            if dashboardPhase == .active && s.valid {
                NavigationStack {
                    RiskOverview().toolbar {
                        ToolbarItem(placement:.cancellationAction) { Button("Fertig") { openRisk = false } }
                    }
                }
            } else { navy.ignoresSafeArea() }
        }
    }
    private func page<Content: View>(_ name: String,_ icon: String,@ViewBuilder content: () -> Content) -> some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading,spacing: 12) {
                    if name == "Home" {
                        HStack(spacing:8) {
                            Brand()
                            Spacer()
                            privacy
                            lock
                        }
                    }
                    if name != "Alerts" && !s.error.isEmpty { Text(s.error).foregroundStyle(.orange).font(.footnote) }
                    if !s.missing.isEmpty && name == "Bots" {
                        DisclosureGroup(s.missing.count == 1 ? "Eine Quelle fehlt oder ist veraltet" : "\(s.missing.count) Quellen fehlen oder sind veraltet") {
                            ForEach(s.missing,id:\.self) { key in
                                Text(key == "server" ? "Paperbericht des Servers" : key).textSelection(.enabled)
                            }
                        }.foregroundStyle(.orange).font(.footnote)
                    }
                    content()
                }.padding(.horizontal,16).padding(.bottom,24).frame(maxWidth:.infinity,alignment:.leading)
            }
            .background(LinearGradient(colors:[adaptive(UIColor(red:0.036,green:0.123,blue:0.143,alpha:1),.systemGroupedBackground),navy],startPoint:.topTrailing,endPoint:.center).ignoresSafeArea())
            .refreshable { await s.refreshDepot(force: true); await s.refresh(force: true) }
            .navigationTitle(name == "Home" ? "" : name).navigationBarTitleDisplayMode(.inline)
            .toolbar {
                if name != "Home" {
                    ToolbarItem(placement:.topBarLeading) {
                        if name == "Depot" { DisplayCurrency() }
                        else if name == "Bots" { Text("Paper").font(.caption.bold()).foregroundStyle(mint) }
                        else if s.busy { ProgressView().controlSize(.small) }
                    }
                    ToolbarItemGroup(placement:.topBarTrailing) { privacy; lock }
                }
            }
            .toolbar(name == "Home" ? .hidden : .visible, for:.navigationBar)
        }.tabItem { Label(name,systemImage:icon) }
    }

    private var privacy: some View {
        Button { s.hidden.toggle() } label: {
            Image(systemName:s.hidden ? "eye.slash" : "eye").frame(width:44,height:44)
        }.accessibilityLabel("Sichtschutz").accessibilityValue(s.hidden ? "Aktiv" : "Inaktiv")
    }
    private var lock: some View {
        Button { s.lock() } label: {
            Image(systemName:"lock").frame(width:44,height:44)
        }.accessibilityLabel("Sperren")
    }
}

// Read-only summary. A wallet value, a risk report and a matched stop
// are independent observations. No cached total can certify the other two.
enum M5Wallet: Equatable {
    case unavailable, expired, credentials, sync, wallet, stale, current
    static func assess(_ code: String?, priced: Bool, failed: Bool) -> Self {
        guard !failed else { return .unavailable }
        switch code {
        case "KEY_EXPIRED": return .expired
        case "NOT_CONFIGURED": return .credentials
        case "SYNC_FAILED", "NO_SYNC": return .sync
        case "WALLET_FAILED", "NO_VALUE": return .wallet
        case "STALE", "NO_TIME": return .stale
        case "FRESH": return priced ? .current : .stale
        default: return .unavailable
        }
    }
    var title: String {
        switch self {
        case .unavailable: return "Abruf offen"
        case .expired: return "API-Schlüssel abgelaufen"
        case .credentials: return "Lesezugang fehlt"
        case .sync: return "Abgleich offen"
        case .wallet: return "Wallet fehlt"
        case .stale: return "Bewertung nicht aktuell"
        case .current: return "Wallet aktuell"
        }
    }
}

enum HomeActions {
    static func wallet(_ status: M5Wallet) -> String? {
        switch status {
        case .expired, .credentials: return status.title + " · Lesezugang prüfen"
        case .wallet, .stale, .sync: return status.title + " · erneut abrufen"
        case .current, .unavailable: return nil
        }
    }

    static func needsProtectionReview(positions: Int?, stops: Int) -> Bool {
        guard let positions, positions > 0 else { return false }
        // A shortfall warrants review. Equal counts never certify coverage.
        return stops < positions
    }

    static func pushIssue(_ result: NativePushState?, bound: Bool, age: TimeInterval) -> String? {
        guard bound, age >= 0, age < 300, let result else { return nil }
        if result.deliveryError != nil { return "Zustellung fehlgeschlagen · Push prüfen" }
        if result.activeElsewhere == true { return "Anderes Gerät aktiv · Zuordnung prüfen" }
        if result.configured && result.registered && !result.verified && result.activeElsewhere == false {
            return "Empfang auf diesem iPhone bestätigen"
        }
        return nil
    }
}

private struct M5Brief: View {
    @EnvironmentObject var s: Session
    @EnvironmentObject var device: NativePushDevice
    let now: Date
    private var wallet: M5Wallet {
        let value = s.depot?.accounts.first(where: { $0.name == "Pionex" })?.value(now)
        return .assess(s.depot?.healthCode, priced:value != nil, failed:s.depotFailed)
    }
    @Environment(\.scenePhase) private var phase
    @State private var checkedToken: String?
    @State private var pushResult: NativePushState?
    @State private var checkedAt = Date.distantPast
    private var push: String? {
        if device.permission == .denied { return "Mitteilungen in iOS aktivieren" }
        guard device.allowed else { return nil }
        if device.registrationFailed { return "Apple-Registrierung prüfen" }
        return HomeActions.pushIssue(pushResult,bound:device.token != nil && checkedToken == device.token,
                                     age:now.timeIntervalSince(checkedAt))
    }
    private func line(_ label: String, _ detail: String, _ icon: String, _ tint: Color) -> some View {
        HStack(spacing:10) {
            Image(systemName:icon).frame(width:22).foregroundStyle(tint)
            VStack(alignment:.leading,spacing:2) {
                Text(label).font(.caption).foregroundStyle(.secondary)
                Text(detail).font(.subheadline.weight(.semibold)).fixedSize(horizontal:false,vertical:true)
            }
            Spacer()
            Image(systemName:"chevron.right").font(.caption2).foregroundStyle(.secondary)
        }.frame(minHeight:44).contentShape(Rectangle()).accessibilityElement(children:.combine)
    }
    private var reviewStops: Bool {
        guard let depot = s.depot, !s.depotFailed, let risk = depot.currentRisk(now) else { return false }
        return HomeActions.needsProtectionReview(positions:risk.count,stops:depot.activeStops(now,failed:false).count)
    }
    var body: some View {
        let walletAction = s.depot == nil ? nil : HomeActions.wallet(wallet)
        let protection = reviewStops
        let pushAction = push
        VStack(spacing:0) {
            if !s.hidden && (walletAction != nil || protection || pushAction != nil) {
                VStack(alignment:.leading,spacing:6) {
                    Label("Heute im Blick",systemImage:"checklist").font(.subheadline.bold()).foregroundStyle(.orange)
                    if protection {
                        NavigationLink { RiskOverview() } label: {
                            line("Positionsschutz","Vollausstiege in Pionex prüfen","shield",.orange)
                        }
                    }
                    if let walletAction {
                        NavigationLink { VenueDetail(name:"Pionex") } label: {
                            line("Pionex",walletAction,"wallet.pass",.orange)
                        }
                        if wallet != .expired && wallet != .credentials {
                            Button("Depot aktualisieren") { Task { await s.refreshDepot(force:true) } }
                                .disabled(s.depotBusy).frame(minHeight:44).foregroundStyle(mint)
                        }
                    }
                    if let pushAction {
                        NavigationLink { NativePushSettings() } label: {
                            line("Push auf diesem iPhone",pushAction,"bell",.orange)
                        }
                    }
                }.buttonStyle(.plain).panel()
            }
        }
        .task(id:phase == .active && s.valid && !s.hidden && device.allowed && !device.registrationFailed ? device.token : nil) {
            checkedToken = nil
            pushResult = nil
            guard phase == .active, !s.hidden, device.allowed, !device.registrationFailed,
                  let token = device.token, s.valid else { return }
            while !Task.isCancelled {
                guard let data = try? await s.nativePush("status",token:token),
                      let result = try? JSONDecoder().decode(NativePushState.self,from:data),
                      !Task.isCancelled, s.valid, device.token == token else { return }
                checkedToken = token
                checkedAt = Date()
                pushResult = result
                do { try await Task.sleep(for:.seconds(300)) } catch { return }
            }
        }
    }
}

struct Home: View {
    var body: some View { WealthView(allocation:false) }
}

// Deliberately receives no Session, market data, order interface or storage.
private struct WorkAreas: View {
    @State private var start = Gate.nextPlan(Date())
    @State private var end = Gate.nextMonth(Gate.nextPlan(Date()))
    var body: some View {
        Form {
            Section("Forschung · rollierende Prüfung") {
                Label("M19.183 bleibt eingefroren",systemImage:"lock.fill")
                TimelineView(.periodic(from: .now, by: 60)) { tick in
                    let month = max(Gate.cutoff, Gate.monthStart(tick.date))
                    VStack(alignment: .leading, spacing: 6) {
                        Text(tick.date < Gate.cutoff ? "Erster Prüfmonat ab Jänner 2027" : "Laufender Prüfmonat")
                        Text(month, style: .date) + Text(" – ") + Text(Gate.nextMonth(month), style: .date)
                        Text("UTC · Ende exklusiv. Geprüfte Freigaben ab 2027: \(Gate.releaseCount(at:tick.date)). Nur der getrennte Prüfdienst darf laufende Tests auswerten.").font(.footnote)
                    }
                }
            }
            Section("Innovation · Termin prüfen") {
                Text("Nur neue Versionen vorab registrieren. Wähle einen oder mehrere ganze Kalendermonate.")
                DatePicker("Beginn",selection:$start,displayedComponents:.date)
                DatePicker("Ende exklusiv",selection:$end,displayedComponents:.date)
                if Gate.validWindow(start:start,end:end,now:Date()) {
                    Label("Zeitraum formal möglich",systemImage:"calendar")
                } else {
                    Text("Wähle zwei Monatsanfänge. Der Beginn muss in der Zukunft liegen, frühestens im Jänner 2027.").foregroundStyle(.orange)
                }
                Text("Alle Termine in UTC. Diese Vorschau speichert nichts und startet keinen Test. Vorabplan und Freigabe bleiben erforderlich.").font(.footnote)
            }
            Section("Betrieb · nur lesen") {
                Text("Depot, Paperberichte und Risikohinweise bleiben verfügbar. Keine Übernahme in die Strategieentwicklung.")
            }
        }
        .environment(\.timeZone,TimeZone(secondsFromGMT:0)!)
        .navigationTitle("Arbeitsbereiche")
    }
}

private struct PaperHome: View {
    @EnvironmentObject var s: Session
    var body: some View {
        Text("Markt & Favoriten").font(.title2.bold())
        PaperDeskLink()
        if let watch = s.reports["watch"], !watch.alarms.isEmpty || watch.olderThanDay(at: Date()) || s.missing.contains("watch") {
            NavigationLink { ScrollView { WatchPanel(report: watch).padding() }.navigationTitle("Wächter") } label: {
                HStack {
                    Image(systemName: "exclamationmark.triangle.fill").foregroundStyle(.orange)
                    VStack(alignment: .leading, spacing: 4) {
                        Text(watch.alarms.isEmpty ? "Wächterbericht prüfen" : "Wächter · \(watch.alarms.count) Alarm" + (watch.alarms.count == 1 ? "" : "e")).bold()
                        Text("Stand " + dateText(watch.date) + " Wien").font(.caption).foregroundStyle(.secondary)
                    }
                    Spacer()
                    Image(systemName: "chevron.right")
                }.panel().foregroundStyle(.primary)
            }
        }
        PulsePanel(expanded: false)
        if let a = s.short {
            VStack(alignment:.leading,spacing:6) {
                Text("Paperkapital · BTC Short").foregroundStyle(.secondary)
                Text(s.hidden ? "••••••" : number(a.equity,"USDT")).font(.system(size:36,weight:.bold,design:.rounded)).minimumScaleFactor(0.6).lineLimit(1)
                Text(s.hidden ? "••••" : number(a.net,"USDT",signed:true)+" · realisiert seit Start").foregroundStyle(tone(a.net))
                Text("Stand "+dateText(a.date)+" Wien").font(.caption).foregroundStyle(.secondary)
            }
            Performance(account: a)
            Market()
            VStack(alignment:.leading,spacing:8) {
                Text("BTC Short · letzter Berichtstag").bold()
                if let through = a.through, let trades = a.trades {
                    let end = Date(timeIntervalSince1970:through/1000)
                    dailySummary(trades,end:end)
                }
                LabeledContent("Offene Positionen",value:a.open.map { String($0) } ?? "–")
                LabeledContent("Abstand zum Hoch",value:s.hidden ? "••••" : number(a.drawdown,"%"))
                Text(a.note ?? "").font(.caption).foregroundStyle(.orange)
            }.panel()
        } else if !s.busy { Text("BTC-Short-Bericht fehlt. Zum Aktualisieren nach unten ziehen.") }
        Text("Favoriten").font(.title2.bold())
        if s.favorites.isEmpty { Text("Unter Bots einen Stern auswählen.").foregroundStyle(.secondary) }
        ForEach(s.accounts.filter { s.favorites.contains($0.id) }) { BotRow(a:$0) }
        CompareLink()
    }
    private func dailySummary(_ trades:[Trade],end:Date) -> Text {
        var calendar = Calendar(identifier:.gregorian)
        calendar.timeZone = vienna
        let day = calendar.startOfDay(for:end)
        let matches = trades.filter { Date(timeIntervalSince1970:$0.at/1000) >= day }
        let pnl = matches.map(\.net).reduce(0,+)
        return Text("\(matches.count) Abschlüsse · " + (s.hidden ? "••••" : number(pnl,"USDT",signed:true)))
    }
}

private struct SpotHistory: View {
    let rows: [SpotLink.Follow]
    private func title(_ item: SpotLink.Follow) -> String {
        switch item.outcome {
        case .unknown: return "Daten unvollständig"
        case .neutral: return "Keine Markierung"
        case .held: return "Richtung blieb stark"
        case .faded: return "Schwelle nicht mehr erreicht"
        case .reversed: return "Starke Gegenrichtung"
        }
    }
    var body: some View {
        DisclosureGroup("Wie ging es danach weiter?") {
            VStack(alignment:.leading,spacing:10) {
                ForEach(rows) { item in
                    VStack(alignment:.leading,spacing:3) {
                        Text(dateText(item.id) + " Wien · " + title(item)).bold()
                        Text("Damals · 24 h " + number(item.signal.day,signed:true) + " · 72 h " + number(item.signal.threeDays,signed:true))
                        Text("Danach · 24 h " + number(item.next,signed:true))
                    }.monospacedDigit().accessibilityElement(children:.combine)
                }
                Text("Drei Rückblicke mit getrennten Folgetagen. Die 72-Stunden-Fenster überschneiden sich. Daraus lässt sich keine Prognose ableiten.").foregroundStyle(.secondary)
            }.font(.caption).padding(.vertical,6)
        }.font(.subheadline)
    }
}

private struct SpotLinkPanel: View {
    @EnvironmentObject var s: Session
    let now: Date
    var body: some View {
        VStack(alignment:.leading,spacing:10) {
            Text("Gleichlauf der Spotmärkte").font(.headline)
            Text("Binance · USDT · Stunden bis " + dateText(SpotLink.end(now)) + " Wien").font(.caption)
            ForEach(SpotLink.pairs(s.market,missing:s.missing,now:now)) { pair in
                Divider()
                VStack(alignment:.leading,spacing:4) {
                    Text(pair.id).bold()
                    Text("24 h  " + number(pair.day,signed:true) + "     72 h  " + number(pair.threeDays,signed:true))
                        .monospacedDigit()
                    if let direction = pair.direction {
                        Label(direction == .together ? "Starker Gleichlauf" : "Starker Gegenlauf",systemImage:"link")
                            .foregroundStyle(.orange)
                    } else if pair.day == nil || pair.threeDays == nil {
                        Text("Kursreihe fehlt, ist veraltet oder schwankt zu wenig.").foregroundStyle(.secondary)
                    }
                }.accessibilityElement(children:.combine)
                let history = pair.followUps(s.market,missing:s.missing,now:now)
                if !history.isEmpty {
                    SpotHistory(rows:history)
                }
            }
            Text("Pearson-Korrelation der stündlichen Schlusskursrenditen. Markierung ab +0,75 oder bis −0,75 in beiden Zeitfenstern. Die Zeitfenster überlappen.").font(.caption).foregroundStyle(.secondary)
        }.panel()
    }
}

private struct BudgetLinks: View {
    @EnvironmentObject var s: Session
    let result: RiskSplit
    var body: some View {
        let groups = result.members.reduce(into:[String:String]()) { map,bucket in
            for id in bucket.value { map[id] = bucket.key }
        }
        let pairs = SpotLink.pairs(s.market,missing:s.missing,now:Date())
        let supported = Set(SpotLink.coins.flatMap { [$0 + " LONG",$0 + " SHORT"] })
        let positive = groups.filter { (result.planned[$0.key] ?? 0) > 0 }
        let recognized = positive.filter { supported.contains($0.value) }.count
        let links = pairs.flatMap { $0.sharedRisks(groups:groups,amounts:result.planned) }
        VStack(alignment:.leading,spacing:6) {
            Text("Kursvergleich · \(recognized) von \(positive.count) Konten mit positivem Nominalwert zugeordnet").font(.caption)
            ForEach(links,id:\.self) { link in
                Label("Gemeinsames Risiko möglich · " + link,systemImage:"exclamationmark.triangle")
                    .foregroundStyle(.orange)
            }
            if pairs.contains(where:{ $0.day == nil || $0.threeDays == nil }) {
                Text("Korrelationsprüfung unvollständig.").foregroundStyle(.orange)
            }
            Text("Hinweise für BTC, ETH und SOL mit Richtung nach der Aufteilung. Gruppenlimits bleiben getrennt. Auch ohne Hinweis können Verluste zusammenfallen.").font(.caption)
        }
    }
}

struct LiquidationChart: View {
    let map: LiquidationMap
    @State private var selected: Int?
    private static let palette = [
        Color(red:0.20,green:0.14,blue:0.42), Color(red:0.29,green:0.24,blue:0.68),
        Color(red:0.21,green:0.41,blue:0.78), Color(red:0.09,green:0.64,blue:0.74),
        Color(red:0.19,green:0.82,blue:0.71), Color(red:0.67,green:0.93,blue:0.40),
        Color(red:1,green:0.88,blue:0.28)
    ]
    private var column: Int { min(selected ?? map.hours-1,map.hours-1) }
    private func level(_ long: Bool) -> Double? {
        map.cells.lazy.filter { $0.column == column && $0.long == long }
            .max { $0.intensity < $1.intensity }?.price
    }
    private func draw(_ ctx: inout GraphicsContext, _ size: CGSize) {
        let w = max(size.width-64,1), h = size.height-32
        let dx = w / CGFloat(map.hours), scale = h / CGFloat(map.high-map.low)
        func y(_ p: Double) -> CGFloat { 10 + CGFloat(map.high-p)*scale }
        func label(_ text: String, _ point: CGPoint, _ anchor: UnitPoint) {
            ctx.draw(Text(text).font(.system(size:10,design:.monospaced)).foregroundColor(.white.opacity(0.82)),
                     at:point,anchor:anchor)
        }
        let palette = Self.palette
        for cell in map.cells {
            let height = max(1.5,CGFloat(cell.price*0.003)*scale)
            let rect = CGRect(x:CGFloat(cell.column)*dx,y:y(cell.price)-height/2,width:dx+0.3,height:height)
            let bin = Int((Double(palette.count-1)*sqrt(cell.intensity)).rounded())
            ctx.fill(Path(rect),with:.color(palette[bin]))
        }
        for i in 0...4 {
            let p = map.high-(map.high-map.low)*Double(i)/4
            ctx.fill(Path(CGRect(x:0,y:y(p),width:w,height:0.6)),with:.color(.white.opacity(0.18)))
            let price = p.formatted(.number.locale(Locale(identifier:"de_AT")).precision(.fractionLength(p < 1000 ? 2 : 0)))
            label(price,CGPoint(x:w+5,y:y(p)),.leading)
        }
        for i in [0,map.hours/2,map.hours-1] {
            let stamp = dateText(map.candles[i].id.addingTimeInterval(3600))
            let text = map.hours == 24 ? String(stamp.suffix(5)) : String(stamp.prefix(6))
            let x = i == 0 ? 3 : (i == map.hours-1 ? w : w/2)
            label(text,CGPoint(x:x,y:h+22),i == 0 ? .leading : (i == map.hours-1 ? .trailing : .center))
        }
        for (i,c) in map.candles.enumerated() {
            let ink = c.close >= c.open ? Color(red:0.38,green:1,blue:0.81) : Color(red:1,green:0.32,blue:0.46)
            let x = (CGFloat(i)+0.5)*dx, width = max(1,dx*0.58)
            let wick = CGRect(x:x-0.45,y:y(c.high),width:0.9,height:max(1,y(c.low)-y(c.high)))
            let body = CGRect(x:x-width/2,y:min(y(c.close),y(c.open)),width:width,height:max(1,abs(y(c.close)-y(c.open))))
            ctx.fill(Path(wick),with:.color(ink))
            ctx.fill(Path(body.insetBy(dx:-0.35,dy:-0.5)),with:.color(.black.opacity(0.8)))
            ctx.fill(Path(body),with:.color(ink))
        }
        let x = (CGFloat(column)+0.5)*dx
        if selected != nil {
            ctx.fill(Path(CGRect(x:x-0.5,y:8,width:1,height:h+4)),with:.color(.white.opacity(0.85)))
        }
        for price in [level(true),level(false)].compactMap({ $0 }) {
            ctx.stroke(Path(ellipseIn:CGRect(x:x-3,y:y(price)-3,width:6,height:6)),with:.color(.white),lineWidth:1.2)
        }
    }
    var body: some View {
        let candle = map.candles[column]
        VStack(alignment:.leading,spacing:10) {
            HStack(alignment:.firstTextBaseline) {
                Text(number(candle.close,"USDT")).font(.title2.bold()).minimumScaleFactor(0.65).lineLimit(1)
                Spacer()
                Text("Markpreis").font(.caption).foregroundStyle(.secondary)
            }
            GeometryReader { geo in
                Canvas { context,size in draw(&context,size) }
                    .background(Color(red:0.06,green:0.07,blue:0.16))
                    .clipShape(RoundedRectangle(cornerRadius:10))
                    .contentShape(Rectangle())
                    .gesture(SpatialTapGesture().onEnded { event in
                        let step = max(1,geo.size.width-64) / CGFloat(map.hours)
                        let index = min(map.hours-1,max(0,Int(event.location.x/step)))
                        selected = selected == index || index == map.hours-1 ? nil : index
                    })
                    .accessibilityLabel("Liquidationszonen in USDT, geschätzt")
                    .accessibilityValue(dateText(candle.id.addingTimeInterval(3600)))
                    .accessibilityAdjustableAction { direction in
                        selected = max(0,min(map.hours-1,column+(direction == .increment ? 1 : -1)))
                    }
            }.frame(height:252)
            HStack(spacing:6) {
                Text("Schwach")
                LinearGradient(colors:Self.palette,startPoint:.leading,endPoint:.trailing).frame(height:6).clipShape(Capsule())
                Text("Stark")
            }.font(.caption2).foregroundStyle(.secondary)
            HStack {
                Text(dateText(candle.id.addingTimeInterval(3600))+" Wien")
                Spacer()
                if selected != nil { Button("Zurück zu aktuell") { selected = nil } }
            }.font(.caption)
            if map.cells.contains(where:{ $0.column == column }) {
                HStack(spacing:12) {
                    ForEach([true,false],id:\.self) { long in
                        VStack(alignment:.leading,spacing:4) {
                            Text(long ? "Stärkste Long-Zone" : "Stärkste Short-Zone").font(.caption).foregroundStyle(.secondary)
                            Text(number(level(long))).font(.headline).monospacedDigit()
                        }.frame(maxWidth:.infinity,alignment:.leading)
                    }
                }
            } else { Text("Keine aktiven Modellzonen").font(.subheadline) }
        }
    }
}

private struct LiquidationPanel: View {
    let coin: String
    let hours: Int
    let now: Date
    @State private var map: LiquidationMap?
    @State private var failed = false
    @State private var attempt = 0

    var body: some View {
        VStack(alignment:.leading,spacing:10) {
            Label("Schätzung · Binance Futures",systemImage:"square.stack.3d.up").font(.subheadline.bold()).foregroundStyle(mint)
            if let map, map.coin == coin, map.hours == hours, map.through <= now, now.timeIntervalSince(map.through) < 7200 {
                LiquidationChart(map:map).id(map.through)
            } else if !failed {
                ProgressView("Lade \(coin)-Zonen …").frame(maxWidth:.infinity,minHeight:160)
            }
            if failed {
                Text("Keine neuen, vollständigen Futures-Daten.").font(.subheadline)
                Button("Erneut laden") { attempt += 1 }
            }
            DisclosureGroup("Wie entstehen die Zonen?") {
                Text("Das Modell verteilt neues Open Interest zum Markpreis auf Long und Short mit 10×, 25× und 50× Hebel und 0,5 % Erhaltungsmarge. Sinkendes Open Interest schwächt Zonen ab. Erreichte Zonen entfallen. Helle Bänder zeigen relative Stärke. Die Werte sind keine beobachteten Liquidationen oder persönlichen Positionsdaten.")
                    .font(.footnote).foregroundStyle(.secondary).padding(.top,5)
            }.font(.subheadline)
        }.panel()
        .task(id:"\(coin)-\(hours)-\(Int(now.timeIntervalSince1970/300))-\(attempt)") {
            failed = false
            do {
                let fresh = try await LiquidationMap.load(coin:coin,hours:hours,now:now)
                try Task.checkCancellation()
                map = fresh
            } catch {
                if !Task.isCancelled { failed = true }
            }
        }
    }
}

enum DashboardTabs {
    static func candle(at cursor: Date?, in rows: [Candle], duration: TimeInterval) -> Candle? {
        guard let cursor, duration > 0,
              let nearest = rows.min(by: { abs($0.id.timeIntervalSince(cursor)) < abs($1.id.timeIntervalSince(cursor)) }),
              abs(nearest.id.timeIntervalSince(cursor)) <= duration / 2 else { return nil }
        return nearest
    }

    static func move(open: Double, close: Double) -> Double? {
        guard open.isFinite, close.isFinite, open > 0, close > 0 else { return nil }
        let value = (close / open - 1) * 100
        return value.isFinite ? value : nil
    }

    static func toggle(_ current: PaperOperation?, _ tapped: PaperOperation) -> PaperOperation? {
        current == tapped ? nil : tapped
    }

    static func valuation(_ stamp: Double?, now: Date, failed: Bool) -> String? {
        if failed { return "Abruf fehlgeschlagen · letzter Stand" }
        guard let stamp, stamp.isFinite else { return nil }
        let date = Date(timeIntervalSince1970:stamp / 1000)
        guard Gate.depotDate(date,now:now) else { return nil }
        return "Bewertung · " + dateText(date) + " Wien"
    }
}

struct SpotReadout: View {
    let first: Candle
    let last: Candle
    let selected: Candle?
    let duration: TimeInterval
    let low: Double
    let high: Double
    var body: some View {
        let start = selected ?? first
        let end = selected ?? last
        let move = DashboardTabs.move(open:start.open,close:end.close)
        VStack(alignment:.leading,spacing:6) {
            ViewThatFits(in:.horizontal) {
                HStack { prices(end.close,move) }
                VStack(alignment:.leading) { prices(end.close,move) }
            }
            Text(selected == nil ? "Binance Spot · Schlusskurs" : "Schluss · Kerze ab " + dateText(start.id) + " Wien")
                .font(.caption).foregroundStyle(.secondary)
            LazyVGrid(columns:[GridItem(.adaptive(minimum:88),alignment:.leading)],alignment:.leading,spacing:6) {
                SummaryMetric(label:"Eröffnung",value:number(start.open))
                SummaryMetric(label:"Tief",value:number(selected?.low ?? low))
                SummaryMetric(label:"Hoch",value:number(selected?.high ?? high))
            }
            Text((duration == 3600 ? "1 Std." : "6 Std.") + " je Kerze · Zum Ablesen streichen")
                .font(.caption2).foregroundStyle(.secondary)
        }.monospacedDigit()
    }
    @ViewBuilder private func prices(_ value: Double,_ change: Double?) -> some View {
        Text(number(value,"USDT")).font(.headline).fixedSize(horizontal:false,vertical:true)
        Text(number(change,"%",signed:true)).font(.subheadline.bold()).foregroundStyle(tone(change)).fixedSize(horizontal:false,vertical:true)
    }
}

enum DashboardReview {
    static func gap(at cursor: Date?, in segments: HistorySegments) -> HistorySegments.Gap? {
        guard let cursor else { return nil }
        return segments.gaps.first { $0.start.date < cursor && cursor < $0.end.date }
    }
    static func scope(_ rows: [Account], archive: Bool) -> [Account] {
        rows.filter { ($0.group == "Archiv") == archive }
    }
    static func matches(_ row: Account, search: String) -> Bool {
        let query = search.trimmingCharacters(in:.whitespacesAndNewlines)
        return query.isEmpty || [row.name,row.group,row.id].contains { $0.localizedCaseInsensitiveContains(query) }
    }
    static func displayRate(_ rate: Double?, euro: Bool) -> (factor: Double, euro: Bool) {
        guard euro, let rate, rate.isFinite, rate > 0 else { return (1,false) }
        return (rate,true)
    }
}

struct AssetBadge: View {
    let symbol:String
    var size:CGFloat = 24
    var body: some View {
        ZStack {
            switch symbol {
            case "BTC":
                Circle().fill(Color(red:0.97,green:0.57,blue:0.08))
                Image(systemName:"bitcoinsign").font(.system(size:size*0.68,weight:.heavy)).foregroundStyle(.white).rotationEffect(.degrees(14))
            case "ETH","SOL","XRP":
                Circle().fill(symbol == "ETH" ? Color(red:0.30,green:0.39,blue:0.83) : .black)
                Canvas { ctx,box in
                    let w = box.width/100
                    func p(_ x:CGFloat,_ y:CGFloat) -> CGPoint { CGPoint(x:x*w,y:y*w) }
                    func shape(_ points:[CGPoint]) -> Path {
                        var path = Path()
                        path.addLines(points)
                        path.closeSubpath()
                        return path
                    }
                    if symbol == "ETH" {
                        for i in [CGFloat(29),71] {
                            let tint = Color.white.opacity(i < 50 ? 1 : 0.65)
                            ctx.fill(shape([p(50,10),p(i,51),p(50,62)]),with:.color(tint))
                            ctx.fill(shape([p(50,68),p(i,56),p(50,89)]),with:.color(tint))
                            ctx.fill(shape([p(50,42),p(i,51),p(50,62)]),with:.color(.black.opacity(0.18)))
                        }
                    } else if symbol == "SOL" {
                        let grad = Gradient(colors:[Color(red:0.1,green:1,blue:0.75),Color(red:0.72,green:0.23,blue:1)])
                        for i in 0..<3 {
                            let y = CGFloat(24+i*20), dx:CGFloat = i == 1 ? 0 : 11
                            let bar = shape([p(18+dx,y),p(71+dx,y),p(82-dx,y+12),p(29-dx,y+12)])
                            ctx.fill(bar,with:.linearGradient(grad,startPoint:p(64,20),endPoint:p(32,80)))
                        }
                    } else {
                        for sign in [CGFloat(1),-1] {
                            var curve = Path()
                            curve.move(to:p(20,50-23*sign))
                            curve.addLine(to:p(38,50-7*sign))
                            curve.addQuadCurve(to:p(62,50-7*sign),control:p(50,50+3*sign))
                            curve.addLine(to:p(80,50-23*sign))
                            ctx.stroke(curve,with:.color(.white),style:StrokeStyle(lineWidth:8*w,lineCap:.round))
                        }
                    }
                }
            default:
                Circle().fill(Color.secondary.opacity(0.15))
                Text(String(symbol.prefix(1))).font(.system(size:size*0.48,weight:.bold))
            }
        }.frame(width:size,height:size).overlay(Circle().strokeBorder(.secondary.opacity(0.28))).accessibilityHidden(true)
    }
}

enum RiskPlot {
    static func fraction(_ distance:Double) -> CGFloat {
        CGFloat(min(1,max(0,distance / 20)))
    }
    struct Reading {
        let row:Depot.Risk.Alert
        let time:Double
        let source:String
    }
    static func nearest(_ depot:Depot?, now:Date, failed:Bool) -> Reading? {
        guard !failed, let depot else { return nil }
        var values:[Reading] = []
        if let risk = depot.currentRisk(now) {
            for row in risk.alerts where row.distance.isFinite {
                values.append(Reading(row:row,time:risk.checked,source:risk.local == true ? "Lokale Prüfung" : "Serverbericht"))
            }
        }
        if let futures = depot.currentFutures(now) {
            for row in futures.rows where row.distance.isFinite {
                values.append(Reading(row:row,time:futures.observed,source:"Futures"))
            }
        }
        return values.min { a,b in
            a.row.distance == b.row.distance ? a.time > b.time : a.row.distance < b.row.distance
        }
    }
    static func series(_ heat:CoinHeat) -> [Double] {
        guard let start = heat.bars.first?.open else { return [] }
        return [start] + heat.bars.map(\.close)
    }
    static func points(_ row:Depot.Risk.Alert, stops:[ConfirmedStop]) -> [(String,Double)] {
        var levels = [("Liquidation",row.boundary),("Markpreis",row.mark)]
        if let entry = row.entry, entry.isFinite, entry > 0 {
            levels.append(("Einstieg",entry))
            if row.boundStop == true, let stop = stops.first(where:{
                $0.symbol == row.symbol && $0.side == row.side && $0.entry == entry
            }) {
                levels.append((stop.basis == "MARKPRICE" ? "SL · Mark" : "SL · Letzter",stop.stop))
            }
        }
        return levels.filter { $0.1.isFinite && $0.1 > 0 }.sorted { $0.1 < $1.1 }
    }
}

struct MiniTrend: View {
    let prices:[Double]
    let change:Double?
    var body: some View {
        Canvas { context,size in
            guard prices.count > 1, let low = prices.min(), let high = prices.max() else { return }
            let tint = tone(change)
            func point(_ i:Int) -> CGPoint {
                let fraction = high > low ? (prices[i]-low)/(high-low) : 0.5
                return CGPoint(x:3+(size.width-6)*CGFloat(i)/CGFloat(prices.count-1),
                               y:4+(size.height-8)*CGFloat(1-fraction))
            }
            let first = point(0), last = point(prices.count-1)
            var line = Path()
            line.move(to:first)
            for i in prices.indices.dropFirst() { line.addLine(to:point(i)) }
            var fill = line
            fill.addLine(to:CGPoint(x:last.x,y:size.height))
            fill.addLine(to:CGPoint(x:first.x,y:size.height))
            fill.closeSubpath()
            context.fill(fill,with:.linearGradient(Gradient(colors:[tint.opacity(0.23),.clear]),startPoint:.zero,endPoint:CGPoint(x:0,y:size.height)))
            var base = Path()
            base.move(to:first)
            base.addLine(to:CGPoint(x:last.x,y:first.y))
            context.stroke(base,with:.color(.secondary.opacity(0.45)),style:StrokeStyle(lineWidth:1,dash:[3,3]))
            context.stroke(line,with:.color(tint),style:StrokeStyle(lineWidth:1.6,lineJoin:.round))
            context.fill(Path(ellipseIn:CGRect(x:last.x-2.5,y:last.y-2.5,width:5,height:5)),with:.color(tint))
        }.frame(height:34).padding(.horizontal,8).accessibilityHidden(true)
    }
}

struct DistanceDial: View {
    let row:Depot.Risk.Alert
    let limit:Int
    var body: some View {
        VStack(spacing:4) {
            ZStack(alignment:.bottom) {
                Canvas { context,size in
                    let r = min(size.width/2-10,size.height-10)
                    guard r > 0 else { return }
                    let c = CGPoint(x:size.width/2,y:size.height-6)
                    func point(_ value:Double,_ radius:CGFloat) -> CGPoint {
                        let angle = Double.pi * (1+Double(RiskPlot.fraction(value)))
                        return CGPoint(x:c.x+radius*CGFloat(cos(angle)),y:c.y+radius*CGFloat(sin(angle)))
                    }
                    func arc(_ end:Double) -> Path {
                        var path = Path()
                        path.addArc(center:c,radius:r,startAngle:.degrees(180),endAngle:.degrees(180+9*end),clockwise:false)
                        return path
                    }
                    let stroke = StrokeStyle(lineWidth:10,lineCap:.round)
                    context.stroke(arc(20),with:.color(.secondary.opacity(0.25)),style:stroke)
                    context.stroke(arc(Double(limit)),with:.color(coral),style:stroke)
                    var tick = Path()
                    tick.move(to:point(Double(limit),r-11))
                    tick.addLine(to:point(Double(limit),r+8))
                    context.stroke(tick,with:.color(.primary),lineWidth:2)
                    let p = point(row.distance,r)
                    let dot = Path(ellipseIn:CGRect(x:p.x-7,y:p.y-7,width:14,height:14))
                    context.fill(dot,with:.color(.primary))
                    context.stroke(dot,with:.color(Color(uiColor:.systemBackground)),lineWidth:2)
                }.accessibilityHidden(true)
                Text(limitText(row.distance,limit)).font(.title2.bold()).monospacedDigit()
                    .foregroundStyle(row.distance < Double(limit) ? coral : Color.primary)
                    .lineLimit(1).minimumScaleFactor(0.55).frame(maxWidth:145)
            }.frame(width:224,height:114)
            HStack { Text("0 %"); Spacer(); Text("20 %+") }.frame(width:224).font(.caption2).foregroundStyle(.secondary).accessibilityHidden(true)
            Text(row.symbol + " · " + row.side).font(.subheadline.bold())
            Text("Kleinster bekannter Abstand · Grenze \(limit) %").font(.caption).foregroundStyle(.secondary)
        }.frame(maxWidth:.infinity).accessibilityElement(children:.combine)
    }
}

struct PriceRail: View {
    let row:Depot.Risk.Alert
    let stops:[ConfirmedStop]
    private func tint(_ name:String) -> Color {
        switch name {
        case "Liquidation": return coral
        case "Einstieg": return .secondary
        case "Markpreis": return mint
        default: return .orange
        }
    }
    var body: some View {
        let levels = RiskPlot.points(row,stops:stops)
        VStack(spacing:5) {
            Canvas { context,size in
                guard let lo = levels.first?.1, let hi = levels.last?.1 else { return }
                let y = size.height/2
                var line = Path()
                line.move(to:CGPoint(x:6,y:y))
                line.addLine(to:CGPoint(x:size.width-6,y:y))
                context.stroke(line,with:.color(.secondary.opacity(0.4)),lineWidth:3)
                for (i,p) in levels.enumerated() {
                    let x = 6 + (size.width-12)*CGFloat(hi > lo ? (p.1-lo)/(hi-lo) : 0.5)
                    let offset = CGFloat(i)*12-CGFloat(levels.count-1)*6
                    var stem = Path()
                    stem.move(to:CGPoint(x:x,y:y))
                    stem.addLine(to:CGPoint(x:x,y:y+offset))
                    context.stroke(stem,with:.color(tint(p.0)),lineWidth:1.5)
                    context.fill(Path(ellipseIn:CGRect(x:x-5,y:y+offset-5,width:10,height:10)),with:.color(tint(p.0)))
                }
            }.frame(height:48).accessibilityHidden(true)
            ForEach(levels.indices,id:\.self) { i in
                let p = levels[i]
                LabeledContent {
                    Text(StopInput.display(p.1)).monospacedDigit()
                } label: {
                    HStack { Circle().fill(tint(p.0)).frame(width:9,height:9); Text(p.0) }
                }
            }
            if !levels.contains(where:{ $0.0.hasPrefix("SL") }) {
                Text("Kein eindeutig bestätigter SL").foregroundStyle(.secondary)
            }
        }.font(.caption)
    }
}

struct MarketSwitch: View {
    @Binding var coin: String
    let moves: [String:Double]
    var trends:[String:[Double]] = [:]
    @Environment(\.dynamicTypeSize) private var size
    var body: some View {
        let columns = Array(repeating:GridItem(.flexible(),spacing:6), count:size.isAccessibilitySize ? 1 : 2)
        LazyVGrid(columns:columns,spacing:6) {
            ForEach(SpotLink.coins,id:\.self) { symbol in
                let move = moves[symbol]
                let selected = coin == symbol
                Button { coin = symbol } label: {
                    VStack(spacing:3) {
                        HStack(spacing:4) {
                            if selected { Image(systemName:"checkmark").font(.caption2.bold()) }
                            AssetBadge(symbol:symbol)
                            Text(symbol).font(.subheadline.bold())
                        }
                        if let values = trends[symbol] { MiniTrend(prices:values,change:move) }
                        else { Text("Keine Daten").font(.caption2).foregroundStyle(.secondary).frame(height:34) }
                        Text(number(move,"%",signed:true)).font(.caption.bold()).monospacedDigit()
                            .foregroundStyle(tone(move)).minimumScaleFactor(0.8)
                    }.padding(.vertical,6).frame(maxWidth:.infinity,minHeight:48)
                        .background(selected ? mint.opacity(0.12) : Color.secondary.opacity(0.08),in:RoundedRectangle(cornerRadius:12))
                        .overlay(RoundedRectangle(cornerRadius:12).strokeBorder(selected ? mint : .clear,lineWidth:1))
                }.buttonStyle(.plain)
                    .accessibilityLabel(symbol + " Spot")
                    .accessibilityValue(move == nil ? "Keine vollständigen Daten" : number(move,"%",signed:true))
                    .accessibilityAddTraits(selected ? .isSelected : [])
            }
        }
    }
}

struct Market: View {
    @State private var spotCursor: Date?
    var showBoard = false
    @EnvironmentObject var s: Session
    @AppStorage("showEUR.build12") private var heatEuro = false
    @State private var coin = "BTC"
    @State private var hours = 24
    @AppStorage("markets.futures") private var futures = true
    private var timePicker: some View {
        Picker("Zeitraum",selection:$hours) {
            Text("24 Std.").tag(24)
            Text("7 Tage").tag(168)
        }.pickerStyle(.menu).fixedSize()
    }
    private var allowed: Bool { s.valid && !s.hidden && !s.depotOnly }
    var body: some View {
        TimelineView(.periodic(from:.now,by:60)) { clock in
            let now = clock.date
            VStack(spacing:10) {
                if showBoard && allowed {
                    Picker("Chart",selection:$futures) {
                        Text("Liquidationszonen").tag(true)
                        Text("Spot").tag(false)
                    }.pickerStyle(.segmented)
                }
                if showBoard && allowed && !futures {
                    let heats = SpotLink.coins.reduce(into:[String:CoinHeat]()) { values, key in
                        if !s.missing.contains(key), let series = s.market[key] {
                            values[key] = CoinHeat(series,hours:hours,now:now)
                        }
                    }
                    VStack(spacing:6) {
                        HStack {
                            Text("Spot · abgeschlossene Stunden").font(.caption).foregroundStyle(.secondary)
                            Spacer()
                            timePicker
                        }
                        MarketSwitch(coin:$coin,moves:heats.mapValues { $0.total },trends:heats.mapValues { RiskPlot.series($0) })
                    }
                } else {
                    HStack(spacing:10) {
                        Picker("Markt",selection:$coin) {
                            ForEach(SpotLink.coins,id:\.self) { Text($0).tag($0) }
                        }.pickerStyle(.segmented)
                        timePicker
                    }
                }
                if showBoard && allowed && futures {
                    LiquidationPanel(coin:coin,hours:hours,now:now).id("\(coin)-\(hours)")
                } else {
                    spot(now)
                }
                if allowed {
                    if showBoard {
                        DisclosureGroup("Coins & Radar") {
                            MarketTiles(chart:Binding(get:{ coin },set:{ coin = $0; futures = false }),now:now)
                            HourlyActivityPanel(now:now)
                        }.panel()
                    }
                    if !s.depotFailed, let depot = s.depot,
                       let total = depot.accounts.first(where:{ $0.name == "Ledger" })?.value(now),
                       !depot.holdings.isEmpty {
                        DisclosureGroup("Meine Coins · Ledger") {
                            WalletBreakdown(items:depot.holdings,total:total,rate:depot.rate(now,euro:heatEuro),euro:heatEuro,hidden:false)
                        }.panel()
                    }
                    DisclosureGroup("Marktphase & Gleichlauf") {
                        PulsePanel(expanded:true)
                        SpotLinkPanel(now:now)
                    }.panel()
                }
            }
        }
    }

    @ViewBuilder private func spot(_ now: Date) -> some View {
        let rows: [Candle] = s.missing.contains(coin) ? [] : bars(now)
        if let first = rows.first, let last = rows.last {
            let duration: TimeInterval = hours == 24 ? 3600 : 21600
            let selected = DashboardTabs.candle(at:spotCursor,in:rows,duration:duration)
            let low = rows.map(\.low).min() ?? 0
            let high = rows.map(\.high).max() ?? 1
            VStack(alignment:.leading,spacing:10) {
                SpotReadout(first:first,last:last,selected:selected,duration:duration,low:low,high:high)
                Chart {
                    if let selected {
                        RuleMark(x:.value("Auswahl",selected.id)).foregroundStyle(Color.secondary)
                            .lineStyle(StrokeStyle(lineWidth:1,dash:[3,3]))
                    }
                    ForEach(rows) { c in
                        let color = c.close >= c.open ? mint : coral
                        RuleMark(x:.value("Zeit",c.id),yStart:.value("Tief",c.low),yEnd:.value("Hoch",c.high)).foregroundStyle(color)
                        RectangleMark(x:.value("Zeit",c.id),yStart:.value("Von",min(c.open,c.close)),yEnd:.value("Bis",max(c.open,c.close)),width:.fixed(6)).foregroundStyle(color)
                    }
                }
                .chartXSelection(value:$spotCursor)
                .onChange(of:coin) { _,_ in spotCursor = nil }
                .onChange(of:hours) { _,_ in spotCursor = nil }
                .onDisappear { spotCursor = nil }
                .chartYScale(domain:low...max(low+0.01,high))
                .frame(height:210)
                .environment(\.timeZone,vienna)
                .accessibilityLabel("Spotkurs in USDT")
                Text("Bis "+dateText(last.id.addingTimeInterval(hours == 24 ? 3600 : 21600))+" Wien").font(.caption).foregroundStyle(.secondary)
                if allowed {
                    DisclosureGroup("Spot & BTC Short") {
                        ForEach(["Short",coin],id:\.self) { key in
                            let result = change(key)
                            LabeledContent(key == "Short" ? "BTC Short · realisiert" : coin+" · Kursänderung") {
                                Text(number(result,"%",signed:true)).foregroundStyle(tone(result)).monospacedDigit()
                            }
                        }
                    }.font(.subheadline)
                }
            }.panel()
        } else { Text("Keine zeitgleichen Kursdaten.").foregroundStyle(.secondary) }
    }
    private func bars(_ now: Date) -> [Candle] {
        guard let data = CoinHeat(s.market[coin] ?? [],hours:hours,now:now)?.bars else { return [] }
        guard hours == 168, data.count == 168 else { return data }
        return stride(from:0,to:168,by:6).map { i in
            let part = data[i..<(i+6)]
            return Candle(id:data[i].id,open:data[i].open,high:part.map(\.high).max()!,low:part.map(\.low).min()!,close:data[i+5].close)
        }
    }
    private func change(_ key: String) -> Double? {
        guard let lastBar = s.market[coin]?.last else { return nil }
        if key == "Short" {
            guard !s.missing.contains("compound"), let a=s.short, let through=a.through,
                  through == (lastBar.id.timeIntervalSince1970+3600)*1000, let trades=a.trades, let net=a.net else { return nil }
            let delta = trades.filter { $0.at > through-Double(hours)*3600000 }.map(\.net).reduce(0,+)
            let initial = 1000+net-delta
            return initial > 0 ? delta/initial*100 : nil
        }
        guard let rows=s.market[key],let first=rows.suffix(hours).first,let last=rows.last,last.id == lastBar.id else { return nil }
        return (last.close/first.open-1)*100
    }
}
private struct OperationLabel: View {
    let value: PaperOperation
    var body: some View {
        switch value {
        case .running: Label(value.rawValue,systemImage:"play.circle.fill").foregroundStyle(mint)
        case .bars: Label(value.rawValue,systemImage:"chart.bar.fill").foregroundStyle(.secondary)
        case .observing: Label(value.rawValue,systemImage:"waveform.path.ecg").foregroundStyle(mint)
        case .paused: Label(value.rawValue,systemImage:"pause.circle").foregroundStyle(.orange)
        case .stopped: Label(value.rawValue,systemImage:"stop.circle.fill").foregroundStyle(coral)
        case .gap: Label(value.rawValue,systemImage:"clock.badge.exclamationmark").foregroundStyle(.orange)
        case .unknown: Label(value.rawValue,systemImage:"questionmark.circle").foregroundStyle(.secondary)
        }
    }
}

struct BotDetail: View {
    @EnvironmentObject var s: Session
    let id: String
    var body: some View {
        ScrollView {
            if let a = s.allAccounts.first(where: { $0.id == id }) {
                VStack(alignment:.leading,spacing:16) {
                    let warnings = s.reports["watch"]?.warnings(for:id) ?? []
                    VStack(alignment:.leading,spacing:9) {
                        HStack {
                            Label(a.group,systemImage:"cpu").font(.subheadline.bold()).foregroundStyle(mint)
                            Spacer()
                            Button { s.star(id) } label: {
                                Image(systemName:s.favorites.contains(id) ? "star.fill":"star").foregroundStyle(.yellow).frame(width:44,height:36)
                            }.accessibilityLabel("Favorit")
                        }
                        Text(a.name).font(.title2.bold())
                        TimelineView(.periodic(from:.now,by:60)) { tick in
                            OperationLabel(value:a.operationAt(tick.date,missing:s.missing))
                            if let note = a.recordedSchedule(at:tick.date,missing:s.missing) {
                                Text(note + " · Kein Live-Abgleich mit Cubrik").font(.caption).foregroundStyle(.secondary)
                            }
                        }
                        Text("Betrieb laut letztem Bericht. Offene Positionen und Ergebnis sind davon unabhängig.").font(.caption).foregroundStyle(.secondary)
                        Text(s.hidden ? "••••" : number(a.equity,a.unit)).font(.system(size:34,weight:.bold,design:.rounded)).minimumScaleFactor(0.6).lineLimit(1)
                        if !s.hidden {
                            Text(number(a.net,a.unit,signed:true) + (a.id == "Short" || a.id == "Long" ? " · realisiert" : " · gemeldet")).foregroundStyle(tone(a.net)).bold()
                        }
                        HStack {
                            Text("Stand "+dateText(a.date)+" Wien")
                            Spacer()
                            if Date().timeIntervalSince(a.date) >= 86400 { Text("Veraltet").foregroundStyle(.orange) }
                        }.font(.caption).foregroundStyle(.secondary)
                    }.padding(18).background(LinearGradient(colors:[mint.opacity(0.17),mint.opacity(0.035)],startPoint:.topLeading,endPoint:.bottomTrailing),in:RoundedRectangle(cornerRadius:22))
                    if !warnings.isEmpty {
                        VStack(alignment:.leading,spacing:8) {
                            Label("Abgleich offen", systemImage:"exclamationmark.triangle.fill").foregroundStyle(.orange)
                            if !s.hidden {
                                ForEach(Array(warnings.enumerated()),id:\.offset) { _, value in Text(value) }
                            }
                            if let watch = s.reports["watch"] { Text("Wächter vom "+dateText(watch.date)+" Wien").font(.caption) }
                            Text("Gemeldeter Wert ohne Korrektur.").font(.caption)
                        }.panel()
                    }
                    if !s.hidden {
                        HStack {
                            Label("Offen",systemImage:"circle.dotted")
                            Text(a.open.map(String.init) ?? "–").bold()
                            Spacer()
                            Text("Abgeschlossen")
                            Text(a.closed.map(String.init) ?? "–").bold()
                        }.font(.subheadline).panel()
                        if let position = a.position { OpenPaperTrade(p:position) }
                        if let ledger = ClosedPeriod(a,period:.all) {
                            VStack(alignment:.leading,spacing:10) {
                                if let last = ledger.trades.last {
                                    HStack {
                                        SummaryMetric(label:"Profitfaktor",value:number(PaperMonth.factor(ledger.trades)))
                                        SummaryMetric(label:"Trefferquote",value:number(ledger.winRate,"%"))
                                    }
                                    MiniTrend(prices:ledger.points.map(\.balance),change:ledger.net)
                    if ledger.trades.contains(where:{ $0.uncertain == true || $0.funding == nil }) {
                        Text("Funding teilweise ungeprüft").font(.caption).foregroundStyle(.orange)
                    }
                                    LabeledContent("Letzter Abschluss",value:number(last.net,a.unit,signed:true))
                                    Text(dateText(Date(timeIntervalSince1970:last.at/1000))+" Wien · seit Start · realisiert").font(.caption).foregroundStyle(.secondary)
                                    if PaperMonth.factor(ledger.trades) == nil { Text("Kein Verlusttrade für den Profitfaktor.").font(.caption) }
                                }
                                DisclosureGroup("Performance-Kalender") {
                                    PaperCalendarView(ledger:ledger,unit:a.unit)
                                }
                            }.panel()
                            Performance(account:a)
                        }
                        else if let daily = a.daily { DailyChart(series:daily,cost:a.costPct).panel() }
                        else { Text("Kein vollständiges Handelsjournal für Kurve und Trefferquote.").font(.footnote).foregroundStyle(.secondary) }
                        VStack(alignment:.leading,spacing:10) {
                            if let base = a.initial { LabeledContent("Startkapital",value:number(base,a.unit)) }
                            if a.group == "V12" {
                                LabeledContent("Gemeldete Kosten",value:number(a.reportedCost,a.unit))
                                LabeledContent("Max. Drawdown",value:number(a.maxDD,"%"))
                                Text("Kosten werden nicht erneut abgezogen.").font(.caption)
                            }
                            if let note = a.note, !note.isEmpty { Text(a.id.hasPrefix("cubrik:") ? "Berichtsnotiz vom " + dateText(a.date) + " · " + note : note).font(.footnote) }
                            Text("– bedeutet nicht ausgewiesen.").font(.caption).foregroundStyle(.secondary)
                        }.frame(maxWidth:.infinity,alignment:.leading).panel()
                    }
                }.padding()
            } else { Text("Bericht nicht verfügbar").padding() }
        }.background(navy).navigationTitle("Botdetails").navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement:.topBarTrailing) {
                Button { s.hidden.toggle() } label: { Image(systemName:s.hidden ? "eye.slash":"eye") }.accessibilityLabel("Sichtschutz").accessibilityValue(s.hidden ? "Aktiv" : "Inaktiv")
            } }
            .refreshable { await s.refresh(force:true) }
    }
}

private struct OpenPaperTrade: View {
    let p: PaperPosition
    private func price(_ x:Double) -> String {
        x.formatted(.number.locale(Locale(identifier:"de_AT")).precision(.significantDigits(1...9)))
    }
    var body: some View {
        VStack(alignment:.leading,spacing:10) {
            HStack {
                Text("WLD · "+p.side).bold()
                Spacer()
                Text(number(p.unrealized,"USDT",signed:true)).bold().foregroundStyle(tone(p.unrealized))
            }
            Text("Offenes Ergebnis · Modellkurs in USDT").font(.caption).foregroundStyle(.secondary)
            Divider()
            LabeledContent("Einstieg",value:price(p.entry))
            LabeledContent("Menge",value:price(p.quantity)+" WLD")
            HStack {
                Text("Stopp "+price(p.stop)).foregroundStyle(coral)
                Spacer()
                Text("Ziel "+price(p.target)).foregroundStyle(mint)
            }.font(.footnote.bold())
            Text("Modellzeit "+stamp(p.at)+" Wien"+(p.catchup ? " · nachträglich erfasst":"")).font(.caption).foregroundStyle(.secondary)
        }.monospacedDigit().panel()
    }
}

struct BotRow: View {
    @EnvironmentObject var s: Session
    let a: Account
    var stamp = Date()
    private var warnings: [String] { s.reports["watch"]?.warnings(for: a.id) ?? [] }
    var body: some View {
        HStack {
            NavigationLink {
                BotDetail(id:a.id)
            } label: {
                HStack {
                    VStack(alignment:.leading,spacing:4) {
                        Text(a.name).fontWeight(.semibold).foregroundStyle(.primary)
                        if !warnings.isEmpty {
                            Label("Abgleich offen", systemImage: "exclamationmark.triangle").font(.caption).foregroundStyle(.orange)
                        }
                        if let note = a.recordedSchedule(at:stamp,missing:s.missing) {
                            Text(note + " · kein Live-Abgleich").font(.caption).foregroundStyle(.secondary)
                        } else if a.operationAt(stamp,missing:s.missing) == .unknown {
                            Text("Nur Bericht").font(.caption).foregroundStyle(.secondary)
                        } else {
                            OperationLabel(value:a.operationAt(stamp,missing:s.missing)).font(.caption.bold())
                        }
                        Text(a.group+" · "+dateText(a.date)+(s.hidden ? "" : (a.open.map { " · \($0) Pos." } ?? ""))).font(.caption).foregroundStyle(.secondary)
                    }
                    Spacer()
                    Text(s.hidden ? "••••" : number(a.net,a.unit,signed:true)).font(.subheadline.bold()).foregroundStyle(s.hidden ? Color.secondary : tone(a.net))
                }
            }
            .buttonStyle(.plain)
            Button { s.star(a.id) } label: {
                Image(systemName:s.favorites.contains(a.id) ? "star.fill":"star").foregroundStyle(s.favorites.contains(a.id) ? Color.yellow : Color.secondary.opacity(0.55)).frame(width:44,height:44)
            }.accessibilityLabel("Favorit "+a.name)
        }.padding(.vertical,2)
    }
}
// Immutable historical reference from #3241, independent of the current
// live report clock. Never included in totals, rankings or trading decisions.
private struct M5Sample: Identifiable {
    let id: String
    let trades: Int
    let net, trimmed, stress: String
    static let snapshot = [
        Self(id:"ALGO 120",trades:9,net:"+68,42",trimmed:"+8,70",stress:"+55,76"),
        Self(id:"ALGO 240",trades:8,net:"+41,70",trimmed:"−23,38",stress:"+30,46"),
        Self(id:"WLD",trades:22,net:"+6,50",trimmed:"−10,88",stress:"+0,77")
    ]
}

private struct M5Study: View {
    @EnvironmentObject var s: Session
    var body: some View {
        DisclosureGroup("Kostencheck · 30.12.2026") {
            if s.hidden { Text("Details ausgeblendet") }
            else {
                VStack(alignment:.leading,spacing:10) {
                    Text("Historischer Paper-Test · USDT").font(.caption.bold()).foregroundStyle(.secondary)
                    ForEach(M5Sample.snapshot) { row in
                        Divider()
                        Text(row.id + " · \(row.trades) von 30 Abschlüssen").font(.subheadline.bold())
                        ProgressView(value:Double(row.trades),total:30).tint(.orange)
                        LabeledContent("Netto",value:row.net)
                        LabeledContent("Ohne Top 3",value:row.trimmed)
                        LabeledContent("Doppelte Kosten",value:row.stress)
                    }
                    Text("Gleiche Ausführungen, Funding einmal berechnet. Beide Belastungstests sind getrennt. Für alle drei fehlen noch Abschlüsse und unabhängige Nachweise.")
                        .foregroundStyle(.secondary)
                }.font(.footnote).monospacedDigit().padding(.top,8)
            }
        }.panel()
    }
}

private struct QFResearchView: View {
    private func estimate(_ title: String, _ value: Double) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(title).font(.subheadline)
            Text(value.formatted(.percent.precision(.fractionLength(1))))
                .font(.title2.weight(.semibold)).monospacedDigit()
        }.accessibilityElement(children: .combine)
    }

    var body: some View {
        List {
            Section("Residual Momentum · TS41") {
                Label(QFReport.synthetic ? "Synthetische Testdaten" : "Historische Studie", systemImage: "flask")
                Text("\(QFReport.weeks) Wochen · \(QFReport.source)")
                Text("Fest im Build enthalten. Keine Live-Daten und keine Handelsfreigabe.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            Section("Aus 1.000 USD nach Kosten") {
                Text("Alle 53 Wochen · 1.637,80 USD")
                Text("Ohne die fünf besten Wochen · 630,96 USD")
                    .foregroundStyle(.orange)
                Text("Der Gewinn hängt stark von wenigen Wochen ab. Rückgänge innerhalb einer Woche sind hier nicht erfasst.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            Section("Bayes-Schätzung") {
                estimate("Wahrscheinlichkeit für einen positiven mittleren Nettoertrag pro Woche", QFReport.positive)
                Text("Das Modell schätzt den Mittelwert über viele Wochen. Einzelne Wochen können auch bei positivem Mittelwert Verluste bringen.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            Section("10.000 Simulationen über je 52 Wochen") {
                estimate("Anteil der Verläufe mit Endverlust", QFReport.loss)
                estimate("Maximaler Rückgang vom Höchststand · 95. Perzentil", abs(QFReport.drawdown))
                Text("Rund 5 % der simulierten Verläufe fallen zeitweise noch tiefer. Die kurze Datenreihe begrenzt die Aussagekraft.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
        }.navigationTitle("QF · Risiko").navigationBarTitleDisplayMode(.inline)
    }
}

enum BotShelf: Int {
    case operating = 0, archive = 1, reports = 3

    static func place(_ row:Account, now:Date, missing:[String]) -> Self {
        if row.group == "Archiv" || row.operation == "retired" { return .archive }
        // Open exposure stays visible even if a report stops updating.
        if (row.open ?? 0) > 0 || row.position != nil { return .operating }
        if row.operation == "stopped" { return .archive }
        switch row.operationAt(now,missing:missing) {
        case .running, .bars, .observing: return .operating
        case .paused, .unknown, .gap, .stopped: return .reports
        }
    }

    static func priority(_ row:Account, favorites:Set<String>) -> Int {
        let open = (row.open ?? 0) > 0 || row.position != nil
        return (open ? 0 : 2) + (favorites.contains(row.id) ? 0 : 1)
    }
}


private struct PaperCockpit: View {
    @EnvironmentObject var s: Session
    let rows:[Account]
    let now:Date
    @State private var calendarAccount:Account?
    @AppStorage("bots.pinnedCockpit") private var pinned = ""
    var body: some View {
        let options = rows.sorted { BotShelf.priority($0,favorites:s.favorites) < BotShelf.priority($1,favorites:s.favorites) }
        let picked = options.first { $0.id == pinned } ?? options.first
        VStack(alignment:.leading,spacing:9) {
            HStack {
                Label("Paper · \(rows.count) Konten",systemImage:"cpu").font(.subheadline.bold())
                Spacer()
                NavigationLink { ComparisonList() } label: { Label("Rangliste",systemImage:"list.number").font(.subheadline.bold()) }
            }
            if !s.hidden {
                let journals = s.allAccounts.filter { BotShelf.place($0,now:now,missing:s.missing) != .archive && ClosedPeriod($0,period:.all) != nil }
                if !journals.isEmpty {
                    Menu {
                        ForEach(journals) { item in
                            Button(item.name) { calendarAccount = item }
                        }
                    } label: { Label("Kalender · Konto wählen",systemImage:"calendar").font(.subheadline) }
                    .sheet(item:$calendarAccount) { selected in
                        NavigationStack {
                            ScrollView {
                                if s.valid && !s.hidden, let item = journals.first(where:{ $0.id == selected.id }),
                                   let ledger = ClosedPeriod(item,period:.all) {
                                    Text(item.name).font(.headline)
                                    Text("Journal bis " + dateText(ledger.end) + " Wien").font(.caption)
                                    PaperCalendarView(ledger:ledger,unit:item.unit).padding()
                                }
                            }.navigationTitle("Abschlüsse").navigationBarTitleDisplayMode(.inline)
                                .toolbar { ToolbarItem(placement:.confirmationAction) { Button("Fertig") { calendarAccount = nil } } }
                        }
                    }
                }
            }
            if s.hidden { Label("Werte ausgeblendet",systemImage:"eye.slash").font(.caption) }
            else if let a = picked {
                HStack {
                    Menu {
                        ForEach(options) { row in
                            Button { pinned = row.id } label: {
                                if row.id == a.id { Label(row.name,systemImage:"checkmark") }
                                else { Text(row.name) }
                            }
                        }
                    } label: {
                        HStack { Text(a.name).bold(); Image(systemName:"chevron.down").font(.caption) }.frame(minHeight:44)
                    }.accessibilityLabel("Konto wechseln, " + a.name)
                    Spacer()
                    NavigationLink { BotDetail(id:a.id) } label: {
                        Label("Details",systemImage:"chevron.right").font(.caption.bold()).frame(minHeight:44)
                    }
                }
                let ledger = ClosedPeriod(a,period:.all)
                let day = a.operationAt(now,missing:s.missing) == .gap ? nil : ledger.flatMap { PaperMonth.today($0,now:now) }
                LazyVGrid(columns:[GridItem(.adaptive(minimum:88),alignment:.leading)],alignment:.leading,spacing:8) {
                    SummaryMetric(label:"Heute realisiert",value:number(day,a.unit,signed:true),tint:tone(day))
                    SummaryMetric(label:a.id.hasPrefix("wld-breakout-forward:") ? "Netto inkl. offen" : "Netto gemeldet",value:number(a.net,a.unit,signed:true),tint:tone(a.net))
                    SummaryMetric(label:"Positionen",value:a.open.map(String.init) ?? "–")
                }
                if let ledger, !ledger.trades.isEmpty {
                    MiniTrend(prices:ledger.points.map(\.balance),change:ledger.net)
                    if ledger.trades.contains(where:{ $0.uncertain == true || $0.funding == nil }) {
                        Text("Funding teilweise ungeprüft").font(.caption).foregroundStyle(.orange)
                    }
                    Text("Realisierte Salden · Journal bis " + dateText(ledger.end) + " Wien").font(.caption).foregroundStyle(.secondary)
                } else {
                    Text("Stand " + dateText(a.date) + " Wien · – keine Tagesdaten").font(.caption).foregroundStyle(.secondary)
                }
                if a.operationAt(now,missing:s.missing) == .gap {
                    Label("Daten prüfen · letzter gemeldeter Stand",systemImage:"clock").font(.caption).foregroundStyle(.orange)
                }
            }
        }.panel()
    }
}

struct PaperCalendarView: View {
    let ledger:ClosedPeriod
    let unit:String
    @State private var page:Date?
    @State private var selection:Date?
    private func title(_ date:Date,_ pattern:String) -> String {
        let f = DateFormatter()
        f.locale = Locale(identifier:"de_AT")
        f.timeZone = vienna
        f.dateFormat = pattern
        return f.string(from:date)
    }
    var body: some View {
        let month = PaperMonth(ledger,selection:page)
        let chosen = month.days.first { $0.id == selection } ?? month.days.last(where:{ !$0.trades.isEmpty }) ?? month.days.last
        VStack(alignment:.leading,spacing:8) {
            HStack {
                Button { page = month.previous; selection = nil } label: {
                    Image(systemName:"chevron.left").frame(width:44,height:44)
                }.disabled(month.previous == nil).accessibilityLabel("Voriger Monat")
                Spacer()
                Text(title(month.first,"MMMM yyyy")).font(.headline)
                Spacer()
                Button { page = month.next; selection = nil } label: {
                    Image(systemName:"chevron.right").frame(width:44,height:44)
                }.disabled(month.next == nil).accessibilityLabel("Nächster Monat")
            }
            LazyVGrid(columns:Array(repeating:GridItem(.flexible(),spacing:3),count:7),spacing:4) {
                ForEach(["Mo","Di","Mi","Do","Fr","Sa","So"],id:\.self) { Text($0).font(.caption2.bold()).foregroundStyle(.secondary) }
                let skip = month.padding + (month.days.first.map { PaperMonth.calendar.component(.day,from:$0.id)-1 } ?? 0)
                ForEach(0..<skip,id:\.self) { _ in Color.clear.frame(height:34).accessibilityHidden(true) }
                ForEach(month.days) { day in
                    let color = tone(day.net)
                    Button { selection = day.id } label: {
                        VStack(spacing:1) {
                            Text(String(PaperMonth.calendar.component(.day,from:day.id))).font(.caption.bold())
                            Text(day.net.map { $0 > 0 ? "+" : ($0 < 0 ? "−" : "0") } ?? "·").font(.caption2.bold()).foregroundStyle(color)
                        }.frame(maxWidth:.infinity,minHeight:38)
                            .background(color.opacity(day.net == nil ? 0.06 : 0.18),in:RoundedRectangle(cornerRadius:7))
                            .overlay(RoundedRectangle(cornerRadius:7).strokeBorder(day.id == chosen?.id ? Color.primary : .clear,lineWidth:1.5))
                    }.buttonStyle(.plain)
                    .accessibilityLabel(title(day.id,"d. MMMM") + " · " + (day.net == nil ? "Keine Abschlüsse" : number(day.net,unit,signed:true)))
                    .accessibilityAddTraits(day.id == chosen?.id ? .isSelected : [])
                }
            }
            if let d = chosen {
                Divider()
                Text(title(d.id,"dd.MM.yyyy") + " · \(d.trades.count) Abschlüsse" + (d.partial ? " · Teiltag" : "")).font(.caption.bold())
                if let net = d.net { Text(number(net,unit,signed:true)).font(.title3.bold()).foregroundStyle(tone(net)) }
            }
            Text("Wien · Netto am Abschlusstag. Punkt = kein Abschluss. Leer = außerhalb des Journals.").font(.caption).foregroundStyle(.secondary)
            if ledger.trades.contains(where:{ $0.uncertain == true || $0.funding == nil }) {
                Text("Funding teilweise ungeprüft").font(.caption).foregroundStyle(.orange)
            }
        }
    }
}

struct Bots: View {
    @EnvironmentObject var s: Session
    @State private var search = ""
    @State private var group = "Alle"
    @State private var focus = 0
    @State private var operation: PaperOperation?
    @State private var section = 0
    @State private var showGaps = false
    var body: some View {
        Picker("Bots",selection:$section) {
            Text("Betrieb").tag(0)
            Text("Berichte").tag(3)
            Text("Archiv").tag(1)
            Text("Analysen").tag(2)
        }.pickerStyle(.segmented).onChange(of:section) { _,_ in
            search = ""
            group = "Alle"
            operation = showGaps && section == 3 ? .gap : nil
            showGaps = false
            focus = 0
        }
        if section == 2 {
            NavigationLink { PaperDesk(tab:7) } label: { RankLaunch() }.buttonStyle(.plain)
            studies
        } else {
            TimelineView(.periodic(from:.now,by:60)) { tick in
                VStack(alignment:.leading,spacing:8) { list(at:tick.date) }
            }
        }
    }
    @ViewBuilder private var studies: some View {
        M5Study()
        DisclosureGroup("Weitere Auswertungen") {
            VStack(alignment:.leading,spacing:10) {
                PaperDeskLink()
                NavigationLink { ResearchPage15() } label: {
                    Label("Strategien vergleichen",systemImage:"flask").frame(maxWidth:.infinity,alignment:.leading).panel()
                }
                CompareLink()
                NavigationLink { TS80EvidenceView() } label: {
                    Label("Ausführungsqualität und Vorwärtstest", systemImage: "clock")
                        .frame(maxWidth: .infinity, alignment: .leading).panel()
                }
                NavigationLink { TS70EvidenceView() } label: {
                    Label("Ausführung und Risiko", systemImage: "clock")
                        .frame(maxWidth: .infinity, alignment: .leading).panel()
                }
                NavigationLink { QF40BudgetView() } label: {
                    Label("Gemeinsames Risikobudget", systemImage: "gauge")
                        .frame(maxWidth: .infinity, alignment: .leading).panel()
                }
                NavigationLink { QF50RiskView() } label: {
                    Label("Zwischenverluste und Stresstest", systemImage: "chart.line.downtrend.xyaxis")
                        .frame(maxWidth: .infinity, alignment: .leading).panel()
                }
                NavigationLink { QF60RiskView() } label: {
                    Label("Verlustlimit und ALGO-Belegung", systemImage: "shield")
                        .frame(maxWidth: .infinity, alignment: .leading).panel()
                }
                NavigationLink { QF70RiskView() } label: {
                    Label("Portfoliorisiko und ALGO-Gruppierung", systemImage: "shield.lefthalf.filled")
                        .frame(maxWidth: .infinity, alignment: .leading).panel()
                }
                NavigationLink { QF80QualityView() } label: {
                    Label("Datenqualität und Vorwärtsprüfung", systemImage: "checklist")
                        .frame(maxWidth: .infinity, alignment: .leading).panel()
                }
                NavigationLink { QFResearchView() } label: {
                    Label("Residual Momentum · Risiko", systemImage: "chart.bar")
                        .frame(maxWidth: .infinity, alignment: .leading).panel()
                }
                DisclosureGroup("Tagesbericht und Forschung") { PaperLaunch15(); PaperHome() }
            }.padding(.top,10)
        }.font(.subheadline)
    }
    private func quickFilters(_ counts: [PaperOperation:Int]) -> some View {
        LazyVGrid(columns:[GridItem(.adaptive(minimum:128),spacing:8)],spacing:8) {
            ForEach(PaperOperation.allCases.filter { counts[$0,default:0] > 0 || operation == $0 },id:\.self) { state in
                let selected = operation == state
                let count = counts[state,default:0]
                Button {
                    operation = DashboardTabs.toggle(operation,state)
                } label: {
                    HStack(spacing:5) {
                        if selected { Image(systemName:"checkmark") }
                        Text(state.rawValue).font(.caption.bold()).fixedSize(horizontal:false,vertical:true)
                        Spacer(minLength:2)
                        Text(String(count)).font(.headline).monospacedDigit()
                    }.padding(.horizontal,10).frame(minHeight:44)
                        .background(selected ? mint.opacity(0.18) : Color.secondary.opacity(0.09),in:RoundedRectangle(cornerRadius:12))
                }.buttonStyle(.plain)
                    .accessibilityLabel(state.rawValue + " · " + String(count))
                    .accessibilityAddTraits(selected ? .isSelected : [])
            }
        }
    }
    @ViewBuilder private func list(at stamp: Date) -> some View {
        let shelf = BotShelf(rawValue:section) ?? .operating
        let lists = Dictionary(grouping:s.allAccounts) { BotShelf.place($0,now:stamp,missing:s.missing) }
        let scope = lists[shelf,default:[]]
        let issues = lists[.reports,default:[]].filter { $0.operationAt(stamp,missing:s.missing) == .gap }.count
        let matches = scope.filter { a in
            guard group == "Alle" || a.group == group else { return false }
            guard DashboardReview.matches(a,search:search) else { return false }
            switch focus {
            case 1: return (a.open ?? 0) > 0 || a.position != nil
            case 2: return a.trades != nil || a.daily != nil
            case 3: return s.favorites.contains(a.id)
            default: return true
            }
        }
        let result = PaperList(matches,now:stamp,missing:s.missing,operation:operation)
        let items = matches.filter { operation == nil || $0.operationAt(stamp,missing:s.missing) == operation }
            .sorted { BotShelf.priority($0,favorites:s.favorites) < BotShelf.priority($1,favorites:s.favorites) }
        if shelf == .operating { PaperCockpit(rows:scope,now:stamp) }
        if shelf == .archive {
            Label("Ausgesonderte und gestoppte Berichte · Historie bleibt erhalten",systemImage:"archivebox")
                .font(.caption).foregroundStyle(.secondary)
        } else if shelf == .reports {
            Text("Pausierte Konten und Berichte ohne aktuellen Betriebsnachweis.").font(.caption).foregroundStyle(.secondary)
        } else {
            if issues > 0 {
                Button { showGaps = true; section = 3 } label: {
                    HStack {
                        Label("\(issues) Berichte mit Datenlücken",systemImage:"clock.badge.exclamationmark")
                        Spacer()
                        Image(systemName:"chevron.right")
                    }.font(.subheadline.bold()).foregroundStyle(.orange).frame(minHeight:44)
                }
            }
            if scope.isEmpty {
                Text("Keine aktuelle Betriebsmeldung oder bekannte offene Position. Unter Berichte findest du die übrigen Konten.").font(.subheadline)
            }
        }
        quickFilters(result.counts)
        Picker("Ansicht",selection:$focus) {
            Text("Alle").tag(0)
            Text("Offen").tag(1)
            Text("Kurven").tag(2)
            Text("Favoriten").tag(3)
        }.pickerStyle(.segmented)
        HStack(spacing:8) {
            Image(systemName:"magnifyingglass").foregroundStyle(.secondary)
            TextField("Bot suchen",text:$search).autocorrectionDisabled()
            if !search.isEmpty {
                Button { search = "" } label: {
                    Image(systemName:"xmark.circle.fill").frame(width:44,height:44)
                }.accessibilityLabel("Suche löschen")
            }
            Menu {
                Picker("Gruppe",selection:$group) {
                    ForEach(["Alle"]+Set(scope.map(\.group)).sorted(),id:\.self) { Text($0).tag($0) }
                }
                Picker("Betrieb",selection:$operation) {
                    Text("Alle").tag(nil as PaperOperation?)
                    ForEach(PaperOperation.allCases,id:\.self) { item in
                        Text("\(item.rawValue) · \(result.counts[item,default:0])").tag(Optional(item))
                    }
                }
            } label: {
                Image(systemName:operation != nil || group != "Alle" ? "line.3.horizontal.decrease.circle.fill" : "line.3.horizontal.decrease.circle")
                    .font(.title3).frame(width:44,height:44)
            }.accessibilityLabel("Gruppe und Betrieb filtern")
        }.padding(.leading,12).frame(minHeight:44).background(.thinMaterial,in:RoundedRectangle(cornerRadius:12))
        HStack {
            Text("\(items.count) Treffer").font(.caption.bold()).foregroundStyle(.secondary)
            if group != "Alle" { Text(group).font(.caption) }
            if let operation { Text(operation.rawValue).font(.caption.bold()).foregroundStyle(mint) }
            Spacer(minLength:0)
            if operation != nil || group != "Alle" || focus != 0 || !search.isEmpty {
                Button("Zurücksetzen") {
                    operation = nil
                    focus = 0
                    group = "Alle"
                    search = ""
                }.font(.caption.bold()).frame(minHeight:44).accessibilityLabel("Alle Filter zurücksetzen")
            }
        }
        DisclosureGroup("Status und Sortierung") {
            Text("Offene Positionen stehen zuerst, Favoriten innerhalb jeder Gruppe oben. Läuft erfordert eine ausdrückliche Betriebsmeldung. Kerzen verarbeitet bestätigt nur die letzte Auswertung. Beobachtet bedeutet, dass die Quelle innerhalb der letzten Stunde eine laufende Beobachtung gemeldet hat. Offen filtert Positionen. Demo-Berichte zeigen den dokumentierten Zeitplan, ohne Live-Abfrage bei Cubrik. Unbekannt bedeutet, dass die Quelle keinen eindeutigen Betriebsstatus liefert. Daten prüfen weist auf fehlende oder alte Meldungen hin. Die Zähler gelten für die gewählte Liste und berücksichtigen die Suche.").font(.footnote)
        }.font(.caption).foregroundStyle(.secondary)
        if items.isEmpty && !scope.isEmpty { Text("Keine passenden Berichte. Filter oder Suche ändern.").foregroundStyle(.secondary) }
        if !items.isEmpty { LazyVStack(spacing:6) { ForEach(items) { BotRow(a:$0,stamp:stamp); Divider() } }.panel() }

    }
}
private struct PaperLaunch15: View {
    @EnvironmentObject var s: Session
    var body: some View {
        TimelineView(.periodic(from: .now, by: 60)) { tick in
            if s.valid && !s.depotOnly && !Gate.depotOnly(at: tick.date) {
                if s.hidden {
                    Label("Paperübersicht ausgeblendet", systemImage: "eye.slash").panel()
                } else {
                    let info = PaperOverview15(reports: s.reports, missing: s.missing, now: tick.date)
                    VStack(alignment: .leading, spacing: 12) {
                        HStack {
                            Label("Paperübersicht", systemImage: "square.grid.2x2.fill").font(.headline)
                            Spacer()
                            if let last = s.last { Text("Abruf " + dateText(last)).font(.caption).foregroundStyle(.secondary) }
                        }
                        if info.count == 0 {
                            Text(s.busy ? "Berichte werden geladen …" : "Keine Paperberichte verfügbar.")
                                .foregroundStyle(.secondary)
                        } else {
                            PaperCounts15(info: info)
                        }
                        if info.missing > 0 {
                            Text("Fehlende oder veraltete Quellen: \(info.missing)").font(.footnote).foregroundStyle(.orange)
                        }
                        Divider()
                        NavigationLink { PaperDesk(tab:7) } label: { RankLaunch() }
                        NavigationLink { PaperDesk(tab: 4) } label: {
                            VStack(alignment: .leading, spacing: 4) {
                                Label("Risikobudget", systemImage: "shield.lefthalf.filled").fontWeight(.bold)
                                if let overlap = info.overlap {
                                    if overlap.multiple {
                                        Text("WLD mehrfach belegt").foregroundStyle(.orange)
                                    } else if overlap.unknown > 0 {
                                        Text("WLD · Zuordnung unvollständig").foregroundStyle(.orange)
                                    } else {
                                        Text("WLD · keine Mehrfachbelegung gemeldet").foregroundStyle(.secondary)
                                    }
                                } else {
                                    Text("WLD · Zuordnung offen").foregroundStyle(.secondary)
                                }
                            }.font(.subheadline)
                            Spacer()
                            Image(systemName: "chevron.right")
                        }.frame(minHeight: 44)
                        NavigationLink { ComparisonList() } label: {
                            Label("Botvergleich · \(info.groups) Gruppen", systemImage: "chart.bar.fill")
                            Spacer()
                            Image(systemName: "chevron.right")
                        }.frame(minHeight: 44)
                        NavigationLink { ResearchPage15() } label: {
                            Label("Strategien vergleichen", systemImage: "flask.fill")
                            Spacer()
                            Image(systemName: "chevron.right")
                        }.frame(minHeight: 44)
                    }.buttonStyle(.plain).panel()
                }
            }
        }
    }
}

struct PaperCounts15: View {
    let info: PaperOverview15
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            LazyVGrid(columns: [GridItem(.adaptive(minimum: 112), spacing: 8)], spacing: 8) {
                tile("Berichte", info.count, 0, "doc.text", mint)
                tile("Mit Position", info.withPositions, 6, "tray.full", .primary)
                tile("Journal heute", info.journals, 1, "calendar", .primary)
                tile("Prüfen", info.review, 2, "exclamationmark.triangle", info.review > 0 ? .orange : .secondary)
            }
            if info.unknownPositions > 0 {
                Text("Positionsstatus unbekannt bei \(info.unknownPositions) Einträgen.").font(.caption).foregroundStyle(.secondary)
            }
            Text("Berichtszeilen können sich überschneiden.").font(.caption).foregroundStyle(.secondary)
        }
    }
    private func tile(_ title: String, _ count: Int, _ tab: Int, _ icon: String, _ color: Color) -> some View {
        NavigationLink { PaperDesk(tab: tab) } label: {
            VStack(alignment: .leading, spacing: 6) {
                HStack {
                    Text(String(count)).font(.title2.bold()).monospacedDigit()
                    Spacer()
                    Image(systemName: icon).font(.footnote)
                }.foregroundStyle(color)
                Text(title).font(.footnote).fixedSize(horizontal: false, vertical: true)
            }.frame(maxWidth: .infinity, alignment: .leading).padding(10)
                .background(Color.secondary.opacity(0.09), in: RoundedRectangle(cornerRadius: 12))
        }.buttonStyle(.plain).accessibilityElement(children: .combine)
    }
}

private struct ResearchPage15: View {
    @EnvironmentObject var s: Session
    var body: some View {
        ScrollView { VStack(alignment: .leading, spacing: 16) { Research() }.padding() }
            .navigationTitle("Strategien").navigationBarTitleDisplayMode(.inline)
            .refreshable { await s.refresh(force: true) }
    }
}

struct Research: View {
    @EnvironmentObject var s: Session
    @State private var phase = StudyPhase15.forward
    @State private var query = ""
    @State private var filter = StudyFilter19.all
    var body: some View {
        if s.hidden {
            Label("Sichtschutz aktiv", systemImage: "eye.slash")
        } else if s.valid && !s.depotOnly, let report = s.reports["research"] {
            let variants = filter.rows(report.rows, phase: phase, query: query)
            if Date() >= Gate.cutoff {
                Label("Archiv 2026 · keine laufenden Testergebnisse", systemImage: "lock.fill")
            }
            Text("Simulation · " + dateText(report.date) + " Wien").font(.subheadline).foregroundStyle(.secondary)
            if s.missing.contains("research") || report.olderThanDay(at: Date()) {
                Label("Letzter verfügbarer Bericht", systemImage: "clock").foregroundStyle(.orange)
            }
            Picker("Testphase", selection: $phase) {
                ForEach(StudyPhase15.allCases, id: \.self) { item in Text(item.title).tag(item) }
            }.pickerStyle(.menu)
            Picker("Prüffilter", selection: $filter) {
                ForEach(StudyFilter19.allCases, id: \.self) { item in Text(item.rawValue).tag(item) }
            }.pickerStyle(.menu)
            TextField("Variante suchen", text: $query).textFieldStyle(.roundedBorder).autocorrectionDisabled()
            Text("\(variants.count) Treffer · nach Name").font(.subheadline.bold())
            DisclosureGroup("Warum keine Rangliste?") {
                Text("Für einen fairen Vergleich fehlen einheitliche Angaben zu Zeitraum, Startkapital, Risikobudget, Kosten und Funding. Der Zeitstempel bezeichnet den Bericht. Fehlende Werte erscheinen als Strich.")
                    .frame(maxWidth: .infinity, alignment: .leading).padding(.top, 6)
            }.font(.footnote)
            if variants.isEmpty { Text("Keine Treffer in dieser Testphase.").foregroundStyle(.secondary) }
            ForEach(variants) { row in
                NavigationLink { StudyDetail15(name: row.name) } label: {
                    VStack(alignment: .leading, spacing: 8) {
                        HStack {
                            Text(row.name).bold()
                            Spacer()
                            Image(systemName: "chevron.right").font(.caption)
                        }
                        if let hint = StudyFilter19.caution(row) {
                            Label(hint, systemImage: "info.circle").font(.footnote).foregroundStyle(.orange)
                        }
                        StudyMetrics15(row: row)
                    }.panel()
                }.buttonStyle(.plain)
            }
        } else { Text("Forschungsbericht nicht verfügbar.") }
    }
}

struct StudyMetrics15: View {
    let row: Account
    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(number(row.net, row.unit, signed: true)).foregroundStyle(tone(row.net))
                .font(.title3.bold()).monospacedDigit()
            LabeledContent("Trades", value: row.closed.map { String($0) } ?? "–")
            LabeledContent("Max. Drawdown", value: number(row.maxDD, "%"))
            LabeledContent("Ohne besten Trade", value: number(row.withoutBest, row.unit, signed: true))
        }.font(.subheadline)
    }
}

private struct StudyDetail15: View {
    @EnvironmentObject var s: Session
    @State private var paperID = ""
    let name: String
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 14) {
                if s.valid && !s.depotOnly && !s.hidden, let report = s.reports["research"] {
                    let rows = StudyPhase15.comparison(report.rows, name: name)
                    Text(name).font(.title2.bold())
                    if Date() >= Gate.cutoff {
                        Label("Archiv 2026 · keine laufenden Testergebnisse", systemImage: "lock.fill")
                    }
                    Text("Simulation · " + dateText(report.date) + " Wien").font(.caption)
                    Text("\(rows.count) von \(StudyPhase15.allCases.count) Phasen im Bericht").font(.subheadline.bold())
                    let paper = PaperSnapshot.collect(s.reports,missing:s.missing,now:Date())
                        .filter { $0.account.unit == "USDT" }.sorted { $0.id < $1.id }
                    DisclosureGroup("Paperkonto danebenlegen") {
                        VStack(alignment:.leading,spacing:8) {
                            if paper.isEmpty {
                                Text("Kein USDT-Paperbericht verfügbar.")
                            } else {
                                Picker("Paperkonto",selection:$paperID) {
                                    Text("Bitte auswählen").tag("")
                                    ForEach(paper) { item in
                                        Text(item.account.name + " · " + item.source).tag(item.id)
                                    }
                                }.pickerStyle(.menu)
                                if let item = paper.first(where:{ $0.id == paperID }) {
                                    Text("Paper · " + item.account.name).bold()
                                    Text(item.source + " · " + dateText(item.account.date) + " Wien")
                                    LabeledContent("Gemeldetes Netto",value:number(item.account.net,"USDT",signed:true))
                                    LabeledContent("Abschlüsse",value:item.account.closed.map { String($0) } ?? "–")
                                    if !item.flags.isEmpty {
                                        Text(item.flags.joined(separator:" · ")).foregroundStyle(.orange)
                                    }
                                    Text("Manuelle Auswahl. Strategieversion, Laufzeit, Kapital und Kosten sind nicht als identisch belegt. Ein Renditeabstand wäre irreführend.")
                                        .foregroundStyle(.secondary)
                                } else if !paperID.isEmpty {
                                    Text("Ausgewählter Bericht nicht mehr verfügbar.").foregroundStyle(.orange)
                                    Button("Auswahl zurücksetzen") { paperID = "" }
                                }
                            }
                        }.font(.footnote).padding(.top,8)
                    }.panel()
                    Text("Netto enthält auch offene Bewertungen. „Ohne besten Trade“ umfasst nur Abschlüsse. Die Differenz ist daher kein Maß für den besten Trade.")
                        .font(.footnote).foregroundStyle(.secondary)
                    if s.missing.contains("research") || report.olderThanDay(at: Date()) {
                        Text("Letzter verfügbarer Bericht").foregroundStyle(.orange)
                    }
                    ForEach(StudyPhase15.allCases, id: \.self) { item in
                        VStack(alignment: .leading, spacing: 8) {
                            Text(item.title).font(.headline)
                            if let row = rows.first(where: { $0.group == item.rawValue }) {
                                if let hint = StudyFilter19.caution(row) {
                                    Label(hint, systemImage: "info.circle").font(.footnote).foregroundStyle(.orange)
                                }
                                StudyMetrics15(row: row)
                            } else {
                                Text("Kein Ergebnis für diese Phase").foregroundStyle(.secondary)
                            }
                        }.frame(maxWidth: .infinity, alignment: .leading).panel()
                    }
                    Text("Zeiträume und Anzahl der Abschlüsse können abweichen. Die Phasen lassen sich nicht zu einer Gesamtrendite addieren.").font(.footnote).foregroundStyle(.secondary)
                } else { Label("Ansicht gesperrt", systemImage: "lock") }
            }.padding()
        }.navigationTitle("Phasenvergleich").navigationBarTitleDisplayMode(.inline)
    }
}

struct WatchPanel: View {
    @EnvironmentObject var s: Session
    let report: Report
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Bericht vom " + dateText(report.date) + " Wien").font(.subheadline)
            if s.missing.contains("watch") {
                Label("Letzter Abruf fehlgeschlagen oder älter als der angezeigte Bericht.", systemImage: "wifi.exclamationmark").foregroundStyle(.orange)
            }
            if report.olderThanDay(at: Date()) {
                Label("Bericht mindestens 24 Stunden alt", systemImage: "clock").foregroundStyle(.orange)
            }
            Text("Prüfhinweise · \(report.alarms.count)").font(.headline)
            ForEach(Array(report.alarms.enumerated()), id: \.offset) { _, value in
                if !s.hidden && value.hasPrefix("D2:") && value.contains("ETH-Long fehlt") {
                    Label("Im D2-Test fehlt die ETH-Long-Position. Tracker und OKX melden sie laut Bericht weiterhin. Die Testdaten stimmen nicht überein.",systemImage:"info.circle")
                    DisclosureGroup("Originalmeldung") { Text(value).font(.caption) }
                } else {
                    Label(s.hidden ? "••••" : value, systemImage:"info.circle").foregroundStyle(.secondary)
                }
            }
            if !report.notes.isEmpty {
                Divider()
                Text("Hinweise · \(report.notes.count)").font(.headline)
                ForEach(Array(report.notes.enumerated()), id: \.offset) { _, value in
                    Label(s.hidden ? "••••" : value, systemImage: "info.circle").foregroundStyle(.secondary)
                }
            }
        }.frame(maxWidth: .infinity, alignment: .leading).panel()
    }
}
private struct LimitControl: View {
    let now:Date
    @EnvironmentObject var s: Session
    @EnvironmentObject var device: NativePushDevice
    @Environment(\.scenePhase) private var phase
    @State private var remote: Int?
    @State private var saving = false
    @State private var failed = false
    @State private var request = UUID()

    var body: some View {
        VStack(alignment:.leading,spacing:8) {
            Label("Liquidationsabstand",systemImage:"scope").font(.headline)
            if !s.hidden {
                if let reading = RiskPlot.nearest(s.depot,now:now,failed:s.depotFailed) {
                    DistanceDial(row:reading.row,limit:s.liquidationPct)
                    Text(reading.source + " · " + stamp(reading.time) + " Wien").font(.caption).foregroundStyle(.secondary).frame(maxWidth:.infinity)
                    if !s.riskCenter.complete { Text("Teilprüfung · weitere Abstände offen").font(.caption).foregroundStyle(.orange) }
                } else {
                    Text("Kein aktueller Einzelabstand verfügbar").font(.caption).foregroundStyle(.secondary)
                }
            }
            Stepper(value:Binding(get:{ s.liquidationPct },set:{ s.saveLimit($0) }),in:LiquidationLimit.range) {
                Text("Unter \(s.liquidationPct) %").font(.title3.bold()).monospacedDigit()
            }.disabled(saving)
            HStack {
                ForEach([3,5,7,10],id:\.self) { pct in
                    Button { s.saveLimit(pct) } label: {
                        Text("\(pct) %").font(.subheadline.bold()).frame(maxWidth:.infinity,minHeight:44)
                            .background(s.liquidationPct == pct ? mint.opacity(0.18) : Color.secondary.opacity(0.08),in:Capsule())
                    }.buttonStyle(.plain).accessibilityAddTraits(s.liquidationPct == pct ? .isSelected : [])
                }
            }.disabled(saving)
            Text("App sofort · Standard 5 % · Je kleiner der Wert, desto später die Warnung.")
                .font(.caption).foregroundStyle(.secondary)
            Divider()
            if let remote {
                Label("iPhone-Push · unter \(remote) %",systemImage:remote == s.liquidationPct ? "checkmark.circle" : "arrow.triangle.2.circlepath")
                    .font(.subheadline.bold())
            } else {
                Text("Push-Grenze nicht bestätigt").font(.subheadline.bold())
            }
            if remote != s.liquidationPct, device.token != nil, device.allowed {
                Button(saving ? "Wird geprüft …" : "Für Push übernehmen") {
                    Task { await sync(save:true) }
                }.buttonStyle(.bordered).disabled(saving)
            }
            if failed { Text("Nur in der App gespeichert. Push-Verbindung und Serverversion prüfen.").font(.caption).foregroundStyle(.orange) }
            if s.liquidationPct > 5 || (remote ?? 0) > 5 {
                Text("Bei einer Push-Grenze über 5 % folgt unter 5 % ein kritischer Alarm.").font(.caption)
            }
            Text("Web-Alarme und Datenlücken bleiben unverändert.").font(.caption).foregroundStyle(.secondary)
        }.panel()
        .task(id:phase == .active && device.allowed ? device.token : nil) { await sync(save:false) }
    }
    @MainActor private func sync(save: Bool) async {
        let id = UUID()
        request = id
        remote = nil
        failed = false
        saving = false
        guard phase == .active, device.allowed, let token = device.token, s.valid else { return }
        let limit = s.liquidationPct
        saving = save
        defer { if request == id { saving = false } }
        do {
            let data = try await s.nativePush(save ? "threshold" : "status",token:token,limit:save ? limit : nil)
            let result = try JSONDecoder().decode(NativePushState.self,from:data)
            guard request == id, device.token == token, s.valid, !Task.isCancelled else { return }
            if result.confirmed(bound:true), let value = result.liquidationPct, LiquidationLimit.range.contains(value) {
                remote = value
            }
            failed = save && remote != limit
        } catch { if request == id { failed = save } }
    }
}

struct Alerts: View {
    @EnvironmentObject var s: Session
    @State private var allWarnings = false
    var body: some View {
        TimelineView(.periodic(from:.now,by:15)) { tick in
            RiskBanner(now:tick.date,details:true)
            LimitControl(now:tick.date)
            if !s.hidden && !s.riskCenter.incidents.isEmpty {
                let active = s.riskCenter.incidents.values.sorted { $0.distance < $1.distance }
                let pending = active.filter { !$0.seen }
                let visible = allWarnings ? active : pending
                VStack(alignment:.leading,spacing:8) {
                    Picker("Warnungen",selection:$allWarnings) {
                        Text("Ungelesen · " + String(pending.count)).tag(false)
                        Text("Alle · " + String(active.count)).tag(true)
                    }.pickerStyle(.segmented)
                    if visible.isEmpty {
                        Button { allWarnings = true } label: {
                            Label("Gelesene Warnungen prüfen (\(active.count))",systemImage:"eye")
                                .font(.subheadline.bold()).frame(minHeight:44)
                        }
                        Text("Alle gelesen. Der Risikostatus bleibt unverändert.").font(.caption).foregroundStyle(.secondary)
                    }
                    ForEach(visible) { item in
                        IncidentCard(item:item,now:tick.date)
                    }
                }
            }
        }
        VStack(alignment:.leading,spacing:4) {
            NavigationLink { NativePushSettings() } label: {
                HStack {
                    Label("Push auf diesem iPhone",systemImage:"bell.badge.fill").font(.subheadline.bold())
                    Spacer()
                    Image(systemName:"chevron.right").font(.caption).foregroundStyle(.secondary)
                }.frame(minHeight:44).contentShape(Rectangle())
            }.buttonStyle(.plain)
            if !s.depotOnly {
                Divider()
                DisclosureGroup {
                    PaperDiagnostics().padding(.top,8)
                } label: {
                    Label("Systemberichte",systemImage:"list.bullet.rectangle")
                        .font(.subheadline.bold()).frame(minHeight:44)
                }
            }
        }.panel()
    }
}

private struct PaperDiagnostics: View {
    @EnvironmentObject var s: Session
    @State private var olderOnly = false
    var body: some View {
        PaperDeskLink(warnings:true)
        Text("Testbetrieb").font(.title2.bold())
        if let r = s.reports["watch"] { WatchPanel(report: r) }
        else { Text("Kein Wächterbericht verfügbar.") }
        Text("Meldungen aus dem letzten Bericht. Keine Push-Nachrichten.").font(.footnote).foregroundStyle(.secondary)
        if !s.missing.isEmpty {
            Text("Abruf prüfen").bold()
            Text(s.missing.map { $0 == "server" ? "Paperbericht des Servers · unabhängig vom Depot" : $0 }.joined(separator:", ")).foregroundStyle(.orange)
        }
        let now = Date()
        let old = s.reports.filter { $0.value.olderThanDay(at: now) }
        let keys = (olderOnly ? old : s.reports).keys.sorted {
            let a = s.reports[$0]?.at ?? 0
            let b = s.reports[$1]?.at ?? 0
            return a == b ? $0 < $1 : a < b
        }
        Text("Datenstand · Wien").font(.title2.bold())
        Toggle("Ab 24 Stunden · \(old.count)", isOn: $olderOnly)
        Text("Älteste Berichte zuerst. Auch Archive und Vergleiche sind enthalten.").font(.caption).foregroundStyle(.secondary)
        ForEach(keys, id: \.self) { key in
            if let report = s.reports[key] {
                LabeledContent(key, value: dateText(report.date)).font(.subheadline)
                    .foregroundStyle(report.olderThanDay(at: now) ? Color.orange : Color.primary)
            }
        }
    }
}

struct Performance: View {
    @EnvironmentObject var s: Session
    let account: Account
    @State private var period = ReportingPeriod.all
    @State private var cursor: Date?
    var body: some View {
        if let result = ClosedPeriod(account, period: period) {
            VStack(alignment: .leading, spacing: 12) {
                Text(account.name + " · Realisiert").font(.headline)
                Picker("Zeitraum", selection: $period) {
                    ForEach(ReportingPeriod.allCases, id: \.self) { Text($0.rawValue).tag($0) }
                }.pickerStyle(.segmented)
                if s.hidden {
                    Label("Werte ausgeblendet", systemImage: "eye.slash")
                } else if result.trades.isEmpty {
                    Text("Keine Abschlüsse in diesem Zeitraum.").foregroundStyle(.secondary)
                } else {
                    Text(number(result.net,"USDT",signed:true) + " · " + number(result.percent,"%",signed:true))
                        .font(.title3.bold()).foregroundStyle(tone(result.net)).minimumScaleFactor(0.7)
                    let selected = result.selected(cursor)
                    if let selected {
                        Text(dateText(selected.time)+" Wien · "+number(selected.balance,"USDT")).font(.caption.bold()).monospacedDigit()
                    } else { Text("Über die Kurve streichen, um den Saldo abzulesen.").font(.caption).foregroundStyle(.secondary) }
                    Chart {
                        ForEach(result.points) { point in
                            LineMark(x:.value("Zeit",point.time),y:.value("USDT",point.balance))
                                .interpolationMethod(.stepEnd).foregroundStyle(tone(result.net))
                        }
                        if let selected {
                            RuleMark(x:.value("Zeit",selected.time)).foregroundStyle(Color.secondary)
                            PointMark(x:.value("Zeit",selected.time),y:.value("USDT",selected.balance)).foregroundStyle(tone(result.net))
                        }
                    }.chartXSelection(value:$cursor).chartYScale(domain:.automatic(includesZero:false))
                        .chartXAxis(.hidden).environment(\.locale,Locale(identifier:"de_AT")).frame(height:135).onChange(of:period) { _,_ in cursor = nil }
                    HStack {
                        VStack(alignment:.leading,spacing:4) {
                            Text("Trefferquote").font(.caption).foregroundStyle(.secondary)
                            Text(number(result.winRate,"%")).font(.title3.bold())
                            Text("\(result.wins) von \(result.trades.count) positiv").font(.caption)
                        }
                        Spacer()
                        VStack(alignment:.trailing,spacing:4) {
                            Text("Max. Drawdown").font(.caption).foregroundStyle(.secondary)
                            Text(number(result.drawdown,"%")).font(.title3.bold())
                            Text("Realisierte Salden").font(.caption)
                        }
                    }.monospacedDigit()
                    Divider()
                    LabeledContent("Gebühren", value: number(result.sum(\.fee), "USDT"))
                    LabeledContent("Funding", value: number(result.sum(\.funding), "USDT", signed: true))
                    if account.id.hasPrefix("wld-breakout-forward:") {
                        LabeledContent("Slippage", value: number(result.sum(\.slip), "USDT"))
                    }
                    if result.trades.contains(where: { $0.uncertain == true }) {
                        Text("Funding teilweise ungeprüft").foregroundStyle(.orange).font(.caption)
                    }
                }
                Text("\(dateText(result.start)) – \(dateText(result.end)) Wien · \(result.trades.count) Abschlüsse")
                    .font(.caption).foregroundStyle(.secondary)
                if result.partial { Text("Teilzeitraum ab Botstart").font(.caption).foregroundStyle(.orange) }
                Text("Nur abgeschlossene Trades. Funding mit Vorzeichen. Drawdown aus realisierten Salden.").font(.caption).foregroundStyle(.secondary)
            }.panel()
        }
    }
}

struct DailyChart: View {
    let series: [DailyReturn]
    let cost: Double?
    @State private var selectedDay: Date?
    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("MT · Rendite seit Start").font(.headline)
            if let item = VenueSeries.nearest(selectedDay,in:series) ?? series.last {
                Text(String(ISO8601DateFormatter().string(from:item.date).prefix(10))+" · "+number(item.value,"%",signed:true)).font(.subheadline.bold())
            }
            Chart(series) { item in
                LineMark(x: .value("Tag", item.date), y: .value("Prozent", item.value)).foregroundStyle(mint)
            }.chartXSelection(value:$selectedDay).frame(height: 140)
            LabeledContent("Gemeldete Kosten", value: number(cost, "%"))
            Text("Tagesstände in % · UTC").font(.caption)
        }.environment(\.timeZone, TimeZone(secondsFromGMT: 0)!)
    }
}

struct CompareLink: View {
    @EnvironmentObject var s: Session
    var body: some View {
        NavigationLink {
            ComparisonList()
        } label: {
            HStack {
                Label("V12 · Rangliste", systemImage: "chart.bar.fill").bold()
                Spacer()
                Text("\(Comparison.available(s.reports, missing: s.missing, now: Date()).count) Gruppen").font(.caption)
                Image(systemName: "chevron.right")
            }.panel()
        }
    }
}

struct ComparisonList: View {
    @State private var order = PaperOrder.net
    @State private var minimum = 0
    @State private var query = ""
    @EnvironmentObject var s: Session
    var body: some View {
        let groups = Comparison.available(s.reports, missing: s.missing, now: Date())
        let visible = groups.compactMap { group -> Comparison? in
            let rows = order.sorted(group.rows,minimum:minimum)
            let filtered = Comparison(id:group.id,rows:rows)
            return rows.count > 1 && filtered.containsName(query) ? filtered : nil
        }
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                Text("Strategievergleich · Paper").font(.title2.bold())
                Text("Pro Gruppe gleiche Familie, gleiches Startkapital und identische Zeitpunkte für Start und Stand. Nur abgeglichene Salden mit mindestens einem Abschluss und Daten unter 24 Stunden.").font(.footnote)
                Text("Quellen erfassen Kosten und Funding unterschiedlich. Wenige Abschlüsse sind kein belastbarer Leistungsnachweis.").font(.footnote).foregroundStyle(.orange)
                if s.missing.contains("v12-winners140") { Text("V12-Abruf unvollständig. Vergleich pausiert.").foregroundStyle(.orange) }
                if groups.isEmpty { Text("Derzeit keine passenden Vergleichspaare. Alle Konten findest du unter Bots.") }
                if s.hidden { Label("Rangliste ausgeblendet",systemImage:"eye.slash") }
                else if !groups.isEmpty {
                    Picker("Sortierung",selection:$order) {
                        ForEach(PaperOrder.allCases,id:\.self) { Text($0.rawValue).tag($0) }
                    }.pickerStyle(.segmented)
                    Picker("Mindestzahl an Abschlüssen",selection:$minimum) {
                        Text("Alle").tag(0)
                        Text("Ab 10").tag(10)
                        Text("Ab 30").tag(30)
                    }.pickerStyle(.segmented)
                    Text(order == .risk ? "Kleinster maximaler Rückgang zuerst. Fehlende Werte sind ausgeschlossen." : "Höchster Wert zuerst.").font(.caption)
                    TextField("Bot oder Version suchen", text: $query).textFieldStyle(.roundedBorder)
                    if visible.isEmpty { Text("Mindestens zwei vergleichbare Konten nötig. Suche oder Filter ändern.") }
                    ForEach(visible) { group in ComparisonCard(order:order,group:group) }
                }
            }.padding()
        }.navigationTitle("V12 · Rangliste")
    }
}

struct ComparisonCard: View {
    var order: PaperOrder = .net
    @EnvironmentObject var s: Session
    let group: Comparison
    var body: some View {
        if let first = group.rows.first, let start = first.started {
            VStack(alignment: .leading, spacing: 10) {
                Text(s.hidden ? "••••" : number(first.initial,"USDT") + " je Konto").bold()
                Text(dateText(Date(timeIntervalSince1970: start / 1000)) + " – " + dateText(first.date) + " Wien").font(.caption)
                let scale = group.rows.compactMap { $0.netPct.map { abs($0) } }.max() ?? 0
                ForEach(Array(group.rows.enumerated()),id:\.element.id) { index,row in
                    Divider()
                    NavigationLink { BotDetail(id:row.id) } label: {
                        VStack(alignment:.leading,spacing:7) {
                            HStack {
                                Text("#\((group.rows.firstIndex { order.metric($0) == order.metric(row) } ?? index) + 1)").font(.caption.bold()).foregroundStyle(.secondary)
                                Text(row.version ?? row.name).font(.headline)
                                Spacer()
                                switch order {
                                case .net: Text(number(row.netPct,"%",signed:true)).bold().foregroundStyle(tone(row.netPct))
                                case .risk: Text(number(order.metric(row),"%")).bold()
                                case .trades: Text(String(row.closed ?? 0)).bold()
                                }
                                Image(systemName:"chevron.right").font(.caption)
                            }
                            if row.version != nil { Text(row.name).font(.caption).foregroundStyle(.secondary) }
                            if (row.closed ?? 0) < 10 { Text("Weniger als 10 Abschlüsse").font(.caption.bold()).foregroundStyle(.orange) }
                            if order == .net { RankBar(value:row.netPct ?? 0,scale:scale) }
                            Text(number(row.net,"USDT",signed:true)+" · \(row.closed ?? 0) Abschlüsse").font(.subheadline)
                            Text("Kosten "+number(row.reportedCost,"USDT")+" · Max. Drawdown "+number(row.maxDD,"%")).font(.caption).foregroundStyle(.secondary)
                        }.contentShape(Rectangle())
                    }.buttonStyle(.plain)
                }
                Text("– bedeutet nicht ausgewiesen.").font(.caption).foregroundStyle(.secondary)
            }.panel()
        }
    }
}

struct PulsePanel: View {
    @EnvironmentObject var s: Session
    let expanded: Bool
    var body: some View {
        if let report = s.reports["barometer"], let pulse = report.pulse {
            TimelineView(.periodic(from: .now, by: 60)) { context in
                let current = pulse.usable(fetched:report.date,now:context.date,failed:s.missing.contains("barometer"))
                VStack(alignment: .leading, spacing: 12) {
                    HStack {
                        Text("Marktbarometer").font(.headline)
                        Spacer()
                        Text("0–100").font(.caption).foregroundStyle(.secondary)
                    }
                    if !current {
                        Label(s.missing.contains("barometer") ? "Abruf fehlgeschlagen · keine aktuelle Phase" : "Keine aktuelle Marktphase", systemImage: "clock.badge.exclamationmark")
                            .font(.subheadline).foregroundStyle(.orange)
                    } else {
                        HStack(spacing: 18) {
                            Gauge(value: pulse.score, in: 0...100) {
                                Text("Markt")
                            } currentValueLabel: {
                                Text(number(pulse.score)).font(.caption.bold()).minimumScaleFactor(0.65)
                            }
                            .gaugeStyle(.accessoryCircularCapacity)
                            .tint(Gradient(colors: [coral, .orange, mint]))
                            .scaleEffect(1.3).frame(width: 82, height: 82)
                            .accessibilityLabel("Marktbarometer")
                            .accessibilityValue(number(pulse.score) + " von 100")
                            VStack(alignment: .leading, spacing: 5) {
                                if let light = MarketLight(pulse,fetched:report.date,now:context.date,failed:false) {
                                    PhaseSignal(light:light,title:pulse.title)
                                }
                                Text(pulse.recovery).font(.subheadline)
                                Text("\(pulse.count) Altcoins · BTC").font(.caption).foregroundStyle(.secondary)
                            }
                        }
                        if expanded {
                            PulseDetails(pulse: pulse, fetched: report.date)
                        } else {
                            DisclosureGroup("Erholungskriterien") {
                                PulseDetails(pulse: pulse, fetched: report.date)
                            }
                        }
                    }
                    Text("Tagesdaten bis \(pulse.asof) UTC").font(.caption).foregroundStyle(.secondary)
                }.panel()
            }
        } else if !s.busy {
            Label("Marktbarometer derzeit nicht verfügbar", systemImage: "clock").font(.footnote)
        }
        if expanded && !s.depotOnly {
            PhaseHistoryView(history:ObservedPhase.history(PhaseStamp.archive + PhaseStamp.cached(),through:Date().timeIntervalSince1970 * 1000))
        }
    }
}

struct PulseDetails: View {
    let pulse: MarketPulse
    let fetched: Date
    private let labels = ["BTC fällt · 30 Tage", "ETH/BTC steigt · 30 Tage",
                          "Marktbreite ≥ +10 Pp. · 7 Tage", "≥ 50 % stärker als BTC · 90 Tage"]
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            ForEach(labels.indices, id: \.self) { i in
                let met = pulse.checks[i]
                HStack {
                    Image(systemName: met ? "checkmark.circle.fill" : "minus.circle")
                        .foregroundStyle(met ? mint : Color.orange)
                        .accessibilityLabel(met ? "Erfüllt" : "Offen")
                    Text(labels[i])
                    Spacer()
                    Text(number(pulse.values[i], i == 2 ? "Pp." : "%", signed: i != 3)).monospacedDigit()
                }
            }
            Divider()
            if let dominance = pulse.dominance {
                LabeledContent("BTC-Dominanz · CoinGecko", value: number(dominance, "%"))
            }
            if let fear = pulse.fear {
                LabeledContent("Fear & Greed", value: number(fear) + " / 100")
            }
            Text("Marktbreite misst den Anteil über der 50-Tage-Linie. Bericht vom " + dateText(fetched) + " Wien.")
                .font(.caption).foregroundStyle(.secondary)
        }.font(.subheadline).padding(.top, 6)
    }
}

private struct DisplayCurrency: View {
    @AppStorage("showEUR.build12") var euro = false
    var body: some View {
        Menu {
            Picker("Währung",selection:$euro) { Text("USD").tag(false); Text("EUR").tag(true) }
        } label: {
            HStack(spacing:4) {
                Text(euro ? "EUR" : "USD")
                Image(systemName:"chevron.down").imageScale(.small)
            }.font(.caption.bold()).frame(minHeight:38)
        }.accessibilityLabel("Währung").accessibilityValue(euro ? "EUR" : "USD")
    }
}

private func venueTint(_ name: String) -> Color {
    switch name {
    case "Pionex": return adaptive(.systemOrange, UIColor(red:0.66,green:0.31,blue:0.02,alpha:1))
    case "Ledger": return mint
    default: return .indigo
    }
}
private func venueIcon(_ name: String) -> String {
    name == "Pionex" ? "square.stack.3d.up.fill" : name == "Ledger" ? "lock.shield.fill" : "square.grid.2x2.fill"
}
private func depotMoney(_ usd: Double?, _ rate: Double?, _ euro: Bool, _ hidden: Bool) -> String {
    if hidden { return "••••" }
    guard let usd, let rate else { return "–" }
    return number(usd * rate, euro ? "€" : "$")
}

struct WealthView: View {
    @EnvironmentObject var s: Session
    @AppStorage("showEUR.build12") var euro = false
    @State private var confirmClear = false
    let allocation: Bool
    var body: some View {
        TimelineView(.periodic(from:.now, by:15)) { context in
            let now = context.date
            VStack(alignment:.leading, spacing:10) {
                if s.depot != nil || s.depotFailed { RiskBanner(now:now) }
                if !allocation && s.depot == nil { M5Brief(now:now) }
                if let depot = s.depot {
                    let rate = depot.rate(now,euro:euro)
                    let total = depot.total(now)
                    if allocation && total != nil {
                        AllocationView(depot:depot, now:now)
                    } else {
                        let missing = depot.accounts.filter { $0.value(now) == nil }.map(\.name)
                        VStack(alignment:.leading, spacing:8) {
                            HStack {
                                Text(total != nil ? "Gesamtvermögen" : missing.count == 3 ? "Bewertung offen" : "Teilsumme")
                                    .font(.subheadline.bold()).foregroundStyle(.secondary)
                                Spacer()
                                DisplayCurrency()
                                Button { Task { await s.refreshDepot(force:true) } } label: {
                                    Group {
                                        if s.depotBusy { ProgressView().controlSize(.small) }
                                        else { Image(systemName:"arrow.clockwise") }
                                    }.frame(width:44,height:44)
                                }.disabled(s.depotBusy).accessibilityLabel("Depot aktualisieren")
                            }
                            if let amount = total ?? depot.subtotal(now) {
                                Text(depotMoney(amount,rate ?? 1,euro && rate != nil,s.hidden))
                                    .font(.system(.largeTitle,design:.rounded,weight:.bold)).monospacedDigit().minimumScaleFactor(0.7)
                            }
                            if !s.hidden {
                                if total != nil, let stamp = DashboardTabs.valuation(depot.pricedAt,now:now,failed:s.depotFailed) {
                                    Text(stamp).font(.caption).monospacedDigit()
                                        .foregroundStyle(s.depotFailed ? Color.orange : Color.secondary)
                                }
                                if !missing.isEmpty {
                                    Label("\(3 - missing.count) von 3 Konten · Offen: " + missing.joined(separator:", "),
                                          systemImage:"exclamationmark.triangle").foregroundStyle(.orange)
                                    Text("Fehlende Konten zählen nicht als null.").font(.footnote).foregroundStyle(.secondary)
                                } else if let rate {
                                    WealthChart(history:s.series.portfolio(depot.history,now:now), now:now, rate:rate, euro:euro, portfolio:true, archive:depot.history, showBTC:s.valid && !s.depotOnly && !s.hidden)
                                    if s.storageIssue { Text("Verlauf auf diesem iPhone nicht dauerhaft gespeichert.").font(.caption).foregroundStyle(.orange) }
                                }
                            }
                        }.frame(maxWidth:.infinity,alignment:.leading).accentPanel()
                    }
                    if rate == nil { Text("EUR-Kurs fehlt · Verfügbare Kontowerte in USD").font(.footnote) }
                    if !allocation {
                        if s.valid && !s.hidden {
                            CockpitRiskStrip(now:now).panel()
                        }
                        if !s.depotOnly, let report = s.reports["barometer"], let pulse = report.pulse,
                           let light = MarketLight(pulse,fetched:report.date,now:now,failed:s.missing.contains("barometer")) {
                            NavigationLink { ScrollView { PulsePanel(expanded:true).padding() }.navigationTitle("Marktphase") } label: {
                                HStack {
                                    PhaseSignal(light:light,title:pulse.title)
                                    Spacer()
                                    Text(pulse.asof).font(.caption).foregroundStyle(.secondary)
                                    Image(systemName:"chevron.right").font(.caption)
                                }.frame(minHeight:44)
                            }.buttonStyle(.plain)
                        } else if !s.depotOnly {
                            let failed = s.missing.contains("barometer")
                            let outdated = s.reports["barometer"].map {
                                $0.pulse?.stale(fetched:$0.date,now:now) == true
                            } ?? false
                            Label(failed ? "Marktphase · Abruf fehlgeschlagen" :
                                outdated ? "Marktphase · Stand veraltet" : "Marktphase · Daten fehlen oder sind ungültig",
                                systemImage:"clock.badge.exclamationmark")
                                .font(.caption).foregroundStyle(.secondary)
                            NavigationLink("Phasenverlauf") {
                                ScrollView { PulsePanel(expanded:true).padding() }.navigationTitle("Marktphase")
                            }
                        }
                        M5Brief(now:now)
                    }
                    let accounts = VStack(spacing:7) {
                        ForEach(depot.accounts) { row in
                            if row.name != depot.accounts.first?.name { Divider() }
                            NavigationLink { VenueDetail(name:row.name) } label: {
                                VenueRow(row:row, now:now, rate:rate ?? 1, euro:euro && rate != nil, portfolioTotal:total)
                            }.buttonStyle(.plain).accessibilityHint("Kontodetails öffnen")
                        }
                    }
                    if DashboardSummary.canFoldAccounts(allocation:allocation,complete:total != nil,failed:s.depotFailed) {
                        DisclosureGroup {
                            accounts.padding(.top,6)
                        } label: {
                            Label("Konten · " + String(depot.accounts.count),systemImage:"wallet.pass")
                                .font(.subheadline.bold()).frame(minHeight:44)
                        }.panel()
                    } else {
                        VStack(alignment:.leading,spacing:8) {
                            HStack {
                                Text("Konten & Wallets").font(.subheadline.bold())
                                Spacer()
                                Label("Nur Lesen",systemImage:"lock.shield").font(.caption).foregroundStyle(.secondary)
                            }
                            accounts
                        }.panel()
                    }
                    if allocation {
                        DisclosureGroup("Daten und Einstellungen") {
                            VStack(alignment:.leading,spacing:10) {
                                DepotClock12()
                                SourceNotes12(depot:depot,now:now)
                                NavigationLink { WorkAreas() } label: {
                                    Label("Arbeitsbereiche",systemImage:"lock.shield")
                                }
                                if s.storageIssue { Label("Lokaler Verlauf nicht verfügbar",systemImage:"exclamationmark.triangle") }
                        Button("Lokale Verläufe löschen",role:.destructive) { confirmClear = true }
                            .confirmationDialog("Alle lokalen Kontoverläufe dieses Zugangs löschen?",isPresented:$confirmClear,titleVisibility:.visible) {
                                Button("Verläufe löschen",role:.destructive) { s.clearLocalHistory() }
                            } message: { Text("Das Serverarchiv bleibt erhalten. Neue Messungen werden wieder gespeichert.") }
                            }.padding(.top,8)
                        }.panel()
                    }
                } else if s.depotFailed {
                    Label("Depot nicht verfügbar · Zum Aktualisieren nach unten ziehen",systemImage:"wifi.exclamationmark").panel()
                    if !s.hidden {
                        let message = diagnosticVersion14 + " · Depotabruf fehlgeschlagen · Risikoabdeckung offen"
                        VStack(alignment: .leading) {
                            Text(message)
                            ShareLink(item: message) { Label("Diagnose teilen", systemImage: "square.and.arrow.up") }
                        }.panel()
                    }
                    ForEach(["Pionex","Ledger","OKX"], id:\.self) { name in
                        LastKnown12(name:name,now:now)
                    }
                } else { ProgressView("Depot laden …") }
            }
        }
    }
}

struct VenueRow: View {
    @EnvironmentObject var s: Session
    @Environment(\.dynamicTypeSize) private var size
    private var layout: AnyLayout {
        size.isAccessibilitySize ? AnyLayout(VStackLayout(alignment:.leading,spacing:8)) : AnyLayout(HStackLayout(spacing:10))
    }
    let row: Depot.Venue
    let now: Date
    let rate: Double?
    let euro: Bool
    var portfolioTotal: Double? = nil
    var body: some View {
        let color = venueTint(row.name)
        layout {
            Image(systemName:venueIcon(row.name)).foregroundStyle(color).frame(width:32,height:32).background(color.opacity(0.14),in:Circle())
            VStack(alignment:.leading,spacing:4) {
                Text(row.name).bold()
                if row.value(now) == nil { LastKnown12(name:row.name,now:now) }
                Text((row.name == "Ledger" ? "Manuell · " : "") + (row.at.map { dateText(Date(timeIntervalSince1970:$0/1000)) } ?? "Stand fehlt"))
                    .font(.caption).foregroundStyle(.secondary)
            }
            if !size.isAccessibilitySize { Spacer() }
            VStack(alignment:size.isAccessibilitySize ? .leading : .trailing,spacing:3) {
                Text(depotMoney(row.value(now),rate,euro,s.hidden)).font(.subheadline.bold())
                    .monospacedDigit().lineLimit(1).minimumScaleFactor(0.7)
                if let share = DashboardSummary.share(value:row.value(now),total:portfolioTotal,hidden:s.hidden) {
                    Text(number(share,"%")).font(.caption.bold()).monospacedDigit().foregroundStyle(color)
                    ProgressView(value:share,total:100).progressViewStyle(.linear)
                        .tint(color).frame(width:76).accessibilityHidden(true)
                }
            }
            Image(systemName:"chevron.right").font(.caption).foregroundStyle(.secondary)
        }.frame(minHeight:48).contentShape(Rectangle())
    }
}

struct AllocationView: View {
    @EnvironmentObject var s: Session
    @Environment(\.dynamicTypeSize) private var size
    private var layout: AnyLayout {
        size.isAccessibilitySize ? AnyLayout(VStackLayout(alignment:.leading,spacing:8)) : AnyLayout(HStackLayout(spacing:10))
    }
    @AppStorage("showEUR.build12") var euro = false
    let depot: Depot
    let now: Date
    var body: some View {
        let total = depot.total(now)
        let currency = DashboardReview.displayRate(depot.rate(now,euro:euro),euro:euro)
        VStack(alignment:.leading,spacing:10) {
            layout {
                VStack(alignment:.leading,spacing:6) {
                    Text("Gesamtvermögen").foregroundStyle(.secondary)
                    Text(depotMoney(total,currency.factor,currency.euro,s.hidden))
                        .font(.system(.title,design:.rounded,weight:.bold)).monospacedDigit().lineLimit(1).minimumScaleFactor(0.6)
                    if !s.hidden, let stamp = DashboardTabs.valuation(depot.pricedAt,now:now,failed:s.depotFailed) {
                        Text(stamp).font(.caption).foregroundStyle(s.depotFailed ? Color.orange : Color.secondary)
                    }
                }
                if !size.isAccessibilitySize { Spacer() }
                if !s.hidden, let total, total > 0 {
                    Chart(depot.accounts) { row in
                        SectorMark(angle:.value("Anteil",(row.usd ?? 0)/total),innerRadius:.ratio(0.72),angularInset:1)
                            .foregroundStyle(venueTint(row.name))
                    }.frame(width:82,height:82)
                }
            }
        }.accentPanel()
    }
}

enum HomeReference {
    // The last observation at or before midnight, within the chart's gap tolerance.
    static func close(_ history: [DailyReturn], ending day: Date) -> DailyReturn? {
        let boundary = DepotWindow.calendar.startOfDay(for: day)
        return history.last {
            $0.value.isFinite && $0.value >= 0 && $0.date <= boundary &&
            boundary.timeIntervalSince($0.date) <= 1800
        }
    }

    static func ticks(_ start: Date, _ end: Date) -> [Date] {
        let span = end.timeIntervalSince(start)
        guard span > 0 else { return [] }
        let step = [60, 300, 900, 1800, 3600, 7200, 10800, 14400, 21600, 43200, 86400, 172800, 604800]
            .map { Double($0) }.last { $0 <= span / 3 } ?? 1
        let origin = DepotWindow.calendar.startOfDay(for:start)
        let offset = start.timeIntervalSince(origin)
        return [0.2, 0.5, 0.8].map { fraction in
            let target = offset + span * fraction
            let rounded = (target / step).rounded() * step
            return origin.addingTimeInterval(abs(rounded - target) <= span * 0.10 ? rounded : target)
        }
    }
}

enum HomeBitcoin {
    static let url = "https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=60"

    static func decode(_ data: Data, now: Date) throws -> [DailyReturn] {
        guard let json = try JSONSerialization.jsonObject(with:data) as? [String:Any],
              let errors = json["error"] as? [String], errors.isEmpty,
              let result = json["result"] as? [String:Any],
              let rows = result["XXBTZUSD"] as? [[Any]], (2...720).contains(rows.count)
        else { throw Failure.invalid }
        var prices = [DailyReturn]()
        // Kraken always includes an unfinished final candle.
        for row in rows.dropLast() {
            guard row.count == 8, let start = row[0] as? Int, start % 3600 == 0,
                  let raw = row[4] as? String, let close = Double(raw), close.isFinite, close > 0
            else { throw Failure.invalid }
            let end = Double(start) + 3600
            guard Gate.depotDate(Date(timeIntervalSince1970:end),now:now),
                  end * 1000 > (prices.last?.at ?? 0) else { throw Failure.invalid }
            prices.append(DailyReturn(at:end * 1000,value:close))
        }
        return prices
    }

    static func price(_ prices: [DailyReturn], at date: Date) -> DailyReturn? {
        prices.last { $0.date <= date && date.timeIntervalSince($0.date) < 3600 }
    }
}


private struct PhaseSignal: View {
    let light:MarketLight
    let title:String
    var body: some View {
        HStack(spacing:8) {
            HStack(spacing:5) {
                ForEach(0..<3,id:\.self) { i in
                    let active = light.rawValue == i
                    let color:Color = i == 0 ? coral : i == 1 ? .orange : mint
                    Circle().fill(active ? color : Color.secondary.opacity(0.18))
                        .frame(width:12,height:12)
                        .overlay(Circle().strokeBorder(active ? Color.primary.opacity(0.7) : .clear))
                }
            }.padding(7).background(Color.secondary.opacity(0.1),in:Capsule()).accessibilityHidden(true)
            Text(title).font(.subheadline.bold())
        }.accessibilityElement(children:.combine)
    }
}

struct RelativeWealth: View {
    let rows:[HourlyComparison]
    @State private var cursor:Date?
    var body: some View {
        if let first = rows.first, let last = rows.last, rows.count >= 2 {
            let item = HourlyComparison.selected(rows,at:cursor)
            VStack(alignment:.leading,spacing:9) {
                if let item {
                Text("BTC-Schluss · " + dateText(item.id) + " Wien").font(.caption.bold())
                Text("Depotstand · " + dateText(item.snapshot) + " Wien").font(.caption).foregroundStyle(.secondary)
                HStack {
                    SummaryMetric(label:"Depot · USD",value:number(item.portfolio,"%",signed:true),tint:mint)
                    SummaryMetric(label:"BTC/USD",value:number(item.bitcoin,"%",signed:true),tint:.orange)
                }
                } else {
                    Label("Keine gemeinsamen Daten an dieser Stelle",systemImage:"clock").font(.caption).frame(minHeight:60)
                }
                Chart(rows) { row in
                    LineMark(x:.value("Zeit",row.id),y:.value("Depot",row.portfolio),series:.value("Reihe","D\(row.segment)"))
                        .foregroundStyle(mint)
                    LineMark(x:.value("Zeit",row.id),y:.value("BTC",row.bitcoin),series:.value("Reihe","B\(row.segment)"))
                        .foregroundStyle(Color.orange).lineStyle(StrokeStyle(lineWidth:2,dash:[5,3]))
                    PointMark(x:.value("Zeit",row.id),y:.value("Depot",row.portfolio)).symbolSize(row.id == item?.id ? 42 : 5).foregroundStyle(mint)
                    PointMark(x:.value("Zeit",row.id),y:.value("BTC",row.bitcoin)).symbolSize(row.id == item?.id ? 42 : 5).foregroundStyle(Color.orange)
                }.chartXSelection(value:$cursor).frame(height:145)
                    .chartXAxis { AxisMarks(values:.automatic(desiredCount:3)) }
                    .environment(\.timeZone,vienna)
                Text("Ab \(dateText(first.id)) bis \(dateText(last.id)) Wien · Depot inkl. Ein- und Auszahlungen. Depotstand höchstens 15 Min. vor dem BTC-Stundenschluss.").font(.caption2)
                let missing = HourlyComparison.missingHours(rows)
                Text("\(rows.count) gemeinsame Stundenwerte von \(rows.count + missing)").font(.caption).monospacedDigit()
                MatchedPhasePanel(rows:rows)
                if last.segment > 0 {
                    Label(missing > 0 ? "Fehlende Stundenwerte im Vergleich" : "Lücke im Depotverlauf",systemImage:"clock")
                        .font(.caption).foregroundStyle(.orange)
                }
            }.foregroundStyle(.primary)
        } else {
            Text("Noch keine zwei gemeinsamen Stundenwerte im Zeitraum.").font(.caption)
        }
    }
}

private struct HomeBitcoinLabel: View {
    let samples:[DailyReturn]
    @EnvironmentObject var session: Session
    @State private var prices = [DailyReturn]()
    let date: Date
    let now: Date
    var body: some View {
        if session.valid && !session.hidden && !session.depotOnly && Gate.monitoring(now,now:now) {
            Group {
                if let quote = HomeBitcoin.price(prices,at:date) {
                    Text("BTC/USD  " + number(quote.value,"$") + " · " + dateText(quote.date) + " Wien")
                        .accessibilityLabel("Bitcoin, Kraken Stundenschluss " + number(quote.value,"USD") + " am " + dateText(quote.date) + " Wien")
                } else {
                    Text("BTC/USD · kein passender Stundenschluss")
                }
            }.font(.caption).monospacedDigit().foregroundStyle(.secondary)
                .task(id:Int(now.timeIntervalSince1970 / 3600)) {
                    do {
                        let data = try await Reader.read(HomeBitcoin.url)
                        let decoded = try HomeBitcoin.decode(data,now:Date())
                        if !Task.isCancelled { prices = decoded }
                    } catch { if !Task.isCancelled { prices = [] } }
                }
            let matched = HourlyComparison.match(samples,prices)
            if let lead = CockpitRisk.lead(matched), let end = matched.last,
               let start = matched.first(where:{ $0.segment == end.segment }) {
                HStack {
                    Label("Depot − BTC",systemImage:"chart.line.uptrend.xyaxis").font(.caption.bold())
                    Spacer()
                    Text(number(lead,"Prozentpunkte",signed:true)).font(.caption.bold()).monospacedDigit().foregroundStyle(tone(lead))
                }
                Text("USD · " + dateText(start.id) + " – " + dateText(end.id) + " Wien · inkl. Ein- und Auszahlungen")
                    .font(.caption2).foregroundStyle(.secondary)
            }
            PhaseReturnsView(samples:samples,now:now)
            DisclosureGroup("Depot und Bitcoin vergleichen") {
                if prices.isEmpty {
                    Text("Keine BTC-Stundenschlüsse verfügbar").font(.caption)
                } else {
                    RelativeWealth(rows:matched).padding(.top,8)
                }
            }.font(.subheadline)
        }
    }
}

struct WealthChart: View {
    let history: [DailyReturn]
    let now: Date
    let rate: Double
    let euro: Bool
    private var gapStroke: StrokeStyle { StrokeStyle(lineWidth:1.5,lineCap:.round,dash:[4,4]) }
    private var gapColor: Color { Color.secondary.opacity(0.75) }

    // Keep the guide out of chart data, hit testing and VoiceOver's list of values.
    private func gapGuides(_ gaps: [HistorySegments.Gap], proxy: ChartProxy) -> some View {
        GeometryReader { geometry in
            if let frame = proxy.plotFrame {
                let origin = geometry[frame].origin
                Path { path in
                    for gap in gaps {
                        guard let left = proxy.position(forX:gap.start.date),
                              let right = proxy.position(forX:gap.end.date),
                              let start = proxy.position(forY:gap.start.value*rate),
                              let end = proxy.position(forY:gap.end.value*rate) else { continue }
                        path.move(to:CGPoint(x:origin.x+left,y:origin.y+start))
                        path.addLine(to:CGPoint(x:origin.x+right,y:origin.y+end))
                    }
                }.stroke(gapColor,style:gapStroke)
            }
        }.allowsHitTesting(false).accessibilityHidden(true)
    }

    private func gapLegend(count: Int, longest: TimeInterval) -> some View {
        let minutes = Int((longest/60).rounded())
        let hours = minutes/60
        let duration = (longest == Double(minutes*60) ? "" : "ca. ") +
            (hours > 0 ? "\(hours) Std. " : "") + "\(minutes%60) Min."
        return VStack(alignment:.leading,spacing:4) {
            HStack(spacing:8) {
                Path { line in
                    line.move(to:CGPoint(x:3,y:4))
                    line.addLine(to:CGPoint(x:33,y:4))
                }
                .stroke(gapColor,style:gapStroke).frame(width:36,height:8)
                .overlay(alignment:.leading) { Circle().fill(mint).frame(width:6,height:6) }
                .overlay(alignment:.trailing) { Circle().fill(mint).frame(width:6,height:6) }
                .accessibilityHidden(true)
                Text(count == 1 ? "1 Messpause · \(duration)" : "\(count) Messpausen · längste \(duration)")
                    .font(.caption.bold()).monospacedDigit()
            }
            Text("Gestrichelt = Messlücke. Keine Rendite berechnet.")
                .font(.caption2).foregroundStyle(.secondary)
        }.fixedSize(horizontal:false,vertical:true)
            .accessibilityElement(children:.combine).accessibilityIdentifier("wealth.gaps")
    }

    private func homePlot(_ segments: HistorySegments, _ first: DailyReturn, _ last: DailyReturn,
                          _ selected: DailyReturn?, _ reference: DailyReturn?, _ low: Double, _ high: Double) -> some View {
        let baseline = (reference?.value ?? first.value) * rate
        let padding = max(0.01, (max(high,baseline) - min(low,baseline)) * 0.06)
        let bottom = min(low,baseline) - padding
        let top = max(high,baseline) + padding
        let split = CGFloat((top - baseline) / (top - bottom))
        let up = reference == nil ? Color.secondary : mint
        let down = reference == nil ? Color.secondary : coral
        let ink = LinearGradient(stops:[
            .init(color:up,location:0), .init(color:up,location:split),
            .init(color:down,location:split), .init(color:down,location:1)
        ],startPoint:.top,endPoint:.bottom)
        let intraday = last.date.timeIntervalSince(first.date) <= 86400
        return Chart {
            if reference != nil {
                RuleMark(y:.value("Vortag",baseline))
                    .foregroundStyle(Color.secondary).lineStyle(StrokeStyle(lineWidth:0.8))
            }
            ForEach(segments.samples) { sample in
                let value = sample.point.value * rate
                if !sample.isolated {
                    LineMark(x:.value("Zeit",sample.point.date),y:.value("Depot",value),
                             series:.value("Abschnitt",sample.segment))
                        .foregroundStyle(ink).alignsMarkStylesWithPlotArea()
                        .lineStyle(StrokeStyle(lineWidth:2.5,lineJoin:.round))
                }
                if sample.bordersGap || sample.id == (selected ?? last).at {
                    PointMark(x:.value("Zeit",sample.point.date),y:.value("Depot",value))
                        .foregroundStyle(reference == nil ? Color.secondary : tone(value - baseline))
                        .symbolSize(sample.id == selected?.at ? 65 : 35)
                }
            }
            if let selected {
                RuleMark(x:.value("Auswahl",selected.date)).foregroundStyle(Color.secondary)
            } else if let selection, DashboardReview.gap(at:selection,in:segments) != nil {
                RuleMark(x:.value("Messpause",selection)).foregroundStyle(Color.orange)
                    .lineStyle(StrokeStyle(lineWidth:1,dash:[3,3]))
            }
        }
        .chartBackground { proxy in
            if segments.hasBreak { gapGuides(segments.gaps,proxy:proxy) }
        }
        .chartXSelection(value:$selection)
        .chartXScale(range:.plotDimension(startPadding:6,endPadding:6))
        .chartYScale(domain:bottom...top)
        .chartYAxis {
            AxisMarks(position:.trailing,values:.automatic(desiredCount:4)) { tick in
                AxisGridLine()
                AxisValueLabel {
                    if let amount = tick.as(Double.self) {
                        Text(number(amount,euro ? "€" : "$")).font(.caption2).monospacedDigit()
                    }
                }
            }
        }
        .chartXAxis {
            AxisMarks(values:HomeReference.ticks(first.date,last.date)) { tick in
                AxisGridLine()
                AxisValueLabel(centered:false,anchor:.top) {
                    if let date = tick.as(Date.self) {
                        let stamp = dateText(date)
                        Text(verbatim:intraday ? String(stamp.suffix(5)) : String(stamp.prefix(5)))
                            .font(.caption2).monospacedDigit()
                    }
                }
            }
        }
        .environment(\.locale,Locale(identifier:"de_AT"))
        .environment(\.timeZone,vienna)
        .frame(height:180)
    }

    private func plot(_ segments: HistorySegments, _ first:DailyReturn, _ last:DailyReturn, _ selected:DailyReturn?, _ color:Color, _ floorValue:Double, _ ceiling:Double) -> some View {
                Chart {
                    ForEach(segments.samples) { sample in
                        if !sample.isolated {
                            if !segments.hasBreak && ceiling > floorValue {
                                AreaMark(x:.value("Zeit",sample.point.date),yStart:.value("Minimum",floorValue),yEnd:.value("Wert",sample.point.value*rate))
                                    .foregroundStyle(LinearGradient(colors:[color.opacity(0.23),color.opacity(0.01)],startPoint:.top,endPoint:.bottom))
                            }
                            LineMark(x:.value("Zeit",sample.point.date),y:.value("Wert",sample.point.value*rate),
                                     series:.value("Abschnitt",sample.segment))
                                .foregroundStyle(color).lineStyle(StrokeStyle(lineWidth:2.5))
                        }
                        if sample.bordersGap && sample.id != selected?.at {
                            PointMark(x:.value("Zeit",sample.point.date),y:.value("Wert",sample.point.value*rate))
                                .foregroundStyle(mint).symbolSize(sample.id == last.at ? 45 : 32)
                        }
                    }
                    if selected == nil && segments.samples.last?.bordersGap != true {
                        PointMark(x:.value("Zeit",last.date),y:.value("Wert",last.value*rate)).foregroundStyle(color).symbolSize(43)
                    }
                    if let selected {
                        RuleMark(x:.value("Auswahl",selected.date)).foregroundStyle(Color.secondary)
                        PointMark(x:.value("Zeit",selected.date),y:.value("Wert",selected.value*rate)).foregroundStyle(color).symbolSize(65)
                    }
                }.chartBackground { proxy in
                    if segments.hasBreak { gapGuides(segments.gaps,proxy:proxy) }
                }.chartXSelection(value:$selection)
                        .chartXScale(range:.plotDimension(startPadding:6,endPadding:6))
                        .chartYScale(domain:.automatic(includesZero:false))
                        .chartYAxis(.hidden)
                        .chartXAxis {
                            AxisMarks(values: [0.25, 0.5, 0.75].map { first.date.addingTimeInterval(last.date.timeIntervalSince(first.date) * $0) }) { tick in
                                AxisGridLine()
                                AxisValueLabel(centered: false, anchor: .top) {
                                    if let date = tick.as(Date.self) {
                                        let stamp = dateText(date)
                                        Text(verbatim: String(last.date.timeIntervalSince(first.date) <= 86400 ? stamp.suffix(5) : stamp.prefix(5)))
                                            .monospacedDigit().fixedSize()
                                    }
                                }
                            }
                        }
                        .environment(\.locale, Locale(identifier:"de_AT"))
                        .environment(\.timeZone, vienna)
                        .frame(height:portfolio ? 152 : 130)
    }
    @State private var details = false
    var portfolio = false
    var archive: [DailyReturn] = []
    var showBTC = false
    @State private var from = Date().addingTimeInterval(-6*86400)
    @State private var through = Date()
    private var window: DepotWindow { DepotWindow(now:now,hours:hours,from:from,through:through) }
    private var controls: some View {
        VStack(spacing:8) {
            Picker("Verlauf",selection:$hours) {
                Text("Heute").tag(0)
                Text("24 h").tag(24)
                Text("7 T").tag(168)
                Text("30 T").tag(720)
                Image(systemName:"calendar").accessibilityLabel("Zeitraum wählen").tag(-1)
            }.pickerStyle(.segmented).onChange(of:hours) { _,_ in selection = nil }
            if hours == -1 {
                let floor = DepotWindow.calendar.startOfDay(for:now.addingTimeInterval(-30*86400))
                DatePicker("Von",selection:$from,in:floor...now,displayedComponents:.date)
                    .onChange(of:from) { _,v in selection = nil; if v > through { through = v } }
                DatePicker("Bis",selection:$through,in:floor...now,displayedComponents:.date)
                    .onChange(of:through) { _,v in selection = nil; if v < from { from = v } }
                Text("Wiener Kalendertage · maximal 30 Tage Verlauf").font(.caption2).foregroundStyle(.secondary)
            }
        }.environment(\.timeZone,vienna).environment(\.locale,Locale(identifier:"de_AT"))
    }
    @State private var selection: Date?
    @State private var hours = 24
    var body: some View {
        let points = window.samples(history)
        let segments = HistorySegments(points)
        let pause = DashboardReview.gap(at:selection,in:segments)
        let selected = pause == nil ? VenueSeries.nearest(selection,in:points) : nil
        VStack(alignment:.leading, spacing:8) {
            controls
            if let first = points.first, let last = points.last, points.count > 1 {
                let delta = last.value-first.value
                let color = segments.hasBreak ? Color.secondary : delta == 0 ? mint : tone(delta)
                if let pause {
                    Label("Keine Messung · " + dateText(pause.start.date) + " – " + dateText(pause.end.date),
                          systemImage:"clock.badge.exclamationmark")
                        .font(.caption.bold()).foregroundStyle(.orange)
                } else if let selected {
                    HStack {
                        Text(number(selected.value*rate,euro ? "€" : "$")).bold()
                        Spacer()
                        Text(dateText(selected.date)).foregroundStyle(.secondary)
                    }.monospacedDigit().font(.subheadline)
                } else {
                    HStack {
                        Label(number(delta*rate,euro ? "€" : "$",signed:true),systemImage:delta == 0 ? "minus" : delta > 0 ? "arrow.up.right" : "arrow.down.right")
                            .font(.subheadline.bold()).foregroundStyle(color).padding(.horizontal,9).padding(.vertical,5).background(color.opacity(0.13),in:Capsule())
                        if first.value > 0 && !segments.hasBreak {
                            Text(number(100 * delta / first.value,"%",signed:true)).font(.subheadline.bold()).foregroundStyle(color)
                        }
                    }.monospacedDigit()
                    Text("Zeitraum inkl. Ein- und Auszahlungen").font(.caption2).foregroundStyle(.secondary)
                }
                let floorValue = (points.map(\.value).min() ?? 0) * rate
                let ceiling = (points.map(\.value).max() ?? 0) * rate
                if portfolio {
                    let close = HomeReference.close(history,ending:window.upper)
                    homePlot(segments,first,last,selected,close,floorValue,ceiling)
                    if let close {
                        HStack(spacing:6) {
                            Capsule().fill(Color.secondary).frame(width:18,height:1)
                            Text("Vortag · " + number(close.value*rate,euro ? "€" : "$") + " · " + dateText(close.date) + " Wien")
                        }.font(.caption).foregroundStyle(.secondary).monospacedDigit()
                    } else {
                        Text("Vortagsschluss fehlt · Verlauf neutral").font(.caption).foregroundStyle(.secondary)
                    }
                    if showBTC { HomeBitcoinLabel(samples:points,date:selected?.date ?? selection ?? last.date,now:now) }
                } else {
                    plot(segments,first,last,selected,color,floorValue,ceiling)
                }
                if let longest = segments.longestGap {
                    gapLegend(count:segments.gaps.count,longest:longest)
                }
                if window.partial(first.date,last.date) {
                    Label("Teilzeitraum",systemImage:"clock").font(.caption).foregroundStyle(.secondary)
                }
                DisclosureGroup("Messwerte und Details",isExpanded:$details) {
                Text(dateText(first.date)+" – "+dateText(last.date)+" Wien"+(euro ? " · heutiger Wechselkurs" : "")).font(.caption).foregroundStyle(.secondary)
                HStack {
                    Text("Tief " + number(floorValue,euro ? "€" : "$"))
                    Spacer()
                    Text("Hoch " + number(ceiling,euro ? "€" : "$"))
                }.font(.caption).monospacedDigit().foregroundStyle(.secondary)
                if portfolio {
                    TransferPanel(archive:archive,window:window,rate:rate,euro:euro,today:hours == 0)
                    Text("Gerät und Server · Ledger wird mit den zuletzt eingetragenen Mengen bewertet. Bei fehlenden Kursen oder Kontowerten bleiben Lücken.").font(.caption).foregroundStyle(.secondary)
                }
                let index = points.firstIndex(where: { $0.at == selected?.at }) ?? (points.count-1)
                HStack {
                    Button { selection = points[max(0,index-1)].date } label: {
                        Image(systemName:"chevron.left").frame(width:44,height:44)
                    }.disabled(index == 0).accessibilityLabel("Vorheriger Messwert")
                    Spacer()
                    Button("Neuester Wert") { selection = last.date }
                    Spacer()
                    Button { selection = points[min(points.count-1,index+1)].date } label: {
                        Image(systemName:"chevron.right").frame(width:44,height:44)
                    }.disabled(index >= points.count-1).accessibilityLabel("Nächster Messwert")
                }.buttonStyle(.borderless)
                if !segments.hasBreak && !portfolio {
                    Text("Inklusive möglicher Ein- und Auszahlungen.").font(.caption).foregroundStyle(.secondary)
                }
                }.font(.footnote)
            } else {
                if let point = points.first {
                    HStack(spacing:10) {
                        Image(systemName:"chart.line.uptrend.xyaxis").font(.title2).foregroundStyle(mint)
                        VStack(alignment:.leading,spacing:3) {
                            Text("Startwert · " + dateText(point.date)).font(.subheadline.bold())
                            Text("Die Kurve startet mit dem zweiten Messwert.").font(.caption).foregroundStyle(.secondary)
                        }
                    }.padding(.vertical,10)
                } else {
                    Text("Noch keine Messwerte in diesem Zeitraum. Zum Aktualisieren nach unten ziehen.").font(.footnote).foregroundStyle(.secondary)
                }
            }

        }
    }
}

private func stamp(_ value: Double?) -> String {
    guard let value else { return "Stand fehlt" }
    return dateText(Date(timeIntervalSince1970: value/1000))
}

private struct BalanceCard: View {
    let row: Depot.Venue
    let now: Date
    let total, rate: Double?
    let euro, hidden: Bool
    var body: some View {
        let color = venueTint(row.name)
        let amount = row.value(now)
        VStack(alignment: .leading, spacing: 16) {
            HStack {
                Label(row.name, systemImage: venueIcon(row.name))
                    .font(.title2.bold()).foregroundStyle(color)
                Spacer()
                DisplayCurrency()
            }
            HStack(spacing: 10) {
                VStack(alignment: .leading, spacing: 5) {
                    Text(row.name == "Ledger" ? "Walletwert" : "Kontowert").font(.subheadline).foregroundStyle(.secondary)
                    Text(depotMoney(amount,rate,euro,hidden))
                        .font(.system(size: 34, weight: .bold, design: .rounded))
                        .lineLimit(1).minimumScaleFactor(0.52)
                }
                Spacer(minLength: 0)
                if !hidden, let amount, let total, total > 0 {
                    let share = min(1,max(0,amount/total))
                    ZStack {
                        Circle().stroke(color.opacity(0.14),lineWidth:7)
                        Circle().trim(from:0,to:CGFloat(share))
                            .stroke(color,style:StrokeStyle(lineWidth:7,lineCap:.round)).rotationEffect(.degrees(-90))
                        VStack(spacing:1) {
                            Text(String(Int((share*100).rounded()))+" %").font(.subheadline.bold())
                            Text("Depot").font(.caption2).foregroundStyle(.secondary)
                        }.minimumScaleFactor(0.7).lineLimit(1)
                    }.frame(width:74,height:74).accessibilityElement(children:.ignore)
                        .accessibilityLabel("Anteil am Depot "+number(share*100,"%"))
                }
            }
            if amount == nil || rate == nil {
                Label(amount == nil ? "Bewertung fehlt oder ist veraltet" : "EUR-Kurs fehlt · USD wählen",systemImage:"exclamationmark.triangle")
                    .font(.subheadline)
            }
        }.padding(20)
            .background(LinearGradient(colors:[color.opacity(0.18),color.opacity(0.025)], startPoint:.topLeading,endPoint:.bottomTrailing))
            .background(adaptive(UIColor(red:0.075,green:0.125,blue:0.19,alpha:1),.white))
            .clipShape(RoundedRectangle(cornerRadius:24))
            .overlay(RoundedRectangle(cornerRadius:24).stroke(color.opacity(0.21)))
    }
}

struct VenueDetail: View {
    @EnvironmentObject var s: Session
    @AppStorage("showEUR.build12") var euro = false
    let name: String
    var body: some View {
        TimelineView(.periodic(from:.now, by:15)) { tick in
            let now = tick.date
            ScrollView {
                VStack(alignment:.leading,spacing:20) {
                    if let depot = s.depot, let row = depot.accounts.first(where: { $0.name == name }) {
                        let rate = depot.rate(now,euro:euro)
                        BalanceCard(row:row,now:now,total:depot.total(now),rate:rate,euro:euro,hidden:s.hidden)
                        if name == "Pionex" {
                            PionexStatus(risk:depot.currentRisk(now), now:now)
                            PositionPanel13(depot:depot,now:now)
                            MarginHistory13(now:now)
                            SourceNotes12(depot:depot,now:now)
                        }
                        if !s.hidden, let rate {
                            let points = s.series.combined(name,archive:name == "Pionex" ? depot.pionexHistory : [])
                            VStack(alignment:.leading,spacing:9) {
                                Text("Wertentwicklung").font(.headline)
                                WealthChart(history:points,now:now,rate:rate,euro:euro)
                                if s.storageIssue { Text("Lokales Speichern nicht verfügbar").font(.caption).foregroundStyle(.secondary) }
                            }.panel()
                        }
                        if name == "Ledger" {
                            WalletBreakdown(items:depot.holdings,total:row.value(now),rate:rate,euro:euro,hidden:s.hidden)
                        }
                        if name == "OKX", !s.hidden {
                            VStack(alignment:.leading,spacing:12) {
                                Text("Bewertung").font(.headline)
                                LabeledContent("USD",value:depotMoney(row.value(now),1,false,false))
                                Divider()
                                LabeledContent("EUR",value:depotMoney(row.value(now),depot.rate(now,euro:true),true,false))
                            }.monospacedDigit().panel()
                        }
                        VStack(alignment:.leading,spacing:12) {
                            HStack {
                                Text("Datenstand").font(.headline)
                                Spacer()
                                Text("Wien").font(.caption).foregroundStyle(.secondary)
                            }
                            LabelledTime(label:name == "Ledger" ? "Manuelle Mengen" : "Kontowert", icon:name == "Ledger" ? "hand.tap" : "wallet.pass",time:row.at)
                            if name == "Ledger" {
                                LabelledTime(label:"Kursabruf",icon:"chart.line.uptrend.xyaxis",time:depot.pricedAt)
                            } else if name == "Pionex" {
                                LabelledTime(label:"Risikoprüfung",icon:"shield",time:depot.risk?.checked ?? depot.monitorAt)
                            }
                        }.panel()
                    } else { Label("Quelle nicht verfügbar",systemImage:"wifi.exclamationmark").panel() }
                }.padding().frame(maxWidth:.infinity,alignment:.leading)
            }.refreshable { await s.refreshDepot(force:true) }.background(navy)
        }.navigationTitle("Kontodetails").navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement:.topBarTrailing) {
                Button { s.hidden.toggle() } label: { Image(systemName:s.hidden ? "eye.slash":"eye") }
                    .accessibilityLabel(s.hidden ? "Werte anzeigen" : "Werte verbergen")
            }
        }
    }
}

private struct LabelledTime: View {
    let label, icon: String
    let time: Double?
    var body: some View {
        LabeledContent {
            Text(stamp(time)).monospacedDigit()
        } label: {
            Label(label,systemImage:icon)
        }.font(.subheadline)
    }
}

private struct WalletBreakdown: View {
    let items: [Depot.Holding]
    let total, rate: Double?
    let euro, hidden: Bool
    private func tint(_ symbol:String) -> Color {
        switch symbol {
        case "BTC": return venueTint("Pionex")
        case "ETH": return adaptive(.systemIndigo, .systemIndigo)
        case "XRP": return adaptive(.systemBlue,.systemBlue)
        case "SOL": return adaptive(.systemPurple, .systemPurple)
        default: return mint
        }
    }
    var body: some View {
        VStack(alignment:.leading,spacing:12) {
            Text("Bestände").font(.title3.bold())
            VStack(alignment:.leading,spacing:16) {
                if items.isEmpty { Text("Keine Bestände gemeldet") }
                if hidden { Label("Werte ausgeblendet",systemImage:"eye.slash").font(.footnote) }
                ForEach(hidden ? items : items.sorted { ($0.usd ?? 0) > ($1.usd ?? 0) },id:\.symbol) { item in
                    let color = tint(item.symbol)
                    HStack(spacing:12) {
                        AssetBadge(symbol:item.symbol,size:38)
                        VStack(alignment:.leading,spacing:6) {
                            HStack {
                                Text(item.symbol).bold()
                                Spacer()
                                Text(depotMoney(item.usd,total == nil ? nil : rate,euro,hidden)).bold().monospacedDigit()
                            }.lineLimit(1).minimumScaleFactor(0.65)
                            if !hidden {
                                HStack {
                                    Text(item.quantity.replacingOccurrences(of:".",with:",")+" "+item.symbol)
                                    Spacer()
                                    if let total, total > 0, let value = item.usd {
                                        Text(number(value/total*100,"%")).monospacedDigit()
                                    }
                                }.font(.caption).foregroundStyle(.secondary)
                                if let total, total > 0, let value = item.usd {
                                    ProgressView(value:min(1,max(0,value/total))).tint(color).accessibilityHidden(true)
                                }
                            }
                        }
                    }
                }
            }.frame(maxWidth:.infinity,alignment:.leading).panel()
        }
    }
}

private func limitText(_ distance:Double,_ limit:Int) -> String {
    if distance <= 0 { return "Grenze erreicht" }
    if distance < 0.01 { return "< 0,01 %" }
    if distance < Double(limit), distance >= Double(limit)-0.005 { return "< \(limit) %" }
    return number(distance,"%")
}

private struct DistanceScale: View {
    let limit: Int
    let distance: Double
    var body: some View {
        VStack(spacing:8) {
            GeometryReader { geo in
                let w = geo.size.width
                HStack(spacing:2) {
                    Capsule().fill(coral.opacity(0.78)).frame(width:w*CGFloat(limit)/20)
                    Capsule().fill(Color.secondary.opacity(0.24))
                }.frame(height:8).offset(y:6)
                Rectangle().fill(Color.primary).frame(width:2,height:20).position(x:w*CGFloat(limit)/20,y:10)
                Circle().fill(coral).frame(width:16,height:16)
                    .overlay(Circle().stroke(Color.primary, lineWidth:2))
                    .position(x:w*CGFloat(min(1,max(0,distance/20))),y:10)
            }.frame(height:20)
            HStack { Text("0 %"); Spacer(); Text("20 %") }
                .overlay(Text("Schwelle \(limit) %").bold()).font(.caption).foregroundStyle(.secondary)
        }.accessibilityElement(children:.ignore).accessibilityLabel("Warnschwelle \(limit) Prozent")
    }
}

struct PionexStatus: View {
    @EnvironmentObject var s: Session
    let risk: Depot.Risk?
    let now: Date
    var body: some View {
        VStack(alignment:.leading,spacing:12) {
            let status = s.riskCenter.status(now)
            let light: RiskLight = status == .alert ? .red : status == .clear ? .green : .amber
            LocalRiskEvidence(now:now)
            HStack {
                Text("Risikoprüfung").font(.headline)
                Spacer()
                Label(light == .red ? "Unter \(s.liquidationPct) %" : light.title,systemImage:light == .green ? "checkmark.circle.fill" : light == .red ? "exclamationmark.octagon.fill" : "exclamationmark.triangle.fill")
                    .foregroundStyle(light == .red ? coral : light == .green ? mint : venueTint("Pionex")).font(.subheadline.bold())
            }
            if let risk {
                let triggered = risk.alerts.filter { $0.distance < Double(s.liquidationPct) }
                if !triggered.isEmpty {
                    if s.hidden { Label("Warnung unter \(s.liquidationPct) %",systemImage:"exclamationmark.triangle.fill").foregroundStyle(coral).panel() }
                    else {
                        ForEach(Array(triggered.sorted { $0.distance < $1.distance }.enumerated()),id:\.offset) { _, alert in
                            VStack(alignment:.leading,spacing:14) {
                                HStack {
                                    Text(alert.symbol).font(.headline)
                                    Text(alert.side).font(.caption.bold()).padding(.horizontal,9).padding(.vertical,4)
                                        .background(Color.secondary.opacity(0.12),in:Capsule())
                                    Spacer()
                                    Image(systemName:"exclamationmark.triangle.fill").foregroundStyle(coral)
                                }
                                Text(limitText(alert.distance,s.liquidationPct)).font(.system(size:32,weight:.bold,design:.rounded)).foregroundStyle(coral)
                                DistanceScale(limit:s.liquidationPct,distance:alert.distance)
                                Divider()
                                RiskPrices(alert:alert)
                            }.panel()
                        }
                    }
                }
                VStack(alignment:.leading,spacing:8) {
                    if !s.riskCenter.complete || !risk.full || (risk.count ?? 0) == 0 {
                        Label("Prüfung unvollständig",systemImage:"exclamationmark.triangle.fill")
                            .foregroundStyle(venueTint("Pionex")).font(.headline)
                        Text("Die Daten decken möglicherweise nicht alle Positionen ab.").font(.subheadline).foregroundStyle(.secondary)
                    } else if triggered.isEmpty {
                        Label("Kein Abstand unter \(s.liquidationPct) % gemeldet",systemImage:"checkmark.circle.fill").foregroundStyle(mint)
                    } else { Text("Prüfung vollständig").bold() }
                    if !s.hidden, let count = risk.count {
                        Divider()
                        LabeledContent("Geprüft",value:String(count)).font(.subheadline)
                    }
                }.frame(maxWidth:.infinity,alignment:.leading).panel()
            } else {
                Label("Keine aktuelle Prüfung verfügbar",systemImage:"clock.badge.exclamationmark").panel()
            }
        }
    }
}


private struct RiskPrices: View {
    let alert: Depot.Risk.Alert
    @State private var expanded = false
    private func price(_ value: Double) -> String {
        value.formatted(.number.locale(Locale(identifier:"de_AT")).precision(.significantDigits(1...10)))
    }
    var body: some View {
        DisclosureGroup(isExpanded:$expanded) {
            VStack(spacing:10) {
                LabeledContent("Markpreis",value:price(alert.mark))
                LabeledContent("Liquidationspreis",value:price(alert.boundary))
                Text("Preise in der Kurswährung des Kontrakts.").font(.caption).foregroundStyle(.secondary)
            }.monospacedDigit().padding(.top,10)
        } label: {
            Text(alert.kind == "bot" ? "Botdetails" : "Positionsdetails").bold()
        }.font(.subheadline)
    }
}


private struct ExchangeStopPanel: View {
    @EnvironmentObject var s: Session
    let now: Date
    var body: some View {
        let stops = s.depot?.activeStops(now,failed:s.depotFailed) ?? []
        VStack(alignment:.leading,spacing:8) {
            Label("Stop-Loss bei Pionex",systemImage:"shield").font(.headline)
            if s.depotFailed {
                Text("Abruf fehlgeschlagen. Letzten SL direkt bei Pionex prüfen.").foregroundStyle(.orange)
            } else if stops.isEmpty {
                Text(s.depot?.stopProbe?.message(now) ?? "Kein aktueller, eindeutig zugeordneter Vollausstieg bestätigt.").font(.footnote)
            }
            if s.depot?.currentRisk(now)?.liteGap != nil {
                Text("Futures Lite ist nicht vollständig geprüft. Andere Positionsstopps gelten nicht automatisch für diesen Bot.").font(.caption).foregroundStyle(.orange)
            }
            ForEach(stops) { row in
                Text(row.symbol + " · " + row.side).bold()
                LabeledContent("Einstieg",value:StopInput.display(row.entry))
                LabeledContent(row.profitSide ? "SL auf Gewinnseite vor Kosten" : "Stop-Loss",
                    value:StopInput.display(row.stop))
                Text((row.basis == "MARKPRICE" ? "Markpreis" : "Letzter Kurs") + " · " + dateText(Date(timeIntervalSince1970:row.observed/1000))).font(.caption)
            }
            if !stops.isEmpty { Text("Ausführungspreis offen. Abstandswarnungen bleiben aktiv.").font(.caption).foregroundStyle(.secondary) }
        }.panel()
    }
}

private struct TransferPanel: View {
    let archive: [DailyReturn]
    let window: DepotWindow
    let rate: Double
    let euro, today: Bool
    var body: some View {
        VStack(alignment:.leading,spacing:4) {
            if let p = DepotPerformance(archive,window:window) {
                let unit = euro ? "€" : "$"
                let partial = window.partial(p.first,p.last)
                LabeledContent(today && !partial && p.first == window.lower ? "Heute ohne Transfers" : "Ohne Transfers · Messzeitraum",
                               value:number(p.flow.change*rate,unit,signed:true))
                    .font(.subheadline.bold()).foregroundStyle(tone(p.flow.change))
                LabeledContent("Einzahlungen minus Auszahlungen",value:number(p.flow.net*rate,unit,signed:true))
                Text(dateText(p.first) + " – " + dateText(p.last) + " Wien" + (euro ? " · aktueller Kurs" : "")).foregroundStyle(.secondary)
                if let pct = p.flow.percent {
                    Text("Rendite geschätzt · " + number(pct,"%",signed:true) + " · Modified Dietz").foregroundStyle(.secondary)
                }
            } else {
                Label("Ergebnis ohne Transfers offen · durchgängige Werte mit Geldflüssen fehlen",systemImage:"info.circle").foregroundStyle(.secondary)
            }
        }.monospacedDigit().font(.caption)
    }
}



private struct RankBar: View {
    let value, scale: Double
    var body: some View {
        GeometryReader { geo in
            let half = geo.size.width/2
            let width = scale > 0 ? half * CGFloat(min(1,abs(value)/scale)) : 0
            ZStack(alignment:.leading) {
                Capsule().fill(Color.secondary.opacity(0.13)).frame(height:6)
                Capsule().fill(tone(value)).frame(width:width,height:6).offset(x:value < 0 ? half-width : half)
                Rectangle().fill(Color.secondary).frame(width:1,height:12).offset(x:half)
            }
        }.frame(height:12).accessibilityHidden(true)
    }
}

extension RiskCenter.Status {
    func titleForOwner(_ limit:Int) -> String {
        switch self {
        case .alert: return "Liquidationsabstand unter \(limit) %"
        case .unknown: return "Risikodaten fehlen"
        case .expired: return "Risikodaten veraltet"
        case .incomplete: return "Prüfung unvollständig"
        case .conflict: return "Risikodaten widersprechen sich"
        case .clear: return "Keine aktuelle Abstandswarnung"
        }
    }
    func guidance(_ risk: Depot.Risk?) -> String {
        switch self {
        case .alert: return "Betroffene Position öffnen und Margin sowie Liquidationspreis in Pionex prüfen."
        case .incomplete:
            if let gap = risk?.liteGap, gap.checked < gap.total {
                return "Futures Lite · \(gap.checked) von \(gap.total) geprüft. Kontrolliere die übrigen Liquidationspreise in Pionex."
            }
            if risk?.local == true { return "Nur Futures-Positionen lokal geprüft. Kontrolliere auch deine Bots in Pionex." }
            return "Nicht alle Risiken sind bestätigt. Öffne die Details und prüfe fehlende Liquidationspreise in Pionex."
        case .unknown, .expired: return "Nach unten ziehen, um die Daten zu aktualisieren. Bis dahin direkt in Pionex prüfen."
        case .conflict: return "Vergleiche die Positionen und Liquidationspreise direkt mit Pionex."
        case .clear: return "Bei der letzten vollständigen Prüfung lag kein Abstand unter deiner Grenze."
        }
    }
}

private extension RiskCenter.Status {
    var label: String {
        switch self {
        case .alert: return "Warnschwelle unterschritten"
        case .unknown: return "Prüfung offen"
        case .expired: return "Prüfung veraltet"
        case .incomplete: return "Prüfung unvollständig"
        case .conflict: return "Widersprüchliche Daten"
        case .clear: return "Kein Alarm gemeldet"
        }
    }
    var color: Color {
        switch self {
        case .alert: return coral
        case .clear: return mint
        default: return adaptive(.systemOrange,.brown)
        }
    }
}

private struct LocalRiskEvidence: View {
    @EnvironmentObject var s: Session
    let now: Date
    var body: some View {
        if let warning = s.riskCenter.localWarning {
            let fresh = warning.fresh(now)
            VStack(alignment:.leading,spacing:6) {
                Label(fresh ? "Lokale Warnung · unter \(s.liquidationPct) %" : "Frühere Warnung ungeklärt",
                      systemImage:"exclamationmark.triangle.fill")
                    .foregroundStyle(fresh ? coral : Color.orange)
                if !s.hidden {
                    Text("iPhone · " + stamp(warning.at) + " Wien")
                    if fresh {
                        Text(limitText(warning.distance,s.liquidationPct))
                            .font(.title2.bold()).monospacedDigit()
                    }
                    Text("Serverbericht bestätigt keine Entwarnung. Position direkt bei Pionex prüfen.")
                }
            }.font(.subheadline).accessibilityElement(children:.combine)
        }
    }
}

enum StopPhoto {
    static func read(_ data: Data) -> String? {
        guard data.count <= 16_000_000 else { return nil }
        let request = VNRecognizeTextRequest()
        request.recognitionLevel = .accurate
        request.usesLanguageCorrection = false
        request.recognitionLanguages = ["de-DE","en-US"]
        do { try VNImageRequestHandler(data:data,options:[:]).perform([request]) }
        catch { return nil }
        let strings = (request.results ?? []).map { observation -> String in
            guard let match = observation.topCandidates(1).first, match.confidence >= 0.75 else { return "" }
            return match.string
        }
        return StopInput.suggestion(strings)
    }
}

private struct StopMemoPanel: View {
    @EnvironmentObject var s: Session
    @State private var market = ""
    @State private var side = ""
    @State private var price = ""
    @State private var entry = ""
    @State private var liquidation = ""
    @State private var bindOrder = false
    @State private var photo: PhotosPickerItem?
    @State private var suggestion: String?
    @State private var scanning = false
    @State private var feedback = ""
    @State private var confirm = false
    let now: Date

    private var fields: some View {
        VStack(alignment:.leading,spacing:10) {
            PhotosPicker(selection:$photo,matching:.images) {
                Label("SL aus Pionex-Screenshot lesen",systemImage:"text.viewfinder")
            }.disabled(scanning)
            Text("Am besten nur die SL-Zeile auswählen. Die Erkennung läuft lokal. Meridian speichert kein Bild.").font(.caption)
            if scanning { ProgressView("SL wird gesucht …") }
            if !feedback.isEmpty { Text(feedback).font(.footnote).foregroundStyle(.secondary) }
            if let suggestion {
                Button("Vorschlag verwerfen") { photo = nil; self.suggestion = nil; feedback = "" }
                Button("Vorschlag übernehmen · " + suggestion) {
                    price = suggestion
                    self.suggestion = nil
                    feedback = "Dezimalstelle, Markt und Richtung mit Pionex abgleichen."
                }.buttonStyle(.bordered)
            }
            TextField("Markt, z. B. BTC_USDT",text:$market)
                .textInputAutocapitalization(.characters).autocorrectionDisabled()
            Picker("Richtung",selection:$side) {
                Text("Richtung").tag("")
                Text("Long").tag("LONG")
                Text("Short").tag("SHORT")
            }.pickerStyle(.segmented)
            TextField("SL-Preis",text:$price).keyboardType(.decimalPad)
            TextField("Einstieg (optional)",text:$entry).keyboardType(.decimalPad)
            TextField("Liquidationspreis (optional)",text:$liquidation).keyboardType(.decimalPad)
            Text("Preise in der Handelswährung, ohne Tausendertrennzeichen.").font(.caption)
        }.textFieldStyle(.roundedBorder)
        .onChange(of:photo) { _,_ in
            suggestion = nil
            feedback = ""
        }
        .task(id:photo) {
            guard let selected = photo else { return }
            scanning = true
            defer { scanning = false }
            let data = try? await selected.loadTransferable(type:Data.self)
            guard !Task.isCancelled, s.valid, !s.hidden else { return }
            let value = await Task.detached(priority:.userInitiated) { data.flatMap(StopPhoto.read) }.value
            guard !Task.isCancelled, s.valid, !s.hidden else { return }
            suggestion = value
            feedback = value == nil ? "Kein eindeutiger SL erkannt. Preis bitte selbst eintragen." : "Vorschlag aus dem Bild · bitte in Pionex prüfen."
        }
    }

    var body: some View {
        let id = s.depotFailed ? nil : StopMemo.singleID(s.depot?.margin,now:now)
        let proposal = StopMemo.note(market:market,side:side,price:price,entry:entry,
                                     liquidation:liquidation,at:now,order:bindOrder ? id : nil)
        VStack(alignment:.leading,spacing:10) {
            Label("Lokale SL-Notiz",systemImage:"note.text").font(.headline)
            if let m = s.series.stopMemo, m.current(now) {
                Text(m.market + (m.short ? " · Short" : " · Long")).bold()
                LabeledContent("SL laut Notiz",value:StopInput.display(m.stop))
                if let open = m.entry, let edge = m.edge {
                    LabeledContent("Einstieg",value:StopInput.display(open))
                    LabeledContent("Abstand zum Einstieg vor Kosten",value:number(edge/open*100,"%",signed:true))
                }
                if let liq = m.liquidation {
                    LabeledContent("Liquidation laut Notiz",value:StopInput.display(liq))
                }
                Text("Selbst erfasst · " + dateText(m.at) + " · keine Börsenbestätigung").font(.caption)
                Button("Notiz entfernen",role:.destructive) { s.setStopMemo(nil) }
            }
            DisclosureGroup("Screenshot oder Preis eintragen") {
                VStack(alignment:.leading,spacing:10) {
                    fields
                    if id != nil {
                        Toggle("Notiz an die einzige Futures-Lite-ID binden",isOn:$bindOrder).font(.footnote)
                    }
                    if let p = proposal {
                        Button("Notiz prüfen") { confirm = true }.buttonStyle(.borderedProminent)
                            .disabled(scanning || suggestion != nil || (bindOrder && id == nil))
                            .confirmationDialog("SL-Notiz für 24 Stunden speichern?",isPresented:$confirm,titleVisibility:.visible) {
                                Button("Geprüft und lokal speichern") {
                                    guard s.valid, !s.hidden, !bindOrder || (!s.depotFailed && id != nil && id == StopMemo.singleID(s.depot?.margin,now:Date())) else { return }
                                    s.setStopMemo(p)
                                    market = ""; side = ""; price = ""; entry = ""; liquidation = ""
                                    photo = nil; bindOrder = false
                                }
                                Button("Abbrechen",role:.cancel) {}
                            } message: {
                                Text(p.market + (p.short ? " Short" : " Long") + " · SL " + StopInput.display(p.stop) + ". Ersetzt eine vorhandene Notiz. Keine Änderung bei Pionex.")
                            }
                    } else if !price.isEmpty {
                        Text("Markt, Richtung und Preise prüfen.").font(.caption).foregroundStyle(.orange)
                    }
                }.padding(.top,6)
            }.onChange(of:id) { _,_ in bindOrder = false; confirm = false }
            Text("24 Stunden auf diesem iPhone. Warnungen bleiben aktiv.").font(.caption).foregroundStyle(.secondary)
            if s.storageIssue { Text("Nur in dieser Sitzung verfügbar.").font(.caption).foregroundStyle(.orange) }
        }.monospacedDigit().panel()
    }
}

struct RiskBanner: View {
    @EnvironmentObject var s: Session
    let now: Date
    var details = false
    var body: some View {
        let center = s.riskCenter
        let status = center.status(now)
        let gap = s.depot?.currentRisk(now)?.liteGap
        let info = s.depot?.onlyLiteGap(center, now:now,failed:s.depotFailed) == true
        let open = (s.depot?.openWarnings ?? 0) > 0
        if details || (status != .clear && !info) || open || center.localWarning != nil || !center.incidents.isEmpty {
            NavigationLink {
                RiskOverview()
            } label: {
                HStack(spacing:12) {
                    Image(systemName:info ? "info.circle" : status == .clear ? "checkmark.shield" : "exclamationmark.shield.fill")
                        .font(.title3).foregroundStyle(info ? Color.secondary : status.color)
                    VStack(alignment:.leading,spacing:4) {
                        Text(info ? "Pionex · Datenlücke" : "Pionex · " + status.titleForOwner(s.liquidationPct))
                            .font(.subheadline.bold()).foregroundStyle(info ? Color.primary : status.color)
                        if !s.hidden {
                            if info {
                                Text("Futures Lite · Abstand unbekannt").font(.caption).foregroundStyle(.secondary)
                            } else if status != .clear {
                                if status == .alert, !s.depotFailed,
                                   let alert = s.depot?.currentRisk(now)?.alerts.filter({ $0.distance < Double(s.liquidationPct) }).min(by:{ $0.distance < $1.distance }) {
                                    let gapText = limitText(alert.distance,s.liquidationPct)
                                    Text(alert.symbol + " " + alert.side + " · " + gapText).font(.subheadline.bold())
                                    Text("Markpreis " + StopInput.display(alert.mark) + " · Liquidation " + StopInput.display(alert.boundary)).font(.caption).monospacedDigit()
                                }
                                Text(status.guidance(s.depot?.currentRisk(now))).font(.footnote).foregroundStyle(.primary)
                            }
                            if open {
                                Text("Frühere Warnung ungeklärt").font(.caption.bold()).foregroundStyle(coral)
                            }
                            if details {
                                let stops = s.depot?.activeStops(now,failed:s.depotFailed) ?? []
                                if let first = stops.first {
                                    Label(first.symbol + " " + first.side + " · SL " + StopInput.display(first.stop),systemImage:"shield")
                                        .font(.subheadline.bold()).foregroundStyle(mint)
                                    if gap != nil { Text("Futures Lite nicht zugeordnet").font(.caption).foregroundStyle(.secondary) }
                                }
                                if let m = s.series.stopMemo, m.current(now) {
                                    Text(m.market + (m.short ? " Short" : " Long") + " · SL " + StopInput.display(m.stop) + " · eigene Notiz")
                                        .font(.caption).foregroundStyle(.secondary)
                                }
                            }
                        }
                    if let warning = center.localWarning, !s.hidden {
                        Text(warning.fresh(now) ? "iPhone · Serverabgleich offen" : "Frühere Warnung ungeklärt")
                            .font(.caption.bold()).foregroundStyle(.orange)
                    }
                    if !s.hidden && center.unread > 0 {
                        Text("\(center.unread) ungelesen").font(.caption.bold())
                    }
                }
                Spacer()
                Image(systemName:"chevron.right").foregroundStyle(.secondary)
            }.frame(maxWidth:.infinity,alignment:.leading).panel().accessibilityElement(children:.combine)
        }.buttonStyle(.plain)
        }
    }
}

private struct IncidentCard: View {
    @EnvironmentObject var s: Session
    let item: RiskCenter.Incident
    let now: Date
    var body: some View {
        let current = s.riskCenter.confirmed(item,now:now)
        return VStack(alignment:.leading,spacing:8) {
            let kind = item.id.kind == "bot" ? "Bot" : "Position"
            let count = item.count == 1 ? "1 Meldung" : "\(item.count) Meldungen"
            let distance = limitText(item.distance,s.liquidationPct)
            LazyVGrid(columns:[GridItem(.adaptive(minimum:124),alignment:.leading)],alignment:.leading,spacing:6) {
                SummaryMetric(label:kind + " · " + count,value:item.id.symbol + " · " + item.id.side)
                if current { SummaryMetric(label:"Kleinster Abstand",value:distance,tint:coral) }
            }
            if current {
                if item.seen {
                    Label("Gelesen · Risiko bleibt aktiv",systemImage:"checkmark")
                } else {
                    Button("Als gelesen markieren") { s.acknowledge(item) }.buttonStyle(.bordered)
                        .accessibilityHint("Das Risiko bleibt aktiv.")
                    Text("Das Risiko bleibt nach dem Lesen sichtbar.").font(.caption2).foregroundStyle(.secondary)
                }
            } else {
                Text("Letzte Warnung nicht erneut bestätigt. Keine Entwarnung.").foregroundStyle(.orange)
                Text(dateText(Date(timeIntervalSince1970:item.checked/1000))).font(.caption)
            }
        }.frame(maxWidth:.infinity,alignment:.leading).panel()
    }
}

private struct RiskOverview: View {
    @EnvironmentObject var s: Session
    @State private var unreadOnly = false
    @State private var showPreview = false
    var body: some View {
        ScrollView {
            TimelineView(.periodic(from:.now,by:15)) { context in
                content(at:context.date)
            }
        }
        .background(navy.ignoresSafeArea())
        .navigationTitle("Risikoübersicht")
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement:.topBarTrailing) {
                Button { s.hidden.toggle() } label: {
                    Image(systemName:s.hidden ? "eye.slash" : "eye")
                }.accessibilityLabel("Sichtschutz").accessibilityValue(s.hidden ? "Aktiv" : "Inaktiv")
            }
        }
        .refreshable { await s.refreshDepot(force:true) }
    }
    private func content(at now: Date) -> some View {
        let c = s.riskCenter
        let status = c.status(now)
        let active = c.incidents.values.sorted { $0.distance < $1.distance }
        let visible = active.filter { !unreadOnly || !$0.seen }
        return VStack(alignment:.leading,spacing:16) {
            VStack(alignment:.leading,spacing:9) {
                LocalRiskEvidence(now:now)
                Text("PIONEX  /  RISIKOSTATUS").font(.caption.bold()).foregroundStyle(.secondary)
                Text(status.label).font(.title2.bold()).foregroundStyle(status.color)
                if let time = c.checked {
                    LabeledContent(s.depot?.risk?.local == true ? "Lokale Prüfung" : "Berichtszeit",value:dateText(Date(timeIntervalSince1970:time/1000)))
                }
                if let risk = s.depot?.currentRisk(now) {
                    if !s.hidden && !s.depotFailed && risk.checked == c.checked && status == .alert,
                       let priority = RiskPriority(risk.alerts,threshold:s.liquidationPct) {
                        let alert = priority.nearest
                        VStack(alignment:.leading,spacing:5) {
                            Label(alert.symbol + " " + alert.side + " · " + limitText(alert.distance,s.liquidationPct),
                                  systemImage:"exclamationmark.triangle.fill")
                                .font(.headline).foregroundStyle(coral)
                            DistanceScale(limit:s.liquidationPct,distance:alert.distance)
                            Text("Kleinster gemeldeter Abstand · \(priority.count) unter \(s.liquidationPct) %")
                                .font(.caption).foregroundStyle(.secondary)
                        }
                    }
                    if !s.hidden && !s.depotFailed, let n = risk.count {
                        HStack {
                            Text("Geprüft · \(n)")
                            if let open = risk.openCount {
                                Text("Ungeprüft · \(open)").foregroundStyle(.orange)
                            }
                        }.font(.subheadline.bold()).monospacedDigit()
                    }
                    if !s.hidden && !s.depotFailed, let open = risk.openCount {
                        if risk.count == nil {
                            Text("Ungeprüft · \(open)").foregroundStyle(.orange)
                        }
                        LiteCheck(risk: risk, now: now)
                    } else if !c.complete {
                        Text("Ein Teil der Positionen ist ungeprüft.").foregroundStyle(.orange)
                    }
                }
                NavigationLink { VenueDetail(name:"Pionex") } label: {
                    Label("Positionsdetails",systemImage:"list.bullet.rectangle")
                }
            }.frame(maxWidth:.infinity,alignment:.leading).panel()
            if !s.hidden {
                ExchangeStopPanel(now:now)
                StopMemoPanel(now:now)
                Toggle("Nur ungelesene Warnungen",isOn:$unreadOnly)
                if !active.isEmpty && visible.isEmpty {
                    Text("Alle Warnungen gelesen. Die Risiken bleiben sichtbar, wenn du den Filter ausschaltest.").font(.footnote)
                }
                ForEach(visible) { item in
                    IncidentCard(item:item,now:now)
                }
            } else if !active.isEmpty {
                Label("Warnungen durch Sichtschutz verdeckt",systemImage:"eye.slash").foregroundStyle(coral)
            }
            marginPanel(now)
            sources(now:now)
            if !s.hidden {
                DisclosureGroup("Sitzungsverlauf · \(c.changes.count)") {
                    ForEach(c.changes) { change in
                        VStack(alignment:.leading,spacing:3) {
                            Text(change.action.rawValue).bold()
                            Text([change.key?.symbol,dateText(change.at)].compactMap { $0 }.joined(separator:" · "))
                                .foregroundStyle(.secondary)
                        }.font(.subheadline).frame(maxWidth:.infinity,alignment:.leading).padding(.vertical,5)
                    }
                }.panel()
            }
            DisclosureGroup("Mitteilungsvorschau",isExpanded:$showPreview) {
                Text(status == .alert ? "Meridian · Bitte prüfe eine Risikowarnung in der App." : "Derzeit keine bestätigte aktuelle Warnung.")
                    .frame(maxWidth:.infinity,alignment:.leading).padding(.top,8)
            }.panel()
            Text("Sitzungsverlauf und Lesestatus werden beim Sperren gelöscht.")
                .font(.footnote).foregroundStyle(.secondary)
        }.padding(16)
    }
    private func marginPanel(_ now: Date) -> some View {
        let m = s.marginWatch
        return VStack(alignment:.leading,spacing:8) {
            Label("Futures Lite · Margin",systemImage:"wallet.pass").font(.headline)
            switch m.status(now) {
            case .conflict: Text("Zeitkonflikt · Prüfung offen").foregroundStyle(.orange)
            case .unavailable: Text("Keine vollständigen Margindaten").foregroundStyle(.orange)
            case .stale: Text("Daten veraltet").foregroundStyle(.orange)
            case .empty: Text("Keine Futures-Lite-Einträge gemeldet")
            case .current:
                if !s.hidden { LabeledContent("Vergleichsbasis",value:String(m.count)) }
            }
            if !s.hidden, let stamp = m.stamp {
                Text("Letzte gültige Daten · " + dateText(Date(timeIntervalSince1970:stamp/1000)))
                if let at = m.changedAt {
                    Text("Letzte Änderung · " + dateText(Date(timeIntervalSince1970:at/1000))).bold()
                    ForEach(m.deltas.indices,id: \.self) { i in
                        let d = m.deltas[i]
                        Text(String(d.previous) + " → " + String(d.current) + " " + d.token)
                    }
                }
            }
            Text("Vergleich nur während der Sitzung. Die Margin ersetzt keinen Liquidationspreis.")
            if s.depotBusy {
                ProgressView("Depot wird abgerufen")
            } else {
                let seconds = s.cadence.remaining(at:DispatchTime.now().uptimeNanoseconds)
                Text(seconds == 0 ? "Automatischer Abruf fällig" : "Nächster Abruf frühestens in " + String(seconds) + " s")
                if s.depotFailed { Text("Letzter Depotabruf fehlgeschlagen").foregroundStyle(.orange) }
            }
            Text("Push-Status unter Alerts prüfen.").foregroundStyle(.secondary)
        }.font(.footnote).frame(maxWidth:.infinity,alignment:.leading).panel()
    }
    private func sources(now: Date) -> some View {
        VStack(alignment:.leading,spacing:10) {
            Text("Datenempfang · Wien").font(.headline)
            if s.depotBusy { ProgressView("Aktualisierung") }
            if s.depotFailed { Text("Abruf fehlgeschlagen oder Daten verworfen").foregroundStyle(.orange) }
            if let date = s.riskCenter.received {
                LabeledContent("Letzte Risikoübernahme",value:dateText(date))
            }
            if let ms = s.riskCenter.durationMS {
                LabeledContent("Letzter Depotabruf",value:"\(ms) ms")
            }
            ForEach(["Pionex","Ledger","OKX"], id:\.self) { name in
                let venue = s.depot?.accounts.first { $0.name == name }
                if let venue, let stamp = venue.at, venue.value(now) != nil {
                    LabeledContent(name,value:dateText(Date(timeIntervalSince1970:stamp/1000)))
                } else {
                    LabeledContent(name,value:"Bewertung offen").foregroundStyle(.orange)
                }
            }
            if let d = s.depot { SourceNotes12(depot:d,now:now) }
            Text("Die Kontodaten zeigen den Bewertungsstand. Nur Pionex liefert Liquidationswarnungen. Die Abrufdauer misst den gesamten Depotabruf am Gerät.")
                .font(.footnote).foregroundStyle(.secondary)
        }.frame(maxWidth:.infinity,alignment:.leading).panel()
    }
}

private struct PaperDeskLink: View {
    var warnings = false
    var body: some View {
        NavigationLink {
            PaperDesk(tab:warnings ? 2 : 0)
        } label: {
            Label(warnings ? "Paperberichte prüfen" : "Paper-Cockpit und Tagesbericht",
                  systemImage:warnings ? "exclamationmark.triangle" : "chart.bar.xaxis")
                .frame(maxWidth:.infinity,alignment:.leading).panel()
        }
    }
}

private struct RankLaunch: View {
    var body: some View {
        Label {
            VStack(alignment:.leading,spacing:4) {
                Text("Strategie-Rangliste").font(.headline)
                Text("Gewichtung und Risiko").font(.caption).foregroundStyle(.secondary)
            }
        } icon: {
            Image(systemName:"chart.bar.xaxis").foregroundStyle(mint)
                .padding(9).background(mint.opacity(0.13),in:Circle())
        }.frame(maxWidth:.infinity,alignment:.leading)
            .padding(12).background(mint.opacity(0.07),in:RoundedRectangle(cornerRadius:16))
    }
}

private func strategyPercent(_ value: Double?, signed: Bool = true, unit: String = "%") -> String {
    guard let value else { return "–" }
    if value != 0 && abs(value) < 0.01 {
        let sign = value < 0 ? "−" : (signed ? "+" : "")
        let tiny = abs(value).formatted(.number.locale(Locale(identifier:"de_AT")).precision(.significantDigits(2)))
        return sign + tiny + " " + unit
    }
    return number(value,unit,signed:signed)
}

private struct StrategyDetail: View {
    let item: StrategyBoard.Entry
    private var data: StrategyResilience { item.resilience }
    @ViewBuilder private func scenario(_ title: String, _ result: StrategyResilience.Result) -> some View {
        VStack(alignment:.leading,spacing:4) {
            Text(title).font(.subheadline.bold())
            Text("Entfernt \(result.removed) · verbleibende Trades \(result.remaining)")
                .foregroundStyle(.secondary)
            Text("Netto " + strategyPercent(result.net) + " · 2× Gebühren " + strategyPercent(result.doubled))
        }.accessibilityElement(children:.combine)
    }
    var body: some View {
        DisclosureGroup("Richtung und Stresstests") {
            VStack(alignment:.leading,spacing:12) {
                Text("Beitrag zur Nettorendite").font(.subheadline.bold())
                ForEach(data.contributions) { direction in
                    HStack {
                        Text((direction.id == "Offen" ? "Unbekannt" : direction.id) + " · \(direction.count)")
                        Spacer()
                        Text(strategyPercent(direction.points,unit:"Prozentpunkte")).bold()
                    }.accessibilityElement(children:.combine)
                }
                Divider()
                if let result = data.trades {
                    scenario("Ohne die größten Gewinntrades",result)
                } else { Text("Für den Gewinnvergleich fehlen \(6-item.count) von sechs Abschlüssen.") }
                if let result = data.blocks {
                    scenario("Ohne die stärksten 7-Tage-Blöcke",result)
                } else {
                    Text("7-Tage-Blöcke mit Abschlüssen · \(data.activeBlocks) von mindestens 6")
                }
                if let result = data.timely {
                    scenario("Ohne nachgeholte Buchungen",result)
                } else if data.hasCatchupInfo {
                    Text("Alle Abschlüsse wurden nachgeholt.")
                } else {
                    Text("Nachträgliche Erfassung nicht vollständig dokumentiert.")
                }
            }.font(.footnote).frame(maxWidth:.infinity,alignment:.leading).padding(.vertical,8)
        }.font(.subheadline).tint(mint)
    }
}

private struct BTCPhasePanel: View {
    let series: [(String,[Trade])]
    let shortOnly: Bool
    @State private var choice = PhaseChoice.all

    private func row(_ side: String, _ label: String, _ breakdown: PhaseBreakdown) -> some View {
        VStack(alignment:.leading,spacing:3) {
            if let cell = breakdown.cell(side:side,phase:choice.rawValue) {
                Text("\(label) · \(cell.count) " + (cell.count == 1 ? "Abschluss" : "Abschlüsse")).bold()
                Text("Netto " + strategyPercent(cell.net) + " · Max. Drawdown " + strategyPercent(cell.drawdown,signed:false))
                    .monospacedDigit()
            } else {
                Text(label + " · keine Abschlüsse").foregroundStyle(.secondary)
            }
        }.accessibilityElement(children:.combine)
    }

    var body: some View {
        DisclosureGroup(shortOnly ? "Short nach Einstiegsphase" : "Long und Short nach Einstiegsphase") {
            let stamps = PhaseStamp.archive + PhaseStamp.cached()
            VStack(alignment:.leading,spacing:10) {
                Picker("Einstiegsphase",selection:$choice) {
                    ForEach(PhaseChoice.allCases,id:\.self) { phase in
                        Text(phase.title).tag(phase)
                    }
                }.pickerStyle(.menu)
                ForEach(series.indices,id:\.self) { index in
                    let data = PhaseBreakdown(trades:series[index].1,base:1000,stamps:stamps)
                    Divider()
                    Text(series[index].0).font(.subheadline.bold())
                    Text("Phase bei \(data.assigned) von \(data.total) Einstiegen belegt").foregroundStyle(.secondary)
                    if !shortOnly { row("LONG","Long",data) }
                    row("SHORT","Short",data)
                }
                Text("Je Gruppe ab 1.000 USDT gerechnet. Der Drawdown erfasst nur abgeschlossene Geschäfte dieser Gruppe. Unbekannte Phasen zählen in der Gesamtansicht mit.")
                    .foregroundStyle(.secondary)
            }.font(.footnote).padding(.top,6).frame(maxWidth:.infinity,alignment:.leading)
        }.accessibilityIdentifier(shortOnly ? "strategy.exitPhase" : "strategy.entryPhase")
    }
}

private struct EntryFilterPanel: View {
    let report: Report
    var body: some View {
        VStack(alignment:.leading,spacing:12) {
            Label("BTC · Einstiegsfilter",systemImage:"line.3.horizontal.decrease.circle").font(.headline).foregroundStyle(mint)
            if let books = report.entryBooks, let first = books.first {
                Text(dateText(Date(timeIntervalSince1970:first.start/1000)) + " – " + dateText(report.date) + " Wien").font(.caption)
                Text("Je 1.000 USDT Startkapital. Je Einstieg bis zu 5 USDT geplantes Stopprisiko und höchstens 500 USDT Einstiegswert. Der Verlust kann höher ausfallen.").font(.footnote)
                ForEach(books) { book in
                    Divider()
                    VStack(alignment:.leading,spacing:4) {
                        Text(book.title).bold()
                        Text("\(book.longs) Long · \(book.shorts) Short").font(.caption).foregroundStyle(.secondary)
                        Text("Netto " + strategyPercent(book.netPercent) + " · Max. Drawdown " + strategyPercent(book.drawdown,signed:false)).font(.subheadline)
                    }.accessibilityElement(children:.combine)
                }
                Text("Vorwärtstest mit modelliertem Funding. Drawdown laut Kontobericht einschließlich offener Bewertungen im Verlauf. Getrennt vom Vergleich an Paarenden lesen.").font(.caption).foregroundStyle(.secondary)
                BTCPhasePanel(series:books.map { ($0.title,$0.settlements) },shortOnly:false)
            } else {
                Text("Vergleich offen. Alle drei Konten benötigen abgeschlossene Trades, bestätigtes Funding und einen gemeinsamen lückenlosen Zeitraum.").font(.footnote)
            }
        }.frame(maxWidth:.infinity,alignment:.leading).panel()
    }
}

private struct ExitStressPanel: View {
    let study: ShortExitStudy
    let doubled: Bool
    @State private var weeks = false
    @State private var five = false
    @State private var byCandidate = false

    private func date(_ stamp: Double) -> String {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier:"de_AT")
        formatter.timeZone = TimeZone(secondsFromGMT:0)
        formatter.dateFormat = weeks ? "dd.MM.yyyy" : "dd.MM.yyyy HH:mm"
        return formatter.string(from:Date(timeIntervalSince1970:stamp/1000))
    }

    private func line(_ label: String, _ path: ShortExitStudy.Path) -> some View {
        VStack(alignment:.leading,spacing:3) {
            Text(label).bold()
            Text("Netto " + strategyPercent(path.netPercent) + " · Max. Drawdown " + strategyPercent(path.drawdown,signed:false))
                .monospacedDigit()
        }.accessibilityElement(children:.combine)
    }

    @ViewBuilder private func figures(_ data: ShortExitStudy.Stress) -> some View {
        if weeks {
            Text("Vollständige Wochen ab Montag (UTC) · \(data.fullWeeks)").bold()
            if data.fullWeeks < 12 {
                Text("Vorläufig. Für den Test mit bis zu fünf Gewinnwochen sind zwölf volle Wochen vorgesehen.").foregroundStyle(.secondary)
            }
        }
        if let scope = data.scope {
            Text("Vor Ausschluss · \(scope.baseline.settlements.count) Paare").bold()
            Text("Bisher " + strategyPercent(scope.baseline.netPercent) + " · Teilausstieg " + strategyPercent(scope.candidate.netPercent))
            if five && (weeks ? data.fullWeeks < 12 : study.total < 6) {
                Text(weeks ? "Noch zu wenige volle Wochen." : "Mindestens sechs Paare erforderlich.")
            } else if data.removed.isEmpty {
                Text("Keine positiven Ergebnisse für diese Auswahl.")
            } else {
                Text((weeks ? "Wochenbeginn" : "Paarabschluss") + " (UTC) · " + data.removed.map(date).joined(separator:", "))
                    .foregroundStyle(.secondary)
                if let rest = data.remainder {
                    Divider()
                    Text("Nach Ausschluss · \(rest.baseline.settlements.count) Paare").bold()
                    line("Bisher",rest.baseline)
                    line("Teilausstieg",rest.candidate)
                    if (scope.delta > 1e-8 && rest.delta < -1e-8) || (scope.delta < -1e-8 && rest.delta > 1e-8) {
                        Label("Die Rangfolge kehrt sich um.",systemImage:"arrow.up.arrow.down").foregroundStyle(.orange)
                    }
                } else {
                    Text("Keine auswertbare Restreihe. Paare fehlen oder das Kapital reicht nicht aus.")
                }
            }
        } else {
            Text("Keine auswertbaren Paare im gewählten Zeitraum.")
        }
    }

    var body: some View {
        DisclosureGroup("Ohne die größten Gewinne") {
            VStack(alignment:.leading,spacing:12) {
                Picker("Auswertung",selection:$weeks) {
                    Text("Paare").tag(false)
                    Text("Wochen").tag(true)
                }.pickerStyle(.segmented)
                Text("Welche Variante bestimmt die Auswahl?").font(.caption)
                Picker("Gewinne auswählen nach",selection:$byCandidate) {
                    Text("Bisher").tag(false)
                    Text("Teilausstieg").tag(true)
                }.pickerStyle(.menu)
                Toggle("Bis zu fünf Gewinne ausschließen",isOn:$five)
                Text("Die gewählte Variante bestimmt die größten Nettogewinne bei normalen Gebühren. Beide Varianten lassen dieselben Paare aus, auch bei doppelten Gebühren.").foregroundStyle(.secondary)
                if let data = study.stress(weeks:weeks,five:five,byCandidate:byCandidate,doubled:doubled) {
                    figures(data)
                } else {
                    Text("Kein vollständiger Vergleich verfügbar.")
                }
            }.font(.footnote).padding(.top,8).frame(maxWidth:.infinity,alignment:.leading)
        }.accessibilityIdentifier("strategy.exitStress")
    }
}

private struct EqualRiskPanel: View {
    let study: ShortExitStudy
    let doubled: Bool

    private func number(_ value: Double) -> String {
        (abs(value) < 0.005 ? 0 : value).formatted(.number.locale(Locale(identifier:"de_AT")).precision(.fractionLength(2)))
    }

    private func metrics(_ label: String, _ path: ShortExitStudy.Path) -> some View {
        VStack(alignment:.leading,spacing:4) {
            Text(label).font(.subheadline.bold())
            Text("Netto \(number(path.netPercent)) %").font(.title3.bold()).monospacedDigit()
            Text("Max. Drawdown \(number(path.drawdown)) %").font(.footnote).foregroundStyle(.secondary)
        }.accessibilityElement(children:.combine)
    }

    var body: some View {
        VStack(alignment:.leading,spacing:12) {
            Label("Gleiches Anfangsrisiko",systemImage:"scalemass").font(.headline)
            if let result = study.equalRisk(doubled:doubled) {
                Text("\(study.total) abgeschlossene Paare · 1.000 USDT Startkapital · 5 USDT geplantes Risiko je Einstieg").font(.footnote)
                ViewThatFits(in:.horizontal) {
                    HStack(alignment:.top,spacing:16) {
                        metrics("Bisher",result.baseline).fixedSize()
                        metrics("Teilausstieg",result.candidate).fixedSize()
                    }
                    VStack(alignment:.leading,spacing:12) {
                        metrics("Bisher",result.baseline)
                        metrics("Teilausstieg",result.candidate)
                    }
                }
                BTCPhasePanel(series:[("Bisher",result.baseline.settlements),
                                      ("Teilausstieg",result.candidate.settlements)],shortOnly:true)
                Text("Teilausstieg gegenüber bisher").font(.caption).foregroundStyle(.secondary)
                Text("\(number(result.delta)) Prozentpunkte netto").font(.headline)
                if let range = result.sensitivity {
                    Text("Ohne jeweils ein Paar liegt die Differenz zwischen \(number(range.lowerBound)) und \(number(range.upperBound)) Prozentpunkten.").font(.footnote)
                    if range.lowerBound < -1e-8 && range.upperBound > 1e-8 {
                        Label("Ein Paar kann die Rangfolge umkehren.",systemImage:"exclamationmark.triangle").font(.footnote.bold()).foregroundStyle(.orange)
                    }
                }
                ExitStressPanel(study:study,doubled:doubled)
                Text("Modellrechnung ohne Zinseszins. Anfangsrisiko inklusive Gebühren und Stop-Slippage, keine Verlustgrenze. Drawdown nur an Paarenden.").font(.caption).foregroundStyle(.secondary)
                if doubled {
                    Text("Gleiche Mengen, nur Gebühren verdoppelt. Funding und Slippage bleiben gleich.").font(.caption)
                }
            } else {
                Text("Vergleich offen. Für alle Paare müssen Anfangsstopp, Kosten, Kontrollbuchung und ausreichendes Kapital bei getrennten Zeiträumen belegt sein.").font(.footnote)
            }
        }
        .padding(12).frame(maxWidth:.infinity,alignment:.leading)
        .background(mint.opacity(0.07),in:RoundedRectangle(cornerRadius:14))
        .accessibilityIdentifier("strategy.equalRisk")
    }
}

struct ExitComparisonCard: View {
    let study: ShortExitStudy
    @State private var doubled = false
    @Environment(\.dynamicTypeSize) private var size
    private func leg(_ title: String, _ amount: Double) -> some View {
        VStack(alignment:.leading,spacing:4) {
            Text(title).foregroundStyle(.secondary).font(.caption)
            Text(ShortExitStudy.amount(amount)).font(.headline)
        }.accessibilityElement(children:.combine).frame(maxWidth:.infinity,alignment:.leading)
    }
    private func contribution(_ label: String, _ amount: Double) -> some View {
        let row = size.isAccessibilitySize ? AnyLayout(VStackLayout(alignment:.leading)) : AnyLayout(HStackLayout())
        return row {
            Text(label).foregroundStyle(.secondary)
            if !size.isAccessibilitySize { Spacer() }
            Text(ShortExitStudy.amount(amount)).bold()
        }.accessibilityElement(children:.combine)
    }
    var body: some View {
        if let result = study.comparison(doubled:doubled) {
            let layout = size.isAccessibilitySize ? AnyLayout(VStackLayout(alignment:.leading)) : AnyLayout(HStackLayout())
            VStack(alignment:.leading,spacing:14) {
                Label("BTC Short · Paper",systemImage:"arrow.triangle.branch").font(.headline).foregroundStyle(mint)
                Text("Lohnt sich der Teilausstieg?").font(.title2.bold())
                Text("Fällt der Schlusskurs ab Einstieg um mindestens den Abstand zum Anfangsstopp, wird zur nächsten Eröffnung die halbe Shortposition geschlossen. Ein bereits erreichter Stopp hat Vorrang. Der Rest folgt dem angepassten Stopp.").font(.footnote)
                Picker("Gebühren",selection:$doubled) {
                    Text("Gemeldet").tag(false)
                    Text("Doppelt").tag(true)
                }.pickerStyle(.segmented).accessibilityIdentifier("strategy.exitFees")
                EqualRiskPanel(study:study,doubled:doubled)
                Text("Ursprüngliche Mengen").font(.headline)
                layout {
                    leg("Bisheriger Ausstieg",result.control)
                    leg("Mit Teilausstieg",result.trial)
                }
                Divider()
                VStack(alignment:.leading,spacing:4) {
                    Text("Differenz durch die neue Regel").font(.caption).foregroundStyle(.secondary)
                    Text(ShortExitStudy.amount(result.difference))
                        .font(.system(.title,design:.rounded,weight:.bold)).foregroundStyle(tone(ShortExitStudy.displayed(result.difference)))
                    Text("\(result.better) besser · \(result.equal) gleich · \(result.worse) schlechter").font(.footnote)
                }.accessibilityElement(children:.combine)
                if let span = result.leaveOneOut {
                    VStack(alignment:.leading,spacing:6) {
                        Label(result.changesSign ? "Ein einzelner Trade kippt das Ergebnis" : "Je ein Paar weggelassen",
                              systemImage:result.changesSign ? "exclamationmark.triangle" : "plus.forwardslash.minus")
                            .font(.subheadline.bold()).foregroundStyle(result.changesSign ? Color.orange : Color.primary)
                        Text("Differenz ohne jeweils ein Paar")
                        Text(ShortExitStudy.amount(span.lowerBound) + " bis " + ShortExitStudy.amount(span.upperBound)).bold()
                    }.font(.footnote).padding(12).frame(maxWidth:.infinity,alignment:.leading)
                        .background(Color.secondary.opacity(0.08),in:RoundedRectangle(cornerRadius:12))
                }
                if let parts = study.attribution(doubled:doubled) {
                    VStack(alignment:.leading,spacing:8) {
                        Text("Woher kommt die Differenz?").font(.subheadline.bold())
                        contribution("Ausstiegskurse",parts.price)
                        contribution("Gebühren",parts.fees)
                        contribution("Funding",parts.funding)
                        Text("Positive Beiträge begünstigen den Teilausstieg. Nur bestätigte Paare. Beträge einzeln gerundet.")
                            .foregroundStyle(.secondary)
                    }.accessibilityIdentifier("strategy.exitAttribution")
                } else {
                    Text("Aufteilung für diesen Datenstand nicht verfügbar.").foregroundStyle(.secondary)
                }
                DisclosureGroup("Einfluss einzelner Trades") {
                    VStack(alignment:.leading,spacing:12) {
                        Text("Größte Abweichung zuerst. Positive Beträge sprechen für den Teilausstieg.").foregroundStyle(.secondary)
                        ForEach(result.impacts) { item in
                            VStack(alignment:.leading,spacing:4) {
                                Divider()
                                Text("Einstieg " + dateText(Date(timeIntervalSince1970:item.id/1000)) + " · Wien").bold()
                                Text(item.partial ? "Mit Teilausstieg" : "Ohne Teilausstieg").foregroundStyle(.secondary)
                                Text("Beitrag " + ShortExitStudy.amount(item.difference))
                                    .foregroundStyle(tone(ShortExitStudy.displayed(item.difference))).bold()
                                if let rest = item.without {
                                    Text("Gesamt ohne dieses Paar " + ShortExitStudy.amount(rest))
                                }
                            }.accessibilityElement(children:.combine)
                        }
                    }.frame(maxWidth:.infinity,alignment:.leading).padding(.top,8)
                }.accessibilityIdentifier("strategy.exitImpacts")
                Text("\(study.pairs.count) von \(study.total) abgeschlossenen Paaren mit bestätigtem Funding. Davon \(study.pairs.filter { $0.partial }.count) mit Teilausstieg.")
                Text("Ab " + dateText(Date(timeIntervalSince1970:study.start/1000)) + " bis " +
                     dateText(Date(timeIntervalSince1970:study.through/1000)) + " · Wien")
                Text("Für beide Varianten gelten derselbe Einstieg und dieselbe Anfangsmenge je Paar. Modellierte Ausführungen. Keine Änderung am Bot.").foregroundStyle(.secondary)
            }.font(.footnote).monospacedDigit().frame(maxWidth:.infinity,alignment:.leading).accentPanel()
        } else {
            Text("Noch keine bestätigten Ausstiegspaare.").panel()
        }
    }
}

private extension StrategyDiagnosis {
    var symbol: String {
        switch self {
        case .incomplete: return "questionmark.circle"
        case .nonPositive: return "minus.circle"
        case .feeSensitive: return "percent"
        case .concentrated: return "chart.bar.fill"
        case .shortHistory: return "clock"
        case .positive: return "checkmark.circle"
        }
    }
    var tint: Color {
        switch self {
        case .positive: return mint
        case .nonPositive: return coral
        case .shortHistory: return .secondary
        default: return .orange
        }
    }
}

private struct JournalPanel: View {
    let board: StrategyBoard
    var body: some View {
        let overlap = LossOverlap(board.entries)
        let total = board.entries.count
        VStack(alignment:.leading,spacing:9) {
            Label("Gemeinsame Verlusttage",systemImage:"calendar.badge.minus").font(.headline)
            if overlap.comparable == 0 {
                Text("Kein Tag mit vergleichbaren Abschlüssen von mindestens zwei Konten.")
                    .foregroundStyle(.secondary)
            } else {
                Text("\(overlap.shared) von \(overlap.comparable) Tagen")
                    .font(.title3.bold().monospacedDigit())
                if let day = overlap.worstDay {
                    let date = Date(timeIntervalSince1970:Double(day)*86400)
                    Text("Meiste betroffene Konten · " + String(date.ISO8601Format().prefix(10)) + " UTC")
                        .font(.caption).foregroundStyle(.secondary)
                    Text(overlap.names.joined(separator:" · ")).font(.subheadline)
                }
            }
            DisclosureGroup("Journalprüfung · \(total) Konten") {
                VStack(alignment:.leading,spacing:10) {
                    Text("Netto und maximaler Rückgang wurden aus denselben gemeldeten Abschlüssen nachgerechnet. Kein Abgleich mit der Börse.")
                    ForEach(board.entries) { e in
                        let r = e.replay
                        VStack(alignment:.leading,spacing:3) {
                            Text(e.name).bold()
                            Text("Marktphase bekannt · \(e.breakdown.assigned)/\(e.count) · Richtung offen · \(r.unknownSide)")
                            Text("Fehlende Kostenangaben · Gebühren \(r.missingFees), Funding \(r.missingFunding), Slippage \(r.missingSlip)")
                            if !e.completeCosts {
                                Text(e.diagnosisReason).foregroundStyle(.orange)
                            }
                        }
                    }
                }.frame(maxWidth:.infinity,alignment:.leading).padding(.vertical,6)
            }.font(.footnote)
            Text("Vergleich mit belegten Kosten · \(overlap.accounts)/\(total) Konten der gewählten Kennzahl, vor dem Diagnosefilter. Basis sind UTC-Tage mit Abschlüssen auf mindestens zwei Konten. Ein gemeinsamer Verlusttag zählt ab zwei negativen Tagesergebnissen. Offene Positionen und gemeinsame Signale sind nicht erfasst.")
                .font(.caption).foregroundStyle(.secondary)
        }.panel()
    }
}

struct StrategyOverview: View {
    let board: StrategyBoard
    @Binding var filter: StrategyDiagnosis?
    @Environment(\.dynamicTypeSize) private var size

    var body: some View {
        let counts = Dictionary(grouping:board.entries,by:\.diagnosis)
        VStack(alignment:.leading,spacing:10) {
            HStack {
                Text("Strategiecheck").font(.headline)
                Spacer()
                if filter != nil {
                    Button("Alle") { filter = nil }.foregroundStyle(mint)
                }
            }
            Text("Je Konto der erste Befund. Antippen zum Filtern.").font(.caption).foregroundStyle(.secondary)
            LazyVGrid(columns:[GridItem(.adaptive(minimum:size.isAccessibilitySize ? 250 : 138),spacing:8)],
                      alignment:.leading,spacing:8) {
                ForEach(StrategyDiagnosis.allCases,id:\.self) { kind in
                    if let matches = counts[kind] {
                        Button {
                            filter = filter == kind ? nil : kind
                        } label: {
                            VStack(alignment:.leading,spacing:6) {
                                Label(String(matches.count),systemImage:kind.symbol)
                                    .font(.headline.monospacedDigit()).foregroundStyle(kind.tint)
                                Text(kind.rawValue).font(.footnote.weight(.medium))
                                    .fixedSize(horizontal:false,vertical:true)
                            }.frame(maxWidth:.infinity,alignment:.leading).padding(10)
                                .background(kind.tint.opacity(filter == kind ? 0.18 : 0.07),in:RoundedRectangle(cornerRadius:12))
                                .overlay(RoundedRectangle(cornerRadius:12).stroke(filter == kind ? kind.tint : Color.clear))
                        }.buttonStyle(.plain)
                         .accessibilityLabel(kind.rawValue + ", " + String(matches.count))
                         .accessibilityAddTraits(filter == kind ? .isSelected : [])
                    }
                }
            }
            if let filter {
                Text("Filter · " + filter.rawValue + " · Rang im Gesamtvergleich").font(.caption)
            }
            Text("Nur abgeschlossene Paper-Trades. Keine Handelsfreigabe.").font(.caption).foregroundStyle(.secondary)
        }.panel().accessibilityIdentifier("strategy.overview")
    }
}

enum PhaseChoice: String, CaseIterable {
    case all, bull, bear, sideways, unknown
    var title: String {
        switch self {
        case .all: return "Alle Phasen"
        case .bull: return "Bullenmarkt"
        case .bear: return "Bärenmarkt"
        case .sideways: return "Seitwärts"
        case .unknown: return "Phase unbekannt"
        }
    }
}

struct PhaseCard: View {
    let item: StrategyBoard.Entry
    let choice: PhaseChoice
    @Environment(\.dynamicTypeSize) private var size

    private func column(_ side: String, _ title: String, _ symbol: String) -> some View {
        let value = item.breakdown.cell(side:side,phase:choice.rawValue)
        return VStack(alignment:.leading,spacing:6) {
            Label(title,systemImage:symbol).font(.subheadline.bold())
            if let value {
                Text(strategyPercent(value.net)).font(.title3.bold()).foregroundStyle(tone(value.net))
                Text("Netto").font(.caption).foregroundStyle(.secondary)
                Divider()
                Text(strategyPercent(value.drawdown,signed:false)).font(.headline)
                Text("Max. Drawdown").font(.caption).foregroundStyle(.secondary)
                Text(value.count == 1 ? "1 Abschluss" : "\(value.count) Abschlüsse").font(.caption)
            } else {
                Text("Keine Abschlüsse").font(.footnote).foregroundStyle(.secondary)
            }
        }.frame(maxWidth:.infinity,alignment:.leading).padding(10)
            .background(Color.secondary.opacity(0.08),in:RoundedRectangle(cornerRadius:12))
            .accessibilityElement(children:.combine)
    }

    var body: some View {
        let data = item.breakdown
        let layout = size.isAccessibilitySize ? AnyLayout(VStackLayout(alignment:.leading)) :
            AnyLayout(HStackLayout(alignment:.top))
        VStack(alignment:.leading,spacing:10) {
            Text(item.name).font(.headline)
            Text(item.source + " · " + choice.title).font(.caption).foregroundStyle(.secondary)
            layout {
                column("LONG","Long","arrow.up.right")
                column("SHORT","Short","arrow.down.right")
            }
            if data.cell(side:"unknown",phase:choice.rawValue) != nil {
                column("unknown","Richtung unbekannt","questionmark.circle")
            }
            Text("Im Zeitraum ist bei \(data.assigned) von \(data.total) Abschlüssen die Einstiegsphase bekannt.")
                .font(.footnote).foregroundStyle(.secondary)
            if item.uncertain || item.uncertainBase || item.fees == nil {
                Label("Vorläufig · Kosten nicht vollständig belegt",systemImage:"exclamationmark.triangle")
                    .font(.caption).foregroundStyle(.orange)
            }
        }.monospacedDigit().frame(maxWidth:.infinity,alignment:.leading).panel()
    }
}

struct StrategyPhaseHeatmap: View {
    let item: StrategyBoard.Entry
    let inspect: (PhaseChoice) -> Void
    @Environment(\.dynamicTypeSize) private var size

    private func cell(_ phase: PhaseChoice, side: String, title: String) -> some View {
        let value = item.breakdown.cell(side:side,phase:phase.rawValue)
        let tint = tone(value?.net)
        let fill = value.map { 0.09 + 0.20 * min(abs($0.net)/5,1) } ?? 0.04
        return VStack(alignment:.leading,spacing:4) {
            Text(title).font(.caption.bold())
            if let value {
                Text(strategyPercent(value.net)).font(.subheadline.bold()).foregroundStyle(tint)
                Text("DD " + strategyPercent(value.drawdown,signed:false)).font(.caption)
                Text(value.count == 1 ? "1 Abschluss" : "\(value.count) Abschlüsse").font(.caption2)
            } else {
                Text("–").font(.subheadline.bold())
                Text("Keine Daten").font(.caption).foregroundStyle(.secondary)
            }
        }
        .fixedSize(horizontal:false,vertical:true)
        .frame(maxWidth:.infinity,maxHeight:.infinity,alignment:.topLeading)
        .padding(8)
        .background(tint.opacity(fill),in:RoundedRectangle(cornerRadius:10))
        .accessibilityElement(children:.combine)
    }

    private func phaseRow(_ phase: PhaseChoice) -> some View {
        let layout = size.isAccessibilitySize ? AnyLayout(VStackLayout(alignment:.leading,spacing:6)) :
            AnyLayout(HStackLayout(alignment:.top,spacing:6))
        return VStack(alignment:.leading,spacing:4) {
            Button {
                inspect(phase)
            } label: {
                HStack {
                    Text(phase.title).font(.subheadline.bold())
                    Spacer()
                    Image(systemName:"chevron.right").font(.caption)
                }.frame(minHeight:44).contentShape(Rectangle())
            }.buttonStyle(.plain)
             .accessibilityHint("Zeigt die Details dieser Marktphase für alle Konten.")
            layout {
                cell(phase,side:"LONG",title:"Long")
                cell(phase,side:"SHORT",title:"Short")
            }
            if item.breakdown.cell(side:"unknown",phase:phase.rawValue) != nil {
                cell(phase,side:"unknown",title:"Richtung unbekannt")
            }
        }
    }

    var body: some View {
        let data = item.breakdown
        VStack(alignment:.leading,spacing:6) {
            Text(item.name).font(.headline)
            Text(item.source).font(.caption).foregroundStyle(.secondary)
            if !item.completeCosts {
                Label("Vorläufig · Kosten unvollständig",systemImage:"exclamationmark.triangle")
                    .font(.caption).foregroundStyle(.orange)
            }
            Text("Einstiegsphase bekannt · \(data.assigned) von \(data.total)").font(.caption)
            ForEach([PhaseChoice.bull,.sideways,.bear],id:\.self) { phase in
                phaseRow(phase)
            }
            if data.assigned < data.total { phaseRow(.unknown) }
        }.monospacedDigit().frame(maxWidth:.infinity,alignment:.leading).panel()
    }
}

private struct PhasePanel: View {
    let entries: [StrategyBoard.Entry]
    @State private var choice = PhaseChoice.all
    @State private var heatmap = true
    var body: some View {
        VStack(alignment:.leading,spacing:8) {
            Text("Marktphase beim Einstieg").font(.headline)
            Picker("Ansicht",selection:$heatmap) {
                Text("Heatmap").tag(true)
                Text("Details").tag(false)
            }.pickerStyle(.segmented)
            if heatmap {
                Text("Farbe nach Nettobeitrag · Grün für Gewinn, Rot für Verlust, volle Stärke ab ±5 %. DD zeigt den maximalen Drawdown. Ein Strich bedeutet fehlende Werte.")
                    .font(.caption).foregroundStyle(.secondary)
            } else {
                Picker("Marktphase",selection:$choice) {
                    ForEach(PhaseChoice.allCases,id:\.self) { Text($0.title).tag($0) }
                }.pickerStyle(.menu).accessibilityIdentifier("strategy.phase")
            }
            Text("Meridian-Barometer · geschlossene Trades je Konto").font(.caption).foregroundStyle(.secondary)
            DisclosureGroup("Berechnung und Datenlücken") {
                VStack(alignment:.leading,spacing:8) {
                    Text("Der Ausstieg bestimmt den Zeitraum. Für den Einstieg gilt nur der zuvor bekannte Barometerstand. Nach 30 Stunden oder 48 Stunden ab UTC-Tagesbeginn verfällt er.")
                    Text("Die App nutzt archivierte Berichte vom 21. bis 30. Dezember 2026 und lokal beobachtete Tagesberichte. Fehlende Zuordnungen bleiben in Alle Phasen enthalten.")
                    Text("Netto ist der Beitrag zum Kontokapital am Anfang des Zeitraums. Jede Gruppe startet mit diesem Kapital. Der Drawdown misst den größten Rückgang vom bisherigen Hoch nach zeitgleichen Abschlüssen. Offene Verluste fehlen. Drawdowns lassen sich nicht addieren.")
                }.padding(.top,6)
            }.font(.footnote)
        }.panel()
        ForEach(entries.sorted { $0.id < $1.id }) { item in
            if heatmap {
                StrategyPhaseHeatmap(item:item) { phase in
                    choice = phase
                    heatmap = false
                }
            } else {
                PhaseCard(item:item,choice:choice)
            }
        }
    }
}

private struct EvidencePanel: View {
    let data: RankingEvidence
    let paired: Bool

    private func interval(_ label: String, _ range: ClosedRange<Double>) -> some View {
        let unit = paired ? "Prozentpunkte" : "%"
        return VStack(alignment:.leading,spacing:3) {
            Text(label).foregroundStyle(.secondary)
            Text(strategyPercent(range.lowerBound,unit:unit) + " bis " + strategyPercent(range.upperBound,unit:unit))
                .monospacedDigit()
            if data.fragile(range) {
                Text("Das Vorzeichen kann wechseln oder das Ergebnis auf null fallen.").foregroundStyle(.orange)
            }
        }.accessibilityElement(children:.combine)
    }

    var body: some View {
        VStack(alignment:.leading,spacing:6) {
            if paired {
                Text("Teilausstieg minus bisher").font(.subheadline.bold())
                Text(strategyPercent(data.total,unit:"Prozentpunkte")).bold()
            }
            Label(data.assessment.rawValue,systemImage:"chart.bar.doc.horizontal").font(.footnote.bold())
            if data.fragile(data.withoutBlock) && !data.fragile(data.withoutOne) {
                Text("Ein einzelner Abschluss ändert das Vorzeichen nicht. Ein ganzer Block kann es ändern.").foregroundStyle(.orange)
            }
            Text("Abschlüsse an \(data.activeDays) von \(data.days) Tagen · \(data.informative) von \(data.blocks) Blöcken mit Vorzeichen")
                .foregroundStyle(.secondary)
            if let change = data.change {
                let unit = paired ? "Prozentpunkte" : "%"
                VStack(alignment:.leading,spacing:3) {
                    Text(paired ? "Differenz · letzte zwei Wochen" : "Nettobeitrag · letzte zwei Wochen").bold()
                    Text(strategyPercent(change.prior,unit:unit) + " → " + strategyPercent(change.recent,unit:unit)).monospacedDigit()
                    if change.weakened {
                        Label(change.prior > 1e-8 && change.recent < -1e-8 ? "Von positiv auf negativ" : "Letzter Block schwächer",
                              systemImage:"arrow.down.right").foregroundStyle(.orange)
                    }
                }.accessibilityElement(children:.combine)
            } else if data.days >= 14 {
                Text("Kein Trendvergleich · mindestens ein Block ohne Abschluss").foregroundStyle(.secondary)
            }
            DisclosureGroup("Belastbarkeit prüfen") {
                VStack(alignment:.leading,spacing:10) {
                    Text("7-Tage-Blöcke ab Fensterbeginn (UTC)").bold()
                    Text("\(data.positive) positiv · \(data.negative) negativ · \(data.flat) ausgeglichen · \(data.empty) ohne Abschluss")
                    if let range = data.withoutOne {
                        interval(paired ? "Je ein Paar weggelassen" : "Je ein Abschluss weggelassen",range)
                    }
                    if let range = data.withoutBlock {
                        interval("Je ein aktiver Block weggelassen",range)
                    } else {
                        Text("Für die Blockprobe fehlen weitere aktive Blöcke.")
                    }
                    if let p = data.signP {
                        Text("Zweiseitiger Vorzeichentest · p = " + p.formatted(.number.locale(Locale(identifier:"de_AT")).precision(.fractionLength(4))))
                            .bold()
                        Text("Der Test vergleicht positive und negative Blöcke bei angenommenen unabhängigen, gleich wahrscheinlichen Vorzeichen. Die Höhe der Ergebnisse geht nicht in den Test ein. Zeitliche Abhängigkeiten und Mehrfachtests bleiben unberücksichtigt.")
                    } else {
                        Text("Der Vorzeichentest erscheint ab sechs Blöcken mit positivem oder negativem Ergebnis. Wähle für den Test den Zeitraum von 84 Tagen.")
                    }
                    Text("Die Spannen zeigen die verbleibenden Ergebnisse nach dem Weglassen. Sie sind keine Prognose. Der Rang bleibt unverändert.").foregroundStyle(.secondary)
                }.padding(.top,6).frame(maxWidth:.infinity,alignment:.leading)
            }
        }.font(.footnote).frame(maxWidth:.infinity,alignment:.leading)
    }
}

private func monitorPhase(_ value: ServerExitMonitor.Phase) -> String {
    switch value {
    case .bear: return "Bärenmarkt"
    case .bull: return "Bullenmarkt"
    case .sideways: return "Seitwärtsmarkt"
    case .unknown: return "Marktphase unbekannt"
    }
}

private func monitorDeadline(_ date: Date) -> String {
    let f = DateFormatter()
    f.locale = Locale(identifier:"de_AT")
    f.timeZone = vienna
    f.dateFormat = "dd.MM. HH:mm:ss"
    return f.string(from:date)
}

struct PortfolioCard: View {
    let report: ServerExitMonitor?
    let now: Date
    private typealias Monitor = ServerExitMonitor

    private var unavailable: String {
        guard let r = report, Gate.monitoring(r.date,now:now) else {
            return "Kein bestätigter Serverbericht verfügbar."
        }
        if !r.current(at:now) { return "Bericht veraltet. Die Gewichtung ist offen." }
        if r.choice == .paused { return "Die Auswertung pausiert. Die Gewichtung ist offen." }
        if r.phase == .unknown { return "Gewichtung offen. Die Marktphase fehlt." }
        if r.portfolio != nil && now >= r.portfolioUntil {
            return "Gewichtung abgelaufen. Ein neuer Bericht ist erforderlich."
        }
        return "Keine aktuelle Gewichtung bestätigt."
    }

    private func explanation(_ sleeve: Monitor.Sleeve, in phase: Monitor.Phase) -> String {
        switch sleeve.reason {
        case .sample:
            let segment: Monitor.Segment
            switch phase {
            case .bear: segment = sleeve.bear
            case .bull: segment = sleeve.bull
            case .sideways: segment = sleeve.sideways
            case .unknown: return "Marktphase unbekannt."
            }
            return "\(segment.older + segment.recent) Abschlüsse · mindestens 10 nötig, davon 3 pro Hälfte."
        case .loss: return "Netto im Gesamtzeitraum oder zuletzt nicht positiv."
        case .cost: return "Kein stabiler Vorteil bei doppelten Gebühren."
        case .decline: return "Der jüngste Durchschnitt liegt unter der Hälfte des früheren Werts."
        case .phase: return "Zwei aufeinanderfolgende Tage mit gleicher Phase fehlen."
        case .cap: return "Gemeinsames Risiko begrenzt den Anteil."
        case .eligible: return "Alle Bedingungen für den vollen Anteil erfüllt."
        }
    }

    private func allocationBar(_ p: Monitor.Portfolio) -> some View {
        GeometryReader { area in
            HStack(spacing:0) {
                mint.frame(width:area.size.width * CGFloat(p.btc.weight) / 100)
                Color.blue.frame(width:area.size.width * CGFloat(p.wld.weight) / 100)
                Color.secondary.opacity(0.35).frame(width:area.size.width * CGFloat(p.reserve) / 100)
            }
        }.frame(height:10).clipShape(Capsule()).accessibilityHidden(true)
    }

    private func allocation(_ name: String, _ weight: Int, _ color: Color, _ detail: String) -> some View {
        HStack(alignment:.firstTextBaseline,spacing:8) {
            Image(systemName:"circle.fill").font(.caption2).foregroundStyle(color).accessibilityHidden(true)
            VStack(alignment:.leading,spacing:3) {
                Text(name + " · \(weight) %").font(.subheadline.bold()).monospacedDigit()
                Text(detail).foregroundStyle(.secondary)
            }
        }.accessibilityElement(children:.combine)
    }

    private func segment(_ name: String, _ s: Monitor.Segment) -> some View {
        VStack(alignment:.leading,spacing:4) {
            Text(name + " · \(s.older + s.recent) Abschlüsse").bold()
            if let mean = s.mean {
                Text("Netto je Trade " + strategyPercent(mean,unit:"R") + " · 2× Gebühren " + strategyPercent(s.stress,unit:"R"))
                Text("Max. Drawdown " + strategyPercent(s.drawdown,signed:false,unit:"R"))
                Text("Erste 21 Tage (\(s.older)) " + strategyPercent(s.olderMean,unit:"R"))
                Text("Letzte 21 Tage (\(s.recent)) " + strategyPercent(s.recentMean,unit:"R"))
                if let recentStress = s.recentStress {
                    Text("Letzte 21 Tage bei 2× Gebühren " + strategyPercent(recentStress,unit:"R"))
                }
            }
        }.monospacedDigit().accessibilityElement(children:.combine)
    }

    private func phaseRow(_ phase: Monitor.Phase, _ btc: Monitor.Segment, _ wld: Monitor.Segment,
                          current: Monitor.Phase) -> some View {
        VStack(alignment:.leading,spacing:8) {
            Text(monitorPhase(phase) + (phase == current ? " · aktuell" : ""))
                .font(.subheadline.bold()).foregroundStyle(phase == current ? mint : Color.primary)
            segment("BTC Short",btc)
            segment("WLD Breakout",wld)
        }.frame(maxWidth:.infinity,alignment:.leading)
    }

    private func phases(_ p: Monitor.Portfolio, current: Monitor.Phase) -> some View {
        DisclosureGroup("Ergebnisse nach Marktphase") {
            VStack(alignment:.leading,spacing:10) {
                Text("Es zählt die Phase beim Einstieg. 1 R ist das geplante Risiko bis zum Stopp inklusive Gebühren und Slippage. Die beiden 21-Tage-Werte zeigen den Nettodurchschnitt pro Abschluss.")
                    .foregroundStyle(.secondary)
                phaseRow(.bull,p.btc.bull,p.wld.bull,current:current)
                Divider()
                phaseRow(.sideways,p.btc.sideways,p.wld.sideways,current:current)
                Divider()
                phaseRow(.bear,p.btc.bear,p.wld.bear,current:current)
            }.padding(.top,6)
        }
    }

    private func outcome(_ title: String, _ net: Double, _ stress: Double, _ dd: Double) -> some View {
        VStack(alignment:.leading,spacing:3) {
            Text(title).bold()
            Text("Netto " + strategyPercent(net)).foregroundStyle(tone(net))
            Text("2× Gebühren " + strategyPercent(stress))
            Text("Max. Drawdown " + strategyPercent(dd,signed:false))
        }.monospacedDigit().accessibilityElement(children:.combine)
    }

    @ViewBuilder private func comparison(_ p: Monitor.Portfolio) -> some View {
        if p.skipped > 0 {
            Label("\(p.skipped) Abschlüsse ohne gültige Vorabgewichtung ausgelassen.",systemImage:"clock.badge.exclamationmark")
                .foregroundStyle(.orange)
        }
        if let c = p.comparison {
            DisclosureGroup("Vergleich mit fester 50/50-Aufteilung") {
                VStack(alignment:.leading,spacing:10) {
                    Text("\(c.count) Abschlüsse · je 1.000 USDT Startkapital. Für jeden Einstieg zählt die damals erfasste Gewichtung. Der Drawdown berücksichtigt nur abgeschlossene Trades.")
                        .foregroundStyle(.secondary)
                    outcome("Adaptive Gewichtung",c.net,c.stress,c.drawdown)
                    outcome("Je 50 % pro Strategie",c.equalNet,c.equalStress,c.equalDrawdown)
                }.frame(maxWidth:.infinity,alignment:.leading).padding(.top,6)
            }
        } else {
            Text("Für den Vergleich mit 50/50 fehlen auswertbare Abschlüsse.").foregroundStyle(.secondary)
        }
    }

    private func risk(_ p: Monitor.Portfolio) -> some View {
        VStack(alignment:.leading,spacing:4) {
            if p.capped {
                Label("Höchstens 25 % je Strategie",systemImage:"shield.lefthalf.filled").foregroundStyle(.orange)
            }
            Text("Gemeinsame Verlusttage \(p.commonLossDays) · mögliche Überschneidungen \(p.overlaps)")
            Text("14 volle UTC-Tage und die bisherigen Abschlüsse von heute (UTC). Hier zählt auch die Ausstiegskerze.").font(.caption).foregroundStyle(.secondary)
        }.accessibilityElement(children:.combine)
    }

    private func weights(_ p: Monitor.Portfolio, _ r: Monitor) -> some View {
        VStack(alignment:.leading,spacing:10) {
            Text(monitorPhase(r.phase) + " · bis 5 USDT Planrisiko").font(.subheadline.bold())
            allocationBar(p)
            VStack(alignment:.leading,spacing:8) {
                allocation("BTC Short · Basis",p.btc.weight,mint,explanation(p.btc,in:r.phase))
                allocation("WLD Breakout · Long/Short",p.wld.weight,.blue,explanation(p.wld,in:r.phase))
                allocation("Reserve",p.reserve,.secondary,"Dieser Anteil bleibt ungenutzt.")
            }
            risk(p)
            Text("Stand " + dateText(r.date) + " · gültig längstens bis " + monitorDeadline(r.portfolioUntil) + " Wien")
                .font(.caption).foregroundStyle(.secondary)
            Divider()
            comparison(p)
            phases(p,current:r.phase)
            DisclosureGroup("Wie entstehen die Anteile?") {
                VStack(alignment:.leading,spacing:6) {
                    Text("Für neue simulierte Einstiege zählt eine an zwei Tagen bestätigte Phase. Pro Strategie braucht es mindestens zehn Abschlüsse dieser Phase, davon jeweils drei in beiden Hälften der letzten 42 Tage.")
                    Text("Der Nettodurchschnitt muss über 42 und über die letzten 21 Tage positiv bleiben, auch bei doppelten Gebühren. Andernfalls bleibt der Anteil in Reserve.")
                    Text("Pro Strategie gilt eine Kapitalgrenze von 500 USDT ohne Hebel, auch bei doppelten Gebühren. Das Planrisiko beträgt höchstens 50 % des Gesamtbudgets (2,50 USDT).")
                    Text("Fällt der jüngste Durchschnitt unter die Hälfte eines positiven früheren Werts oder besteht gemeinsames Risiko, sinkt die Obergrenze auf 25 %. Die BTC-Ausstiegsregel wird separat verglichen.")
                }.padding(.top,6)
            }
        }
    }

    var body: some View {
        VStack(alignment:.leading,spacing:10) {
            Label("Simuliertes Risikobudget",systemImage:"chart.pie.fill").font(.headline).foregroundStyle(mint)
            Text("42 Tage unabhängig vom Zeitfilter · keine Botänderung").font(.caption).foregroundStyle(.secondary)
            if let r = report, let p = r.portfolio, r.portfolioCurrent(at:now) {
                weights(p,r)
            } else {
                Label(unavailable,systemImage:"clock").foregroundStyle(.orange)
            }
        }.font(.footnote).frame(maxWidth:.infinity,alignment:.leading).accentPanel()
    }
}

struct ExitMonitorCard: View {
    let report: ServerExitMonitor?
    let now: Date

    private func reason(_ value: ServerExitMonitor.Reason) -> String {
        switch value {
        case .history: return "Noch keine 42 vollständigen Tage"
        case .coverage: return "Daten oder Paarabschlüsse fehlen in mindestens einem Wochenblock"
        case .weekly: return "Kein durchgehender Vorteil in allen sechs Blöcken"
        case .cost: return "Ergebnis unter Gebührenstress nicht stabil"
        case .drawdown: return "Größerer Rückgang beim Teilausstieg"
        case .phase: return "Vorteil in der aktuellen Marktphase nicht ausreichend belegt"
        case .qualified: return "Vergleichsbedingungen einschließlich Marktphase erfüllt"
        case .stale: return "Eingangsdaten veraltet"
        case .invalid: return "Eingangsdaten nicht bestätigt"
        }
    }

    private func unavailable(_ status: ServerExitMonitor.DecisionStatus) -> String {
        switch status {
        case .expired: return "Die Entscheidung ist abgelaufen. Der Bericht zeigt den letzten Stand."
        case .staleData: return "Die BTC-Daten sind mindestens drei Stunden alt."
        case .paused: return "Die Simulation pausiert."
        case .unknownPhase: return "Die Marktphase ist noch offen."
        case .incomplete: return "Gewichtung oder Risikodaten fehlen."
        case .invalid: return "Die Zeitangaben sind ungültig."
        case .valid: return "Die Gewichtung fehlt."
        }
    }

    @ViewBuilder private func progress(_ a: ServerExitMonitor.Adaptive, phase current: ServerExitMonitor.Phase) -> some View {
        VStack(alignment:.leading,spacing:6) {
            Text("Vergleichspaare · " + monitorPhase(current)).font(.subheadline.bold())
            ProgressView(value:a.phaseProgress).tint(mint)
                .accessibilityLabel("Mindestzahl an Paaren in dieser Marktphase")
                .accessibilityValue("\(a.entries) von mindestens 10")
            if a.remainingPairs > 0 {
                Text("\(a.entries) von 10 · noch \(a.remainingPairs) bis zur Mindestzahl")
            } else {
                Text("\(a.entries) Paare · Mindestzahl erreicht")
            }
            if let prior = a.previous {
                if a.state == .changed {
                    Label("Phasenwechsel von " + monitorPhase(prior) + " zu " + monitorPhase(current),systemImage:"arrow.triangle.swap")
                        .foregroundStyle(.orange)
                } else {
                    Text("Gleiche Phase an zwei aufeinanderfolgenden Barometertagen.")
                }
            } else {
                Text("Für den Vergleich fehlt der vorherige Barometertag.").foregroundStyle(.secondary)
            }
            if let b = a.base, let t = a.trial {
                Text("Netto · Basis " + strategyPercent(b) + " · Teilausstieg " + strategyPercent(t))
                if a.phaseAdvantage == false {
                    Text("Für den Mix muss der Teilausstieg netto über null und vor der Basis liegen.").foregroundStyle(.secondary)
                }
            }
            if let score = a.winScore {
                Text("Geglättete Trefferquote der Basis " + strategyPercent(score*100,signed:false))
            }
        }
    }

    @ViewBuilder private func mix(_ r: ServerExitMonitor) -> some View {
        let status = r.decisionStatus(at:now)
        Divider()
        Label("Simulierter Mix · 42 Tage",systemImage:"chart.pie").font(.headline)
        if status == .valid, let a = r.adaptive, let weight = a.weight {
            Text("Basis \(100-weight) % · Teilausstieg \(weight) %").font(.subheadline.bold())
            Text("Anzeige längstens bis " + monitorDeadline(r.decisionUntil) + " Wien. Ein neuer Bericht ersetzt diese Werte.")
                .font(.caption).foregroundStyle(.secondary)
            if r.choice == .partial && weight == 0 {
                Text("Die Regel wählt den Teilausstieg. Der Mix bleibt bis zur zusätzlichen Prüfung vollständig bei der Basis.")
            }
            progress(a,phase:r.phase)
            if let m = a.mixed, let ref = a.reference {
                Text("Alle Phasen · \(a.settled) Paare").bold()
                Text("Mix " + strategyPercent(m) + " · Basis " + strategyPercent(ref))
                Text("Mix bei doppelten Gebühren " + strategyPercent(a.stress))
                Text("Max. Drawdown des Mix " + strategyPercent(a.drawdown,signed:false))
            } else {
                Text("Noch kein Abschluss mit vorab erfasstem Gewicht.").foregroundStyle(.secondary)
            }
            DisclosureGroup("Wann sind 25 % Teilausstieg möglich?") {
                VStack(alignment:.leading,spacing:6) {
                    Text("Der Mix benötigt die bestandene Sechs-Wochen-Prüfung, eine stabile Phase und mindestens zehn Paare dieser Phase. Der Teilausstieg muss netto positiv sein und die Basis auch bei doppelten Gebühren schlagen. Nur der Server legt das Gewicht fest.")
                    Text("Gezählt werden Abschlüsse der letzten 42 Tage mit vorab erfasstem Gewicht. Die Zahl kann bei einem Phasenwechsel oder mit der Zeit sinken. Je Paar gelten das damals erfasste Gewicht und 5 USDT Planrisiko.")
                    Text("Die Trefferquote der Basis berücksichtigt zwei angenommene Gewinne und zwei Verluste als Startwert. Sie beschreibt die Vergangenheit.")
                }.padding(.top,5)
            }
        } else {
            Label("Keine aktuelle Gewichtung",systemImage:"clock").foregroundStyle(.orange)
            Text(unavailable(status)).foregroundStyle(.secondary)
        }
    }

    @ViewBuilder private func results(_ r: ServerExitMonitor) -> some View {
        if let since = r.since {
            Text("Vergleich seit " + dateText(Date(timeIntervalSince1970:since/1000)) + " Wien")
        }
        if r.choice != .paused {
            Text("\(r.pairs) abgeschlossene Paare · \(r.switched) mit Teilausstieg als Regel")
            if r.missed > 0 {
                Text("\(r.missed) Paare ohne gültige Vorabwahl ausgelassen.").foregroundStyle(.orange)
            }
            if let net = r.net, let control = r.control {
                VStack(alignment:.leading,spacing:4) {
                    Text("Netto · Basis " + strategyPercent(control) + " · Simulation " + strategyPercent(net))
                    Text("Differenz " + strategyPercent(net-control,unit:"Prozentpunkte")).bold()
                    Text("Max. Drawdown · Basis " + strategyPercent(r.controlDD,signed:false) + " · Simulation " + strategyPercent(r.dd,signed:false))
                    Text("Doppelte Gebühren · Basis " + strategyPercent(r.controlStress) + " · Simulation " + strategyPercent(r.stress))
                }.monospacedDigit()
                if r.switched == 0 { Text("Bisher kein Wechsel geprüft.").foregroundStyle(.secondary) }
            } else {
                Text("Noch kein auswertbares Paar nach der ersten Auswahl.").foregroundStyle(.secondary)
            }
        }
    }

    @ViewBuilder private func comparison(_ m: ServerExitMonitor.Metrics?) -> some View {
        Divider()
        Text("BTC und WLD · letzte 14 volle UTC-Tage").font(.subheadline.bold())
        if let m, m.quality == .ok, let losses = m.commonLossDays, let overlap = m.simultaneousPairs {
            Text("Gemeinsame Verlusttage · \(losses)")
            Text("Gesicherte zeitliche Überschneidungen · \(overlap)")
            Text("Nur abgeschlossene Trades, ohne unsichere Überschneidungen in der Ausstiegskerze. Offene Positionen können die Zahl erhöhen.").foregroundStyle(.secondary)
            switch m.budget {
            case .sharedCap: Text("Gemeinsames Risiko · Paperkonten unverändert").foregroundStyle(.orange)
            case .hold: Text("Keine Budgetänderung vorgeschlagen.")
            case .unavailable: Text("Budgetbewertung offen.")
            }
        } else {
            Text("Gemeinsames Risiko nicht vollständig prüfbar.").foregroundStyle(.secondary)
        }
        if let m, m.backtest == .matched, let gap = m.gapPP {
            Text("WLD · Paper minus Backtest " + strategyPercent(gap,unit:"Prozentpunkte"))
        } else {
            Text("WLD · Keine passende Backtest-Referenz bestätigt.").foregroundStyle(.secondary)
        }
    }

    var body: some View {
        VStack(alignment:.leading,spacing:10) {
            Label("BTC Short · Ausstiegsvergleich",systemImage:"arrow.triangle.branch").font(.headline).foregroundStyle(mint)
            Text("Serverdaten unabhängig vom Zeitfilter · keine Botänderung").font(.caption).foregroundStyle(.secondary)
            if let r = report, Gate.monitoring(r.date,now:now) {
                Text("Serverbericht " + dateText(r.date) + " Wien").foregroundStyle(.secondary)
                if r.current(at:now) {
                    switch r.choice {
                    case .basis: Text("Letzte Regelwahl · Basis").font(.title3.bold())
                    case .partial: Text("Letzte Regelwahl · Teilausstieg").font(.title3.bold())
                    case .paused: Label("Auswertung pausiert",systemImage:"pause.circle").foregroundStyle(.orange)
                    }
                    Text(monitorPhase(r.phase) + " · " + reason(r.reason))
                    if r.through > 0 {
                        Text("BTC-Daten bis " + dateText(Date(timeIntervalSince1970:r.through/1000)) + " Wien").foregroundStyle(.secondary)
                    }
                    results(r)
                    mix(r)
                    comparison(r.metrics)
                } else {
                    Label("Bericht mindestens drei Stunden alt. Keine aktuelle Bewertung.",systemImage:"clock").foregroundStyle(.orange)
                }
            } else {
                Label("Kein bestätigter Serverbericht verfügbar.",systemImage:"exclamationmark.triangle").foregroundStyle(.orange)
            }
            DisclosureGroup("Wann wechselt die Ausstiegsregel?") {
                VStack(alignment:.leading,spacing:8) {
                    Text("Der Server prüft stündlich, auch bei geschlossener App. Eine Wahl gilt höchstens zwei Stunden und nur für spätere Einstiege. Fehlende Entscheidungen werden nicht nachgetragen.")
                    Text("In sechs vollständigen 7-Tage-Blöcken muss der Teilausstieg jeweils netto besser sein, insgesamt positiv bleiben und darf keinen höheren Drawdown haben. Sein Vorsprung muss auch ohne jedes einzelne Paar bestehen. Alle Bedingungen gelten auch bei doppelten Gebühren.")
                    Text("Für die aktuelle Marktphase braucht es zusätzlich mindestens drei zuvor erfasste Paare und einen Nettovorteil mit normalen und doppelten Gebühren.")
                    Text("Unabhängig vom Zeitfilter oben. Je 1.000 USDT, 5 USDT geplantes Anfangsrisiko, Drawdown an Paarenden. Die App zeigt nur den Serverbericht. Keine Orders und keine Änderungen am Risikobudget.")
                }.padding(.top,6)
            }
        }.font(.footnote).frame(maxWidth:.infinity,alignment:.leading).panel()
    }
}

struct OverallRanks: View {
    let board: StrategyBoard
    let exits: ShortExitStudy?

    private func value(_ label: String, _ amount: Double, signed: Bool = true, precise: Bool = false) -> some View {
        VStack(alignment:.leading,spacing:3) {
            Text(label).font(.caption).foregroundStyle(.secondary)
            Text(precise ? amount.formatted(.number.locale(Locale(identifier:"de_AT")).precision(.fractionLength(4))) + " %" : strategyPercent(amount,signed:signed))
                .font(.subheadline.bold()).monospacedDigit()
        }.accessibilityElement(children:.combine)
    }

    private func card(_ row: StrategyRanking.Row, ranked: Bool) -> some View {
        let p = row.profile
        return VStack(alignment:.leading,spacing:10) {
            Text(ranked ? "Rang \(row.tier)" : "Einzelwert · kein Rang").font(.caption.bold()).foregroundStyle(mint)
            Text(p.name).font(.headline)
            Text(p.detail + " · \(p.count) Abschlüsse").font(.caption).foregroundStyle(.secondary)
            Text("Netto " + strategyPercent(p.net)).font(.title2.bold()).foregroundStyle(tone(p.net))
            LazyVGrid(columns:[GridItem(.adaptive(minimum:135),spacing:12,alignment:.leading)],alignment:.leading,spacing:12) {
                value("Max. Drawdown",p.drawdown,signed:false)
                value("Gebühren",p.fees,signed:false,precise:true)
                value("Netto bei 2× Gebühren",p.stress)
                value("Ohne besten Gewinn",p.trimmed)
            }
            DisclosureGroup("M5 · Profitabilität prüfen") {
                VStack(alignment:.leading,spacing:6) {
                    Text(p.count < 30 ? "Noch \(30 - p.count) Abschlüsse bis zur ersten Prüfung" : "Mindestens 30 Abschlüsse")
                    Text(p.net > 0 ? "Netto positiv" : "Netto nicht positiv")
                    Text(p.drawdown < 10 ? "Drawdown unter 10 %" : "Drawdown ab 10 %")
                    Text("Separat prüfen: Profitfaktor über 1,3, positives Netto ohne die drei größten Gewinne und bei doppelten Ausführungskosten. Benchmark, unabhängiger Zeitraum und Gegenprüfung erforderlich.")
                        .foregroundStyle(.secondary)
                }.font(.footnote).frame(maxWidth:.infinity,alignment:.leading)
            }
            if let evidence = p.evidence {
                Divider()
                EvidencePanel(data:evidence,paired:false)
            } else {
                Text("Belastbarkeit nicht auswertbar").font(.footnote)
            }
            if let other = row.superior {
                Text(other + " ist in keiner Kennzahl schlechter und in mindestens einer besser.").font(.footnote)
            }
            if p.net <= 1e-8 {
                Label("Kein positiver Nettoertrag",systemImage:"exclamationmark.triangle").foregroundStyle(.orange).font(.footnote)
            } else if p.stress <= 1e-8 || p.trimmed <= 1e-8 {
                Text("Der Gewinn entfällt bei doppelten Gebühren oder ohne den besten Abschluss.").foregroundStyle(.orange).font(.footnote)
            }
        }.frame(maxWidth:.infinity,alignment:.leading).panel()
    }

    @ViewBuilder private func group(_ title: String, _ note: String, _ ranking: StrategyRanking) -> some View {
        VStack(alignment:.leading,spacing:6) {
            Text(title).font(.headline)
            Text(note).font(.footnote).foregroundStyle(.secondary)
            if let changed = ranking.differentPairs, let count = ranking.rows.first?.profile.count {
                Text("Unterschiedliches Netto bei \(changed) von \(count) Paaren").font(.footnote.bold())
                if changed == 1 {
                    Label("Ein Paar erklärt den gesamten Nettounterschied.",systemImage:"exclamationmark.triangle")
                        .foregroundStyle(.orange).font(.footnote)
                }
            }
            if let paired = ranking.pairedEvidence {
                EvidencePanel(data:paired,paired:true)
            }
            if ranking.rows.isEmpty {
                Text("Keine vergleichbaren Ergebnisse.").font(.footnote)
            } else if ranking.rows.filter({ $0.tier == 1 }).count > 1 {
                Text("Geteilter erster Rang · kein eindeutiger Vorsprung").font(.footnote.bold())
            }
        }.frame(maxWidth:.infinity,alignment:.leading)
        ForEach(ranking.rows) { row in
            card(row,ranked:ranking.rows.count > 1)
        }
        if !ranking.pending.isEmpty {
            DisclosureGroup("Ohne Wertung · \(ranking.pending.count)") {
                ForEach(ranking.pending.indices,id:\.self) { i in
                    Text(ranking.pending[i]).font(.footnote).frame(maxWidth:.infinity,alignment:.leading).padding(.vertical,4)
                }
            }.panel()
        }
    }

    var body: some View {
        let accounts = StrategyRanking(board:board)
        let paired = exits.map { StrategyRanking.exits($0,start:board.start,end:board.end) }
        DisclosureGroup("Wie entstehen die Ränge?") {
            VStack(alignment:.leading,spacing:8) {
                Text("Je Gruppe zählen höhere Nettorenditen, auch bei doppelten Gebühren und ohne den jeweils besten Gewinn. Niedrigere Gebühren und kleinere Drawdowns sind besser.")
                Text("Eine Strategie fällt nur zurück, wenn eine andere in mindestens einem Punkt besser und in keinem schlechter ist. Alle übrigen teilen sich Rang 1. Für die nächsten Ränge wiederholen wir den Vergleich ohne die bereits platzierten Strategien. Die Berechnung nutzt mehr Nachkommastellen als die Anzeige.")
                Text("Mindestens zwei Abschlüsse und vollständige Kosten sind erforderlich. Der Drawdown misst nur abgeschlossene Geschäfte. Ein hoher Rang kann auch bei Verlusten entstehen.")
            }.font(.footnote).padding(.top,6)
        }.panel()
        group("Paperkonten · \(accounts.rows.count) von \(board.entries.count + board.excluded.count)",
              "Bezogen auf das jeweilige Kapital zu Beginn des Zeitraums. Die Konten können unterschiedliche Risiken tragen.",accounts)
        if let paired {
            group("BTC Short · gleiches Anfangsrisiko",
                  "Je 1.000 USDT Startkapital und 5 USDT geplantes Risiko je Paar. Für die Zuordnung zählt der spätere der beiden Ausstiege.",paired)
        } else {
            Text("BTC-Paarvergleich nicht verfügbar.").font(.footnote).foregroundStyle(.secondary)
        }
    }
}

private struct StrategyRanks: View {
    let monitor: ServerExitMonitor?
    let rows: [PaperSnapshot]
    let missing: [String]
    let now: Date
    let exits: ShortExitStudy?
    private enum Mode { case overall, metrics, phase }
    @State private var mode = Mode.overall
    @State private var days = 14
    @State private var metric = StrategyBoard.Metric.net
    @State private var filter: StrategyDiagnosis?
    var body: some View {
        let stamps = PhaseStamp.archive + PhaseStamp.cached()
        let board = StrategyBoard(rows:rows,missing:missing,now:now,days:days,metric:mode == .metrics ? metric : .net,stamps:stamps)
        VStack(alignment:.leading,spacing:12) {
            Label("Paperstrategien",systemImage:"chart.bar.xaxis")
                .font(.caption.bold()).foregroundStyle(mint)
            if mode == .overall {
                Text("Gesamtwertung").font(.title2.bold())
            } else {
                Text("\(board.entries.count) von \(rows.count) im Vergleich").font(.title2.bold())
            }
            Picker("Auswertung",selection:$mode) {
                Text("Gesamt").tag(Mode.overall)
                Text("Kennzahlen").tag(Mode.metrics)
                Text("Long / Short").tag(Mode.phase)
            }.pickerStyle(.segmented).accessibilityIdentifier("strategy.mode")
            Picker("Abgeschlossene Tage",selection:$days) {
                ForEach([7,14,28,84],id:\.self) { Text("\($0) T").tag($0) }
            }.pickerStyle(.segmented)
             .onChange(of:days) { _, value in
                 filter = nil
                 if value < 42 && metric == .weekly { metric = .net }
             }
            Text(board.start.formatted(.iso8601.year().month().day()) + " – " +
                 board.end.addingTimeInterval(-1).formatted(.iso8601.year().month().day()) + " UTC")
                .font(.caption).foregroundStyle(.secondary)
            if mode == .metrics {
                Picker("Sortieren nach",selection:$metric) {
                    ForEach(StrategyBoard.Metric.allCases,id:\.self) { Text($0.rawValue).tag($0) }
                }.pickerStyle(.menu).labelsHidden()
                 .onChange(of:metric) { _, value in
                     filter = nil
                     if value == .weekly { days = 84 }
                 }
                if metric == .weekly {
                    Text("84 Tage · mindestens sechs aktive Wochen. Kürzere Zeiträume wechseln zur Nettorendite.")
                        .font(.caption).foregroundStyle(.secondary)
                }
                Text(metric.ascending ? "Kleinster Wert zuerst" : "Größter Wert zuerst").font(.caption)
            }
            if !missing.isEmpty { Text("Abruf fehlgeschlagen · " + missing.joined(separator:", ")).foregroundStyle(.orange) }
        }.frame(maxWidth:.infinity,alignment:.leading).accentPanel()
        if mode == .overall {
            if let monitor {
                // Each evaluation can expire before the next minute tick.
                let times = [now,monitor.portfolioUntil,monitor.decisionUntil,monitor.reportUntil]
                TimelineView(.explicit(Set(times).sorted())) { tick in
                    let instant = max(now,tick.date)
                    VStack(alignment:.leading,spacing:14) {
                        PortfolioCard(report:monitor,now:instant)
                        ExitMonitorCard(report:monitor,now:instant)
                    }
                }
            } else {
                PortfolioCard(report:nil,now:now)
                ExitMonitorCard(report:nil,now:now)
            }
            OverallRanks(board:board,exits:exits)
        } else {
            if board.entries.isEmpty {
                Label("Keine vergleichbaren Journale. Prüfe den Zeitraum oder die gewählte Kennzahl.",systemImage:"calendar.badge.exclamationmark").panel()
            }
            if !board.entries.isEmpty { JournalPanel(board:board) }
            if mode == .phase {
                PhasePanel(entries:board.entries)
            } else {
                if !board.entries.isEmpty {
                    StrategyOverview(board:board,filter:$filter)
                    if let filter, !board.entries.contains(where:{ $0.diagnosis == filter }) {
                        Text("Keine Treffer mehr. Mit „Alle“ den Filter aufheben.").panel()
                    }
                }
                ForEach(Array(board.entries.enumerated()),id:\.element.id) { index,item in
                    if filter == nil || filter == item.diagnosis {
                        RankCard(item:item,place:index+1,metric:metric)
                    }
                }
            }
            if !board.excluded.isEmpty {
                DisclosureGroup("Ausgeschlossen · \(board.excluded.count)") {
                    ForEach(board.excluded.indices,id:\.self) { i in
                        Text(board.excluded[i]).font(.footnote).frame(maxWidth:.infinity,alignment:.leading).padding(.vertical,4)
                    }
                }.panel()
            }
            if mode == .metrics {
                DisclosureGroup("So wird verglichen") {
                    Text("Der Strategiecheck gilt für die aktuell sortierbaren Konten. Ungeklärte Kosten haben Vorrang. Danach prüfen wir Netto, doppelte Gebühren, den besten Trade und getrennt bis zu fünf Gewinntrades und Gewinnwochen. Für ein positives Gesamturteil braucht es mindestens sechs aktive Wochen. Der Vergleich prüft weder gleiche Risiken noch künftige Gewinne.").padding(.top,6)
                    Text("Realisierte Abschlüsse nach Ausstiegskerze in vollen UTC-Tagen. Eine Buchung kann erst später eingetroffen sein. Netto und Gebühren beziehen sich auf das Kapital zu Beginn des Fensters. Der maximale Rückgang misst den Verlust vom bisherigen Hoch nach zeitgleichen Abschlüssen. Offene Positionen fehlen. Die Linie zeigt die Nettorendite je Abschlusszeitpunkt, ohne gleichmäßigen Zeitabstand.").padding(.vertical,6)
                    Text("Bei doppelten Gebühren werden nur die Gebühren der verbleibenden Abschlüsse ein zweites Mal abgezogen. Funding und Slippage bleiben gleich. Ab sechs Abschlüssen oder sechs aktiven 7-Tage-Blöcken entfallen jeweils bis zu fünf positive Ergebnisse, absteigend nach ursprünglichem Netto. Die Blöcke beginnen am ersten Fenstertag. Positionsgrößen und Startkapital bleiben gleich. Konten können sich überschneiden und unterschiedlich viel Risiko tragen. Gleiche Werte werden nach Kennung sortiert.").padding(.bottom,6)
                }.font(.footnote).panel()
            }
        }
    }
}

struct RankCard: View {
    let item: StrategyBoard.Entry
    let place: Int
    let metric: StrategyBoard.Metric
    @Environment(\.dynamicTypeSize) private var size
    var body: some View {
        let layout = size.isAccessibilitySize ? AnyLayout(VStackLayout(alignment:.leading)) : AnyLayout(HStackLayout())
        VStack(alignment:.leading,spacing:12) {
            HStack(alignment:.top) {
                Text("#\(place)").font(.headline.monospacedDigit()).foregroundStyle(mint)
                    .padding(7).background(mint.opacity(0.11),in:RoundedRectangle(cornerRadius:10))
                VStack(alignment:.leading,spacing:4) {
                    Text(item.name).font(.headline)
                    Text(item.source + " · \(item.count) Abschlüsse").font(.caption).foregroundStyle(.secondary)
                }
            }
            VStack(alignment:.leading,spacing:5) {
                Label(item.diagnosis.rawValue,systemImage:item.diagnosis.symbol)
                    .font(.subheadline.bold()).foregroundStyle(item.diagnosis.tint)
                Text(item.diagnosisReason).font(.footnote)
                if item.diagnosis == .shortHistory {
                    Text("Aktive Wochen · " + String(item.resilience.activeBlocks) + " von 6")
                        .foregroundStyle(.secondary).font(.caption)
                }
            }.accessibilityElement(children:.combine)
            layout {
                VStack(alignment:.leading,spacing:3) {
                    Text(metric.rawValue).font(.caption).foregroundStyle(.secondary)
                    Text(strategyPercent(item.value(metric),signed:!metric.ascending))
                        .font(.system(.title2,design:.rounded,weight:.bold))
                        .foregroundStyle(metric.ascending ? Color.primary : tone(item.value(metric)))
                }.layoutPriority(1)
                VStack(alignment:.leading,spacing:2) {
                    Text("Nettoverlauf").font(.caption2).foregroundStyle(.secondary)
                    Chart {
                        RuleMark(y:.value("Null",0)).foregroundStyle(Color.secondary.opacity(0.4))
                        ForEach(item.curve.indices,id:\.self) { i in
                            LineMark(x:.value("Zeitpunkt",i),y:.value("Netto",item.curve[i]))
                                .foregroundStyle(tone(item.net)).lineStyle(StrokeStyle(lineWidth:2,lineJoin:.round))
                        }
                    }.chartXAxis(.hidden).chartYAxis(.hidden).frame(height:42)
                        .accessibilityLabel("Nettoverlauf in Prozent")
                }
            }
            Divider()
            LazyVGrid(columns:[GridItem(.adaptive(minimum:size.isAccessibilitySize ? 190 : 110),spacing:10)],alignment:.leading,spacing:12) {
                ForEach(StrategyBoard.Metric.allCases.filter { $0 != metric && $0 != .combined && $0 != .weekly },id:\.self) { key in
                    VStack(alignment:.leading,spacing:3) {
                        Text(key.rawValue).font(.caption).foregroundStyle(.secondary)
                        Text(strategyPercent(item.value(key),signed:!key.ascending)).font(.subheadline.bold())
                    }.accessibilityElement(children:.combine)
                }
            }
            if let timely = item.resilience.timely, timely.removed > 0 {
                Label("Ohne nachgeholte Buchungen " + strategyPercent(timely.net),systemImage:"clock.arrow.circlepath")
                    .font(.footnote.bold()).foregroundStyle(item.net * timely.net < 0 ? Color.orange : Color.primary)
            }
            if item.uncertainBase {
                Label("Startkapital enthält ungeprüfte Kosten",systemImage:"info.circle")
                    .font(.caption).foregroundStyle(.orange)
            }
            StrategyDetail(item:item)
            if item.uncertain || item.fees == nil {
                Label("Vorläufig · Kostenangaben unvollständig",systemImage:"exclamationmark.triangle")
                    .font(.caption).foregroundStyle(.orange)
            }
        }.monospacedDigit().frame(maxWidth:.infinity,alignment:.leading).panel()
    }
}

private struct PaperDesk: View {
    @EnvironmentObject var s: Session
    @State var tab: Int
    @State private var exits = false
    @State private var search = ""
    var body: some View {
        TimelineView(.periodic(from:.now,by:60)) { tick in
            if !s.valid || s.depotOnly || Gate.depotOnly(at:tick.date) {
                Text("Berichte gesperrt")
            } else if s.hidden {
                Label("Sichtschutz aktiv",systemImage:"eye.slash")
            } else {
                desk(now:tick.date)
            }
        }.navigationTitle("Paper-Cockpit").navigationBarTitleDisplayMode(.inline)
    }
    private func desk(now: Date) -> some View {
        let failures = s.missing.filter { !["research","barometer","watch","exitMonitor","BTC","ETH","SOL","XRP"].contains($0) }
        let rows = PaperSnapshot.collect(s.reports,missing:failures,now:now)
        let selected = rows.filter { item in
            (tab != 1 || item.today != nil) &&
            (tab != 6 || (item.account.open ?? 0) > 0) &&
            (tab != 2 || !item.flags.isEmpty) &&
            (search.isEmpty || item.account.name.localizedCaseInsensitiveContains(search)
             || item.source.localizedCaseInsensitiveContains(search))
        }
        return ScrollView {
            LazyVStack(alignment:.leading,spacing:14) {
                Picker("Auswertung",selection:$tab) {
                    Text("Konten").tag(0)
                    Text("Rangliste").tag(7)
                    Text("Heute").tag(1)
                    Text("Prüfen").tag(2)
                    Text("Tiefe").tag(3)
                    Text("Budget").tag(4)
                    Text("Marktphase").tag(5)
                    Text("Mit Position").tag(6)
                }.pickerStyle(.menu).accessibilityIdentifier("paper.section")
                if tab == 4 || tab == 2 {
                    OverlapPanel(report:PaperOverlap.assess(rows,failed:failures.contains("wld-breakout-forward"),now:now))
                }
                if tab == 7 {
                    Picker("Strategieansicht",selection:$exits) {
                        Text("Rangliste").tag(false)
                        Text("BTC-Vergleich").tag(true)
                    }.pickerStyle(.segmented).accessibilityIdentifier("strategy.view")
                    if exits {
                        if failures.contains("compound") {
                            Label("BTC-Bericht konnte nicht aktualisiert werden.",systemImage:"arrow.clockwise").panel()
                        } else if let report = s.reports["compound"], Gate.monitoring(report.date,now:now),
                                  let study = report.shortExits {
                            if now.timeIntervalSince1970 - study.through/1000 >= 86400 {
                                Label("BTC-Daten mindestens 24 Stunden alt",systemImage:"clock").foregroundStyle(.orange)
                            }
                            ExitComparisonCard(study:study)
                        } else {
                            Label("Kein prüfbarer BTC-Ausstiegsvergleich vorhanden.",systemImage:"doc.text.magnifyingglass").panel()
                        }
                        if !failures.contains("btc-direction-forward"), let entries = s.reports["btc-direction-forward"],
                           Gate.monitoring(entries.date,now:now), now.timeIntervalSince(entries.date) < 86400 {
                            EntryFilterPanel(report:entries)
                        } else {
                            Label("Kein aktueller Bericht zu den BTC-Einstiegsfiltern.",systemImage:"clock").panel()
                        }
                    } else {
                        StrategyRanks(monitor:s.missing.contains("exitMonitor") ? nil : s.reports["exitMonitor"]?.exitMonitor,
                                      rows:rows,missing:failures,now:now,exits:s.reports["compound"].flatMap { report in
                            guard !failures.contains("compound"), Gate.monitoring(report.date,now:now),
                                  now.timeIntervalSince(report.date) < 86400 else { return nil }
                            return report.shortExits
                        })
                    }
                } else if tab == 4 {
                    BudgetPanel(rows:rows,automatic:PaperOverlap.assess(rows,failed:failures.contains("wld-breakout-forward"),now:now)?.groupByID ?? [:])
                } else if tab == 5 {
                    if let review = MarketReview(report:s.reports["barometer"],failed:s.missing.contains("barometer"),
                                                 rows:rows,now:now) {
                        PhaseReviewPanel(review:review,exposure:PhaseExposure(PaperOverlap.assess(rows,failed:failures.contains("wld-breakout-forward"),now:now),phase:review.regime))
                    }
                } else if tab == 3 {
                    depth(now)
                } else {
                    VStack(alignment:.leading,spacing:6) {
                        Text("\(selected.count) von \(rows.count) Berichtszeilen").font(.title2.bold())
                        Text("Gesamt · Ergebnis \(rows.filter { $0.account.net != nil }.count) · Kostenangaben \(rows.filter { $0.hasCost }.count) · Journal heute \(rows.filter { $0.today != nil }.count)")
                        Text("Paper, Server und Vorwärtstests können sich überschneiden. Keine Kontosumme. Kostenangaben können unvollständig sein.").font(.footnote).foregroundStyle(.secondary)
                        if !failures.isEmpty { Text("Abruf prüfen · " + failures.joined(separator:", ")).foregroundStyle(.orange) }
                    }.panel()
                    if tab == 0 {
                        Button { tab = 7 } label: { RankLaunch() }.buttonStyle(.plain)
                        Button("Gemeinsames Risikobudget") { tab = 4 }.buttonStyle(.bordered)
                        DisclosureGroup("Verlustgruppe · ECO153") {
                            Text("22.12.2026 · 13 überlappende Paperbuchungen. ENA −207,26 · ICP −177,06 · ETC −132,78 USDT. Zusammen −517,10 USDT netto inklusive 17,85 Gebühren und 0,37 Fundingaufwand. Keine Aussage zur Ursache.").font(.footnote)
                        }
                    }
                    if tab == 6 { Text("Nur Einträge mit gemeldeter offener Position.").font(.footnote) }
                    if tab == 1 { Text("Ab 00 Uhr Wien bis zum jeweiligen Journalstand. Nur realisierte Ergebnisse.").font(.footnote) }
                    TextField("Konto oder Quelle suchen",text:$search).textFieldStyle(.roundedBorder)
                    if selected.isEmpty { Text("Keine passenden Berichtszeilen.") }
                    ForEach(selected) { row in card(row) }
                }
            }.padding()
        }.refreshable { await s.refresh(force:true) }
    }
    private func card(_ row: PaperSnapshot) -> some View {
        let a = row.account
        return VStack(alignment:.leading,spacing:7) {
            Text(a.name).font(.headline)
            Text(a.group + " · " + row.source + " · " + dateText(a.date) + " Wien").font(.caption).foregroundStyle(.secondary)
            if tab != 1 {
                LabeledContent("Gemeldetes Ergebnis",value:number(a.net,a.unit,signed:true))
                LabeledContent("Kontowert",value:number(a.equity,a.unit))
                if let initial = a.initial { LabeledContent("Startkapital",value:number(initial,a.unit)) }
                if let dd = a.maxDD { LabeledContent("Max. Drawdown",value:number(dd,"%")) }
                if let cost = a.reportedCost { LabeledContent("Gemeldete Kosten",value:number(cost,a.unit)) }
                if let pct = a.costPct { LabeledContent("Gemeldete Kosten",value:number(pct,"%")) }
                if let note = a.note, !note.isEmpty { Text(note).font(.footnote).foregroundStyle(.secondary) }
            }
            if let ledger = (tab == 1 ? row.today : row.journal) {
                Divider()
                Text("Abschlüsse bis " + dateText(ledger.end) + " Wien").font(.caption)
                LabeledContent("Realisiert · \(ledger.trades.count) Trades",value:number(ledger.net,a.unit,signed:true))
                if !ledger.trades.isEmpty {
                    LabeledContent("Gebühren",value:number(ledger.sum(\.fee),a.unit))
                    LabeledContent("Funding",value:number(ledger.sum(\.funding),a.unit,signed:true))
                    LabeledContent("Slippage",value:number(ledger.sum(\.slip),a.unit))
                }
            } else if tab == 1 { Text("Kein auswertbares Journal für heute.").foregroundStyle(.secondary) }
            if tab == 0 { EconomicsPanel(row:row) }
            if !row.flags.isEmpty { Text(row.flags.joined(separator:" · ")).font(.footnote.bold()).foregroundStyle(.orange) }
        }.monospacedDigit().frame(maxWidth:.infinity,alignment:.leading).panel()
    }
    @ViewBuilder private func depth(_ now: Date) -> some View {
        Text("ALGO · OKX").font(.title2.bold())
        Text("ECO200 · 28.12.2026 · Modell für 1.000 USDT bei 7 Basispunkten je Seite. Neun Messungen an fünf Startzeiten. Keine bestätigten Ausführungen.")
        ForEach(DepthReference.rows(at:now)) { r in
            VStack(alignment:.leading,spacing:8) {
                Text("ALGO \(r.id) · \(r.covered)/\(r.expected) verfügbar").font(.headline)
                LabeledContent("Briefstufen · Median",value:"\(r.median) (\(r.low)–\(r.high))")
                LabeledContent("Sofort hin und zurück",value:number(r.immediate,"USDT"))
                LabeledContent("Doppelte Gebühr",value:number(r.doubledFee,"USDT"))
                Text("Mediane am selben Buch, ohne Haltedauer").font(.caption).foregroundStyle(.secondary)
                Divider()
                Text("Getrennte Ein- und Ausstiege · je Paar").bold()
                LabeledContent("Ø Gebühren",value:number(r.fees / Double(r.covered),"USDT"))
                LabeledContent("Ø Spread",value:number(r.spread / Double(r.covered),"USDT"))
                LabeledContent("Ø Tiefenkosten",value:number(r.depth / Double(r.covered),"USDT"))
                LabeledContent("Ø Funding",value:number(r.funding / Double(r.covered),"USDT"))
                LabeledContent("Ø inklusive Funding",value:number(r.pairedMean,"USDT")).bold()
            }.monospacedDigit().panel()
        }
        Text("Beide Rechnungen getrennt betrachten. Keine Live-Tiefe. Signalempfang, Teilausführungen und Marktreaktion bleiben offen.").font(.footnote)
    }
}

struct BudgetPanel: View {
    let rows: [PaperSnapshot]
    let automatic: [String:String]
    @State private var groups: [String:String] = [:]
    @State private var cap = 50
    @State private var capital = "10000"
    @State private var limit = ""
    @State private var shock = 5
    @State private var scenario = SharedBudget.Scenario.peak
    @State private var entries: [String:String] = [:]
    private var eligible: [PaperSnapshot] { rows.filter { $0.account.unit == "USDT" } }

    var body: some View {
        VStack(alignment:.leading,spacing:14) {
            Text("Gemeinsames Risikobudget").font(.title2.bold())
            Text("Lokale Simulation in USDT. Kein Zugriff auf Orders oder echtes Kapital.").font(.footnote)
            Picker("Grundlage",selection:$scenario) {
                ForEach(SharedBudget.Scenario.allCases,id:\.self) { Text($0.rawValue).tag($0) }
            }.pickerStyle(.segmented)
            amountField("Vergleichskapital",value:$capital)
            amountField("Verlustbudget · optional",value:$limit)
            Picker("Gleichzeitige Gegenbewegung",selection:$shock) {
                Text("1 %").tag(1)
                Text("3 %").tag(3)
                Text("5 %").tag(5)
                Text("10 %").tag(10)
            }.pickerStyle(.segmented)
            if scenario == .manual {
                Text("Nominal je ausgewählter Zeile eingeben. Überschneidungen werden addiert. Doppelte Quellen selbst ausschließen.").font(.footnote)
                DisclosureGroup("Auswahl · \(entries.count) von \(eligible.count)") {
                    ForEach(eligible) { row in
                        VStack(alignment:.leading) {
                            Toggle(row.account.name,isOn:Binding(get:{ entries[row.id] != nil },
                                set:{ entries[row.id] = $0 ? "" : nil; groups[row.id] = nil }))
                            Text(row.source).font(.caption).foregroundStyle(.secondary)
                            if entries[row.id] != nil {
                                amountField("Nominal für " + row.account.name,value:Binding(
                                    get:{ entries[row.id] ?? "" },set:{ entries[row.id] = $0 }))
                            }
                        }.padding(.vertical,4)
                    }
                }
                let missing = Set(entries.keys).subtracting(eligible.map(\.id))
                if !missing.isEmpty {
                    Label("Berichte fehlen · \(missing.count) ausgewählte Konten",systemImage:"exclamationmark.triangle")
                        .foregroundStyle(.orange)
                    Button("Nur fehlende Konten entfernen") {
                        for id in missing { entries[id] = nil; groups[id] = nil }
                    }
                }
                Button("Auswahl löschen") { entries.removeAll(); groups.removeAll() }
            } else {
                Text("ECO140 · 21 getrennte V12-Konten. Spitze am 23.12.2026 um 00:30 Wien. 74 Abschlüsse aus 37 Kombinationen von Coin und Einstieg.").font(.footnote)
            }
            if let b = SharedBudget(capital:capital,limit:limit,shock:shock,scenario:scenario,
                                    entries:entries,available:Set(eligible.map(\.id))) {
                BudgetResult(b:b)
                if !b.contributions.isEmpty {
                    SplitPanel(b:b,rows:eligible.filter { entries[$0.id] != nil },
                               automatic:automatic,groups:$groups,cap:$cap)
                    StressShares(b:b,rows:eligible)
                }
            } else {
                Text("Kapital, Auswahl und Nominale prüfen. Beträge ohne Tausendertrennzeichen. Budget höchstens in Höhe des Kapitals.").foregroundStyle(.orange)
            }
            Text("Die Rechnung addiert Einstiegsnominale ohne Verrechnung und ohne Kosten. Sie ermittelt weder Margin noch Liquidationsgrenze oder maximalen Verlust.").font(.footnote).foregroundStyle(.secondary)
        }.accessibilityIdentifier("paper.budget")
        .onChange(of:automatic) { _, latest in
            for id in latest.keys { groups[id] = nil }
        }
    }
    private func amountField(_ label:String,value:Binding<String>) -> some View {
        VStack(alignment:.leading) {
            Text(label).font(.subheadline)
            TextField("USDT",text:value).keyboardType(.decimalPad).textFieldStyle(.roundedBorder)
                .accessibilityLabel(label)
        }
    }
}

private struct SplitPanel: View {
    let b: SharedBudget
    let rows: [PaperSnapshot]
    let automatic: [String:String]
    @Binding var groups: [String:String]
    @Binding var cap: Int
    var body: some View {
        DisclosureGroup("Gemeinsame Risiken begrenzen") {
            VStack(alignment:.leading,spacing:12) {
                Text("Gleicher Gruppenname bündelt Risiken. WLD übernimmt die Richtung aus dem aktuellen Bericht. Andere Gruppen selbst festlegen, etwa BTC LONG. Für den automatischen Vergleich BTC, ETH oder SOL mit LONG oder SHORT eintragen.")
                    .font(.footnote)
                ForEach(rows) { row in
                    VStack(alignment:.leading,spacing:4) {
                        Text(row.account.name).bold()
                        Text(row.source).font(.caption)
                        if let group = automatic[row.id] {
                            Label(group + " · Bericht",systemImage:"link")
                        } else {
                            TextField("Risikogruppe",text:Binding(get:{ groups[row.id] ?? "" },set:{ groups[row.id] = $0 }))
                                .textFieldStyle(.roundedBorder).autocorrectionDisabled()
                                .accessibilityLabel("Gruppe für " + row.account.name)
                        }
                    }
                }
                Picker("Maximal je Gruppe",selection:$cap) {
                    ForEach([25,33,50,75,100],id:\.self) { value in Text("\(value) %").tag(value) }
                }
                if b.limit == nil {
                    Text("Für die Simulation oben ein Verlustbudget eintragen.").foregroundStyle(.orange)
                } else if Set(rows.map(\.id)).count != rows.count {
                    Text("Doppelte Kontokennung. Keine Berechnung.").foregroundStyle(.orange)
                } else if let result = RiskSplit(budget:b,groups:groups.merging(automatic) { _,source in source },capPercent:cap) {
                    BudgetLinks(result:result)
                    SplitResult(result:result,rows:rows,b:b)
                } else {
                    Text("Bitte alle Risikogruppen angeben.").foregroundStyle(.orange)
                }
            }.padding(.top,8)
        }.panel()
    }
}

private struct SplitResult: View {
    let result: RiskSplit
    let rows: [PaperSnapshot]
    let b: SharedBudget
    private func money(_ cents:Int64) -> String { number(Double(cents)/100,"USDT") }
    private func group(_ name:String) -> some View {
        let ids = result.members[name] ?? []
        let sum = ids.reduce(Int64(0)) { $0 + result.original[$1,default:0] }
        let after = ids.reduce(Int64(0)) { $0 + result.planned[$1,default:0] }
        return VStack(alignment:.leading,spacing:6) {
            Divider()
            Text(name).bold()
            if ids.count > 1 {
                Label("\(ids.count) Konten in derselben Gruppe",systemImage:"link").font(.caption)
            }
            Text(money(sum) + " → " + money(after)).bold()
            ForEach(ids,id:\.self) { id in
                if let row = rows.first(where:{ $0.id == id }) {
                    Text(row.account.name + " · " + row.source).font(.caption)
                    Text(money(result.original[id,default:0]) + " → " + money(result.planned[id,default:0]))
                        .font(.subheadline)
                }
            }
        }
    }
    var body: some View {
        VStack(alignment:.leading,spacing:10) {
            Text("Simulation ohne Hebel").font(.headline)
            LabeledContent("Maximal gesamt",value:money(result.capacity))
            LabeledContent("Maximal je Gruppe",value:money(result.groupLimit))
            LabeledContent("Simuliertes Nominal",value:money(result.used))
            LabeledContent("Kapital in Reserve",value:money(Int64((b.capital*100).rounded()) - result.used))
            Text("Stressverlust bei \(Int(b.shock)) %").bold()
            Text(SharedBudget.Stress.money(b.selected.loss) + " → " + SharedBudget.Stress.money(result.loss))
            ForEach(result.members.keys.sorted(),id:\.self) { name in group(name) }
            Text("Verlustbudget geteilt durch Stresssatz, begrenzt auf das Kapital. Zuerst je Gruppe, dann insgesamt anteilig kürzen und auf Cent abrunden. Keine Aufstockung, keine Verrechnung von Long und Short. Ohne Gebühren.").font(.caption)
        }.monospacedDigit()
    }
}

private struct StressShares: View {
    let b: SharedBudget
    let rows: [PaperSnapshot]
    var body: some View {
        VStack(alignment:.leading,spacing:12) {
            Text("Anteile am Stressverlust").font(.headline)
            Text("Manuelle Nominale · \(Int(b.shock)) % Gegenbewegung").font(.caption)
            if b.selected.loss == 0 {
                Text("Alle Nominale sind null. Keine Anteile berechenbar.").font(.footnote)
            } else {
                ForEach(b.contributions) { part in
                    if let row = rows.first(where:{ $0.id == part.id }), let share = part.share {
                        VStack(alignment:.leading,spacing:4) {
                            Text(row.account.name).bold()
                            Text(row.source).font(.caption).foregroundStyle(.secondary)
                            ProgressView(value:share,total:100).accessibilityHidden(true)
                            Text(SharedBudget.Stress.money(part.loss) + " · " + number(share,"%"))
                                .monospacedDigit()
                        }.accessibilityElement(children:.combine)
                    }
                }
            }
        }.panel()
    }
}

struct BudgetResult: View {
    let b: SharedBudget
    var body: some View {
        VStack(alignment:.leading,spacing:10) {
            LabeledContent("Bruttonominal",value:number(b.gross,"USDT"))
            LabeledContent("Anteil am Kapital",value:number(b.exposure,"%"))
            LabeledContent("Fehlbetrag ohne Hebel",value:number(b.uncovered,"USDT"))
            Divider()
            LabeledContent("Stressverlust",value:SharedBudget.Stress.money(b.selected.loss)).bold()
            if let left = b.selected.balance {
                LabeledContent(left < 0 ? "Budget überschritten um" : "Restbudget",value:SharedBudget.Stress.money(left))
                    .foregroundStyle(left < 0 ? coral : Color.primary)
            } else { Text("Kein Verlustbudget festgelegt").foregroundStyle(.secondary) }
            DisclosureGroup("Vier Stressstufen vergleichen") {
                ForEach(b.ladder) { item in
                    VStack(alignment:.leading,spacing:4) {
                        LabeledContent("Verlust bei \(item.id) %",value:SharedBudget.Stress.money(item.loss))
                        if let rest = item.balance {
                            Text((rest < 0 ? "Über Budget · " : "Verbleibend · ") + SharedBudget.Stress.money(rest))
                                .foregroundStyle(rest < 0 ? coral : Color.secondary)
                        }
                    }.font(.subheadline).padding(.vertical,4).accessibilityElement(children:.combine)
                }
            }
        }.monospacedDigit().panel().accessibilityIdentifier("paper.budget.result")
    }
}

private struct WeeklyPanel: View {
    let ledger: ClosedPeriod
    let unit: String
    var body: some View {
        DisclosureGroup("Wochenvergleich") {
            if let r = WeeklyReview(start:ledger.start,end:ledger.end,trades:ledger.trades) {
                VStack(alignment:.leading,spacing:8) {
                    Text("\(r.active) von \(r.weeks.count) vollen Wochen mit Abschlüssen").bold()
                    LabeledContent("Netto",value:number(r.net,unit,signed:true))
                    LabeledContent("Doppelte Gebühren",value:number(r.stressed,unit,signed:true))
                    if r.removed > 0 {
                        LabeledContent("Ohne beste Gewinnwochen (\(r.removed))",value:number(r.trimmed,unit,signed:true))
                        if r.trimmed == nil { Text("Keine auswertbaren Abschlüsse übrig.").font(.caption) }
                    }
                    if r.provisional { Text("Funding oder Slippage ungeprüft").foregroundStyle(.orange) }
                    if r.net != nil && r.stressed == nil { Text("Gebühren nicht vollständig prüfbar.").foregroundStyle(.orange) }
                    ForEach(r.weeks.reversed()) { w in
                        LabeledContent(w.id.formatted(.iso8601.year().month().day()),
                            value:w.count == 0 ? "Keine Abschlüsse" : number(w.net,unit,signed:true))
                    }.font(.caption.monospacedDigit())
                    Text("Bis zu zwölf volle Wochen ab Montag, 00 Uhr UTC, bis zum Journalstand. Ein Test zieht die gemeldeten Gebühren erneut ab. Der andere lässt bis zu fünf der stärksten Gewinnwochen weg.").font(.caption)
                }
            } else {
                Text("Noch keine volle UTC-Woche auswertbar.").font(.caption)
            }
        }
    }
}

private struct EconomicsPanel: View {
    let row: PaperSnapshot
    var body: some View {
        if let e = BotEconomics(row) {
            DisclosureGroup("Wirtschaftlichkeit · \(e.count) Abschlüsse") {
                VStack(alignment:.leading,spacing:8) {
                    LabeledContent("Ø netto je Abschluss",value:number(e.average,row.account.unit,signed:true))
                    LabeledContent("Positive Abschlüsse",value:number(e.gains,row.account.unit))
                    LabeledContent("Negative Abschlüsse",value:number(e.losses,row.account.unit))
                    LabeledContent("Schwächster Abschluss",value:number(e.worst,row.account.unit))
                    LabeledContent("Ohne größten Gewinn",value:number(e.withoutBest,row.account.unit))
                    LabeledContent("Doppelte Gebühren",value:number(e.feeStress,row.account.unit))
                    if e.provisional { Text("Vorläufig · Funding ungeprüft").foregroundStyle(.orange) }
                    Text("Gesamtes Journal. Gebührenstress zieht eine weitere gemeldete Gebühr je Abschluss ab.").font(.caption)
                    if let journal = row.journal { WeeklyPanel(ledger:journal,unit:row.account.unit) }
                    if row.account.unit == "USDT" {
                        OperatingPanel(row:row).id(row.account.at)
                    }
                }.padding(.top,8)
            }
        } else {
            Text("Keine Aufschlüsselung nach Abschlüssen möglich.").font(.footnote).foregroundStyle(.secondary)
        }
    }
}

private struct PhaseReviewPanel: View {
    let review: MarketReview
    let exposure: PhaseExposure?
    var body: some View {
        VStack(alignment:.leading,spacing:12) {
            Text(review.phase ?? "Marktphase offen").font(.title2.bold())
            ForEach(review.flags,id:\.self) { flag in
                Label(flag,systemImage:"exclamationmark.triangle").foregroundStyle(.orange)
            }
            VStack(alignment:.leading,spacing:6) {
                Text("WLD · offene Paperpositionen").bold()
                if let e = exposure {
                    Text("Bestätigt · Long \(e.longs) · Short \(e.shorts) · Unklar \(e.unresolved)")
                    if let warning = e.conflict {
                        Label(warning,systemImage:"exclamationmark.triangle").foregroundStyle(.orange)
                    }
                    Text("\(e.outside) weitere Berichtszeilen außerhalb des WLD-Vergleichs.").font(.caption)
                } else { Text("Kein aktueller, eindeutiger WLD-Bericht.").foregroundStyle(.secondary) }
                Text("Vergleich mit der aktuellen Marktphase. Die Anzahl sagt nichts über Positionsgrößen oder Absicherungen aus.").font(.caption)
            }.panel()
            if review.phase != nil { PulsePanel(expanded:true) }
            Text("Markt und Tagesjournale sind getrennte Beobachtungen. Kein Handelssignal.").font(.footnote)
        }.accessibilityIdentifier("paper.phase")
    }
}

struct OverlapPanel: View {
    let report: PaperOverlap?
    var body: some View {
        VStack(alignment:.leading,spacing:9) {
            Label("Mehrfachbelegung · WLD",systemImage:"square.stack.3d.up").font(.headline)
            if let report {
                Text("Paperstand " + dateText(report.snapshot) + " Wien").font(.caption)
                ForEach(report.sides) { side in
                    VStack(alignment:.leading,spacing:4) {
                        Text(side.id + " · " + String(side.names.count) + " offene Varianten")
                            .foregroundStyle(side.names.count > 1 ? Color.orange : Color.primary)
                        Text(side.names.joined(separator:", ")).font(.footnote)
                        if side.sameEntryCount > 1 {
                            Text("Größte Gruppe mit gleicher Einstiegszeit · " + String(side.sameEntryCount))
                        }
                    }
                }
                if report.sides.isEmpty { Text("Keine eindeutig zuordenbaren offenen WLD-Zeilen.") }
                if report.unknown > 0 { Text("Unklar oder nachgeholt · " + String(report.unknown)).foregroundStyle(.orange) }
                Text("Weitere Berichtszeilen ohne Instrumentenvergleich · " + String(report.outside))
            } else {
                Text("Prüfung offen · aktueller, eindeutiger WLD-Bericht fehlt.").foregroundStyle(.orange)
            }
            Text("Gleichgerichtete Paperpositionen werden getrennt gezählt. Keine Bestätigung von Doppelorders.").font(.caption)
        }.frame(maxWidth:.infinity,alignment:.leading).panel().accessibilityIdentifier("paper.overlap")
    }
}

private struct OperatingPanel: View {
    let row: PaperSnapshot
    @State private var hosting = ""
    @State private var data = ""
    @State private var ai = ""
    @State private var other = ""
    var body: some View {
        VStack(alignment:.leading,spacing:9) {
            Text("Betriebskosten · Simulation").bold()
            if let ledger = row.journal {
                Text(dateText(ledger.start) + " – " + dateText(ledger.end) + " Wien").font(.caption)
            }
            Text("Nur den Anteil dieses Bots für den Journalzeitraum in USDT eintragen. 0 ausdrücklich bestätigen. Bereits enthaltene Handelskosten weglassen.").font(.footnote)
            field("Hosting",$hosting)
            field("Daten",$data)
            field("KI",$ai)
            field("Sonstiges",$other)
            if let c = OperatingCosts(row,hosting:hosting,data:data,ai:ai,other:other) {
                LabeledContent("Zusatzkosten",value:number(c.extra,"USDT"))
                LabeledContent("Nach Betriebskosten",value:number(c.after,"USDT",signed:true))
                LabeledContent("Je Abschluss",value:number(c.perClose,"USDT",signed:true))
                if c.uncertain { Text("Handelskosten teilweise ungeprüft").foregroundStyle(.orange) }
            } else { Text("Vier gültige Beträge erforderlich.").font(.footnote) }
            Text("Vor Steuern · nur lokal · Eingaben werden nicht gespeichert.").font(.caption)
        }
    }
    private func field(_ name:String,_ text:Binding<String>) -> some View {
        LabeledContent(name) {
            TextField("USDT",text:text).textFieldStyle(.roundedBorder).keyboardType(.decimalPad)
                .frame(maxWidth:145).accessibilityLabel(name)
        }
    }
}


private struct PositionPanel13: View {
    @EnvironmentObject var s: Session
    let depot: Depot
    let now: Date
    @State private var expanded = false
    var body: some View {
        VStack(alignment:.leading,spacing:12) {
            Label("Futures · Abstand zur Liquidation",systemImage:"scope").font(.headline)
            if let data = depot.currentFutures(now) {
                if s.hidden {
                    Label("Positionswerte ausgeblendet",systemImage:"eye.slash")
                } else {
                    Text("\(data.rows.count) von \(data.reported) gemeldeten Positionen bewertet · " + dateText(Date(timeIntervalSince1970:data.observed/1000)))
                        .font(.caption).foregroundStyle(.secondary)
                    ForEach(Array(data.rows.prefix(expanded ? data.rows.count : 3).enumerated()),id:\.offset) { _, row in
                        Divider()
                        HStack {
                            VStack(alignment:.leading) {
                                Text(row.symbol).bold()
                                Text(row.side).font(.caption.bold()).foregroundStyle(.secondary)
                            }
                            Spacer()
                            Text(limitText(row.distance,s.liquidationPct))
                                .monospacedDigit().bold().foregroundStyle(row.distance < Double(s.liquidationPct) ? coral : Color.primary)
                        }
                        if !s.depotFailed {
                            PriceRail(row:row,stops:depot.activeStops(now,failed:false))
                        } else {
                            Text("Letzter Abruf fehlgeschlagen").font(.caption).foregroundStyle(.orange)
                        }
                    }
                    if !data.rows.isEmpty {
                        Button(expanded ? "Weniger anzeigen" : "Alle Positionen anzeigen") { expanded.toggle() }
                            .frame(minHeight:44)
                    }
                }
                Text("Lokale Teilprüfung ohne Bots · Warnschwelle unter \(s.liquidationPct) %").font(.footnote).foregroundStyle(.secondary)
            } else {
                Text("Keine aktuellen Positionsdaten für die Einzelansicht.").foregroundStyle(.secondary)
            }
        }.frame(maxWidth:.infinity,alignment:.leading).panel()
    }
}

private struct MarginHistory13: View {
    @EnvironmentObject var s: Session
    let now: Date
    var body: some View {
        let watch = s.marginWatch
        VStack(alignment:.leading,spacing:10) {
            Label("Futures Lite · Marginverlauf",systemImage:"clock.arrow.circlepath").font(.headline)
            if s.hidden {
                Label("Werte ausgeblendet",systemImage:"eye.slash")
            } else if watch.status(now) == .current {
                Text("\(watch.count) Einträge · Änderungen dieser Sitzung").font(.caption).foregroundStyle(.secondary)
                if watch.history.isEmpty { Text("Noch keine vergleichbare Änderung.").font(.footnote) }
                ForEach(watch.history) { event in
                    Divider()
                    Label(dateText(Date(timeIntervalSince1970:event.at/1000)),systemImage:event.current > event.previous ? "arrow.up.right" : "arrow.down.right")
                        .font(.caption).foregroundStyle(.secondary)
                    Text(String(event.previous) + " → " + String(event.current) + " " + event.token).monospacedDigit()
                }
            } else {
                Text(watch.status(now) == .empty ? "Keine Futures-Lite-Einträge gemeldet." : "Aktuelle Vergleichsbasis fehlt.").font(.footnote)
            }
        }.frame(maxWidth:.infinity,alignment:.leading).panel()
    }
}

private struct DepotClock12: View {
    @EnvironmentObject var s: Session
    var body: some View {
        TimelineView(.periodic(from:.now, by:1)) { _ in
            let seconds = s.cadence.remaining(at:DispatchTime.now().uptimeNanoseconds)
            HStack {
                Text(s.depotBusy ? "Depot wird aktualisiert …" : (seconds == 0 ? "Depotabruf fällig" : "Im Vordergrund · Abruf in \(seconds) s"))
                    .font(.caption).monospacedDigit().foregroundStyle(.secondary)
                Spacer()
                Button { Task { await s.refreshDepot(force:true) } } label: {
                    Image(systemName:"arrow.clockwise").frame(width:44,height:44)
                }.accessibilityLabel("Depot aktualisieren").disabled(s.depotBusy)
            }
        }
    }
}

private struct LastKnown12: View {
    @EnvironmentObject var s: Session
    let name: String
    let now: Date
    var body: some View {
        if !s.hidden, let point = s.series.combined(name,archive:name == "Pionex" ? (s.depot?.pionexHistory ?? []) : []).last,
           Gate.depotDate(point.date,now:now), now.timeIntervalSince(point.date) <= 30*86400 {
            Text("\(name) zuletzt · \(number(point.value,"$")) · \(dateText(point.date)) · vor \(Int(now.timeIntervalSince(point.date)/60)) Min.")
                .font(.caption).foregroundStyle(.orange).fixedSize(horizontal:false,vertical:true)
        }
    }
}

private var diagnosticVersion14: String {
    let v = Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "?"
    let b = Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String ?? "?"
    return "Meridian Achi " + v + " (" + b + ")"
}

private struct LiteCheck: View {
    let risk: Depot.Risk
    let now: Date
    var body: some View {
        if let gap = risk.liteGap, !risk.full, risk.local != true {
            VStack(alignment: .leading, spacing: 6) {
                Label("Futures Lite · \(gap.checked) von \(gap.total) geprüft", systemImage: "exclamationmark.triangle")
                    .font(.subheadline.bold()).foregroundStyle(.orange)
                Text(gap.explanation(now))
                Text("Margin und Liquidationspreis in Pionex prüfen.").fontWeight(.medium)
            }
            .font(.footnote)
            .fixedSize(horizontal: false, vertical: true)
            .accessibilityElement(children: .combine)
        }
    }
}

private struct DepotDiagnostics14: View {
    @EnvironmentObject var s: Session
    let depot: Depot
    let now: Date
    private var status: String {
        if s.depotFailed { return "Abruf fehlgeschlagen · letzter Stand" }
        switch depot.healthCode {
        case "KEY_EXPIRED": return "Pionex meldet einen abgelaufenen API-Schlüssel"
        case "NOT_CONFIGURED": return "Pionex-Zugang am Server fehlt"
        case "NO_SYNC": return "Kein Synchronisierungsbericht"
        case "SYNC_FAILED": return "Abgleich fehlgeschlagen · Ursache offen"
        case "WALLET_FAILED": return "Wallet-Abruf fehlgeschlagen"
        case "NO_TIME": return "Zeitstempel fehlt oder ist ungültig"
        case "STALE": return "Wallet-Daten älter als 15 Minuten"
        case "NO_VALUE": return "Wallet-Wert fehlt"
        case "FRESH":
            if let item = depot.accounts.first(where: { $0.name == "Pionex" }), item.value(now) != nil {
                return "Wallet beim Abruf aktuell · Bewertung verfügbar"
            }
            return "Wallet beim Abruf aktuell · Bewertung offen"
        default: return "Status unbekannt"
        }
    }
    private var report: String {
        let risk = depot.currentRisk(now)
        let coverage = s.depotFailed || risk == nil || s.riskCenter.localWarning != nil ? "offen" : (risk?.full == true ? "vollständig" : "teilweise")
        let lite = s.depotFailed ? "" : (risk?.liteGap.map { " · Futures Lite offen. " + $0.explanation(now) } ?? "")
        func age(_ stamp: Double?) -> String {
            guard let t = stamp, t.isFinite, t >= 0, t <= now.timeIntervalSince1970 * 1000 else { return "unbekannt" }
            return "vor " + String(Int((now.timeIntervalSince1970 - t / 1000) / 60)) + " Min."
        }
        return [
            diagnosticVersion14,
            "Stand " + dateText(now) + " Wien",
            "Pionex · " + status,
            "Versuch · " + age(depot.attemptAt),
            "Erfolg · " + age(depot.syncAt),
            "Risikoabdeckung · " + coverage + lite,
            "USD-Kurs · " + (depot.usdSource == nil ? "offen" : "beim Abruf vorhanden"),
            "EUR-Kurs · " + (depot.rate(now,euro:true) == nil ? "offen" : "verfügbar")
        ].joined(separator: "\n")
    }
    var body: some View {
        let preview = report
        DisclosureGroup {
            VStack(alignment: .leading, spacing: 10) {
                Text(preview).monospacedDigit()
                Text("Nur dieser Text wird geteilt. Keine Beträge, Positionen oder Schlüssel.").foregroundStyle(.secondary)
                ShareLink(item: preview) {
                    Label("Diagnose teilen", systemImage: "square.and.arrow.up")
                }.buttonStyle(.bordered)
            }.frame(maxWidth: .infinity, alignment: .leading)
        } label: {
            Label("Diagnose ansehen", systemImage: "stethoscope")
        }
    }
}

private struct SourceNotes12: View {
    @EnvironmentObject var s: Session
    let depot: Depot
    let now: Date
    var body: some View {
        VStack(alignment:.leading,spacing:8) {
            Text("Datenquellen · Wien").font(.headline)
            if !s.hidden {
                DepotDiagnostics14(depot: depot, now: now)
            }
            if depot.healthCode == "KEY_EXPIRED" && !s.depotFailed {
                Label("Pionex meldet einen abgelaufenen API-Schlüssel. Serverzugang prüfen.", systemImage: "key")
                    .foregroundStyle(.orange)
            } else {
                Text("Pionex · " + (depot.syncNote ?? "Status offen"))
            }
            if let venue = depot.accounts.first(where: { $0.name == "Pionex" }), let source = depot.pionexSource {
                Text("Bewertung · " + source + (venue.value(now) == nil ? " · nicht aktuell" : ""))
            }
            if let t = depot.syncAt { Text("Letzter erfolgreicher Abgleich · " + dateText(Date(timeIntervalSince1970:t/1000))) }
            Text("Risiko · " + (s.riskCenter.localWarning != nil ? s.riskCenter.status(now).label : (depot.risk != nil && depot.currentRisk(now) == nil ? "Prüfung abgelaufen" : (depot.monitorNote ?? "offen"))))
            if let n = depot.openWarnings, n > 0, !s.hidden { Text("Ungeklärte frühere Warnungen · \(n)").foregroundStyle(coral) }
            Text("Ledger · " + (depot.accounts.first(where: { $0.name == "Ledger" })?.value(now) == nil ? "Bewertung offen" : "Manuelle Mengen mit Kursen"))
            Text("OKX · " + (depot.accounts.first(where: { $0.name == "OKX" })?.value(now) == nil ? "Bewertung offen" : "Bewertung verfügbar"))
            Text("USDT/USD · " + (depot.usdSource ?? "Kurs fehlt"))
            Text("EUR · " + (depot.rate(now,euro:true) == nil ? "Kurs fehlt oder abgelaufen" : (depot.fxSource ?? "verfügbar")))
        }.font(.footnote).frame(maxWidth:.infinity,alignment:.leading).panel()
    }
}


// Native push pilot. All financial payloads stay generic on the lock screen.
@MainActor final class NativePushDevice: NSObject, UIApplicationDelegate, ObservableObject, UNUserNotificationCenterDelegate {
    @Published private(set) var token: String?
    @Published private(set) var permission: UNAuthorizationStatus = .notDetermined
    @Published private(set) var registrationFailed = false
    @Published private(set) var signingIssue = false
    @Published private(set) var quiet: [String] = []
    @Published private(set) var lastTest: Date?
    private var timeout: Task<Void,Never>?
    var allowed: Bool { permission == .authorized || permission == .provisional || permission == .ephemeral }

    func application(_ application: UIApplication,
                     didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey:Any]? = nil) -> Bool {
        UNUserNotificationCenter.current().delegate = self
        Task { await refreshPermission() }
        return true
    }
    func refreshPermission() async {
        let settings = await UNUserNotificationCenter.current().notificationSettings()
        permission = settings.authorizationStatus
        quiet = []
        if settings.alertSetting != .enabled { quiet.append("Banner") }
        if settings.lockScreenSetting != .enabled { quiet.append("Sperrbildschirm") }
        if settings.soundSetting != .enabled { quiet.append("Ton") }
        timeout?.cancel()
        registrationFailed = false
        signingIssue = false
        guard allowed else { token = nil; return }
        UIApplication.shared.registerForRemoteNotifications()
        if token == nil {
            timeout = Task { [weak self] in
                do { try await Task.sleep(for: .seconds(15)) } catch { return }
                if self?.token == nil { self?.registrationFailed = true }
            }
        }
    }
    func requestPermission() async {
        do {
            _ = try await UNUserNotificationCenter.current().requestAuthorization(options:[.alert,.sound,.badge])
            await refreshPermission()
        } catch { registrationFailed = true }
    }
    func application(_ application: UIApplication, didRegisterForRemoteNotificationsWithDeviceToken deviceToken: Data) {
        timeout?.cancel()
        guard allowed else { return }
        signingIssue = false
        registrationFailed = !(16...256).contains(deviceToken.count)
        token = registrationFailed ? nil : deviceToken.map { String(format:"%02x",$0) }.joined()
    }
    func application(_ application: UIApplication, didFailToRegisterForRemoteNotificationsWithError error: Error) {
        timeout?.cancel()
        registrationFailed = true
        let cause = error as NSError
        signingIssue = cause.domain == NSCocoaErrorDomain && cause.code == 3000
        token = nil
    }
    // A visible delivery is useful for diagnosis but must never confirm the code.
    nonisolated func userNotificationCenter(_ center: UNUserNotificationCenter,
         willPresent notification: UNNotification,
         withCompletionHandler completionHandler: @escaping (UNNotificationPresentationOptions) -> Void) {
        if notification.request.trigger is UNPushNotificationTrigger,
           notification.request.content.title == "Meridian · Push-Test" {
            let at = notification.date
            Task { @MainActor in self.lastTest = at }
        }
        completionHandler([.banner,.list,.sound])
    }
}
struct NativePushState: Decodable {
    let configured, registered, verified, legacyEnabled: Bool
    let preferences: [String:Bool]
    let testExpiresAt, retryAt: Double?
    let activeElsewhere: Bool?
    var deliveryError: String?
    var liquidationPct: Int?
    // GET /status describes the entire pilot account. Only a token-bound
    // response can prove that this iPhone has been confirmed.
    func confirmed(bound: Bool) -> Bool {
        bound && configured && registered && verified && activeElsewhere != true && deliveryError == nil
    }
    func usable(bound: Bool, allowed: Bool, registrationFailed: Bool) -> Bool {
        allowed && !registrationFailed && confirmed(bound:bound)
    }
    static func validCode(_ code: String) -> Bool {
        code.utf8.count == 6 && code.utf8.allSatisfy { (48...57).contains($0) }
    }
}

private struct NativePushSettings: View {
    @EnvironmentObject var s: Session
    @EnvironmentObject var device: NativePushDevice
    @Environment(\.scenePhase) private var phase
    @State private var state: NativePushState?
    @State private var boundToken: String?
    @State private var challengeToken: String?
    @State private var busy = false
    @State private var message = ""
    @State private var code = ""
    @State private var sent = Date.distantPast
    @State private var expires = Date.distantPast
    @State private var retry = Date.distantPast
    @State private var request = UUID()
    @State private var replacing = false
    @State private var removing = false

    private var bound: Bool { device.token != nil && boundToken == device.token }
    private var verified: Bool { state?.usable(bound:bound,allowed:device.allowed,registrationFailed:device.registrationFailed) == true }
    private var title: String {
        if !device.allowed { return "Mitteilungen ausgeschaltet" }
        if device.registrationFailed { return "Apple-Registrierung fehlt" }
        if device.token == nil { return "Warte auf Apple" }
        guard let state else { return "Verbindung offen" }
        if !state.configured { return "Push am Server inaktiv" }
        if verified { return "Empfang bestätigt" }
        if bound && state.deliveryError != nil { return "Zustellung fehlgeschlagen" }
        return bound && state.registered ? "Bestätigung ausstehend" : "Gerät verbinden"
    }
    var body: some View {
        Form {
            Section {
                Label(title, systemImage:verified ? "bell.badge.fill" : "bell")
                    .font(.headline).foregroundStyle(verified ? mint : Color.primary)
                if device.permission == .notDetermined {
                    Button("Mitteilungen erlauben") { Task { await device.requestPermission() } }
                }
                if device.signingIssue {
                    Text("iOS meldet Fehler 3000. Die Push-Signatur des Builds muss geprüft werden.").foregroundStyle(.orange)
                } else if device.registrationFailed {
                    Text("Apple-Registrierung fehlgeschlagen. Verbindung prüfen und Status aktualisieren.")
                } else if device.allowed && !device.quiet.isEmpty {
                    Text("In iOS deaktiviert · " + device.quiet.joined(separator:" · "))
                }
                if let failure = state?.deliveryError, bound, message.isEmpty {
                    Text(PushResponse.description(failure)).foregroundStyle(.orange)
                }
                if device.permission != .notDetermined {
                    Button("Mitteilungseinstellungen") {
                        if let url = URL(string:UIApplication.openNotificationSettingsURLString) { UIApplication.shared.open(url) }
                    }
                }
            }
            if device.allowed, !device.registrationFailed, let state, state.configured, device.token != nil {
                Section("Empfangstest") {
                    TimelineView(.periodic(from:.now, by:1)) { context in
                        VStack(alignment:.leading,spacing:8) {
                            if retry > context.date {
                                Text("Nächster Test in \(Int(min(60,ceil(retry.timeIntervalSince(context.date))))) s").foregroundStyle(.secondary)
                            } else {
                                Button(bound && state.registered ? "Test senden" : "Verbinden und Test senden") {
                                    if !bound && state.registered { replacing = true }
                                    else { Task { await submit("test") } }
                                }.buttonStyle(.borderedProminent).disabled(busy)
                            }
                            if challengeToken == device.token && expires <= context.date {
                                Text("Testcode abgelaufen. Neuen Test senden.").font(.footnote).foregroundStyle(.orange)
                            } else if challengeToken == device.token && expires > context.date {
                                Text((device.lastTest ?? .distantPast) >= sent
                                     ? "Test empfangen. Code aus der Mitteilung eingeben."
                                     : "Von Apple angenommen. Code aus der Mitteilung eingeben.")
                                    .font(.footnote)
                            }
                        }
                    }
                    if state.activeElsewhere == true {
                        Text("Die Code-Bestätigung wechselt den Empfang vom bisherigen Gerät auf dieses iPhone.").font(.footnote)
                    }
                    if challengeToken == device.token || (!bound && state.registered) {
                        TextField("6-stelliger Testcode",text:$code).keyboardType(.numberPad).textContentType(.oneTimeCode)
                        Button("Code bestätigen") { Task { await submit("confirm") } }
                            .disabled(busy || !NativePushState.validCode(code))
                        Text("Der Code gilt 10 Minuten. Nichts erhalten? Fokus und Mitteilungszentrale prüfen.").font(.footnote).foregroundStyle(.secondary)
                    }
                }
            }
            Section {
                if !message.isEmpty { Text(message).font(.footnote).foregroundStyle(.orange) }
                if busy { ProgressView() }
                Button("Status aktualisieren") { Task { await update() } }.disabled(busy)
                if bound && state?.registered == true {
                    Button("Dieses iPhone abmelden",role:.destructive) { removing = true }.disabled(busy)
                }
            } footer: {
                Text("Liquidationsabstand, Margin und Datenlücken. Web-Alarme bleiben aktiv.")
            }
        }
        .navigationTitle("Push")
        .confirmationDialog("Die neue Registrierung kann ein bisheriges Gerät ersetzen.",isPresented:$replacing,titleVisibility:.visible) {
            Button("Verbinden und Test senden") { Task { await submit("test") } }
        }
        .confirmationDialog("Diesen Push-Empfang beenden?",isPresented:$removing,titleVisibility:.visible) {
            Button("Abmelden",role:.destructive) { Task { await submit("unsubscribe") } }
        }
        .task(id:phase) { if phase == .active { await update() } }
        .onChange(of:device.token) { _,_ in
            request = UUID()
            busy = false
            state = nil
            message = ""
            boundToken = nil
            clearCode()
            if phase == .active { Task { await refresh() } }
        }
    }
    private func clearCode() {
        code = ""; challengeToken = nil
        sent = .distantPast; expires = .distantPast; retry = .distantPast
    }
    private func update() async {
        await device.refreshPermission()
        if !Task.isCancelled { await refresh() }
    }
    private func refresh() async {
        guard !busy,s.valid,device.allowed,!device.registrationFailed,let token = device.token else { return }
        let id = UUID()
        request = id
        do {
            let data: Data, local: Bool
            do {
                data = try await s.nativePush("status",token:token)
                local = true
            } catch PushResponse.unsupported {
                data = try await s.nativePush("status")
                local = false
            }
            guard request == id, device.token == token, !Task.isCancelled else { return }
            let result = try JSONDecoder().decode(NativePushState.self,from:data)
            state = result
            boundToken = local ? token : nil
            message = ""
            if !local { clearCode() }
            if local {
                if let until = result.testExpiresAt {
                    challengeToken = token
                    expires = Date(timeIntervalSince1970:until/1000)
                    sent = expires.addingTimeInterval(-600)
                } else { clearCode() }
                retry = Date(timeIntervalSince1970:(result.retryAt ?? 0)/1000)
            }
        } catch {
            if request == id && device.token == token && !Task.isCancelled {
                state = nil; boundToken = nil; message = PushResponse.message(error)
            }
        }
    }
    private func submit(_ action: String) async {
        guard !busy,s.valid,device.allowed,!device.registrationFailed,let token = device.token else { return }
        let id = UUID()
        request = id; busy = true; message = ""
        defer { if request == id { busy = false } }
        do {
            if action == "test" {
                guard Date() >= retry else { return }
                let registration = try await s.nativePush("register",token:token)
                guard request == id, token == device.token, s.valid else { return }
                let result = try JSONDecoder().decode(NativePushState.self,from:registration)
                guard result.configured && result.registered else { throw Failure.invalid }
                state = result; boundToken = token
                let at = Date()
                retry = at.addingTimeInterval(60)
                _ = try await s.nativePush("test",token:token)
                guard request == id, token == device.token else { return }
                state?.deliveryError = nil
                code = ""; sent = at; challengeToken = token; expires = at.addingTimeInterval(600)
            } else {
                if action == "confirm", challengeToken == token, Date() >= expires {
                    code = ""
                    message = "Testcode abgelaufen. Neuen Test senden."
                    return
                }
                guard action == "confirm" ? NativePushState.validCode(code) : (action == "unsubscribe" && bound) else { return }
                let data = try await s.nativePush(action,token:token,code:action=="confirm" ? code:nil)
                guard request == id, token == device.token else { return }
                let result = try JSONDecoder().decode(NativePushState.self,from:data)
                guard action == "confirm" ? result.verified && result.registered : !result.registered else { throw Failure.invalid }
                state = result; boundToken = token
                clearCode()
            }
        } catch {
            if request == id && token == device.token {
                message = PushResponse.message(error)
                if action != "confirm" { boundToken = nil }
            }
        }
    }
}


private struct HourlyActivityPanel: View {
    @EnvironmentObject var s: Session
    let now: Date

    private func status(_ reading: HourlyActivity) -> String {
        guard let volume = reading.volumeSpike else {
            return reading.priceSpike ? "Kurs auffällig · Umsatz offen" : "Umsatz offen"
        }
        if reading.priceSpike { return volume ? "Kurs und Umsatz auffällig" : "Kurs auffällig" }
        return volume ? "Umsatz auffällig" : "Unauffällig"
    }

    var body: some View {
        VStack(alignment:.leading,spacing:10) {
            Label("Stundencheck",systemImage:"waveform.path.ecg").font(.headline)
            Text("Binance Spot · letzte volle Stunde bis " + dateText(SpotLink.end(now)) + " Wien")
                .font(.caption).foregroundStyle(.secondary)
            ForEach(SpotLink.coins,id:\.self) { symbol in
                Divider()
                if let activity = HourlyActivity(s.market[symbol] ?? [],now:now) {
                    let unusual = activity.priceSpike || activity.volumeSpike == true
                    VStack(alignment:.leading,spacing:4) {
                        HStack {
                            AssetBadge(symbol:symbol)
                            Text(symbol).bold()
                            Spacer()
                            Text(number(activity.move,"%",signed:true)).foregroundStyle(tone(activity.move))
                        }
                        Label(status(activity),systemImage:unusual ? "exclamationmark.triangle" : "info.circle")
                            .foregroundStyle(unusual ? Color.orange : Color.secondary)
                        if let multiple = activity.multiple {
                            Text("USDT-Umsatz " + number(multiple) + " × Median").foregroundStyle(.secondary)
                        }
                    }.accessibilityElement(children:.combine)
                } else {
                    Text(symbol + " · Stundenwerte unvollständig oder veraltet").foregroundStyle(.secondary)
                }
            }
            DisclosureGroup("Wann fällt eine Stunde auf?") {
                Text("Vergleich mit den 167 Stunden davor. Die absolute Kursänderung oder der USDT-Umsatz muss mindestens den jeweiligen Median plus vier mediane absolute Abweichungen erreichen. Zusätzlich gelten mindestens 1 % Kursbewegung oder doppelter Medianumsatz für den jeweiligen Wert. Reine Anzeige ohne Push oder Order.")
                    .padding(.top,5)
            }
        }.font(.footnote).monospacedDigit().panel()
    }
}

private struct MarketTiles: View {
    @EnvironmentObject var s: Session
    @Binding var chart: String
    let now: Date
    @State private var ledger = false
    @State private var benchmark = false
    @State private var selected: String?
    @State private var all = false

    private func delta(_ item: MarketBoard.Tile, _ board: MarketBoard) -> Double? {
        guard let quote = item.quote else { return nil }
        return benchmark ? board.relative(quote) : quote.move
    }
    private func shade(_ value: Double?) -> Color {
        guard let value, abs(value) >= 0.005 else { return .secondary }
        return value > 0 ? mint : coral
    }
    private func valueText(_ value: Double?) -> String {
        guard let value else { return "–" }
        return number(value,benchmark ? "PP" : "%",signed:true)
    }
    private func tile(_ item: MarketBoard.Tile, board: MarketBoard) -> some View {
        let value = delta(item,board)
        let color = shade(value)
        return Button {
            selected = item.id
        } label: {
            VStack(spacing:4) {
                Text(item.id).font(.subheadline.bold()).lineLimit(1).minimumScaleFactor(0.65)
                Text(valueText(value)).font(.caption.bold()).monospacedDigit()
                if let share = item.weight { Text(number(share*100,"%") + " Anteil").font(.caption2) }
            }
            .frame(maxWidth:.infinity,minHeight:52).padding(.vertical,6)
            .background(color.opacity(0.09 + min(abs(value ?? 0)/10,1)*0.32),in:RoundedRectangle(cornerRadius:12))
            .overlay(RoundedRectangle(cornerRadius:12).stroke(selected == item.id ? Color.primary : Color.clear))
        }.buttonStyle(.plain)
        .accessibilityAddTraits(selected == item.id ? .isSelected : [])
    }
    private func detail(_ item: MarketBoard.Tile, board: MarketBoard) -> some View {
        VStack(alignment:.leading,spacing:6) {
            Text(item.id + " · 24 Stunden").bold()
            if let q = item.quote {
                LabeledContent("Spot",value:number(q.move,"%",signed:true))
                LabeledContent("Differenz zu BTC",value:number(board.relative(q),"PP",signed:true))
                LabeledContent("Umsatz",value:number(q.turnover,"USDT"))
                if SpotLink.coins.contains(item.id) {
                    Button("Im Kerzenchart anzeigen") { chart = item.id }
                }
            } else {
                Text("Kein aktuelles USDT-Paar. Der Ledger-Anteil bleibt sichtbar.")
            }
        }.font(.footnote).monospacedDigit()
    }
    private func contents(_ board: MarketBoard) -> some View {
        let depot = s.depot
        let total = s.depotFailed ? nil : depot?.accounts.first(where: { $0.name == "Ledger" })?.value(now)
        let rows = ledger ? board.wallet(depot?.holdings ?? [],total:total) : board.top
        let visible = all || ledger || rows.count <= 9 ? rows : Array(rows.prefix(5)) + Array(rows.suffix(4))
        let measured = rows.compactMap { delta($0,board) }
        let up = measured.filter { $0 > 0 }.count
        let down = measured.filter { $0 < 0 }.count
        return VStack(alignment:.leading,spacing:10) {
            Picker("Coin-Auswahl",selection:$ledger) {
                Text("Top 50").tag(false)
                Text("Mein Ledger").tag(true)
            }.pickerStyle(.segmented)
            if !ledger { RadarPanel(radar:SpotRadar(board),now:now) }
            Picker("Vergleich",selection:$benchmark) {
                Text("Kurs · 24 Std.").tag(false)
                Text("Gegen BTC").tag(true)
            }.pickerStyle(.segmented)
            if rows.isEmpty {
                Text("Keine aktuelle vollständige Ledger-Bewertung.").font(.footnote)
            } else {
                HStack {
                    Label(String(up),systemImage:"arrow.up.right").foregroundStyle(mint)
                    Label(String(down),systemImage:"arrow.down.right").foregroundStyle(coral)
                    Spacer()
                    Text("\(measured.count) von \(rows.count) mit Daten")
                }.font(.subheadline.bold())
                if ledger {
                    Text("Gewichtung im Ledger").font(.caption.bold())
                    GeometryReader { area in
                        HStack(spacing:0) {
                            ForEach(rows) { item in
                                Rectangle().fill(shade(delta(item,board)))
                                    .frame(width:area.size.width * CGFloat(item.weight ?? 0))
                            }
                        }
                    }.frame(height:12).clipShape(Capsule()).accessibilityHidden(true)
                }
                Text(benchmark ? "Vorsprung in Prozentpunkten (PP) gegenüber BTC. Grün kann auch einen kleineren Verlust bedeuten." : "Grün zeigt Gewinne, Rot Verluste. Grau bedeutet unverändert oder ohne Kurs (–).")
                    .font(.caption).foregroundStyle(.secondary)
                if let item = rows.first(where: { $0.id == selected }) {
                    detail(item,board:board)
                }
                if !all && !ledger && rows.count > 9 { Text("5 stärkste und 4 schwächste nach Kursänderung").font(.caption.bold()) }
                LazyVGrid(columns:[GridItem(.adaptive(minimum:91),spacing:6)],spacing:6) {
                    ForEach(visible) { item in
                        tile(item,board:board)
                    }
                }
                if !ledger && rows.count > 9 {
                    Button(all ? "Weniger anzeigen" : "Alle \(rows.count) anzeigen") { all.toggle() }
                }
                Text(ledger ? "Balkenbreite nach Anteil, Kacheln in derselben Reihenfolge." : "Bis zu 50 aktuelle USDT-Paare nach Umsatz, sortiert nach Kursänderung. Tippe für Details.")
                    .font(.caption).foregroundStyle(.secondary)
            }
            Text("Binance Spot · rollierende 24 Std. · Abruf " + dateText(board.fetched) + " Wien. Der Chart nutzt abgeschlossene Stunden.")
                .font(.caption).foregroundStyle(.secondary)
        }
    }
    var body: some View {
        VStack(alignment:.leading,spacing:10) {
            Label("Markt & Ledger",systemImage:"square.grid.2x2.fill").font(.headline)
            if let board = s.board?.current(now) {
                contents(board)
            } else if s.boardFailed {
                Text("Kurse nicht verfügbar. Später erneut versuchen.")
            } else if s.board != nil {
                Text("Kurse veraltet. Bitte neu laden.")
            } else {
                Text("Die umsatzstärksten USDT-Paare und deine Ledger-Coins im Vergleich mit Bitcoin.")
            }
            Button {
                Task { await s.loadBoard() }
            } label: {
                Label(s.boardBusy ? "Lädt …" : s.boardReady(now) ? "24-Stunden-Kurse laden" : "Aktualisierung in Kürze",systemImage:"arrow.clockwise")
                    .frame(minHeight:44)
            }.disabled(!s.boardReady(now))
        }.panel()
    }
}

private struct RadarPanel: View {
    @EnvironmentObject var s: Session
    let radar: SpotRadar
    let now: Date
    private func list(_ rows:[SpotRadar.Row]) -> some View {
        ForEach(rows) { item in
            Button {
                Task { await s.inspectFlow(item.id) }
            } label: {
                VStack(alignment:.leading,spacing:4) {
                    HStack {
                        Text(item.id).bold()
                        Spacer()
                        Text(number(item.move,"%",signed:true)).foregroundStyle(tone(item.move))
                        Image(systemName:"chart.bar.fill").foregroundStyle(mint)
                    }
                    Text(number(item.advantage,"PP",signed:true)+" gegenüber BTC").font(.caption).foregroundStyle(.secondary)
                }.frame(minHeight:44)
            }.buttonStyle(.plain)
            .disabled(s.checking != nil || s.boardBusy || FlowCheck.path(item.id,now:now) == nil)
            .accessibilityHint("Vierstundenumsatz prüfen")
            if s.checking == item.id {
                ProgressView("Prüfe 28 Stunden …")
            } else if let f = s.flow, f.symbol == item.id, f.end == SpotLink.end(now) {
                VStack(alignment:.leading,spacing:6) {
                    Text("Umsatz " + number(f.ratio) + " × Durchschnitt").bold()
                    Text("Kurs 4 Std. " + number(f.change,"%",signed:true) + " · davor " + number(f.previous,"%",signed:true))
                    Text("Letzte 4 volle Stunden bis " + dateText(f.end) + " Wien. USDT-Umsatz im Vergleich zum Mittel der sechs vorigen 4-Stunden-Blöcke.")
                        .foregroundStyle(.secondary)
                }.font(.caption).padding(10).background(Color.secondary.opacity(0.09),in:RoundedRectangle(cornerRadius:10))
            }
        }
    }
    var body: some View {
        DisclosureGroup("Momentum & Short-Radar") {
            VStack(alignment:.leading,spacing:10) {
                if let btc = radar.btc, radar.compared > 0 {
                    let move = number(btc,"%",signed:true)
                    Text(verbatim:"BTC \(move) · \(radar.rising) von \(radar.compared) weiteren Paaren steigen.")
                    Text("24 Stunden · Tippe auf ein Paar für den Umsatzcheck.").font(.caption).foregroundStyle(.secondary)
                    Divider()
                    Text("Momentum").bold()
                    if radar.leaders.isEmpty { Text("Kein steigendes Paar vor BTC.") }
                    list(radar.leaders)
                    Divider()
                    Text("Short-Radar").bold()
                    if !radar.recovery {
                        Text("Pausiert. BTC muss steigen und mehr als die Hälfte von mindestens zehn Vergleichspaaren muss im Plus liegen.")
                    } else if radar.laggards.isEmpty {
                        Text("Kein fallendes Paar bei breiter Erholung.")
                    } else {
                        Text("Trotz breiter Erholung im Minus").font(.caption)
                        list(radar.laggards)
                    }
                    if let problem = s.flowError { Text(problem).foregroundStyle(.orange) }
                } else {
                    Text("Zeitgleiche BTC-Vergleichsdaten fehlen.")
                }
                Text("Bis zu drei Paare je Richtung aus den Top 50. Nur Beobachtung.").font(.caption).foregroundStyle(.secondary)
            }.padding(.top,8).font(.subheadline).monospacedDigit()
        }
    }
}

// QF20 · #3269 · TS41 0530aeaa, offline snapshot
private enum QFReport {
    static let source = "02.01.2024 – 07.01.2025"
    static let synthetic = false
    static let weeks = 53
    static let positive: Double = 0.8532120119432163
    static let loss: Double = 0.2315
    static let drawdown: Double = 0.588990788339478
}

// QF50 · One complete snapshot, no account connection or actions.
// A flat arm must supply zero. A missing arm never counts as flat.
enum QF50Budget {
    enum Arm: CaseIterable, Hashable { case algo120, algo240, wld }
    struct Sample {
        let arm: Arm
        let gross: Double
        let observedAt: Date
    }
    enum Status: Equatable { case unknown, withinLimit, overLimit }

    static func assess(_ samples: [Sample], asOf: Date, maxAge: TimeInterval) -> Status {
        guard maxAge.isFinite, maxAge > 0, samples.count == Arm.allCases.count else { return .unknown }
        var seen = Set<Arm>()
        var total = 0.0
        for sample in samples {
            let age = asOf.timeIntervalSince(sample.observedAt)
            guard seen.insert(sample.arm).inserted, sample.gross.isFinite, sample.gross >= 0,
                  age.isFinite, age >= 0, age <= maxAge else { return .unknown }
            total += sample.gross
        }
        guard total.isFinite else { return .unknown }
        return total > 1_000 ? .overLimit : .withinLimit
    }
}

// Offline snapshot evaluator. No subscriptions, account changes or orders.
// Each arm supplies only its slice. Flat arms explicitly report zero with no lot.
struct QF60RiskMonitor {
    typealias Arm = QF50Budget.Arm
    struct Sample {
        let arm: Arm
        let lot: String?
        let gross: Decimal
        let openPnL: Decimal
        let observedAt: Date
    }
    enum Status: Equatable { case unknown, sharedLotConflict, overBudget, lossLocked, withinBudget }
    private(set) var lossLocked = false
    private var latest: Date?

    mutating func assess(_ samples: [Sample], asOf: Date, maxAge: TimeInterval) -> Status {
        guard let time = samples.first?.observedAt, maxAge.isFinite, maxAge > 0,
              samples.count == Arm.allCases.count else { return .unknown }
        let age = asOf.timeIntervalSince(time)
        guard age.isFinite, age >= 0, age <= maxAge else { return .unknown }
        if let latest, time < latest { return .unknown }
        var seen = Set<Arm>()
        var algoLots = Set<String>()
        var gross: Decimal = 0
        var algo: Decimal = 0
        var wld: Decimal = 0
        for sample in samples {
            guard seen.insert(sample.arm).inserted, sample.observedAt == time,
                  sample.gross.isFinite, sample.gross >= 0, sample.openPnL.isFinite else { return .unknown }
            if sample.gross == 0 {
                guard sample.lot == nil, sample.openPnL == 0 else { return .unknown }
                continue
            }
            guard let id = sample.lot, !id.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
                else { return .unknown }
            gross += sample.gross
            if sample.arm == .wld {
                wld += sample.openPnL
            } else {
                algoLots.insert(id)
                algo += sample.openPnL
            }
        }
        let portfolio = algo + wld
        guard gross.isFinite, algo.isFinite, wld.isFinite, portfolio.isFinite else { return .unknown }
        if gross == 0 && latest != time { lossLocked = false }
        latest = time
        if algo <= -10 || wld <= -10 || portfolio <= -10 { lossLocked = true }
        if lossLocked { return .lossLocked }
        if algoLots.count > 1 { return .sharedLotConflict }
        // 10 USDT / (5% + 50 bp), rounded down to cents.
        return gross > Decimal(18181) / 100 ? .overBudget : .withinBudget
    }
}

// QF70 · Keep one adapter for each uninterrupted account stream.
// The current account summaries lack synchronized lot IDs and mark PnL.
// No automatic source or actions are enabled.
struct QF70Portfolio {
    struct Summary {
        let status: QF60RiskMonitor.Status
        let observedAt: Date
        let gross: Decimal
        let remaining: Decimal
        let pnl: Decimal
    }

    private var monitor = QF60RiskMonitor()

    mutating func evaluate(_ samples: [QF60RiskMonitor.Sample], asOf: Date,
                           maxAge: TimeInterval) -> Summary? {
        let status = monitor.assess(samples, asOf: asOf, maxAge: maxAge)
        guard status != .unknown, let time = samples.first?.observedAt else { return nil }
        let gross = samples.reduce(Decimal.zero) { $0 + $1.gross }
        let pnl = samples.reduce(Decimal.zero) { $0 + $1.openPnL }
        let headroom = Decimal(10) - gross * (Decimal(55) / 1000)
        guard gross.isFinite, pnl.isFinite, headroom.isFinite else { return nil }
        // No available budget displayed when admission is blocked.
        return Summary(status: status, observedAt: time, gross: gross,
                       remaining: status == .withinBudget ? max(0, headroom) : 0, pnl: pnl)
    }
}

// QF80 · One offline monitor per portfolio. No notification or order API.
struct QF80Monitor {
    typealias Status = QF60RiskMonitor.Status
    enum Decision: Equatable {
        case unavailable, incomplete, gap, stale, unpaired, outOfOrder
        case clear, duplicate, candidate(Status)
    }
    private var lastSlot: Double?
    private var reported: [Status] = []

    mutating func evaluate(complete: Bool, marketAt: Date?, paperAt: Date?,
                           gap: Bool, risk: QF70Portfolio.Summary?, now: Date,
                           maxAge: TimeInterval) -> Decision {
        guard complete else { return .incomplete }
        guard !gap else { return .gap }
        guard let marketAt, let paperAt, let risk, risk.status != .unknown,
              maxAge.isFinite, maxAge > 0 else { return .unavailable }
        let stamps = [marketAt, paperAt, risk.observedAt]
        guard stamps.allSatisfy({ stamp in
            let age = now.timeIntervalSince(stamp)
            return age.isFinite && age >= 0 && age <= maxAge
        }) else { return .stale }
        let slot = floor(marketAt.timeIntervalSince1970 / 60)
        guard stamps.allSatisfy({ floor($0.timeIntervalSince1970 / 60) == slot }) else {
            return .unpaired
        }
        // Only a new validated minute may change the episode.
        if let lastSlot {
            if slot < lastSlot { return .outOfOrder }
            if slot == lastSlot { return .duplicate }
        }
        lastSlot = slot
        if risk.status == .withinBudget {
            reported.removeAll()
            return .clear
        }
        guard !reported.contains(risk.status) else { return .duplicate }
        reported.append(risk.status)
        return .candidate(risk.status)
    }
}

private struct QF80QualityView: View {
    var body: some View {
        List {
            Section("Datenverbindung") {
                Label("Live-Daten in der App fehlen", systemImage: "antenna.radiowaves.left.and.right.slash")
                Text("Die App erhält noch keine gemeinsamen Minutendaten für ALGO 120, ALGO 240 und WLD.")
                LabeledContent("Aktuelles Risiko", value: "Unbekannt")
                LabeledContent("Risikowarnungen für diese Prüfung", value: "Inaktiv")
            }
            Section("Vorwärtsprüfung") {
                LabeledContent("Beginn", value: "04.01.2027 · 00:00 UTC")
                LabeledContent("Zielintervall", value: "1 Minute")
                LabeledContent("Erforderliche Minutenpaare", value: "10.080 pro Woche")
                Text("Für jede Minute werden die Varianten mit und ohne ALGO-Gruppierung verglichen. Überlappende Aufnahmen zählen nur einmal. Fehlende oder ungültige Minuten verhindern die Wochenwertung.")
                Text("Eine bestätigte Vorwärtsrendite liegt in dieser Ansicht noch nicht vor.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            Section("Vorgesehene Warnprüfung") {
                Text("Marktpreise, Paper-Positionen und Risikostand müssen aktuell sein und zur selben UTC-Minute gehören.")
                Text("Bei Lücken bleibt die Warnprüfung gesperrt. Erst ein gültiger Stand innerhalb des Budgets setzt die Prüfung für denselben Warnfall zurück.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
        }
        .navigationTitle("Datenqualität")
        .navigationBarTitleDisplayMode(.inline)
    }
}

private struct QF70RiskView: View {
    private func comparison(_ title: String, net: String, drawdown: String) -> some View {
        Section(title) {
            LabeledContent("Netto", value: "\(net) USDT")
            LabeledContent("Größter Rückgang", value: "\(drawdown) USDT")
        }
    }

    var body: some View {
        List {
            Section("Gemeinsames Stressbudget") {
                Label("Live-Prüfung inaktiv", systemImage: "bell.slash")
                LabeledContent("Verbleibendes Budget", value: "Unbekannt")
                Text("Für die Prüfung müssen ALGO 120, ALGO 240 und WLD gleichzeitig aktuelle Positionsgrößen und offene Ergebnisse melden. Die ALGO-Anteile brauchen eine gemeinsame Positionskennung.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            Section("Historischer Vergleich · 31.12.2026") {
                Text("39 Einstiegsanfragen mit derselben EWMA-Gewichtung und derselben Obergrenze von rund 181,82 USDT. Das Stressbudget von 10 USDT setzt 5 % Kursverlust und 0,5 % Schließungskosten voraus.")
                Text("Die Gruppierung teilt einen gemeinsamen ALGO-Einstieg auf beide Laufzeiten auf und verhindert weitere Einstiege, bis die Position geschlossen ist.")
            }
            comparison("Ohne ALGO-Gruppierung", net: "+14,50", drawdown: "7,07")
            comparison("Mit ALGO-Gruppierung", net: "+14,67", drawdown: "6,61")
            Section("Einordnung") {
                Text("Der größte offene Verlust betrug in beiden Varianten 2,62 USDT.")
                Text("Die einzige Abweichung war ein entfallener ALGO-120-Einstieg. Ohne diesen Fall ist das Ergebnis gleich. Die eingesetzten Beträge unterscheiden sich trotz gleicher Obergrenze. Die Rückgänge basieren auf minütlichen Markpreisen. Ausführungen sind nicht bestätigt.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
        }
        .navigationTitle("Portfoliorisiko")
        .navigationBarTitleDisplayMode(.inline)
    }
}

private struct QF60RiskView: View {
    var body: some View {
        List {
            Section("Historisches Modell · 31.12.2026") {
                Label("Live-Überwachung inaktiv", systemImage: "bell.slash").font(.headline)
                Text("ALGO 120 und 240 teilen sich bei gleichem Einstieg eine Position. Solange sie offen ist, kommt keine zweite ALGO-Position hinzu.")
                Text("Für ALGO und WLD zusammen sind 10 USDT als Verlustbudget angesetzt. Bei 5 % Kursverlust und 0,5 % Schließungskosten entspricht das auf Cent abgerundet 181,81 USDT Positionsvolumen.")
                Text("Bei 10 % Kursverlust plus Kosten wären es bereits 19,09 USDT. Die Modellrechnung löst keine Orders aus.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            Section("Größter offener Verlust im Portfolio") {
                LabeledContent("Bisheriges Limit mit EWMA", value: "17,12 USDT")
                LabeledContent("Gemeinsames Verlustbudget", value: "2,62 USDT")
                Text("Zeitgleiche Bewertung der offenen Positionen zu Markpreisen am Minutenschluss.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            Section("Größter Rückgang vom Höchststand") {
                LabeledContent("Bisheriges Limit mit EWMA", value: "33,08 USDT")
                LabeledContent("Gemeinsames Verlustbudget", value: "6,61 USDT")
                Text("Enthält auch abgeschlossene Trades. Verluste innerhalb einer Minute können höher sein.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            Section("Ergebnis der 39 Modellabschlüsse") {
                LabeledContent("Bisheriges Limit mit EWMA", value: "+61,70 USDT")
                LabeledContent("Gemeinsames Verlustbudget", value: "+14,67 USDT")
                Text("Das neue Budget verringert auch das eingesetzte Kapital. Die historischen Ausführungspreise sind nicht bestätigt.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            Section("Vorgesehene Warnregel") {
                Text("Ab 10 USDT offenem Verlust bei ALGO, WLD oder im gesamten Portfolio bleibt der Einstieg im Prüfmodell gesperrt, bis alle Positionen geschlossen sind.")
                Text("Fehlende oder veraltete Daten heben die Sperre nicht auf.")
            }
        }
        .navigationTitle("Gemeinsames Verlustlimit")
        .navigationBarTitleDisplayMode(.inline)
    }
}

private struct QF50RiskView: View {
    var body: some View {
        List {
            Section("Historisches Modell · 31.12.2026") {
                Label("Automatische Überwachung inaktiv", systemImage: "bell.slash")
                    .font(.headline)
                Text("ALGO 120, ALGO 240 und WLD teilen sich im Modell 1.000 USDT Positionsvolumen. EWMA passt die Größe anhand früherer Abschlüsse an.")
                Text("10.515 Kursminuten über beide Märkte, davon elf ohne Umsatz. Die Modellpreise sind keine bestätigten Ausführungen. Für WLD wurde der Verlauf in der letzten 30-Minuten-Kerze rekonstruiert. Innerhalb einer Minute können höhere Verluste aufgetreten sein.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            Section("Größter Rückgang vom Höchststand") {
                LabeledContent("Nur Limit", value: "38,45 USDT")
                LabeledContent("Limit und EWMA", value: "33,57 USDT")
                Text("Bewertung zum Minutenschluss einschließlich offener Positionen.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            Section("Größter offener Kursverlust") {
                LabeledContent("Nur Limit", value: "14,39 USDT")
                LabeledContent("Limit und EWMA", value: "16,90 USDT")
                Text("Die offenen Positionen werden jeweils zur selben Minute bewertet. Mit EWMA fiel der größte offene Verlust höher aus, obwohl der Rückgang vom Höchststand kleiner war.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            Section("Stressfall mit Limit und EWMA") {
                LabeledContent("Größter Modellverlust", value: "105,00 USDT")
                Text("Angenommen sind 10 % gegen jede Position und 0,5 % Schließungskosten auf das Einstiegsvolumen. Das ist keine Liquidationsprognose.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
        }
        .navigationTitle("Zwischenverluste")
        .navigationBarTitleDisplayMode(.inline)
    }
}

// QF40 · Frozen paper study #3293. No account data or order controls.
private struct QF40BudgetView: View {
    var body: some View {
        List {
            Section("Historisches Modell · 31.12.2026") {
                Label("Rot · Modell über der Vergleichsgrenze", systemImage: "exclamationmark.octagon.fill")
                    .foregroundStyle(.red).font(.headline)
                LabeledContent("Gemeinsame Grenze", value: "1.000 USDT")
                LabeledContent("Spitze im Original", value: "2.100 USDT")
                LabeledContent("Über der Grenze", value: "24,75 Std.")
                LabeledContent("Spitze mit Begrenzung", value: "1.000 USDT")
                Text("Die Grenze gilt für das gesamte Positionsvolumen. Sie begrenzt den möglichen Verlust nicht direkt.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            Section("Ursprüngliche Positionsgrößen") {
                LabeledContent("ALGO 120", value: "1.000 USDT")
                LabeledContent("ALGO 240", value: "1.000 USDT")
                LabeledContent("WLD", value: "100 USDT")
                Text("Beide ALGO-Strategien teilen sich im Vergleich eine Grenze von 1.000 USDT. Gegenläufige Positionen zählen jeweils voll.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            Section("Gemeinsames Limit im Modell") {
                LabeledContent("Netto mit Limit", value: "+63,09 USDT")
                LabeledContent("Mit zusätzlicher EWMA-Skalierung", value: "+61,70 USDT")
                Text("Der größte Rückgang aus abgeschlossenen Trades sank mit der Skalierung von 23,56 auf 18,78 USDT. Verluste während offener Positionen fehlen.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            Section("Verlauf der letzten Abschlüsse") {
                Label("Gelb · WLD beobachten", systemImage: "exclamationmark.triangle.fill")
                    .foregroundStyle(.orange)
                Text("WLD im Schnitt je Trade von +0,99 auf −1,44 USDT im Vergleich der letzten beiden Fünfergruppen. Die offene Position ist ausgenommen.")
                Text("ALGO 120 hat neun und ALGO 240 acht Abschlüsse. Für den Vergleich sind je zehn nötig.")
            }
            Section("Aussagekraft") {
                Label("Gelb · Ausführung ungeklärt", systemImage: "exclamationmark.triangle.fill")
                    .foregroundStyle(.orange).font(.headline)
                Text("39 Modellabschlüsse und eine offene WLD-Position. Die Stichproben sind klein. Tatsächliche Ausführungspreise und Zeitpunkte sind nicht belegt.")
                Text("Nur historische Simulation. Keine Live-Daten, keine Änderung der Bots und keine Handelsfreigabe.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
        }
        .navigationTitle("Risikobudget")
        .navigationBarTitleDisplayMode(.inline)
    }
}

private struct TS70EvidenceView: View {
    var body: some View {
        List {
            Section("Historische Prüfung · 31.12.2026") {
                Label("Ausführung offen", systemImage: "clock")
                Text("Für 39 abgeschlossene Modelltrades fehlen zeitgenaue Geld- und Briefkurse mit verfügbarer Menge. Eine WLD-Position war noch offen.")
                Text("Seit Auswahl der Prüfregeln liegen noch keine vollständigen neuen Wochen vor.").foregroundStyle(.secondary)
            }
            Section("Zeit nach dem Modelleinstieg") {
                Text("ALGO 120 · 9 Einstiege · 26,93 Min.")
                Text("ALGO 240 · 8 Einstiege · 25,61 Min.")
                Text("WLD · 22 Einstiege · 14,04 Min.")
                Text("Median bis zur Ausgabe des ALGO-Laufs bzw. zur ersten protokollierten WLD-Signalbeobachtung. Die Zeitpunkte messen unterschiedliche Schritte.").font(.footnote)
                Text("Beide ALGO-Konten waren im Modell 17 Std. 15 Min. gleichzeitig investiert.")
            }
            Section("RE134 und feste ETF-Quote") {
                Text("2020 bis November 2026 · Basiskosten · 1 Tag Verzögerung")
                Text("RE134 · 5,78 % pro Jahr · 6,15 % maximaler Rückgang")
                Text("RE81 · 4,79 % pro Jahr · 7,23 % maximaler Rückgang")
                Text("Bei nachträglich auf 5 % angeglichener Jahresvolatilität lag RE134 in 8 von 8 Szenarien bei der Rendite vorn und in 6 von 8 beim Rückgang.")
                Text("Die Gewichtung setzt Kenntnis des gesamten Zeitraums voraus. Die Szenarien verwenden dieselben Kursreihen. Keine Handelsfreigabe.").font(.footnote)
            }
        }
        .navigationTitle("Strategieprüfung")
    }
}

private struct TS80EvidenceView: View {
    var body: some View {
        List {
            TS90EvidenceSections()
            Section("Prüfstand 31.12.2026 · keine Live-Daten") {
                Label("Vorwärtsnachweis offen", systemImage: "clock")
                Text("0 unabhängig belegte Abschlüsse seit Prüfstart. Die Rendite ist noch unbekannt.")
                Text("Die beiden Orderbuchproben waren keinem Handelssignal zugeordnet.")
            }
            Section("OKX · 07:50 UTC · beste Preisstufe") {
                Text("ALGO · 1.000 USDT").font(.headline)
                Text("850 Kontrakte benötigt. 3 zum Kauf und 532 zum Verkauf verfügbar. Spread 2,55 Basispunkte.")
                Text("WLD · 100 USDT").font(.headline)
                Text("388 Kontrakte benötigt. Beide Seiten hatten ausreichend Menge. Spread 3,89 Basispunkte.")
                Text("Einzelaufnahme ohne Ausführungsbestätigung. Weitere Preisstufen wurden nicht gemessen.").font(.footnote)
            }
            Section("RE134 · Risiko vorab geschätzt") {
                Text("Januar 2021 bis November 2026 · Basiskosten · erste Eröffnung")
                Text("RE134 · 6,12 % pro Jahr · 5,11 % Volatilität · 6,03 % maximaler Rückgang")
                Text("Feste ETF-Quote · 4,78 % pro Jahr · 5,26 % Volatilität · 8,81 % maximaler Rückgang")
                Text("5 % Zielvolatilität aus 252 früheren Tagesrenditen. RE134 lag in acht verwandten historischen Vergleichen vorn.").font(.footnote)
            }
        }
        .navigationTitle("Ausführungsqualität")
    }
}

enum TS90Evidence {
    static func budgetStatus(peak: Double?, limit: Double) -> String {
        guard let peak, peak.isFinite, peak >= 0, limit.isFinite, limit > 0 else {
            return "Belegung unbekannt"
        }
        return peak > limit ? "Budget überschritten" : "Im Nominalrahmen"
    }
}

private struct TS90EvidenceSections: View {
    var body: some View {
        Group {
            Section("Prüfkriterien · 31.12.2026") {
                Label("Keine Handelsfreigabe", systemImage: "lock")
                Text("ALGO und WLD · Die Stichproben zeigen verfügbare Mengen. Für eine Bewertung fehlen zeitlich zugeordnete Signale, Ausführungen und Kosten.")
                Text("RE134 · Die bisher geforderten 12 % Jahresrendite wurden verfehlt.")
                Text("Momentum · Das Ergebnis ohne die fünf besten Wochen und die statistische Untergrenze verfehlten die Vorgaben.")
            }
            Section("Orderbuchtiefe · 07:52 UTC") {
                Text("ALGO · 850 Kontrakte über 4 Kauf- oder 5 Verkaufsstufen. WLD · 389 Kontrakte auf der ersten Stufe.")
                Text("Separate Aufnahme mit 20 Preisstufen je Seite. Ohne Börsenbestätigung bleibt der Ausführungspreis unbekannt.").font(.footnote)
            }
            Section("RE134 und die defensive Alternative") {
                Text("Januar 2021 bis November 2026 · Erste Eröffnung · 5 % Zielvolatilität")
                Text("Jahresrendite nach Basiskosten").font(.headline)
                Text("RE134 6,12 % · ETF-Mix mit 50 % Cash 5,87 % · SPY und Gold 5,58 %")
                Text("Bei höheren Kosten").font(.headline)
                Text("Aus 1.000 USD wurden mit RE134 1.389,12 USD und mit dem ETF-Mix 1.388,58 USD. Der Abstand betrug nur 0,54 USD.")
                Text("Maximaler Rückgang im Stresstest · RE134 6,47 % · ETF-Mix 8,47 %")
                Text("Der ETF-Mix teilt die investierte Hälfte gleich auf SPY, QQQ und GLD auf. Die andere Hälfte erhält Zinsen. Alle Ergebnisse sind historisch.").font(.footnote)
            }
            Section("Momentum und Paperkonten · Dezember 2026") {
                Label(TS90Evidence.budgetStatus(peak: 2000, limit: 1000), systemImage: "exclamationmark.triangle")
                Text("Mit einem Momentum-Korb von 1.000 USDT stieg das gemeinsame Nominal im Modell auf bis zu 3.100 USDT. Mit der Begrenzung für ALGO und WLD waren es noch 2.000 USDT.")
                Text("In den verfügbaren Abschnitten der drei abgeschlossenen Momentum-Wochen lagen beide Varianten 140 Std. 45 Min. über dem gemeinsamen Limit von 1.000 USDT.")
                Text("Nur geschlossene Paperpositionen. Die Woche ab 29. Dezember ist separat. Das Nominal misst die Belegung, keine Verlusthöhe.").font(.footnote)
            }
        }
    }
}

private struct PhaseHistoryView: View {
    let history:[ObservedPhase]
    var body: some View {
        VStack(alignment:.leading,spacing:10) {
            Label("Phasenverlauf",systemImage:"clock.arrow.circlepath").font(.headline)
            Text("Zuletzt erfasst · Wiener Zeit").font(.caption).foregroundStyle(.secondary)
            if history.isEmpty {
                Text("Keine Beobachtungen verfügbar")
            }
            ForEach(Array(history.suffix(12).reversed())) { row in
                let phase = PhaseChoice(rawValue:row.name) ?? .unknown
                HStack {
                    Circle().fill(phase == .bull ? mint : phase == .bear ? coral : Color.secondary)
                        .frame(width:8,height:8)
                    Text(phase.title)
                    Spacer()
                    Text(dateText(Date(timeIntervalSince1970:row.id/1000))).foregroundStyle(.secondary)
                }.font(.subheadline).monospacedDigit().accessibilityElement(children:.combine)
            }
        }.frame(maxWidth:.infinity,alignment:.leading).panel()
    }
}

private struct PhaseReturnsView: View {
    let samples:[DailyReturn]
    let now: Date
    @State private var expanded = false
    var body: some View {
        DisclosureGroup("Depot nach Marktphase",isExpanded:$expanded) {
            if expanded {
                let end = now.timeIntervalSince1970 * 1000
                let history = ObservedPhase.history(PhaseStamp.archive + PhaseStamp.cached(),through:end)
                let result = PhaseChanges(samples,history:history,through:end)
                VStack(alignment:.leading,spacing:10) {
                    Text("Ø Änderung des USD-Depotwerts je Stundenpaar (%)").font(.caption.bold())
                    if result.changes.isEmpty {
                        Text("Keine zusammenhängenden Stundenpaare").font(.caption)
                    }
                    ForEach([PhaseChoice.bull,.sideways,.bear,.unknown],id:\.self) { phase in
                        if let row = result.changes[phase.rawValue] {
                            HStack {
                                Text(phase.title)
                                Text("× \(row.count)").foregroundStyle(.secondary)
                                Spacer()
                                Text(number(row.mean,"%",signed:true)).bold().foregroundStyle(tone(row.mean))
                            }.monospacedDigit().accessibilityElement(children:.combine)
                        }
                    }
                    if result.skipped > 0 {
                        Text("Wegen Lücken ausgelassene Übergänge · \(result.skipped)").foregroundStyle(.orange)
                    }
                    Text("Phase vor dem ersten Depotstand jedes Paars. Die Stände sind zur vollen Stunde höchstens 15 Minuten alt. Ein- und Auszahlungen sind enthalten.")
                        .font(.caption).foregroundStyle(.secondary)
                }.padding(.top,8)
            }
        }.font(.subheadline)
    }
}

private struct MatchedPhasePanel: View {
    let rows:[HourlyComparison]
    @Environment(\.dynamicTypeSize) private var size

    private func comparison(_ name:String,_ p:Double,_ b:Double) -> some View {
        let layout = size.isAccessibilitySize ? AnyLayout(VStackLayout(alignment:.leading)) : AnyLayout(HStackLayout())
        return layout {
            Text(name).font(.caption.bold()).frame(maxWidth:.infinity,alignment:.leading)
            Text("Depot " + number(p,"%",signed:true)).foregroundStyle(mint)
            Text("BTC " + number(b,"%",signed:true)).foregroundStyle(.orange)
        }.font(.caption).monospacedDigit().accessibilityElement(children:.combine)
    }

    var body: some View {
        let stamps = PhaseStamp.archive + PhaseStamp.cached()
        let end = (rows.last?.id.timeIntervalSince1970 ?? 0) * 1000
        let stats = MatchedPhaseStats(rows,history:ObservedPhase.history(stamps,through:end))
        VStack(alignment:.leading,spacing:10) {
            Divider()
            if stats.pairs == 0 {
                Text("Keine zusammenhängenden Stundenpaare für den Vergleich.").font(.caption)
            } else {
                Text("Ø Änderung je Stundenpaar").font(.subheadline.bold())
                ForEach([PhaseChoice.bull,.sideways,.bear,.unknown],id:\.self) { phase in
                    if let pair = stats.changes[phase.rawValue] {
                        comparison(phase.title + " · " + String(pair.portfolio.count),pair.portfolio.mean,pair.bitcoin.mean)
                    }
                }
                Divider()
                comparison("Max. Drawdown",0-stats.portfolioLoss,0-stats.bitcoinLoss)
                Text("Gleiche Stunden für beide Reihen. Maßgeblich ist die vor dem ersten Depotstand bekannte Phase. Der Drawdown misst den größten Rückgang vom Hoch der Stundenschlüsse. Nach jeder Datenlücke wird das Hoch neu bestimmt.")
                    .font(.caption2).foregroundStyle(.secondary)
            }
        }
    }
}

private struct CockpitRiskStrip: View {
    @EnvironmentObject private var session: Session
    @Environment(\.dynamicTypeSize) private var size
    @State private var trail = CockpitRisk()
    @State private var expanded = false
    let now: Date
    private var reading: CockpitRisk.Point? {
        guard session.valid && !session.hidden,
              let value = RiskPlot.nearest(session.depot,now:now,failed:session.depotFailed) else { return nil }
        return CockpitRisk.Point(id:value.time,distance:value.row.distance,
                                  instrument:value.row.symbol+" "+value.row.side,source:value.source)
    }
    var body: some View {
        let current = reading
        DisclosureGroup(isExpanded:$expanded) {
            VStack(alignment:.leading,spacing:8) {
                if let current {
                    Text(current.instrument + " · " + current.source + " · " + dateText(current.date) + " Wien")
                } else {
                    Text("Kein aktueller Abstand verfügbar.").foregroundStyle(.secondary)
                }
                if trail.points.count >= 2 {
                    Chart(trail.points) { point in
                        PointMark(x:.value("Zeit",point.date),y:.value("Abstand in Prozent",point.distance))
                            .symbolSize(24)
                            .foregroundStyle(point.distance < Double(session.liquidationPct) ? coral : mint)
                            .accessibilityLabel(Text(point.instrument + " " + dateText(point.date)))
                            .accessibilityValue(Text(number(point.distance,"%")))
                    }.frame(height:96)
                        .chartXAxis { AxisMarks(values:.automatic(desiredCount:3)) }
                        .environment(\.timeZone,vienna)
                    if let low = trail.points.min(by:{ $0.distance < $1.distance }) {
                        Text("Tiefster Abstand · " + number(low.distance,"%") + " · " + low.instrument + " · " + dateText(low.date))
                    }
                } else {
                    Text("Verlauf ab zwei Messungen").foregroundStyle(.secondary)
                }
                Text("Je Messung der kleinste gemeldete Abstand zur Liquidation. Positionen und Quellen können wechseln. Bis zu 60 Messungen in dieser Ansicht, ohne Speicherung.").foregroundStyle(.secondary)
                NavigationLink { RiskOverview() } label: { Label("Risikoprüfung",systemImage:"shield") }
            }.font(.caption).padding(.top,6)
        } label: {
            let layout = size.isAccessibilitySize ? AnyLayout(VStackLayout(alignment:.leading)) : AnyLayout(HStackLayout())
            layout {
                Label("Liquidationsabstand",systemImage:"waveform.path.ecg").frame(maxWidth:.infinity,alignment:.leading)
                if let current {
                    Text(limitText(current.distance,session.liquidationPct)).monospacedDigit()
                        .foregroundStyle(current.distance < Double(session.liquidationPct) ? coral : Color.primary)
                } else { Text("Offen").foregroundStyle(.secondary) }
            }.font(.subheadline.bold()).frame(minHeight:44)
        }.onChange(of:current,initial:true) { _,value in trail.record(value) }
    }
}
