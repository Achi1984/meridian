# Native iOS Push — guarded pilot

Native pilot is off by default. Existing web push dispatch stays enabled in all cases. No order, Paperbot, M19.183 or research logic changes.

## Deployment and acceptance
1. Enable Push Notifications on the existing Apple App ID at.meridianachi.mobile. Sign a TestFlight build with a profile containing production aps-environment. Never reuse an App Store Connect admin credential as a push credential.
2. Configure a narrowly scoped APNs key in the server secret store: MERIDIAN_APNS_TEAM_ID, MERIDIAN_APNS_KEY_ID, MERIDIAN_APNS_PRIVATE_KEY_PATH=/run/secrets/meridian-apns.p8 (protected mounted secret file, preferred; PEM environment variable is an alternative), MERIDIAN_APNS_ENABLED=1. Never commit or log the key. Initially set MERIDIAN_APNS_ENABLED=0 while preparing the server secret. TestFlight uses production APNs.
3. Authenticated app registers its APNs token using POST /api/private/native-push/register; then /test sends a nonce to that device. The owner confirms the six-digit code via /confirm. A 200 from APNs is NOT proof of reception. Test on a locked physical iPhone and with the app backgrounded; check iOS permission, notification sound and display. No account data appears on the lock screen.
4. Keep both channels active; compare actual liquidation, coverage, margin/stress and manual-reference event handling. The pilot only activates native operational delivery after the device code is confirmed. Verify retries, fresh samples, dedup and <5% escalation.
5. Position changes, bot failures and market phase change need independent, authoritative server-side sources and tests. Preferences are reserved for these sources but do not imply their dispatch is implemented.
6. Only after end-to-end coverage verification should a separate cutover change suppress the old Web Push dispatcher, with health checks and explicit rollback. This PR intentionally cannot disable legacy alerts. A registered or APNs-accepted token alone is insufficient.

No Apple secret, device token, signed binary or deployment is included.

## Device recovery

The authenticated app reads `POST /api/private/native-push/status` using its current APNs token in a JSON body. Legacy `GET` remains account-wide and cannot confirm the identity of this installation. The token must never appear in a URL or in a response.

Only one verified receiver gets native operational alerts. Registering another token stages one replacement while keeping the verified receiver active. Only confirmation of a fresh test on the staged device replaces the existing receiver. Cancelling registration on the staged device leaves the original receiver intact.

After a lock or relaunch, reload device status. A pending code expires at `testExpiresAt` and another test is available at `retryAt`, both in Unix milliseconds. Apple is asked to expire the notification at the same ten-minute deadline as the code. An optional `deliveryError` reports a bounded failure category. Never log the full Apple response or a code. Check registration, app topic and production signing for a device failure and APNs credential configuration for provider denial. Only an actual receipt can complete the test.
