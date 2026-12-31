#!/usr/bin/env python3
"""Insider Android push audit: reads an Android Studio project and reports problems.

Usage: insider_android_audit.py [PROJECT_PATH]

Read-only. Standard library only (Python 3.8+).
Exit codes: 0 no failures, 1 failures found, 2 the tool could not run.
"""
import os
import re
import sys
import xml.etree.ElementTree as ET

VERSION = "1.0.0"
ANDROID_NS = "{http://schemas.android.com/apk/res/android}"
SKIP_DIRS = {"build", ".gradle", ".git", ".idea", "node_modules"}
GRADLE_FILES = ("build.gradle", "build.gradle.kts")
SETTINGS_FILES = ("settings.gradle", "settings.gradle.kts")
SOURCE_EXTS = (".kt", ".java")
MIN_SDK = 24
FCM_ACTION = "com.google.firebase.MESSAGING_EVENT"
TEMPLATE_PARTNER = "your_partner_name"

PASS, INFO, WARN, FAIL = "PASS", "INFO", "WARN", "FAIL"
ICONS = {PASS: "✓", INFO: "ℹ", WARN: "⚠", FAIL: "✗"}

PARTNER_PLACEHOLDER_RE = re.compile(r"""['"]partner['"]\s*(?:\]\s*=|:)\s*['"]([^'"]*)['"]""")
INIT_RE = re.compile(r"""Insider\.Instance\.init\(\s*[^,]+,\s*"([^"]*)""", re.S)
INIT_ANY_RE = re.compile(r"Insider\.Instance\.init\(")


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def walk_files(root, names=None, exts=None):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if names and name not in names:
                continue
            if exts and not name.endswith(exts):
                continue
            yield os.path.join(dirpath, name)


def is_app_plugin_line(line):
    return "com.android.application" in line and "apply false" not in line


def find_app_modules(root):
    modules = []
    for path in walk_files(root, names=GRADLE_FILES):
        text = read_text(path) or ""
        if any(is_app_plugin_line(line) for line in text.splitlines()):
            modules.append(os.path.dirname(path))
    return sorted(set(modules))


def first_existing(folder, names):
    for name in names:
        path = os.path.join(folder, name)
        if os.path.isfile(path):
            return path
    return None


def find_source(mod_dir, fqcn):
    """Finds the Kotlin or Java file that declares the class (matched by simple name)."""
    simple = fqcn.split(".")[-1]
    src = os.path.join(mod_dir, "src")
    for path in walk_files(src, exts=SOURCE_EXTS):
        base = os.path.basename(path)
        if base in (simple + ".kt", simple + ".java"):
            return path
    return None


def resolve_class(name, package):
    if name and name.startswith("."):
        return (package or "") + name
    return name or ""


def is_template(value):
    """True for values still left from the Insider or Android Studio templates."""
    return value == TEMPLATE_PARTNER or value.upper().startswith("INSERT")


def add(checks, name, status, message, fix=None):
    checks.append((name, status, message, fix))


def audit_project(root):
    checks = []
    texts = []
    for name in SETTINGS_FILES + GRADLE_FILES:
        path = os.path.join(root, name)
        if os.path.isfile(path):
            texts.append(read_text(path) or "")
    if "mobilesdk.useinsider.com/android" in "\n".join(texts):
        add(checks, "Insider repository", PASS, "mobilesdk.useinsider.com/android is in the Gradle repositories.")
    else:
        add(checks, "Insider repository", FAIL,
            "The Insider Maven repository is missing.",
            'Add maven { url = uri("https://mobilesdk.useinsider.com/android") } to the repositories in '
            "settings.gradle(.kts) (or to the root build.gradle(.kts) in legacy projects).")
    return checks


