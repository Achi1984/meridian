import Foundation

struct PublicQuote {
    let end:Date
    let usd, change:Double
    init?(_ data:Data, now:Date) {
        guard data.count <= 524288,
              let object = try? JSONSerialization.jsonObject(with:data) as? [String:Any],
              let errors = object["error"] as? [String], errors.isEmpty,
              let result = object["result"] as? [String:Any],
              let rows = result["XXBTZUSD"] as? [[Any]], (26...720).contains(rows.count)
        else { return nil }
        // Exclude the open candle. Require 25 consecutive closes for a 24h change.
        let hour = Int(now.timeIntervalSince1970/3600)*3600
        guard let open = rows.last, open.count == 8, open[0] as? Int == hour else { return nil }
        var prices = [Double]()
        for (i,row) in rows.dropLast().suffix(25).enumerated() {
            guard row.count == 8, let start = row[0] as? Int, start == hour-(25-i)*3600,
                  let raw = row[4] as? String, let value = Double(raw), value.isFinite, value > 0 else { return nil }
            prices.append(value)
        }
        let delta = (prices[24]/prices[0]-1)*100
        guard delta.isFinite else { return nil }
        end = Date(timeIntervalSince1970:Double(hour))
        usd = prices[24]
        change = delta
    }
}
