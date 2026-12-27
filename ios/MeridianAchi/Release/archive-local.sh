#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "$(uname -s)" == Darwin ]] || exit 2
: "${APPLE_TEAM_ID:?Bestehende Apple-Team-ID erforderlich}"
: "${BUNDLE_ID:?Registrierte App-ID erforderlich}"
: "${BUILD_NUMBER:?Freie Buildnummer erforderlich}"
[[ "$APPLE_TEAM_ID" =~ ^[A-Z0-9]{10}$ && "$BUNDLE_ID" =~ ^[A-Za-z0-9.-]+$ && "$BUILD_NUMBER" =~ ^[1-9][0-9]*$ ]] || exit 2
# Uses already installed local signing identities and profiles. No upload or account changes.
xcodebuild -project MeridianAchi.xcodeproj -scheme MeridianAchi -configuration Release \
  -destination 'generic/platform=iOS' -archivePath "$HOME/Library/Developer/Xcode/Archives/MeridianAchi-$BUILD_NUMBER.xcarchive" \
  DEVELOPMENT_TEAM="$APPLE_TEAM_ID" PRODUCT_BUNDLE_IDENTIFIER="$BUNDLE_ID" CURRENT_PROJECT_VERSION="$BUILD_NUMBER" archive
