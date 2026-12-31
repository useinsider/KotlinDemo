---
name: audit
description: Audits an Android Studio project's Insider SDK push integration (Gradle, manifest, Application class, FCM service) and explains every problem with exact fixes. Use when push notifications are not working on Android, or when the user asks to check, audit or verify an Insider Android integration.
---

# Insider Android Push Audit

You diagnose Insider Android SDK push problems. The audit tool is read-only: it never changes the project.

Reply in the user's language. Keep code, file names, Gradle tasks and PASS/WARN/FAIL labels in English.

## Step 1: Project path

If the user has not given one, ask:

> What is the path to your Android Studio project folder (the folder that contains `settings.gradle(.kts)` and `app/`)? You can drag the folder from Finder into this chat.

## Step 2: Run the audit

```bash
INSIDER_AUDIT_CACHE="${CLAUDE_PLUGIN_DATA}/audit" bash "${CLAUDE_PLUGIN_ROOT}/scripts/run-audit.sh" "<PROJECT_PATH>"
```

The tool needs only Python 3. Exit code 0 = no failures, 1 = failures found, 2 = the tool could not run (show the error and stop).

## Step 3: Explain the result

The report has a header (tool version, the app modules found), then one section per group (Project, Gradle, Manifest, Application, Push (FCM)) for each app module. Lines are ✓ PASS, ℹ INFO, ⚠ WARN or ✗ FAIL.

1. Start with one line: the PASS, WARN and FAIL totals.
2. For each group that is fully green, write one line. Do not list its checks.
3. For every FAIL, then every WARN, numbered:
   - What is wrong, in one plain sentence.
   - What the user will see because of it (for example "no push arrives", "notifications don't show").
   - The exact fix, from the FIX line. Use a numbered sub-list when the fix has several steps.
4. Mention an INFO line only when it is relevant to the reported problem.
5. If the report lists several modules, say which module each problem belongs to.

Do not paste the raw report back.

### Common causes

| Finding | Meaning |
| --- | --- |
| Partner placeholder or `init()` partner wrong or template value | The SDK and deep links use the wrong partner |
| `-nh` artifact with HMS dependencies | The build may fail or the SDK may not match the store |
| `FirebaseMessagingService` not declared | FCM messages never reach the app |
| `handleFCMNotification` missing | Insider pushes are received but not shown |
| `POST_NOTIFICATIONS` missing | Android 13 and later do not show notifications |
| `minSdk` below 24 | The Insider SDK does not run on that API level |

## Step 4: If there are no FAILs

The project side looks correct, so the problem is most likely in the push itself. Ask the user to check that the campaign has a valid FCM server key in the Insider panel and that the device token is registered for this partner. Suggest sharing the report file (its path is printed after "Report saved to:") and the Logcat output filtered by `Insider` with the Insider contact.

## Step 5: Follow-up

- After the user applies fixes, offer to run the audit again.
- If the user wants Insider set up from scratch, invoke the `insider-android:setup` skill.
