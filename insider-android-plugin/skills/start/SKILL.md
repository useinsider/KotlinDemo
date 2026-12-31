---
name: start
description: Insider Android SDK assistant entry point. Use when the user wants help with the Insider Android SDK in an Android Studio project and has not said whether they want a new integration or an audit, for example "help me with Insider on Android" or "/insider-android:start". Asks which one and hands over to the setup or audit skill.
---

# Insider Android SDK Assistant

Reply in the user's language. Keep code, file names, Gradle and Android Studio menu paths and PASS/WARN/FAIL labels in English.

Ask this and nothing else. Do not run tools or read files first:

> **Insider Android SDK Assistant**
>
> What would you like to do?
>
> **1.** Set up a new Insider integration in an Android Studio project
> **2.** Audit an existing integration (for example, push or rich push images not working)
>
> Type **1** or **2**.

- **1** → invoke the `insider-android:setup` skill and follow it.
- **2** → invoke the `insider-android:audit` skill and follow it.
- Anything else → ask again: "Please type **1** to set up a new integration or **2** to audit an existing one."

If the user already said what they want ("audit my project", "set up Insider"), skip the question and invoke the matching skill directly.
