import SwiftUI

private let green = Color(red:0.22,green:0.88,blue:0.65)
private let red = Color(red:1,green:0.36,blue:0.44)
private let blue = Color(red:0.25,green:0.27,blue:0.79)
private let amber = Color(red:1,green:0.72,blue:0.33)
private let ink = Color(red:0.08,green:0.10,blue:0.18)
private let names = ["Home","Depot","Pionex","Ledger","OKX","Bots","Märkte","Alerts"]
private let tabs = [0,1,5,6,7]
private let icons = ["house.fill","wallet.pass.fill","cpu","chart.xyaxis.line","bell.fill"]
private let amounts = ["48.625","48.625","18.425","24.800","5.400"]
private let deltas = ["+726","+726","+432","+333","−39"]
private let returns = ["+1,52","+1,52","+2,40","+1,36","−0,72"]
private let captions = ["Gesamtvermögen","Gesamtvermögen","Eigenkapital","Bewerteter Bestand","Kontowert"]
private let allocation: [[Double]] = [[18425,24800,5400],[18425,24800,5400],[8600,5725,4100],[15100,7100,2600],[5400]]
private let categories = [["Pionex","Ledger","OKX"],["Pionex","Ledger","OKX"],["Spot","Margin","Frei"],["BTC","ETH","SOL"],["Spot"]]

@main struct DesignStudy: App {
    var body: some Scene { WindowGroup { Study() } }
}

struct Curve: Shape {
    let series: [Double]
    let fillArea: Bool
    func path(in r: CGRect) -> Path {
        var path = Path()
        guard series.count > 1 else { return path }
        let low = series.min() ?? 0
        let span = max(1,(series.max() ?? 0) - low)
        for (i,v) in series.enumerated() {
            let pt = CGPoint(x:r.width * CGFloat(i) / CGFloat(series.count-1), y:r.height * CGFloat(1-(v-low)/span))
            if i == 0 { path.move(to:pt) } else { path.addLine(to:pt) }
        }
        if fillArea {
            path.addLine(to:CGPoint(x:r.maxX,y:r.maxY))
            path.addLine(to:CGPoint(x:0,y:r.maxY))
            path.closeSubpath()
        }
        return path
    }
}

