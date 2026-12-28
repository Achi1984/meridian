import SwiftUI
import Charts

private let mint = Color(red: 0.32, green: 0.92, blue: 0.74)
private let coral = Color(red: 1, green: 0.42, blue: 0.51)
private let navy = Color(red: 0.037, green: 0.065, blue: 0.105)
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
extension View {
    func panel() -> some View {
        padding(16).background(.white.opacity(0.055),in: RoundedRectangle(cornerRadius: 20))
    }
}
@main struct MeridianAchi: App {
    @StateObject private var session = Session()
    @Environment(\.scenePhase) private var phase
    var body: some Scene {
        WindowGroup {
            ZStack {
                navy.ignoresSafeArea()
                if session.opened { Dashboard() } else { Login() }
                if phase != .active { navy.ignoresSafeArea().overlay(Brand()) }
            }
            .environmentObject(session)
            .preferredColorScheme(.dark)
            .tint(mint)
            .onChange(of: phase) { _, value in
                if value == .active && session.opened { Task { await session.refresh() } }
            }
            .task(id: phase) {
                guard phase == .active else { return }
                while !Task.isCancelled {
                    do { try await Task.sleep(for: .seconds(15)) } catch { return }
                    if session.opened && Date().timeIntervalSince(session.last ?? .distantPast) >= 300 {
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
    @State private var password = ""
    @State private var save = false
    @State private var notice = ""
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                Brand().padding(.top, 70)
                Text("Willkommen zurück").font(.largeTitle.bold())
                Text("Dein persönlicher Lesezugang").foregroundStyle(.secondary)
                SecureField("Meridian-Passwort", text: $password)
                    .textContentType(.password).textInputAutocapitalization(.never).panel()
                Toggle("Mit Face ID oder Touch ID entsperren", isOn: $save)
                Text("Optional im Schlüsselbund dieses Geräts speichern. Automatische Sperre nach 15 Minuten.").font(.footnote).foregroundStyle(.secondary)
                Button {
                    let value = password
                    password = ""
                    Task { await s.login(value,save: save) }
                } label: {
                    Text("Öffnen").fontWeight(.bold).frame(maxWidth: .infinity).padding(.vertical,7)
                }.buttonStyle(.borderedProminent).foregroundStyle(navy).disabled(password.isEmpty || s.busy)
                Button { Task { await s.login(nil, save: false) } } label: {
                    Label("Biometrisch entsperren",systemImage: "faceid")
                }.disabled(s.busy)
                Button("Gespeicherten Zugang entfernen") {
                    notice = Vault.remove() ? "Zugang entfernt." : "Entfernen fehlgeschlagen."
                }.font(.footnote).disabled(s.busy)
                if s.busy { ProgressView() }
                Text(s.error.isEmpty ? notice : s.error).foregroundStyle(.orange)
            }.padding(24)
        }
        .background(LinearGradient(colors: [mint.opacity(0.11),navy], startPoint: .topTrailing,endPoint: .center))
    }
}

struct Dashboard: View {
    @EnvironmentObject var s: Session
    var body: some View {
        TabView {
            page("Home", "house.fill") { Home() }
            page("Bots", "cpu") { Bots() }
            page("Märkte", "chart.xyaxis.line") { PulsePanel(expanded: true); Market() }
            page("Research", "flask") { Research() }
            page("Alerts", "bell") { Alerts() }.badge(s.reports["watch"]?.alarms.count ?? 0)
        }
    }
    private func page<Content: View>(_ name: String,_ icon: String,@ViewBuilder content: () -> Content) -> some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading,spacing: 16) {
                    HStack {
                        Brand()
                        Spacer()
                        Button { s.hidden.toggle() } label: { Image(systemName: s.hidden ? "eye.slash" : "eye").frame(width: 44,height: 44) }.accessibilityLabel("Sichtschutz")
                        Button { s.lock() } label: { Image(systemName: "lock").frame(width: 40,height: 44) }.accessibilityLabel("Sperren")
                    }
                    HStack {
                        Text("PAPER").foregroundStyle(mint).bold()
                        Spacer()
                        if s.busy { ProgressView() }
                        Text(s.last.map { "Abruf " + dateText($0) } ?? "Noch kein Abruf")
                    }.font(.caption).foregroundStyle(.secondary)
                    if !s.error.isEmpty { Text(s.error).foregroundStyle(.orange) }
                    if !s.missing.isEmpty { Text("Teilabruf · \(s.missing.count) Quellen fehlen oder sind veraltet").foregroundStyle(.orange).font(.footnote) }
                    content()
                }.padding(.horizontal,18).padding(.bottom,20).frame(maxWidth:.infinity,alignment:.leading)
            }
            .background(LinearGradient(colors:[Color(red:0.065,green:0.15,blue:0.18),navy],startPoint:.topTrailing,endPoint:.center).ignoresSafeArea())
            .refreshable { await s.refresh(force: true) }
            .navigationTitle(name).navigationBarTitleDisplayMode(.inline)
        }.tabItem { Label(name,systemImage:icon) }
    }
}

