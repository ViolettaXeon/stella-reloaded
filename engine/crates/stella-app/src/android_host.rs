//! Android ARM64 entry point: native window, wgpu, native audio and Lua 5.1.
//! Resources are staged by BootstrapActivity; saves remain in private appdata.

use std::ffi::{CString, c_char, c_int};
use anyhow::{Context, Result};
use winit::platform::android::{activity::AndroidApp, EventLoopBuilderExtAndroid};
use jni::{JavaVM, objects::{GlobalRef, JObject, JValue}};
use std::sync::Mutex;

struct AndroidPlatformBridge {
    vm: JavaVM,
    activity: GlobalRef,
}

static PLATFORM_BRIDGE: Mutex<Option<AndroidPlatformBridge>> = Mutex::new(None);

struct PlatformBridgeLifetime;

impl Drop for PlatformBridgeLifetime {
    fn drop(&mut self) {
        // A later NativeActivity instance must never retain an old Activity.
        if let Ok(mut bridge) = PLATFORM_BRIDGE.lock() {
            *bridge = None;
        }
    }
}

fn install_platform_bridge(android: &AndroidApp) -> Result<PlatformBridgeLifetime> {
    // AndroidApp owns both pointers while run() and its event loop are alive.
    let vm = unsafe { JavaVM::from_raw(android.vm_as_ptr().cast()) }?;
    let activity = {
        let env = vm.attach_current_thread()?;
        // JObject does not delete this borrowed global reference on drop.
        let borrowed = unsafe { JObject::from_raw(android.activity_as_ptr().cast()) };
        env.new_global_ref(&borrowed)?
    };
    *PLATFORM_BRIDGE.lock().map_err(|_| anyhow::anyhow!("Android bridge lock poisoned"))? =
        Some(AndroidPlatformBridge { vm, activity });
    Ok(PlatformBridgeLifetime)
}

pub(crate) fn open_platform_url(target: &str) -> Result<()> {
    let bridge = PLATFORM_BRIDGE.lock().map_err(|_| anyhow::anyhow!("Android bridge lock poisoned"))?;
    let bridge = bridge.as_ref().context("Android Activity is unavailable")?;
    let mut env = bridge.vm.attach_current_thread()?;
    let result: jni::errors::Result<()> = env.with_local_frame(8, |env| {
        let target = env.new_string(target)?;
        env.call_method(bridge.activity.as_obj(), "openPlatformUrl", "(Ljava/lang/String;)V",
            &[JValue::Object(target.as_ref())])?;
        Ok(())
    });
    if result.is_err() && env.exception_check().unwrap_or(false) {
        let _ = env.exception_describe();
        let _ = env.exception_clear();
    }
    result.context("open Android platform URL")?;
    Ok(())
}

#[link(name = "log")]
unsafe extern "C" {
    fn __android_log_write(priority: c_int, tag: *const c_char, text: *const c_char) -> c_int;
}

fn android_log(priority: c_int, message: &str) {
    if let Ok(message) = CString::new(message.replace('\0', " ")) {
        unsafe { __android_log_write(priority, c"StellaRevamped".as_ptr(), message.as_ptr()); }
    }
}

struct AndroidLogger;
static LOGGER: AndroidLogger = AndroidLogger;

impl log::Log for AndroidLogger {
    fn enabled(&self, metadata: &log::Metadata<'_>) -> bool {
        metadata.level() <= log::Level::Info
    }

    fn log(&self, record: &log::Record<'_>) {
        if self.enabled(record.metadata()) {
            android_log(match record.level() {
                log::Level::Error => 6,
                log::Level::Warn => 5,
                _ => 4,
            }, &format!("{}: {}", record.target(), record.args()));
        }
    }

    fn flush(&self) {}
}

fn run(android: AndroidApp) -> Result<()> {
    let _platform_bridge_lifetime = install_platform_bridge(&android)?;
    let language = android.config().language().unwrap_or_else(|| "en".into());
    let country = android.config().country().unwrap_or_default();
    let locale = if country.is_empty() { language } else { format!("{language}_{country}") };
    let root = android.internal_data_path().context("Android private storage unavailable")?.join("stella");
    std::env::set_current_dir(&root).context("select private Stella runtime")?;
    let data = root.join("data");
    anyhow::ensure!(data.join("scripts/game.lua").is_file(), "Stella resources are missing");
    let event_loop = crate::EventLoop::builder()
        .with_android_app(android)
        .build()
        .context("create Android event loop")?;
    let mut app = crate::StellaApp::new_with_missing_global_diagnostics(
        data,
        crate::GameResolution::default(),
        false,
        crate::PlatformServiceOptions { local_services: true, ..Default::default() },
    )?;
    app.runtime.set_preferred_language(&locale)
        .map_err(|error| anyhow::anyhow!("apply Android language: {error}"))?;
    android_log(4, "Native ARM64 engine started; using wgpu and native audio");
    let result = event_loop.run_app(&mut app).context("run Android game loop");
    app.finish_window_run(result)
}

#[unsafe(no_mangle)]
pub fn android_main(android: AndroidApp) {
    let _ = log::set_logger(&LOGGER);
    log::set_max_level(log::LevelFilter::Info);
    std::panic::set_hook(Box::new(|panic| android_log(6, &format!("Native panic: {panic}"))));
    match std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| run(android))) {
        Ok(Ok(())) => android_log(4, "Native game exited normally"),
        Ok(Err(error)) => android_log(6, &format!("Native game failed: {error:#}")),
        Err(_) => android_log(6, "Native game stopped after a panic"),
    }
}
