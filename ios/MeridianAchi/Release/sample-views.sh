set -euo pipefail
cd ios/MeridianAchi
release=$(find "$HOME/Library/Developer/Xcode/DerivedData" -path '*/Build/Products/Release-iphoneos/MeridianAchi.app' -type d -print -quit)
bash Release/check-iphone.sh "$release"
xcrun --sdk iphonesimulator swiftc -typecheck -parse-as-library -target arm64-apple-ios17.0-simulator -sdk "$(xcrun --sdk iphonesimulator --show-sdk-path)" Widget/AchiWidget.swift
echo "TEST WidgetKit source passed"
device=$(xcrun simctl list devices available -j | python3 -c 'import json,sys; print(next(d["udid"] for k,ds in sorted(json.load(sys.stdin)["devices"].items(),reverse=True) if "iOS-" in k for d in ds if d["name"].startswith("iPhone")))')
xcrun simctl bootstatus "$device" -b
python3 - <<'PY'
p='Sources/MeridianAchi.swift'
s=open(p).read()
s=s[:s.index('@main struct MeridianAchi')]+s[s.index('struct Brand:'):]
s=s.replace('TabView {','TabView(selection: .constant(CommandLine.arguments.contains("depot") ? 1 : 0)) {',1)
s=s.replace('{ Home() }','{ Home() }.tag(0)').replace('{ WealthView(allocation: true) }','{ WealthView(allocation: true) }.tag(1)',1)
s=s.replace('Text("NUR LESEN")','Text("DEMO")').replace('? "NUR LESEN"', '? "DEMO"')
s=s.replace('NavigationStack {','NavigationStack {',1)
pSession='Sources/Session.swift'
openSession=open(pSession).read().replace('var depotOnly = Gate.depotOnly(at:Date())','var depotOnly = true').replace('@Published private(set) var depot:', '@Published var depot:')
open(pSession,'w').write(openSession.replace('private(set) var series','var series'))
s=s.replace('@State private var expanded = false','@State private var expanded = true')
s=s.replace('@State private var selection: Date?\n    @State private var hours','@State private var selection: Date? = Date().addingTimeInterval(-360)\n    @State private var hours')
s=s.replace('@State private var cursor: Date?', '@State private var cursor: Date? = Date().addingTimeInterval(-18600)')
open(p,'w').write(s)
PY
cat >> Sources/MeridianAchi.swift <<'SWIFT'