def audit_gradle(checks, mod_dir, text):
    dep = re.search(r"""com\.useinsider:insider:([^\s'"\)]+)""", text)
    version = dep.group(1) if dep else ""
    if dep:
        add(checks, "Insider SDK dependency", PASS, f"com.useinsider:insider:{version}")
    else:
        add(checks, "Insider SDK dependency", FAIL,
            "com.useinsider:insider is not in this module's dependencies.",
            'Add implementation("com.useinsider:insider:<version>") to the app module build.gradle(.kts).')

    if version:
        nh = version.endswith("-nh")
        hms = "com.huawei.hms" in text
        if nh and hms:
            add(checks, "Distribution flavor", FAIL,
                "The -nh artifact is used together with com.huawei.hms dependencies.",
                "Remove the com.huawei.hms:* dependencies, or drop -nh if the app is on AppGallery.")
        elif not nh and not hms:
            add(checks, "Distribution flavor", WARN,
                "No Huawei HMS dependencies and no -nh artifact.",
                "If the app is on AppGallery, add the com.huawei.hms:* dependencies. "
                "If it is on Google Play only, use com.useinsider:insider:<version>-nh.")
        else:
            add(checks, "Distribution flavor", PASS, "Artifact matches the HMS dependencies.")

    if "com.google.firebase:firebase-messaging" in text:
        add(checks, "Firebase Messaging dependency", PASS, "com.google.firebase:firebase-messaging is present.")
    else:
        add(checks, "Firebase Messaging dependency", FAIL,
            "com.google.firebase:firebase-messaging is missing.",
            'Add implementation("com.google.firebase:firebase-messaging:<version>") to the app module.')

    placeholder = PARTNER_PLACEHOLDER_RE.search(text)
    if not placeholder:
        add(checks, "Partner placeholder", FAIL,
            "manifestPlaceholders does not set 'partner'.",
            "Inside android { defaultConfig { } } add manifestPlaceholders = ['partner': '<your partner name>'] "
            "(Kotlin DSL: manifestPlaceholders[\"partner\"] = \"<your partner name>\").")
    else:
        value = placeholder.group(1)
        if is_template(value):
            add(checks, "Partner placeholder", FAIL,
                f"The partner placeholder still has the template value '{value}'.",
                "Replace it with the partner name from the Insider panel (lowercase).")
        elif value != value.lower():
            add(checks, "Partner placeholder", WARN,
                f"Partner name '{value}' is not lowercase.",
                "Use the partner name in lowercase, exactly as shown in the Insider panel.")
        else:
            add(checks, "Partner placeholder", PASS, f"partner = '{value}'")

    if "google-services" in text:
        add(checks, "google-services plugin", PASS, "The google-services plugin is applied.")
    else:
        add(checks, "google-services plugin", WARN,
            "The google-services plugin is not applied.",
            'Apply id("com.google.gms.google-services") (or apply plugin: "com.google.gms.google-services") in the app module.')

    app_id = re.search(r"""applicationId\s*=?\s*["']([^"']*)["']""", text)
    if app_id and is_template(app_id.group(1)):
        add(checks, "applicationId", FAIL,
            f"applicationId is still the template value '{app_id.group(1)}'.",
            "Set applicationId to your app's package name, the same one as in google-services.json.")
    elif app_id:
        add(checks, "applicationId", PASS, f"applicationId = {app_id.group(1)}")

    min_sdk = re.search(r"minSdk(?:Version)?\s*=?\s*(\d+)", text)
    if not min_sdk:
        add(checks, "minSdk", INFO, "minSdk is not set in this file (it may come from a version catalog).")
    elif int(min_sdk.group(1)) < MIN_SDK:
        add(checks, "minSdk", FAIL,
            f"minSdk is {min_sdk.group(1)}; the Insider SDK requires API {MIN_SDK} or higher.",
            f"Set minSdk to {MIN_SDK} or higher.")
    else:
        add(checks, "minSdk", PASS, f"minSdk is {min_sdk.group(1)}.")


