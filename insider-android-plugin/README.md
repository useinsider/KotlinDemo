# Insider Android SDK Integration Skills

A [Claude Code](https://claude.com/claude-code) plugin that checks and sets up the Insider Android SDK in your Android Studio project.

- **Audit** finds why push notifications don't arrive or don't show, and gives you the exact fix for each problem. It only reads your project; nothing is changed or uploaded.
- **Setup** integrates the Insider SDK with push notifications: Gradle repository and dependencies, the partner placeholder, permissions, the Application class and the Firebase Cloud Messaging service. It then verifies the result with the audit and a Gradle build.

## Requirements

- Android Studio with a Gradle project
- Python 3 (for the audit; macOS: `xcode-select --install`)
- Claude Code
- Access to this repository, and a GitHub login that `git` can use (for example `gh auth login`)
- A Firebase project with `google-services.json` for the app

## Install

Clone the repository, then add the `insider-android-plugin` folder inside it as a marketplace:

```bash
git clone https://github.com/useinsider/kotlindemo.git
claude plugin marketplace add ./kotlindemo/insider-android-plugin
claude plugin install insider-android@insider-sdk-integration-skills-android
```

To update, run `git pull` in the clone and run the `marketplace add` command again.

## Use

Start Claude Code in any folder and run one of these commands:

| Command | What it does |
| --- | --- |
| `/insider-android:start` | Asks whether you want to set up Insider or audit an existing integration |
| `/insider-android:audit` | Audits your project. It reports each problem with its fix |
| `/insider-android:setup` | Sets up the Insider SDK with push notifications |

You can also describe the problem in your own words, for example "push notifications don't show on Android", in any language.

When asked, give the path to the folder that contains your `settings.gradle(.kts)` and `app/`.

## What the audit checks

The audit reads your Gradle files, manifest and sources. It reports each app module separately.

| Area | Checks |
| --- | --- |
| Project | Insider Maven repository |
| Gradle | SDK dependency, `-nh` / HMS match, Firebase Messaging, partner placeholder, `google-services` plugin, minimum API level |
| Manifest | INTERNET, network state and notification permissions |
| Application | SDK initialization, Application class declared, partner name in `init()` matches the placeholder |
| Push (FCM) | Messaging service declared for `MESSAGING_EVENT`, Insider message handling, token forwarding |

Results are ✓ PASS, ℹ INFO, ⚠ WARN (should be reviewed) and ✗ FAIL (needs a fix).

The audit checks the project files, not the running app. Some checks are heuristics, for example it looks for the call text in the source. Confirm a result on a device when in doubt.

## Running the audit without Claude Code

```bash
bash kotlindemo/insider-android-plugin/scripts/run-audit.sh /path/to/YourApp
```

It prints the report and saves `last-report.txt` in the cache folder (or the file given with `--report`).

## Support

Share the audit report with your Insider contact or Insider support.
