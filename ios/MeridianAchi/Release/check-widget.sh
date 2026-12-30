#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
{
  echo 'import Foundation'
  echo 'protocol TimelineEntry {}'
  sed -n '/^struct AchiEntry: TimelineEntry {/,/^}/p' Widget/AchiWidget.swift
  cat <<'SWIFT'
let boundary = AchiEntry.rollover
func entry(_ now:Double,_ checked:Double,_ level:String = "red") -> AchiEntry {
    AchiEntry(date:boundary.addingTimeInterval(now),level:level,checked:boundary.addingTimeInterval(checked))
}
precondition(entry(-1,-100).entries.last?.date == boundary)
precondition(entry(0,-1).state == "unknown")
precondition(entry(0,0).state == "red")
precondition(entry(1799,0,"amber").state == "amber")
precondition(entry(1800,0).state == "unknown")
precondition(entry(10,11).state == "unknown")
precondition(entry(10,10,"invalid").entries.first?.checked == nil)
let schedule = entry(60,30,"green").entries
precondition(schedule.count == 2 && schedule[0].state == "green")
precondition(schedule[1].date == boundary.addingTimeInterval(1830))
precondition(schedule[1].state == "unknown" && schedule[1].checked == nil)
print("Widget expiry and rollover passed")
SWIFT
} > "$tmp/main.swift"
swift "$tmp/main.swift"