@main struct SampleScene: App {
    @StateObject private var model = Session()
    var body: some Scene {
        WindowGroup {
            Group {
                if CommandLine.arguments.contains("btc") { NavigationStack { BotDetail(id:"Short") } }
                else if CommandLine.arguments.contains("wld") { NavigationStack { BotDetail(id:"wld-breakout-forward:WLD baseline") } }
                else if CommandLine.arguments.contains("rank") { NavigationStack { ComparisonList() } }
                else if CommandLine.arguments.contains("pionex") { NavigationStack { VenueDetail(name:"Pionex") } }
                else if CommandLine.arguments.contains("ledger") { NavigationStack { VenueDetail(name:"Ledger") } }
                else if CommandLine.arguments.contains("okx") { NavigationStack { VenueDetail(name:"OKX") } }
                else { Dashboard() }
            }.environmentObject(model).tint(mint).onAppear {
                let t = Date().timeIntervalSince1970 * 1000
                let daily = floor(t / 86400000) * 86400000
                let day = String(ISO8601DateFormatter().string(from: Date(timeIntervalSince1970: daily/1000 - 86400)).prefix(10))
                let pulse = MarketPulse(day: daily, score: 62.4, asof: day, phase: "bull", count: 42, checks: [false, true, true, false], values: [5.4, 8.2, 12.1, 45.2], dominance: 54.2, fear: 58)
                model.reports["barometer"] = Report(pulse: pulse, at: t, rows: [], messages: nil, alarmCount: nil)
                let moves: [Double] = [3,-4,9,5,-4,12,4,-6,-5,13,6,9,-4,12,-2,7]
                var trades = [Trade]()
                for (i,n) in moves.enumerated() {
                    trades.append(Trade(at: t - Double(16-i)*3600000,net:n,fee:0.23,funding:0.01,slip:nil,uncertain:false))
                }
                let net = moves.reduce(0,+)
                let a = Account(id:"Short",name:"BTC Short",group:"Paper",unit:"USDT",note:nil,at:t,net:net,equity:1000+net,peak:1000+net,through:t,open:0,closed:16,trades:trades,daily:nil,costPct:nil,initial:1000,started:t-86400000,reportedCost:nil,maxDD:nil,netPct:nil,cohort:nil,version:nil)
                model.reports["compound"] = Report(at:t,rows:[a],messages:nil,alarmCount:nil)
                var w = Account(id:"wld-breakout-forward:WLD baseline",name:"WLD Breakout",group:"Forward",unit:"USDT",note:"Kerzenmodell",at:t,net:net+2.6,equity:1000+net+2.6,peak:nil,through:t,open:1,closed:16,trades:trades,daily:nil,costPct:nil,initial:1000,started:t-86400000,reportedCost:nil,maxDD:nil,netPct:nil,cohort:nil,version:nil)
                w.position = PaperPosition(side:"SHORT",entry:0.251,quantity:400,stop:0.256,target:0.236,at:t-2400000,unrealized:2.6,catchup:true)
                model.reports["wld-breakout-forward"] = Report(at:t,rows:[w],messages:nil,alarmCount:nil)
                var peers = [Account]()
                let names = ["Trend","Momentum","Rotation"]
                for i in 0...2 {
                    let v = [24.2,12.9,-9.6][i]
                    peers.append(Account(id:names[i],name:names[i],group:"V12",unit:"USDT",note:nil,at:t,net:v,equity:1000+v,peak:nil,through:t,open:0,closed:10+i,trades:nil,daily:nil,costPct:nil,initial:1000,started:t-86400000,reportedCost:1.9,maxDD:1.5,netPct:v/10,cohort:"demo",version:"Demo "+String(i+1)))
                }
                model.reports["v12-winners140"] = Report(at:t,rows:peers,messages:nil,alarmCount:nil)
                var bars = [Candle]()
                var price = 46100.0
                for i in 0..<168 {
                    let close = price + moves[i % moves.count] * 12
                    bars.append(Candle(id:Date(timeIntervalSince1970:t/1000-Double(168-i)*3600),open:price,high:max(price,close)+38,low:min(price,close)-35,close:close))
                    price = close
                }
                model.market["BTC"] = bars
                let venues = [
                    Depot.Venue(name:"Pionex",at:t,until:t+900000,usd:20000),
                    Depot.Venue(name:"Ledger",at:t-172800000,until:t+180000,usd:27000),
                    Depot.Venue(name:"OKX",at:t-60000,until:t+86400000,usd:5800)]
                var history = [DailyReturn]()
                for i in 0...96 {
                    let v = 51900.0 + Double(i)*9.0 + sin(Double(i)/4.0)*110 + sin(Double(i)*1.25)*45
                    history.append(DailyReturn(at:t-Double(96-i)*890000,value:v,flow:i < 48 ? 0 : 300))
                }
                let positions = [Depot.Holding(symbol:"BTC",quantity:"0.25",usd:16200),
                                 Depot.Holding(symbol:"ETH",quantity:"2.5",usd:8100),
                                 Depot.Holding(symbol:"SOL",quantity:"20",usd:2700)]
                let risk = Depot.Risk(checked:t,count:2,full:false,alerts:[Depot.Risk.Alert(symbol:"BTC",side:"LONG",distance:8.6,kind:"position",mark:80000,boundary:73120)])
                let curve = history.map { DailyReturn(at:$0.at,value:$0.value-32800) }
                for i in 0...6 {
                    let at = t-Double(6-i)*120000
                    let v = [26920.0,26950,26930,26990,26950,26980,27000][i]
                    let rows = [Depot.Venue(name:"Ledger",at:t-172800000,until:t+180000,usd:v),Depot.Venue(name:"OKX",at:at-60000,until:t+86400000,usd:v-21200)]
                    let sample = Depot(accounts:rows,history:[],holdings:positions,pricedAt:at,fx:0.92,fxUntil:t+180000,risk:nil,pionexHistory:[])
                    model.series.record(sample,now:Date())
                }
                model.depot = Depot(accounts:venues,history:history,holdings:positions,pricedAt:t,fx:0.92,fxUntil:t+180000,risk:risk,pionexHistory:curve)
                model.last = Date()
            }
        }
    }
}
SWIFT
xcodebuild -project MeridianAchi.xcodeproj -scheme MeridianAchi -configuration Debug -derivedDataPath "$RUNNER_TEMP/preview" -destination "platform=iOS Simulator,id=$device" CODE_SIGNING_ALLOWED=NO build > "$RUNNER_TEMP/build.txt" || { grep 'error:' "$RUNNER_TEMP/build.txt"; exit 1; }
xcrun simctl install "$device" "$RUNNER_TEMP/preview/Build/Products/Debug-iphonesimulator/MeridianAchi.app"
xcrun simctl status_bar "$device" override --time "9:41" || true
for screen in home depot; do
  style=dark
  if [[ "$screen" == depot || "$screen" == wld ]]; then style=light; fi
  xcrun simctl ui "$device" appearance "$style"
  xcrun simctl launch --terminate-running-process "$device" at.meridianachi.mobile "$screen"
  if [[ "$screen" == home ]]; then sleep 40; else sleep 16; fi
  xcrun simctl io "$device" screenshot "$RUNNER_TEMP/$screen.png"
  sips -s format jpeg -s formatOptions 87 --resampleWidth 670 "$RUNNER_TEMP/$screen.png" --out "$RUNNER_TEMP/$screen.jpg"
  python3 - "$screen" "$RUNNER_TEMP/$screen.jpg" <<'PY'
import sys,base64
b=base64.b64encode(open(sys.argv[2],"rb").read()).decode()
for i in range(0,len(b),1600):print("SIMFRAME_"+sys.argv[1]+"_"+b[i:i+1600])
PY
done
