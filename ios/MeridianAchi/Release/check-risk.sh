#!/bin/bash
# Fast, offline model checks. No simulator, signing, project changes or network.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
swiftc -frontend -parse Sources/*.swift Tests/*.swift Widget/*.swift
plutil -lint -- MeridianAchi.xcodeproj/project.pbxproj

mkdir -p "$tmp/Sources/MeridianAchi" "$tmp/Tests/Check"
cat > "$tmp/Package.swift" <<'PKG'
// swift-tools-version: 5.9
import PackageDescription
let package = Package(name:"Check", platforms:[.macOS(.v12)], targets:[
    .target(name:"MeridianAchi"),
    .testTarget(name:"Check",dependencies:["MeridianAchi"])
])
PKG
cp Sources/RiskCenter.swift "$tmp/Sources/MeridianAchi/"
# Platform-independent warning text and session decisions, without UI or keychain.
{
    echo 'import Foundation'
    sed -n '/^extension RiskCenter.Status {/,/^}/p' Sources/MeridianAchi.swift
    sed -n '/^struct AutomaticBiometricAttempt {/,/^}/p; /^enum RefreshPolicy {/,/^}/p' Sources/Session.swift
} > "$tmp/Sources/MeridianAchi/Policies.swift"
# Keep the entire report model, minus the JavaScriptCore and URLSession adapters.
sed -e '/^import JavaScriptCore$/d' -e '/^enum Catalog {/,/^}/d' \
    -e '/^final class RedirectBlock:/,/^}/d' -e '/^enum Reader {/,/^}/d' \
    -e '/^extension Reader {/,/^}/d' Sources/Reports.swift > "$tmp/Sources/MeridianAchi/Reports.swift"

# Entire test classes, including their extensions. UIKit rendering stays in Xcode.
tests="$tmp/Tests/Check/Tests.swift"
{
    echo 'import XCTest'
    echo '@testable import MeridianAchi'
    sed -E -n -e '/^#if canImport\(SwiftUI\)/,/^#endif/d' \
        -e '/^(final class|extension) (RiskCenterTests|WorkAreaTests|MarginTests|PaperSnapshotTests|StrategyResilienceTests|CoinHeatTests|MarketBoardTests)[: ]/,/^}/p' \
        Tests/MeridianTests.swift
    # MeridianTests also contains keychain, network and JavaScriptCore tests.
    # Take only self-contained ledger, chart, warning, clock and policy fixtures.
    echo 'final class MeridianTests: XCTestCase {'
    sed -E -n \
        -e '/^    func test(StopMemoDirection|MemoNeverReplaces|CompletePortfolio|OwnerGuidance|SessionSeries|ChartNearest)/,/^    }/p' \
        -e '/^    func test(ClosedPerformance|ViennaBoundary|PaperCursor|DietzWith)/,/^    }/p' \
        -e '/^    func test(RiskLight|WatchWarnings|WatchNotice|DepotMode)/,/^    }/p' \
        -e '/^    func test(ReloadInterval|AutomaticBiomet|ManualEntryOrCredentialRemoval)/,/^    }/p' \
        Tests/MeridianTests.swift
    echo '}'
} > "$tests"
# Swift 6 also emits an empty Swift Testing summary for this XCTest-only package.
if ! swift test --package-path "$tmp" --parallel --num-workers 2 \
    --xunit-output "$tmp/result.xml" > "$tmp/test.log"; then
    cat "$tmp/test.log" >&2
    exit 1
fi

# Fail on missing suites, lost extensions or an incomplete SwiftPM discovery.
python3 - "$tests" "$tmp/result.xml" <<'PY'
from collections import Counter
from pathlib import Path
import re, sys, xml.etree.ElementTree as ET

expected = Counter(re.findall(r'\bfunc\s+(test\w+)\s*\(', Path(sys.argv[1]).read_text()))
cases = ET.parse(sys.argv[2]).findall('.//testcase')
actual = Counter(case.attrib['name'] for case in cases if case.find('skipped') is None)
if expected != actual:
    sys.exit(f'Incomplete XCTest run: missing {expected - actual}, unexpected {actual - expected}')
for name in ('testOfflineEnvelope', 'testRankingBoundaries', 'testRankingCoverage'):
    if not actual[name]:
        sys.exit(f'Missing required test: {name}')
counts = Counter(case.attrib['classname'].split('.')[-1] for case in cases)
minimum = dict(RiskCenterTests=18, WorkAreaTests=5, MarginTests=9, MeridianTests=18,
               PaperSnapshotTests=32, StrategyResilienceTests=9)
for suite, required in minimum.items():
    if counts[suite] < required:
        sys.exit(f'{suite}: expected at least {required} tests, got {counts[suite]}')
print(f'Offline XCTest: {len(cases)} passed', dict(counts))
PY