struct Home: View {
    @EnvironmentObject var s: Session
    var body: some View {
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
                }.panel().foregroundStyle(.white)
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
                Text("Tagesbericht").bold()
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

struct Market: View {
    @EnvironmentObject var s: Session
    @State private var coin = "BTC"
    @State private var hours = 24
    var body: some View {
        VStack(spacing:12) {
            Picker("Spotmarkt",selection:$coin) { Text("BTC / USDT").tag("BTC"); Text("ETH / USDT").tag("ETH") }.pickerStyle(.segmented)
            let rows = bars()
            if let last = rows.last {
                let low = rows.map(\.low).min() ?? 0
                let high = rows.map(\.high).max() ?? 1
                HStack { Text(number(last.close,"USDT")).bold(); Spacer(); Text("Binance Spot").font(.caption).foregroundStyle(.secondary) }
                Chart(rows) { c in
                    let color = c.close >= c.open ? mint : coral
                    RuleMark(x:.value("Zeit",c.id),yStart:.value("Tief",c.low),yEnd:.value("Hoch",c.high)).foregroundStyle(color)
                    RectangleMark(x:.value("Zeit",c.id),yStart:.value("Von",min(c.open,c.close)),yEnd:.value("Bis",max(c.open,c.close)),width:.fixed(6)).foregroundStyle(color)
                }
                .chartYScale(domain:low...max(low+0.01,high))
                .frame(height:168)
                .animation(.easeInOut(duration:0.23),value:hours)
                .accessibilityLabel("Spotkurs in USDT")
                Text("Bis "+dateText(last.id.addingTimeInterval(hours == 24 ? 3600 : 21600))+" Wien").font(.caption).foregroundStyle(.secondary)
                Picker("Zeitraum",selection:$hours) { Text("24 Stunden").tag(24); Text("7 Tage").tag(168) }.pickerStyle(.segmented)
                HStack {
                    ForEach(["Short","BTC","ETH"],id:\.self) { key in
                        let result = change(key)
                        VStack(spacing:5) {
                            Text(key == "Short" ? "BTC Short" : key).font(.caption).foregroundStyle(.secondary)
                            Text(s.hidden ? "••••" : number(result,"%",signed:true)).foregroundStyle(tone(result)).font(.subheadline.bold())
                        }.frame(maxWidth:.infinity)
                    }
                }.panel()
                Text("Short realisiert, BTC und ETH als Kursänderung im selben Zeitraum.").font(.caption).foregroundStyle(.secondary)
            } else { Text("Keine zeitgleichen Kursdaten.").foregroundStyle(.secondary) }
        }
    }
    private func bars() -> [Candle] {
        let data = Array((s.market[coin] ?? []).suffix(hours))
        guard hours == 168, data.count == 168 else { return data }
        return stride(from:0,to:168,by:6).map { i in
            let part = data[i..<(i+6)]
            return Candle(id:data[i].id,open:data[i].open,high:part.map(\.high).max()!,low:part.map(\.low).min()!,close:data[i+5].close)
        }
    }
    private func change(_ key: String) -> Double? {
        if key == "Short" {
            guard let a=s.short, let through=a.through, let trades=a.trades, let net=a.net else { return nil }
            let delta = trades.filter { $0.at > through-Double(hours)*3600000 }.map(\.net).reduce(0,+)
            let initial = 1000+net-delta
            return initial > 0 ? delta/initial*100 : nil
        }
        guard let rows=s.market[key],let first=rows.suffix(hours).first,let last=rows.last else { return nil }
        return (last.close/first.open-1)*100
    }
}
struct BotRow: View {
    @EnvironmentObject var s: Session
    let a: Account
    private var warnings: [String] { s.reports["watch"]?.warnings(for: a.id) ?? [] }
    var body: some View {
        HStack {
            NavigationLink {
                List {
                    if !warnings.isEmpty {
                        Section("Abgleich offen") {
                            ForEach(Array(warnings.enumerated()), id: \.offset) { _, value in
                                Label(s.hidden ? "••••" : value, systemImage: "exclamationmark.triangle").foregroundStyle(.orange)
                            }
                            if let watch = s.reports["watch"] { Text("Wächter vom " + dateText(watch.date) + " Wien").font(.caption) }
                            Text("Angezeigt wird der gemeldete Wert ohne Korrektur.").font(.footnote)
                        }
                    }
                    if a.trades != nil {
                        Section { Performance(account: a) }.listRowInsets(EdgeInsets())
                    }
                    if let daily = a.daily, !s.hidden {
                        Section { DailyChart(series: daily, cost: a.costPct) }
                    }
                    Section(a.name) {
                        LabeledContent("Gruppe",value:a.group)
                        LabeledContent("Stand Wien",value:dateText(a.date))
                        LabeledContent("Ergebnis",value:s.hidden ? "••••" : number(a.net,a.unit,signed:true))
                        LabeledContent("Kontowert",value:s.hidden ? "••••" : number(a.equity,a.unit))
                        if let base = a.initial {
                            LabeledContent("Startkapital", value: s.hidden ? "••••" : number(base, a.unit))
                        }
                        if a.group == "V12" {
                            LabeledContent("Gemeldete Kosten", value: s.hidden ? "••••" : number(a.reportedCost, a.unit))
                            LabeledContent("Max. Drawdown", value: s.hidden ? "••••" : number(a.maxDD, "%"))
                            Text("– bedeutet nicht ausgewiesen. Kosten werden nicht erneut abgezogen.").font(.caption)
                        }
                        LabeledContent("Offen",value:a.open.map { String($0) } ?? "–")
                        LabeledContent("Abgeschlossen",value:a.closed.map { String($0) } ?? "–")
                        if let note=a.note,!note.isEmpty { Text(s.hidden ? "••••" : note) }
                    }
                }.navigationTitle("Details")
            } label: {
                HStack {
                    VStack(alignment:.leading,spacing:4) {
                        Text(a.name).fontWeight(.semibold).foregroundStyle(.white)
                        if !warnings.isEmpty {
                            Label("Abgleich offen", systemImage: "exclamationmark.triangle").font(.caption).foregroundStyle(.orange)
                        }
                        Text(a.group+" · "+dateText(a.date)).font(.caption).foregroundStyle(.secondary)
                    }
                    Spacer()
                    Text(s.hidden ? "••••" : number(a.net,a.unit,signed:true)).font(.subheadline.bold()).foregroundStyle(tone(a.net))
                }
            }
            Button { s.star(a.id) } label: {
                Image(systemName:s.favorites.contains(a.id) ? "star.fill":"star").foregroundStyle(.yellow).frame(width:44,height:44)
            }.accessibilityLabel("Favorit "+a.name)
        }.padding(.vertical,2)
    }
}
struct Bots: View {
    @EnvironmentObject var s: Session
    @State private var search = ""
    @State private var group = "Alle"
    var body: some View {
        let items = s.accounts.filter { (group == "Alle" || group == $0.group) && (search.isEmpty || $0.name.localizedCaseInsensitiveContains(search)) }
        CompareLink()
        TextField("Bot suchen",text:$search).panel()
        HStack {
            Text("\(items.count) Einträge").bold()
            Spacer()
            Picker("Gruppe",selection:$group) {
                ForEach(["Alle"]+Set(s.accounts.map(\.group)).sorted(),id:\.self) { Text($0).tag($0) }
            }
        }
        LazyVStack(spacing:6) { ForEach(items) { BotRow(a:$0); Divider() } }
        Text("Enthält auch Archive, Demo, Signale und Vergleiche. Fehlende Beträge bleiben offen.").font(.caption)
    }
}
struct Research: View {
    @EnvironmentObject var s: Session
    @State private var phase = "forward"
    var body: some View {
        Picker("Testphase",selection:$phase) {
            Text("Forward").tag("forward"); Text("Holdout").tag("holdout"); Text("Stress").tag("stress")
        }.pickerStyle(.segmented)
        if let report=s.reports["research"] {
            Text("BTC-USDT · "+dateText(report.date)).foregroundStyle(.secondary)
            ForEach(report.rows.filter { $0.group == phase }.sorted { ($0.net ?? -Double.infinity) > ($1.net ?? -Double.infinity) }) { row in
                VStack(alignment:.leading,spacing:8) {
                    LabeledContent(row.name,value:s.hidden ? "••••" : number(row.net,row.unit,signed:true)).bold()
                    Text("Trades · "+(row.closed.map { String($0) } ?? "–"))
                    if !s.hidden { Text(row.note ?? "").foregroundStyle(.secondary) }
                }.panel()
            }
        } else { Text("Forschungsbericht fehlt.") }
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
            Text("Alarme · \(report.alarms.count)").font(.headline)
            ForEach(Array(report.alarms.enumerated()), id: \.offset) { _, value in
                Label(s.hidden ? "••••" : value, systemImage: "exclamationmark.triangle.fill").foregroundStyle(coral)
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
struct Alerts: View {
    @EnvironmentObject var s: Session
    @State private var olderOnly = false
    var body: some View {
        Text("Wächter").font(.title2.bold())
        if let r = s.reports["watch"] { WatchPanel(report: r) }
        else { Text("Kein Wächterbericht verfügbar.") }
        Text("Meldungen aus dem letzten Bericht. Keine Push-Nachrichten.").font(.footnote).foregroundStyle(.secondary)
        if !s.missing.isEmpty {
            Text("Abruf prüfen").bold()
            Text(s.missing.joined(separator:", ")).foregroundStyle(.orange)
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
                    Chart(result.points) { point in
                        LineMark(x: .value("Zeit", point.time), y: .value("USDT", point.balance))
                            .interpolationMethod(.stepEnd).foregroundStyle(tone(result.net))
                    }.chartYScale(domain: .automatic(includesZero: false)).frame(height: 140)
                    LabeledContent("Gebühren", value: number(result.sum(\.fee), "USDT"))
                    LabeledContent("Funding", value: number(result.sum(\.funding), "USDT", signed: true))
                    if account.id.hasPrefix("wld-breakout-forward:") {
                        LabeledContent("Slippage", value: number(result.sum(\.slip), "USDT"))
                    }
                    LabeledContent("Max. Drawdown", value: number(result.drawdown, "%"))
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
    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("MT · Rendite seit Start").font(.headline)
            Chart(series) { item in
                LineMark(x: .value("Tag", item.date), y: .value("Prozent", item.value)).foregroundStyle(mint)
            }.frame(height: 140)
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
                Text("\(Comparison.matched(s.reports["v12-winners140"]).count) Gruppen").font(.caption)
                Image(systemName: "chevron.right")
            }.panel()
        }
    }
}

struct ComparisonList: View {
    @EnvironmentObject var s: Session
    var body: some View {
        let groups = Comparison.matched(s.reports["v12-winners140"])
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                Text("Netto seit Start · Paper").font(.title2.bold())
                Text("Pro Gruppe gleiche Familie, gleiches Startkapital und identische Zeitpunkte für Start und Stand. Nur abgeglichene Salden mit mindestens einem Abschluss und Daten unter 24 Stunden.").font(.footnote)
                Text("Quellen erfassen Kosten und Funding unterschiedlich. Wenige Abschlüsse sind kein belastbarer Leistungsnachweis.").font(.footnote).foregroundStyle(.orange)
                if s.missing.contains("v12-winners140") { Text("Abruf fehlgeschlagen oder älter. Letzter verfügbarer Stand.").foregroundStyle(.orange) }
                if groups.isEmpty { Text("Derzeit keine passenden Vergleichspaare. Alle Konten findest du unter Bots.") }
                ForEach(groups) { group in
                    ComparisonCard(group: group)
                }
            }.padding()
        }.navigationTitle("V12 · Rangliste")
    }
}

struct ComparisonCard: View {
    @EnvironmentObject var s: Session
    let group: Comparison
    var body: some View {
        if let first = group.rows.first, let start = first.started {
            VStack(alignment: .leading, spacing: 10) {
                Text(s.hidden ? "••••" : number(first.initial,"USDT") + " je Konto").bold()
                Text(dateText(Date(timeIntervalSince1970: start / 1000)) + " – " + dateText(first.date) + " Wien").font(.caption)
                ForEach(group.rows) { row in
                    Divider()
                    Text(row.version ?? row.name).font(.headline)
                    Text(row.name).font(.caption).foregroundStyle(.secondary)
                    if !s.hidden {
                        Text(number(row.netPct,"%",signed:true) + " · " + number(row.net,"USDT",signed:true)).bold().foregroundStyle(tone(row.net))
                        Text("Kosten " + number(row.reportedCost,"USDT") + " · Max. Drawdown " + number(row.maxDD,"%")).font(.caption)
                    }
                    Text("Abschlüsse \(row.closed ?? 0)").font(.caption)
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
                let stale = pulse.stale(fetched: report.date, now: context.date)
                VStack(alignment: .leading, spacing: 12) {
                    HStack {
                        Text("Marktbarometer").font(.headline)
                        Spacer()
                        Text("0–100").font(.caption).foregroundStyle(.secondary)
                    }
                    if stale || s.missing.contains("barometer") {
                        Label(stale ? "Veralteter Stand" : "Letzter Abruf fehlgeschlagen", systemImage: "clock.badge.exclamationmark")
                            .font(.subheadline).foregroundStyle(.orange)
                    }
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
                            Text(pulse.title).font(.title3.bold())
                            Text("Frühe Erholung · \(pulse.passed)/4").font(.subheadline)
                            Text("\(pulse.count) Altcoins · BTC").font(.caption).foregroundStyle(.secondary)
                        }
                    }
                    Text("Tagesdaten bis \(pulse.asof) UTC").font(.caption).foregroundStyle(.secondary)
                    if expanded {
                        PulseDetails(pulse: pulse, fetched: report.date)
                    } else {
                        DisclosureGroup("Erholungskriterien") {
                            PulseDetails(pulse: pulse, fetched: report.date)
                        }
                    }
                }.panel()
            }
        } else if !s.busy {
            Label("Marktbarometer derzeit nicht verfügbar", systemImage: "clock").font(.footnote)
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