struct Study: View {
    @State private var theme = Int(ProcessInfo.processInfo.environment["STYLE"] ?? "0") ?? 0
    @State private var page = Int(ProcessInfo.processInfo.environment["PAGE"] ?? "0") ?? 0
    @State private var masked = false
    @State private var range = 0
    @State private var info = ""
    var light: Bool { theme == 1 }
    var compact: Bool { theme == 2 }
    var accent: Color { light ? blue : compact ? amber : green }
    var plus: Color { light ? Color(red:0.0,green:0.43,blue:0.31) : green }
    var minus: Color { light ? Color(red:0.73,green:0.12,blue:0.21) : red }
    var bg: Color { light ? Color(red:0.955,green:0.952,blue:0.935) : compact ? Color(white:0.045) : Color(red:0.032,green:0.068,blue:0.122) }
    var card: Color { light ? .white : compact ? Color(white:0.115) : Color(red:0.075,green:0.125,blue:0.19) }
    var colors: [Color] { light ? [blue,Color(red:0.06,green:0.58,blue:0.53),Color.orange] : [amber,green,Color(red:0.47,green:0.61,blue:1)] }
    func conceal(_ text: String) -> String { masked ? "••••" : text }
    func open(_ index: Int) { page = index; range = 0 }
    func surface<V: View>(_ color: Color? = nil, @ViewBuilder _ content: () -> V) -> some View {
        VStack(alignment:.leading,spacing:12) { content() }
            .padding(16).frame(maxWidth:.infinity,alignment:.leading)
            .background(color ?? card,in:RoundedRectangle(cornerRadius:compact ? 14 : 23,style:.continuous))
    }
    var body: some View {
        VStack(spacing:0) {
            header.padding(.horizontal,20).padding(.bottom,8)
            ScrollView {
                VStack(alignment:.leading,spacing:16) {
                    if page == 1 {
                        depot
                    } else if page <= 4 {
                        if compact && page != 3 && page != 4 { risk }
                        if light { circleHero } else { lineHero }
                        if page < 2 { accounts }
                        if page == 2 { if !compact { risk }; pionex }
                        if page == 3 { ledger }
                        if page == 4 { surface { metric("Spot","5.400 €"); metric("Stand","09:40 Uhr") } }
                        if !compact && (page < 2) { risk }
                        if page == 0 { paper }

                    } else if page == 5 {
                        paper
                        surface { metric("WLD Breakout","+11,51 USDT");metric("BTC Short","+47,71 USDT") }
                    } else if page == 6 {
                        surface { Text("Marktbarometer").bold();metric("Beispielwert","38 / 100");metric("Marktbreite","42 Coins") }
                    } else {
                        risk
                        surface { Text("Ledger").bold();Text("Bestände vor 2 Tagen bestätigt.").font(.subheadline) }
                    }
                }.frame(maxWidth:.infinity,alignment:.leading).padding(.horizontal,18).padding(.top,8).padding(.bottom,18)
            }.id(page).scrollIndicators(.hidden)
            navigation
        }
        .background(bg.ignoresSafeArea()).foregroundColor(light ? ink : Color.white)
        .preferredColorScheme(light ? .light : .dark).tint(accent).buttonStyle(.plain)
        .environment(\.locale,Locale(identifier:"de_AT"))
        .alert("Meridian Achi · Demo",isPresented:Binding(get:{!info.isEmpty},set:{ if !$0 {info = ""} })) {
            Button("Schließen") { info = "" }
        } message: { Text(info) }
    }
    var header: some View {
        HStack(spacing:9) {
            if (2...4).contains(page) {
                Button { open(1) } label: { Image(systemName:"chevron.left").frame(width:30,height:44) }.accessibilityLabel("Zurück zum Depot")
            }
            Menu {
                Button("A · Verlauf") { theme = 0 }
                Button("B · Verteilung") { theme = 1 }
                Button("C · Risiko") { theme = 2 }
            } label: {
                HStack(spacing:8) {
                    HStack(alignment:.bottom, spacing:2) {
                        ForEach(0..<5,id:\.self) { i in
                            Capsule().frame(width:4,height:CGFloat([10,14,9,13,16][i]))
                                .background(Rectangle().frame(width:1.4,height:CGFloat([18,21,17,21,23][i])))
                                .foregroundStyle(i.isMultiple(of:2) ? plus : minus)
                                .padding(.bottom,CGFloat([0,5,3,9,12][i]))
                        }
                    }
                    if page == 0 {
                        HStack(spacing:4) { Text("Meridian");Text("Achi").foregroundStyle(accent) }
                    } else { Text(names[page]) }
                }.font(.title3.bold()).lineLimit(1).minimumScaleFactor(0.75)
            }.accessibilityLabel("Design wechseln")
            Spacer()
            Text("DEMO").font(.caption2.bold()).tracking(1).padding(.horizontal,8).padding(.vertical,5).background(.secondary.opacity(0.13),in:Capsule())
            Button { masked.toggle() } label: { Image(systemName:masked ? "eye.slash" : "eye").frame(width:40,height:44) }.accessibilityLabel("Werte ausblenden")
        }
    }
    var navigation: some View {
        HStack(spacing:0) {
            ForEach(0..<5,id:\.self) { i in
                let selected = tabs[i] == (page >= 2 && page <= 4 ? 1 : page)
                Button { open(tabs[i]) } label: {
                    VStack(spacing:4) {
                        Image(systemName:icons[i]).font(.system(size:18,weight:.medium))
                        Text(names[tabs[i]]).font(.system(size:11,weight:.medium))
                    }.frame(maxWidth:.infinity).frame(height:52)
                    .foregroundStyle(selected ? accent : Color.secondary)
                    .background(selected ? accent.opacity(0.12) : Color.clear,in:Capsule())
                }
            }
        }.padding(5).background(card,in:Capsule()).padding(.horizontal,12).padding(.vertical,6)
    }
    var amount: some View {
        VStack(alignment:.leading,spacing:5) {
            Text(captions[page]).font(.subheadline).foregroundStyle(.secondary)
            Text(conceal(amounts[page]+",00 €")).font(.system(size:compact ? 34 : 40,weight:.bold,design:.rounded)).minimumScaleFactor(0.6).lineLimit(1)
            Text(conceal(deltas[page]+" €   "+returns[page]+" %")+"  ·  24 h").font(.subheadline.weight(.semibold)).foregroundStyle(page == 4 ? minus : plus)
        }
    }
    var lineHero: some View {
        VStack(alignment:.leading,spacing:14) {
            amount
            if !masked {
                if compact {
                    distribution
                } else {
                    graph
                    Picker("Zeitraum",selection:$range) {
                        ForEach(0..<4,id:\.self) { i in Text(["24 h","7 T","1 M","1 J"][i]).tag(i) }
                    }.pickerStyle(.segmented)
                }
            }
        }.padding(.horizontal,4).padding(.vertical,6)
    }
    var graph: some View {
        let data = [12.0,15,12,16,19,17,22,18,14,17,13,15,11,14,16,20,19,24,28,25,26,32,28,34,32,39,43,38,41,37,35,39,38,41,45,43,48,53,49,54]
        let series: [Double] = data.enumerated().map { i,x in
            let adjusted = sin(Double(i * (range+1))) * Double(range+page+1)
            return (page == 4 ? -x : x) + adjusted
        }
        let line = page == 4 ? minus : accent
        return VStack(spacing:6) {
            ZStack {
                VStack { Divider();Spacer();Divider();Spacer();Divider() }
                Curve(series:series,fillArea:true).fill(LinearGradient(colors:[line.opacity(0.29),line.opacity(0.01)],startPoint:.top,endPoint:.bottom))
                Curve(series:series,fillArea:false).stroke(line,style:StrokeStyle(lineWidth:2.6,lineCap:.round,lineJoin:.round))

            }.frame(height:100)
            HStack { Text(["Gestern","Vor 7 Tagen","Vor 1 Monat","Vor 1 Jahr"][range]);Spacer();Text("09:41 Uhr") }.font(.caption).foregroundStyle(.secondary)
        }.accessibilityLabel("Beispielverlauf")
    }
    var circleHero: some View {
        surface {
            HStack(spacing:8) {
                amount
                if !masked {
                    ZStack {
                        ForEach(categories[page].indices,id:\.self) { i in
                            let start = allocation[page].prefix(i).reduce(0,+)/allocation[page].reduce(0,+)
                            let end = allocation[page].prefix(i+1).reduce(0,+)/allocation[page].reduce(0,+)
                            Circle().trim(from:start,to:end-0.009).stroke(colors[i],lineWidth:14).rotationEffect(.degrees(-90))
                        }
                        Image(systemName:page==3 ? "lock.shield" : "chart.pie.fill").foregroundStyle(blue).font(.title2)
                    }.frame(width:96,height:96).padding(8)
                }
            }
            Divider()
            legend
        }
    }
    var legend: some View {
        HStack(spacing:6) {
            ForEach(categories[page].indices,id:\.self) { i in
                let pct = Int((100 * allocation[page][i] / allocation[page].reduce(0,+)).rounded())
                HStack(spacing:4) { Circle().fill(colors[i]).frame(width:7,height:7);Text(categories[page][i]+" "+conceal("\(pct)%")) }
                if i < categories[page].count-1 { Spacer(minLength:0) }
            }
        }.font(.caption.weight(.medium)).lineLimit(1).minimumScaleFactor(0.7)
    }
    var distribution: some View {
        VStack(spacing:10) {
            GeometryReader { geo in
                HStack(spacing:2) {
                    ForEach(categories[page].indices,id:\.self) { i in
                        let weight = allocation[page][i] / allocation[page].reduce(0,+)
                        Capsule().fill(colors[i]).frame(width:(geo.size.width-4)*weight)
                    }
                }
            }.frame(height:9)
            legend
        }
    }
    func metric(_ key:String,_ value:String) -> some View {
        HStack { Text(key).foregroundStyle(.secondary);Spacer();Text(conceal(value)).fontWeight(.semibold) }.font(.subheadline)
    }
    func entry(_ i:Int) -> some View {
        Button { open(i) } label: {
            HStack(spacing:12) {
                Image(systemName:["circle","circle","square.stack.3d.up.fill","lock.shield.fill","square.grid.2x2.fill"][i])
                    .font(.system(size:18)).foregroundStyle(colors[i-2]).frame(width:42,height:42).background(colors[i-2].opacity(0.13),in:Circle())
                VStack(alignment:.leading,spacing:4) {
                    Text(names[i]).font(.headline)
                    Text(["","","3 Bots · 09:41","Manuell · 2 Tage","Spot · 09:40"][i]).font(.caption).foregroundStyle(.secondary)
                }
                Spacer()
                VStack(alignment:.trailing,spacing:4) {
                    Text(conceal(amounts[i]+" €")).font(.headline)
                    Text(conceal(returns[i]+" %")).font(.caption.weight(.semibold)).foregroundStyle(i==4 ? minus : plus)
                }
                Image(systemName:"chevron.right").font(.caption).foregroundStyle(.secondary)
            }.contentShape(Rectangle())
        }
    }
    var depot: some View {
        VStack(alignment:.leading,spacing:14) {
            HStack(alignment:.firstTextBaseline) {
                Text("Konten & Wallets").font(.title2.bold())
                Spacer()
                Text("24 Stunden").font(.caption).foregroundStyle(.secondary)
            }
            surface {
                HStack {
                    Text(conceal("48.625,00 €")).font(.system(size:26,weight:.bold,design:.rounded))
                    Spacer()
                    Text(conceal("+726 €")).font(.headline).foregroundStyle(plus)
                }
                if !masked { distribution }
            }
            ForEach(2...4,id:\.self) { i in
                surface {
                    entry(i)
                    Divider()
                    HStack {
                        Text("Ergebnis").foregroundStyle(.secondary)
                        Text(conceal(deltas[i]+" €")).bold().foregroundStyle(i == 4 ? minus : plus)
                        Spacer()
                        Label(["","","2/3 prüfbar","Manuell","Aktuell"][i], systemImage:["","","exclamationmark.triangle","hand.raised","checkmark.circle"][i])
                            .foregroundStyle(i == 2 ? (light ? Color.brown : amber) : Color.secondary)
                    }.font(.subheadline)
                }
            }
            Text("Paperkonten findest du unter Bots.").font(.footnote).foregroundStyle(.secondary)
        }
    }
    var accounts: some View {
        VStack(alignment:.leading,spacing:10) {
            HStack {
                Text(page == 0 ? "Meine Konten" : "Konten & Wallets").font(.title3.bold())
                Spacer()
                if page == 0 { Button("Depot ›") { open(1) }.foregroundStyle(accent) }
                else { Text("24 h").font(.caption).foregroundStyle(.secondary) }
            }
            if light {
                ForEach(2...4,id:\.self) { i in surface { entry(i) } }
            } else {
                surface { entry(2);Divider();entry(3);Divider();entry(4) }
            }
        }
    }
    var risk: some View {
        Button {
            if page != 2 { open(2) } else { info = "BTC Grid hat den kleinsten Abstand. Bei Futures Lite fehlt der Liquidationspreis. Warnschwelle unter 10 %." }
        } label: {
            surface(compact ? Color(red:0.18,green:0.135,blue:0.08) : card) {
                HStack {
                    Label("Liquidationsabstand",systemImage:"exclamationmark.triangle.fill").font(.subheadline.bold())
                    Spacer()
                    Text(conceal("14,8 %")).bold().foregroundStyle(light ? Color.brown : amber)
                    Image(systemName:"chevron.right").font(.caption)
                }
                if compact && !masked {
                    GeometryReader { g in
                        ZStack(alignment:.leading) {
                            HStack(spacing:3) { Capsule().fill(red);Capsule().fill(amber);Capsule().fill(green) }
                            Circle().fill(.white).frame(width:13,height:13).offset(x:g.size.width*0.493-6)
                        }
                    }.frame(height:13)
                }
                Text("Pionex · BTC Grid · 2 von 3 Bots prüfbar").font(.caption).foregroundStyle(.secondary)
            }
        }
    }
    var pionex: some View {
        VStack(alignment:.leading,spacing:12) {
            Text("Bots · Abstand zur Liquidation").font(.headline)
            surface {
                metric("BTC Grid","14,8 %")
                Divider()
                metric("ETH Futures","28,4 %")
                Divider()
                metric("Futures Lite","Preis fehlt")
            }
            if theme == 0 && !masked { distribution }
            surface {
                metric("Freie Mittel","4.100 €")
                metric("Grid-Ertrag · 24 h","+42,80 €")
                metric("Gebühren · 24 h","3,10 €")
                Text("Warnschwelle unter 10 % · Stand 09:41").font(.caption).foregroundStyle(.secondary)
            }
        }
    }
    var ledger: some View {
        VStack(alignment:.leading,spacing:12) {
            surface {
                Label("Manuelle Bestände",systemImage:"lock.shield").font(.headline)
                metric("Mengen bestätigt","26.12. · 09:20")
                metric("Kurse aktualisiert","28.12. · 09:41")
            }
            Text("Bestände").font(.title3.bold())
            surface {
                metric("BTC   ·   0,25","15.100 €")
                Divider()
                metric("ETH   ·   2,50","7.100 €")
                Divider()
                metric("SOL   ·   20","2.600 €")
            }
            Text("Bewertung anhand der erfassten Mengen.").font(.footnote).foregroundStyle(.secondary)
        }
    }
    var paper: some View {
        Button { open(5) } label: {
            surface {
                HStack { Text("Paperbots").bold();Spacer();Text("Simulation").font(.caption).foregroundStyle(.secondary) }
                metric("BTC Short · realisiert","+47,71 USDT")
            }
        }
    }
}