def audit_manifest(checks, mod_dir, package):
    path = os.path.join(mod_dir, "src", "main", "AndroidManifest.xml")
    if not os.path.isfile(path):
        add(checks, "AndroidManifest.xml", FAIL, "src/main/AndroidManifest.xml was not found.",
            "Check the app module's source set.")
        return None, None
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as error:
        add(checks, "AndroidManifest.xml", FAIL, f"The manifest is not valid XML: {error}",
            "Fix the XML syntax in AndroidManifest.xml.")
        return None, None

    perms = {p.get(ANDROID_NS + "name") for p in root.iter("uses-permission")}
    if "android.permission.INTERNET" in perms:
        add(checks, "INTERNET permission", PASS, "Present.")
    else:
        add(checks, "INTERNET permission", FAIL, "android.permission.INTERNET is missing.",
            'Add <uses-permission android:name="android.permission.INTERNET" /> to AndroidManifest.xml.')
    for perm, why in (
        ("android.permission.ACCESS_NETWORK_STATE", "the SDK checks connectivity"),
        ("android.permission.POST_NOTIFICATIONS", "Android 13 and later need it to show notifications"),
    ):
        if perm in perms:
            add(checks, perm.split(".")[-1], PASS, "Present.")
        else:
            add(checks, perm.split(".")[-1], WARN, f"{perm} is missing ({why}).",
                f'Add <uses-permission android:name="{perm}" /> to AndroidManifest.xml.')

    app = root.find("application")
    app_class = resolve_class(app.get(ANDROID_NS + "name") if app is not None else None, package)
    service_class = None
    if app is not None:
        for service in app.findall("service"):
            actions = {a.get(ANDROID_NS + "name") for f in service.iter("intent-filter") for a in f.iter("action")}
            if FCM_ACTION in actions:
                service_class = resolve_class(service.get(ANDROID_NS + "name"), package)
    return app_class, service_class


def audit_application(checks, mod_dir, app_class, placeholder_partner):
    inits = []
    for path in walk_files(os.path.join(mod_dir, "src"), exts=SOURCE_EXTS):
        text = read_text(path) or ""
        if INIT_ANY_RE.search(text):
            match = INIT_RE.search(text)
            inits.append((path, match.group(1) if match else None))

    app_file = find_source(mod_dir, app_class) if app_class else None
    app_inits = [i for i in inits if app_file and os.path.samefile(i[0], app_file)]

    if app_inits:
        add(checks, "SDK initialized", PASS, f"Insider.Instance.init is called in {os.path.basename(app_file)}.")
    elif inits:
        add(checks, "SDK initialized", INFO,
            "Insider.Instance.init is called outside the Application class (late initialization). "
            "Check that completeDeferredInit() is called after init().")
    else:
        add(checks, "SDK initialized", FAIL, "Insider.Instance.init(...) is not called anywhere in the app.",
            'In onCreate() of your Application class call Insider.Instance.init(this, "<partner name>").')

    if not app_class:
        add(checks, "Application class", WARN,
            "No Application class is declared in AndroidManifest.xml.",
            'Create an Application subclass that calls init() and set android:name on <application>. '
            "Skip this if you use late initialization.")
    elif app_file is None:
        add(checks, "Application class", FAIL, f"Source file for {app_class} was not found.",
            "Check that android:name in AndroidManifest.xml matches the class.")
    else:
        add(checks, "Application class", PASS, f"{app_class} is declared in the manifest.")

    partners = {p for _, p in inits if p is not None}
    template_partners = sorted(p for p in partners if is_template(p))
    if template_partners:
        add(checks, "Partner in init", FAIL,
            f"init() still uses the template value '{', '.join(template_partners)}'.",
            "Replace it with the partner name from the Insider panel.")
    elif partners and placeholder_partner and partners != {placeholder_partner}:
        add(checks, "Partner in init", FAIL,
            f"init() uses '{', '.join(sorted(partners))}' but manifestPlaceholders uses '{placeholder_partner}'.",
            "Use the same partner name in init() and in manifestPlaceholders['partner'].")
    elif partners:
        add(checks, "Partner in init", PASS, "init() uses partner '" + ", ".join(sorted(partners)) + "'.")


