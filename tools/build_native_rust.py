"""Compile Stella Rehost's Android activity directly to an AArch64 shared library."""
from pathlib import Path
import os
import subprocess

ROOT = Path(__file__).resolve().parent
TOOLS = ROOT / "native-tools"
NDK = TOOLS / "android-ndk-r30/toolchains/llvm/prebuilt/linux-x86_64"
environment = os.environ.copy()
environment.update({
    "CARGO_HOME": str(TOOLS / "cargo"),
    "RUSTUP_HOME": str(TOOLS / "rustup"),
    "PATH": str(TOOLS / "cargo/bin") + os.pathsep + str(NDK / "bin") + os.pathsep + environment["PATH"],
    "CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER": str(NDK / "bin/aarch64-linux-android26-clang"),
    "CC_aarch64_linux_android": str(NDK / "bin/aarch64-linux-android26-clang"),
    "CXX_aarch64_linux_android": str(NDK / "bin/aarch64-linux-android26-clang++"),
    "AR_aarch64_linux_android": str(NDK / "bin/llvm-ar"),
    "ANDROID_NDK_HOME": str(TOOLS / "android-ndk-r30"),
})
subprocess.run([
    str(TOOLS / "cargo/bin/cargo"), "build", "--manifest-path", str(ROOT / "rehost/Cargo.toml"),
    "--lib", "-p", "stella-app", "--target", "aarch64-linux-android", "--profile", "android",
    "--jobs", "2",
], env=environment, check=True)
