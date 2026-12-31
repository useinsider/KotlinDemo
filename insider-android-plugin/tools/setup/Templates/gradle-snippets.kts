// ---- settings.gradle.kts: inside dependencyResolutionManagement { repositories { } }
// (Legacy projects: put this in the root build.gradle.kts allprojects/repositories block.)
maven { url = uri("https://mobilesdk.useinsider.com/android") }

// ---- app/build.gradle.kts: inside android { defaultConfig { } }
manifestPlaceholders["partner"] = "__PARTNER_NAME__"

// ---- app/build.gradle.kts: inside dependencies { }
// Google Play only: use the -nh suffix and do not add HMS.
// AppGallery and Google Play: no suffix, and add the com.huawei.hms artifacts from the Insider docs.
implementation("com.useinsider:insider:__INSIDER_VERSION__")
implementation("com.google.firebase:firebase-messaging:__FIREBASE_MESSAGING_VERSION__")
implementation("androidx.lifecycle:lifecycle-process:__LIFECYCLE_VERSION__")
implementation("androidx.work:work-runtime:__WORK_VERSION__")
implementation("androidx.security:security-crypto:__SECURITY_VERSION__")
implementation("com.google.android.gms:play-services-location:__LOCATION_VERSION__")
implementation("com.google.android.play:review:__REVIEW_VERSION__")
// Use the versions from the current Insider Android documentation; do not copy old values.