def audit_messaging(checks, mod_dir, service_class):
    if not service_class:
        add(checks, "FirebaseMessagingService", FAIL,
            f"No service with the {FCM_ACTION} intent filter is declared in AndroidManifest.xml.",
            "Create InsiderFirebaseMessagingService (FirebaseMessagingService) and declare it in the manifest "
            f"with an intent-filter for {FCM_ACTION}.")
        return
    source = find_source(mod_dir, service_class)
    if source is None:
        add(checks, "FirebaseMessagingService", FAIL, f"Source file for {service_class} was not found.",
            "Check that the service class in AndroidManifest.xml exists.")
        return
    add(checks, "FirebaseMessagingService", PASS, f"{service_class} is declared with {FCM_ACTION}.")
    text = read_text(source) or ""
    if "handleFCMNotification" in text:
        add(checks, "Insider push handling", PASS, "onMessageReceived forwards Insider messages to the SDK.")
    else:
        add(checks, "Insider push handling", FAIL,
            "The service does not call Insider.Instance.handleFCMNotification, so Insider pushes are not shown.",
            "In onMessageReceived, when remoteMessage.data[\"source\"] == \"Insider\", call "
            "Insider.Instance.handleFCMNotification(applicationContext, remoteMessage).")
    if "setPushToken" in text:
        add(checks, "Token forwarding", PASS, "onNewToken calls Insider.Instance.setPushToken.")
    else:
        add(checks, "Token forwarding", WARN, "onNewToken does not call Insider.Instance.setPushToken.",
            "In onNewToken(token) call Insider.Instance.setPushToken(token).")


def audit(root):
    sections = []
    sections.append(("Project", audit_project(root)))
    modules = find_app_modules(root)
    for mod_dir in modules:
        rel = os.path.relpath(mod_dir, root)
        label = "app" if rel == "." else rel
        gradle_path = first_existing(mod_dir, GRADLE_FILES)
        gradle_text = read_text(gradle_path) or ""
        package_match = re.search(r"""(?:namespace|applicationId)\s*=?\s*["']([\w.]+)["']""", gradle_text)
        package = package_match.group(1) if package_match else None

        gradle_checks = []
        audit_gradle(gradle_checks, mod_dir, gradle_text)
        sections.append((f"Gradle — {label}", gradle_checks))
        placeholder = PARTNER_PLACEHOLDER_RE.search(gradle_text)
        placeholder_partner = placeholder.group(1) if placeholder else None

        manifest_checks = []
        app_class, service_class = audit_manifest(manifest_checks, mod_dir, package)
        sections.append((f"Manifest — {label}", manifest_checks))

        app_checks = []
        audit_application(app_checks, mod_dir, app_class, placeholder_partner)
        sections.append((f"Application — {label}", app_checks))

        push_checks = []
        audit_messaging(push_checks, mod_dir, service_class)
        sections.append((f"Push (FCM) — {label}", push_checks))
    return modules, sections


def count(sections, status):
    return sum(1 for _, checks in sections for c in checks if c[1] == status)


def print_report(root, modules, sections):
    print("")
    print(f"━━━ Insider Android Push Audit ━━━")
    print(f"Tool version: {VERSION}")
    print(f"Input: {root}")
    print(f"App modules: {', '.join(os.path.relpath(m, root) for m in modules)}")
    print("")
    for title, checks in sections:
        print(f"[{title}]")
        for name, status, message, fix in checks:
            print(f"  {ICONS[status]} {name}")
            print(f"    {message}")
            if fix and status in (WARN, FAIL):
                print(f"    FIX: {fix}")
        print("")

    passes, warns, fails = count(sections, PASS), count(sections, WARN), count(sections, FAIL)
    print("━━━ Summary ━━━")
    print(f"  PASS {passes}/{passes + warns + fails}  WARN {warns}  FAIL {fails}")
    print("")
    if fails:
        print(f"{fails} failure(s) detected. Fix them before testing push notifications.")
    elif warns:
        print("No critical failures. Review warnings above.")
    else:
        print("All checks passed.")
    print("")
    return fails


def main(argv):
    if "--version" in argv:
        print(VERSION)
        return 0
    if "--help" in argv or "-h" in argv:
        print("Usage: insider_android_audit.py [PROJECT_PATH]")
        return 0
    args = [a for a in argv if not a.startswith("-")]
    root = os.path.abspath(args[0] if args else os.getcwd())
    if not os.path.isdir(root):
        print(f"error: [Insider Android Audit] folder does not exist: {root}", file=sys.stderr)
        return 2
    modules, sections = audit(root)
    if not modules:
        print("error: [Insider Android Audit] no Android app module found. Give the folder that contains "
              "settings.gradle(.kts) and app/ (a build.gradle(.kts) with com.android.application).", file=sys.stderr)
        return 2
    fails = print_report(root, modules, sections)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
