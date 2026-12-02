package app.stella.reloaded;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.os.Bundle;
import android.util.Log;
import android.view.Gravity;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import java.io.IOException;
import java.io.InputStream;

/** Stage immutable game resources before the NativeActivity's surface starts. */
public final class BootstrapActivity extends Activity {
    private ProgressBar progress;
    private TextView status;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setGravity(Gravity.CENTER);
        layout.setPadding(64, 48, 64, 48);
        layout.setBackgroundColor(Color.rgb(28, 22, 40));
        status = new TextView(this);
        status.setText("Preparando Stella Revamped…");
        status.setTextColor(Color.WHITE);
        status.setTextSize(20);
        status.setGravity(Gravity.CENTER);
        layout.addView(status);
        progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progress.setMax(100);
        layout.addView(progress, new LinearLayout.LayoutParams(-1, -2));
        setContentView(layout);
        new Thread(new Runnable() {
            @Override public void run() {
                try {
                    prepareResources();
                    runOnUiThread(new Runnable() {
                        @Override public void run() {
                            if (!isFinishing()) {
                                startActivity(new Intent(BootstrapActivity.this, StellaActivity.class));
                                finish();
                            }
                        }
                    });
                } catch (final Exception error) {
                    Log.e("StellaRevamped", "Resource preparation failed", error);
                    runOnUiThread(new Runnable() {
                        @Override public void run() {
                            status.setText("No se pudieron preparar los archivos del juego.\n" + error.getMessage());
                        }
                    });
                }
            }
        }, "stella-resources").start();
    }

    private void prepareResources() throws Exception {
        ResourceInstaller.prepare(new ResourceInstaller.ResourceSource() {
            @Override public InputStream open(String name) throws IOException {
                return getAssets().open(name);
            }
        }, getFilesDir(), new ResourceInstaller.Progress() {
            @Override public void update(final int value) {
                runOnUiThread(new Runnable() {
                    @Override public void run() { progress.setProgress(value); }
                });
            }
        });
    }
}
