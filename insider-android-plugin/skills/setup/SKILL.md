---
name: setup
description: Sets up the Insider Android SDK with push notifications (Gradle repositories and dependencies, manifest placeholder, permissions, Application class initialization, Firebase Cloud Messaging service) in an Android Studio project, end to end. Verifies with the audit and a Gradle build. Use when the user wants to integrate or install Insider on Android from scratch.
---

# Insider Android SDK Setup

Scope: core Insider SDK initialization plus push notifications through Firebase Cloud Messaging (FCM).

Reply in the user's language. Keep code, file names, Gradle tasks and PASS/WARN/FAIL labels in English.

**You do the work.** Edit the Gradle files, manifest and Kotlin/Java sources yourself. The user only answers questions. Manual steps are limited to Step 8.

Tools in this plugin:
- Templates: `${CLAUDE_PLUGIN_ROOT}/tools/setup/Templates/` (`InsiderApplication.kt`, `InsiderFirebaseMessagingService.kt`, `gradle-snippets.kts`)
- Audit: `${CLAUDE_PLUGIN_ROOT}/scripts/run-audit.sh`

## Step 1: Project path

Ask:
> Please provide the path to your Android Studio project folder (the folder that contains `settings.gradle(.kts)` and `app/`). You can drag the folder from Finder into this chat.

Then inspect the project without changing anything:
- Find `settings.gradle(.kts)`, the root `build.gradle(.kts)` and the app module's `build.gradle(.kts)`. Note whether the project uses Groovy or Kotlin DSL (`.kts` means Kotlin).
- Read `app/src/main/AndroidManifest.xml`: the `android:name` of `<application>`, existing permissions and services.
- Read `minSdk` and `namespace` (or `applicationId`) from the app module. The package name is needed for the new files.
- Check whether `app/google-services.json` exists. If not, Step 4a asks for it.
- Look for an existing `Application` subclass.
- If the code already contains `Insider.Instance.init`, tell the user the SDK appears to be integrated already and offer the `insider-android:audit` skill instead.

Summarize what you found in 3 to 5 lines.

## Step 2: Minimum SDK

The Insider SDK needs API 24 or higher. If `minSdk` is lower, ask before changing it, because raising it can drop older devices.

## Step 3: Store distribution

Ask:
> Is the app published to Huawei AppGallery as well as Google Play, or only to Google Play?

- **AppGallery and Google Play** → `com.useinsider:insider:<version>` and the Huawei HMS artifacts from the Insider docs.
- **Google Play only** → `com.useinsider:insider:<version>-nh`, and no `com.huawei.hms:*` artifacts.

## Step 4: Partner name

Ask:
> What is your partner name in the Insider panel? Use lowercase, no spaces. It is shown at the top right of the Insider panel next to your username, or your Insider One contact can give it to you.

## Step 4a: Firebase config file (google-services.json)

The partner provides this file. It is downloaded from the Firebase console for the app's Android entry (Project settings → your Android app → `google-services.json`). Insider does not provide it.

If `app/google-services.json` does not exist, ask:
> Please give the path to the `google-services.json` you downloaded from the Firebase console for this app. I will copy it into the `app/` folder on this computer. I will not upload or share it, and I will not paste its contents into this chat, because it contains keys.

Then:
1. Read `client[].client_info.android_client_info.package_name` from the file.
2. Compare it with the `applicationId` from Step 1. If it matches one client, continue. If it matches none, stop and ask which package name is correct. Do not change `applicationId` on your own.
3. Copy the file to `app/google-services.json`. If that file already exists and differs, ask before overwriting it.

Only after this step, apply the `google-services` plugin in Step 5.

## Step 5: Configure Gradle and the manifest (automatic)

Use `${CLAUDE_PLUGIN_ROOT}/tools/setup/Templates/gradle-snippets.kts` as the reference. Merge into the existing files; never replace the user's code.

1. **Repository:** add `maven { url = uri("https://mobilesdk.useinsider.com/android") }` to the repositories in `settings.gradle(.kts)`. In legacy projects, put it in the root build file.
2. **Plugin:** apply `com.google.gms.google-services` in the app module, after Step 4a has placed `google-services.json`. For AppGallery also add the Huawei `agcp` plugin in the root build file, as the Insider docs describe.
3. **Partner placeholder:** inside `android { defaultConfig { } }` set `manifestPlaceholders["partner"] = "<PARTNER_NAME>"` (Groovy: `manifestPlaceholders = ['partner': '<PARTNER_NAME>']`).
4. **Dependencies:** in the app module add `com.useinsider:insider:<version>` (or the `-nh` version from Step 3), `com.google.firebase:firebase-messaging`, and the AndroidX and Google Play dependencies listed in the template. Use the versions from the current Insider Android documentation, not versions copied from older examples.
5. **Manifest permissions:** add `INTERNET` and `ACCESS_NETWORK_STATE`, and `POST_NOTIFICATIONS` (Android 13 and later need a runtime request too).

Explain each change in one short line.

## Step 6: Initialize the SDK in the Application class (automatic)

Use `${CLAUDE_PLUGIN_ROOT}/tools/setup/Templates/InsiderApplication.kt` as the reference.

- If the app has an `Application` class, add `Insider.Instance.init(this, "<PARTNER_NAME>")` at the start of its `onCreate()`, after `super.onCreate()`. Keep the user's existing code.
- If it has none, create one from the template, declare it in `AndroidManifest.xml` with `android:name=".<ClassName>"` on `<application>`.
- Java projects: the call is `Insider.Instance.init(this, "<PARTNER_NAME>");`.

Show the user the lines you added.

## Step 7: Firebase messaging service (automatic)

Use `${CLAUDE_PLUGIN_ROOT}/tools/setup/Templates/InsiderFirebaseMessagingService.kt` as the reference.

- Create the service in the app's package. If the app already has a `FirebaseMessagingService`, merge its methods into that class.
- `onMessageReceived`: when `remoteMessage.data["source"] == "Insider"`, call `Insider.Instance.handleFCMNotification(applicationContext, remoteMessage)` and return.
- `onNewToken`: call `Insider.Instance.setPushToken(token)`.
- Declare the service in `AndroidManifest.xml` with `android:exported="false"` and an intent filter for `com.google.firebase.MESSAGING_EVENT`.

## Step 8: Verify and user steps

1. Run the audit and explain it as the `insider-android:audit` skill describes:
   ```bash
   INSIDER_AUDIT_CACHE="${CLAUDE_PLUGIN_DATA}/audit" bash "${CLAUDE_PLUGIN_ROOT}/scripts/run-audit.sh" "<PROJECT_PATH>"
   ```
2. Build the debug variant yourself:
   ```bash
   cd "<PROJECT_PATH>" && ./gradlew :app:assembleDebug
   ```
   Fix any error and repeat Steps 5 to 8 until the audit has no FAIL and the build succeeds. Report to the user only when both pass, or when you are blocked on something only they can provide.
3. Summarize what was set up in at most 5 lines, then ask the user only for:
   - Confirm the partner name in the Insider panel is the same one you set.
   - Confirm FCM is connected to the app in the Firebase console (`google-services.json` from the same Firebase project).
   - Test on a physical device or an emulator with Google Play services. Send a test push from the Insider panel.
   - For AppGallery only: the HMS app configuration in the Huawei console.
