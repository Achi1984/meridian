#!/bin/bash
# Offline XCTest subset. No signing, simulator, project mutation or network dependencies.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/Sources/MeridianAchi" "$tmp/Tests/Check"
cat > "$tmp/Package.swift" <<'PKG'
// swift-tools-version: 5.9
import PackageDescription
let package = Package(name:"Check",targets:[.target(name:"MeridianAchi"),.testTarget(name:"Check",dependencies:["MeridianAchi"])])
PKG
cp Sources/RiskCenter.swift "$tmp/Sources/MeridianAchi/"
{ echo 'import Foundation'; sed -n '/^enum Gate {/,/^}/p;/^struct DailyReturn:/,/^}/p;/^struct Trade:/,/^}/p;/^struct PaperPosition:/,/^}/p;/^struct Account:/,/^}/p;/^struct MarketPulse:/,/^}/p;/^struct Report:/,/^}/p;/^struct BalancePoint:/,/^}/p;/^enum ReportingPeriod:/,/^}/p;/^struct ClosedPeriod {/,/^}/p;/^struct PaperSnapshot:/,/^}/p;/^struct DepthReference:/,/^}/p;/^struct SharedBudget {/,/^}/p;/^struct BotEconomics {/,/^}/p;/^struct MarketReview {/,/^}/p;/^struct OperatingCosts {/,/^}/p;/^struct PaperOverlap {/,/^}/p;/^struct Depot:/,/^}/p' Sources/Reports.swift; } > "$tmp/Sources/MeridianAchi/Base.swift"
{ echo 'import XCTest'; echo '@testable import MeridianAchi'; sed -n '/^final class RiskCenterTests/,$p' Tests/MeridianTests.swift; } > "$tmp/Tests/Check/Tests.swift"
grep -q 'func testOfflineEnvelope' "$tmp/Tests/Check/Tests.swift"
swiftc -frontend -parse Sources/*.swift Tests/MeridianTests.swift
plutil -lint -- MeridianAchi.xcodeproj/project.pbxproj
swift test --package-path "$tmp"
