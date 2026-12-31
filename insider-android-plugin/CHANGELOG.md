# Changelog

## 1.0.0 (unreleased)

First release.

- `/insider-android:start`, `/insider-android:audit` and `/insider-android:setup` skills for Claude Code.
- Audit reads the Gradle files, manifest and sources of each app module. It reports per module and checks the Insider repository, SDK dependency, Huawei / `-nh` match, partner placeholder, `google-services` plugin, minimum API level, permissions, Application initialization and FCM handling.
- Audit tool is Python 3 standard library only, read-only, with the same PASS / INFO / WARN / FAIL report style as the iOS plugin.
- Setup merges Gradle, manifest, Application class and messaging service changes from templates, then verifies with the audit and `./gradlew :app:assembleDebug`.
- Not included yet: a payload check for push data (`payload` command in the iOS plugin); the Insider Android payload keys still need to be confirmed.
