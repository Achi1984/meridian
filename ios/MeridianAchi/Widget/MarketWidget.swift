import Foundation
import WidgetKit
import SwiftUI

struct QuoteEntry: TimelineEntry {
    let date:Date
    let quote:PublicQuote?
    var expired = false
}

struct QuoteProvider: TimelineProvider {
    func placeholder(in context:Context) -> QuoteEntry { QuoteEntry(date:Date(),quote:nil) }
    func getSnapshot(in context:Context,completion:@escaping (QuoteEntry)->Void) {
        completion(placeholder(in:context))
    }
    func getTimeline(in context:Context,completion:@escaping (Timeline<QuoteEntry>)->Void) {
        Task {
            let quote = await fetch()
            let now = Date()
            var entries = [QuoteEntry(date:now,quote:quote)]
            let retry = now.addingTimeInterval(900)
            var refresh = retry
            if let quote {
                let expiry = quote.end.addingTimeInterval(3600)
                guard expiry > now else {
                    completion(Timeline(entries:[QuoteEntry(date:now,quote:nil,expired:true)],policy:.after(retry)))
                    return
                }
                entries.append(QuoteEntry(date:expiry,quote:nil,expired:true))
                refresh = expiry.addingTimeInterval(60)
            }
            completion(Timeline(entries:entries,policy:.after(refresh)))
        }
    }
    private func fetch() async -> PublicQuote? {
        guard let url = URL(string:"https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=60") else { return nil }
        do {
            let session = URLSession(configuration:.ephemeral)
            defer { session.finishTasksAndInvalidate() }
            let request = URLRequest(url:url,cachePolicy:.reloadIgnoringLocalCacheData,timeoutInterval:12)
            let (data,response) = try await session.data(for:request)
            guard response.url == url, (response as? HTTPURLResponse)?.statusCode == 200 else { return nil }
            return PublicQuote(data,now:Date())
        } catch { return nil }
    }
}

struct QuoteTile: View {
    let entry:QuoteEntry
    var body: some View {
        VStack(alignment:.leading,spacing:6) {
            Label("BTC/USD",systemImage:"bitcoinsign.circle.fill").font(.subheadline.bold()).foregroundStyle(.orange)
            if let quote = entry.quote {
                Text(quote.usd,format:.currency(code:"USD").precision(.fractionLength(0)))
                    .font(.title2.bold()).minimumScaleFactor(0.55).lineLimit(1)
                HStack(spacing:4) {
                    Image(systemName:quote.change > 0 ? "arrow.up.right" : quote.change < 0 ? "arrow.down.right" : "minus")
                    Text(quote.change/100,format:.percent.precision(.fractionLength(2)))
                    Text("24 h")
                }.font(.caption.bold()).foregroundStyle(quote.change < 0 ? Color.pink : quote.change > 0 ? Color.mint : Color.primary)
                Text("Kraken · \(quote.end,style:.time) Wien").font(.caption2)
                    .environment(\.timeZone,TimeZone(identifier:"Europe/Vienna") ?? .current)
            } else {
                Text(entry.expired ? "Neuer Stundenschluss ausstehend" : "Kein gültiger 24-h-Verlauf").font(.caption)
                Text("Stand \(entry.date,style:.time) Wien").font(.caption2)
                    .environment(\.timeZone,TimeZone(identifier:"Europe/Vienna") ?? .current)
            }
            Spacer(minLength:0)
            Text("Meridian Achi").font(.caption2.bold()).foregroundStyle(.secondary)
        }.frame(maxWidth:.infinity,alignment:.leading)
            .containerBackground(for:.widget) { LinearGradient(colors:[.mint.opacity(0.14),.indigo.opacity(0.12)],startPoint:.topLeading,endPoint:.bottomTrailing) }
    }
}

@main struct MeridianMarketWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind:"MeridianMarket",provider:QuoteProvider()) { entry in
            QuoteTile(entry:entry)
        }.configurationDisplayName("Meridian · Bitcoin")
         .description("BTC/USD zum letzten Stundenschluss und Änderung über 24 Stunden.")
         .supportedFamilies([.systemSmall])
    }
}
