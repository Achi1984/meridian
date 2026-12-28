import UIKit
import WidgetKit
import SwiftUI

// Standalone extension source. No app group or access to private account data.
struct AchiEntry: TimelineEntry {
    let date: Date
    let level: String?
    let checked: Date?
    var state: String {
        guard date.timeIntervalSince1970 < 1798761600, let checked,
              checked <= date, date.timeIntervalSince(checked) < 1800 else { return "unknown" }
        return level ?? "unknown"
    }
}

struct AchiProvider: TimelineProvider {
    func placeholder(in context: Context) -> AchiEntry { AchiEntry(date:Date(),level:nil,checked:nil) }
    func getSnapshot(in context: Context, completion: @escaping (AchiEntry) -> Void) {
        completion(placeholder(in:context))
    }
    func getTimeline(in context: Context, completion: @escaping (Timeline<AchiEntry>) -> Void) {
        completion(Timeline(entries:[placeholder(in:context)],policy:.never))
    }
}

struct AchiTile: View {
    let entry: AchiEntry
    var body: some View {
        VStack(alignment:.leading,spacing:10) {
            Label("Meridian Achi",systemImage:"chart.bar.fill").font(.caption.bold()).foregroundStyle(.mint)
            Text("Pionex").font(.title3.bold())
            switch entry.state {
            case "red": Label("Unter 10 %",systemImage:"exclamationmark.octagon.fill").foregroundStyle(.pink)
            case "amber": Label("Prüfung offen",systemImage:"exclamationmark.triangle.fill").foregroundStyle(.orange)
            case "green": Label("Kein Alarm",systemImage:"checkmark.circle.fill").foregroundStyle(.mint)
            default: Text("In App prüfen").foregroundStyle(.secondary)
            }
        }.font(.subheadline).privacySensitive().containerBackground(for:.widget) { Color(uiColor:.secondarySystemBackground) }
    }
}

@main struct AchiWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind:"AchiRisk",provider:AchiProvider()) { entry in AchiTile(entry:entry) }
            .configurationDisplayName("Meridian Achi")
            .description("Prüfstatus ohne Kontostand")
            .supportedFamilies([.systemSmall])
    }
}
