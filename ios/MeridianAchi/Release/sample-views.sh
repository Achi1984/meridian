set -euo pipefail
cd ios/MeridianAchi
device=$(xcrun simctl list devices available -j | python3 -c 'import json,sys; print(next(d["udid"] for k,ds in sorted(json.load(sys.stdin)["devices"].items(),reverse=True) if "iOS-" in k for d in ds if d["name"].startswith("iPhone")))')
xcrun simctl bootstatus "$device" -b
python3 - <<'PY'
p='Sources/MeridianAchi.swift'
s=open(p).read()
s=s[:s.index('@main struct MeridianAchi')]+s[s.index('struct Brand:'):]
s=s.replace('TabView {','TabView(selection: .constant(CommandLine.arguments.contains("markets") ? 2 : 0)) {',1)
s=s.replace('{ Home() }','{ Home() }.tag(0)').replace('Market() }','Market() }.tag(2)',1)
open(p,'w').write(s)
PY
cat >> Sources/MeridianAchi.swift <<'SWIFT'

@main struct SampleScene: App {
    @StateObject private var model = Session()
    var body: some Scene {
        WindowGroup {
            Dashboard().environmentObject(model).preferredColorScheme(.dark).tint(mint).onAppear {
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
                var bars = [Candle]()
                var price = 46100.0
                for i in 0..<168 {
                    let close = price + moves[i % moves.count] * 12
                    bars.append(Candle(id:Date(timeIntervalSince1970:t/1000-Double(168-i)*3600),open:price,high:max(price,close)+38,low:min(price,close)-35,close:close))
                    price = close
                }
                model.market["BTC"] = bars
                model.last = Date()
            }
        }
    }
}
SWIFT
xcodebuild -project MeridianAchi.xcodeproj -scheme MeridianAchi -configuration Debug -derivedDataPath "$RUNNER_TEMP/preview" -destination "platform=iOS Simulator,id=$device" CODE_SIGNING_ALLOWED=NO build > "$RUNNER_TEMP/build.txt" || { grep 'error:' "$RUNNER_TEMP/build.txt"; exit 1; }
xcrun simctl install "$device" "$RUNNER_TEMP/preview/Build/Products/Debug-iphonesimulator/MeridianAchi.app"
for screen in home markets; do
  xcrun simctl launch --terminate-running-process "$device" at.meridianachi.mobile "$screen"
  sleep 7
  xcrun simctl io "$device" screenshot "$RUNNER_TEMP/$screen.png"
  sips -s format jpeg -s formatOptions 87 --resampleWidth 750 "$RUNNER_TEMP/$screen.png" --out "$RUNNER_TEMP/$screen.jpg"
  python3 - "$screen" "$RUNNER_TEMP/$screen.jpg" <<'PY'
import sys,base64
b=base64.b64encode(open(sys.argv[2],"rb").read()).decode()
for i in range(0,len(b),1600):print("SIMFRAME_"+sys.argv[1]+"_"+b[i:i+1600])
PY
done
