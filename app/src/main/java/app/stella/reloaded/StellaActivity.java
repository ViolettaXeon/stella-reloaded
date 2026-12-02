package app.stella.reloaded;

import android.app.NativeActivity;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.widget.Toast;

/** Android surface and lifecycle only; the game executes in native ARM64 Rust. */
public final class StellaActivity extends NativeActivity {
    private boolean toonsOpening;

    /** Called on the native game thread through JNI, then handled on UI thread. */
    public void openPlatformUrl(final String target) {
        runOnUiThread(new Runnable() {
            @Override public void run() {
                try {
                    if (ToonsActivity.HOME.equals(target)) {
                        if (toonsOpening) return;
                        toonsOpening = true;
                        startActivity(new Intent(StellaActivity.this, ToonsActivity.class));
                    } else {
                        Uri uri = Uri.parse(target);
                        if ("https".equals(uri.getScheme()) || "http".equals(uri.getScheme())) {
                            startActivity(new Intent(Intent.ACTION_VIEW, uri).addCategory(Intent.CATEGORY_BROWSABLE));
                        }
                    }
                } catch (RuntimeException error) {
                    toonsOpening = false;
                    android.util.Log.e("StellaRevamped", "Could not open platform view", error);
                    Toast.makeText(StellaActivity.this, "No se pudo abrir el enlace", Toast.LENGTH_LONG).show();
                }
            }
        });
    }
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        immersive();
    }

    @Override public void onResume() {
        super.onResume();
        toonsOpening = false;
        immersive();
    }

    @Override public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if (focused) immersive();
    }

    private void immersive() {
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if (Build.VERSION.SDK_INT >= 28) {
            WindowManager.LayoutParams attributes = getWindow().getAttributes();
            attributes.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            getWindow().setAttributes(attributes);
        }
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            WindowInsetsController controller = getWindow().getInsetsController();
            if (controller != null) {
                controller.hide(WindowInsets.Type.systemBars());
                controller.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
            }
        } else {
            getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        }
    }
}
