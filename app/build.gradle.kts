plugins { id("com.android.application") }
android {
 namespace = "app.stella.reloaded"
 compileSdk = 35
 defaultConfig {
  applicationId = "app.stella.reloaded"
  minSdk = 26
  targetSdk = 35
  versionCode = 7
  versionName = "0.7-dev"
  ndk { abiFilters += "arm64-v8a" }
 }
 buildTypes { release { isMinifyEnabled = false } }
 compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
 packaging { jniLibs.useLegacyPackaging = true }
}
val verifyRuntime by tasks.registering {
 doLast {
  check(file("src/main/jniLibs/arm64-v8a/libstella_revamped.so").isFile) { "Compile the Rust ARM64 library first; see README.md" }
  check(file("src/main/assets/runtime/data.pack").isFile && file("src/main/assets/runtime/files.json").isFile) { "Prepare your private runtime resources; see README.md" }
 }
}
tasks.named("preBuild").configure { dependsOn(verifyRuntime) }
