package app.stella.reloaded;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.RenderProcessGoneDetail;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

/** Optional online Toons viewer. The game remains in its native Activity. */
public final class ToonsActivity extends Activity {
    public static final String HOME = "https://toonstvclassicremastered.netlify.app/";
    private FrameLayout root;
    private FrameLayout content;
    private LinearLayout panel;
    private ProgressBar progress;
    private WebView web;
    private View fullVideo;
    private WebChromeClient.CustomViewCallback fullVideoCallback;
    private boolean mainFrameFailed;

    private int dp(int value) {
        return (int)(value * getResources().getDisplayMetrics().density + 0.5f);
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        getWindow().setStatusBarColor(Color.BLACK);
        getWindow().setNavigationBarColor(Color.BLACK);
        // Native toolbar stays outside the display cutout; fullscreen video
        // receives its own overlay. Android's ordinary HTTPS checks stay active.
        if (Build.VERSION.SDK_INT >= 30) getWindow().setDecorFitsSystemWindows(true);
        root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);
        panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        root.addView(panel, new FrameLayout.LayoutParams(-1, -1));
        LinearLayout toolbar = new LinearLayout(this);
        toolbar.setGravity(Gravity.CENTER_VERTICAL);
        toolbar.setPadding(dp(4), 0, dp(4), 0);
        toolbar.setBackgroundColor(Color.rgb(42, 24, 61));
        Button close = button("‹ Volver", "Volver al juego");
        close.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View view) { finish(); }
        });
        toolbar.addView(close, new LinearLayout.LayoutParams(-2, -1));
        TextView title = new TextView(this);
        title.setText("Toons.TV");
        title.setTextSize(18);
        title.setTextColor(Color.WHITE);
        title.setGravity(Gravity.CENTER);
        toolbar.addView(title, new LinearLayout.LayoutParams(0, -1, 1));
        Button reload = button("↻", "Recargar Toons.TV");
        reload.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View view) { loadHome(); }
        });
        toolbar.addView(reload, new LinearLayout.LayoutParams(dp(52), -1));
        panel.addView(toolbar, new LinearLayout.LayoutParams(-1, dp(44)));
        progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progress.setMax(100);
        panel.addView(progress, new LinearLayout.LayoutParams(-1, dp(2)));
        content = new FrameLayout(this);
        panel.addView(content, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(root);
        loadHome();
    }

    private Button button(String text, String description) {
        Button result = new Button(this);
        result.setText(text);
        result.setTextColor(Color.WHITE);
        result.setTextSize(16);
        result.setAllCaps(false);
        result.setMinWidth(0);
        result.setMinimumWidth(0);
        result.setContentDescription(description);
        result.setBackgroundColor(Color.TRANSPARENT);
        return result;
    }

    private void loadHome() {
        hideFullVideo();
        if (web != null) {
            content.removeView(web);
            web.destroy();
        }
        content.removeAllViews();
        mainFrameFailed = false;
        progress.setVisibility(View.VISIBLE);
        progress.setProgress(0);
        try {
            web = new WebView(this);
            WebSettings settings = web.getSettings();
            settings.setJavaScriptEnabled(true);
            settings.setDomStorageEnabled(true);
            settings.setMediaPlaybackRequiresUserGesture(true);
            settings.setAllowFileAccess(false);
            settings.setAllowContentAccess(false);
            settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
            settings.setSupportMultipleWindows(false);
            if (Build.VERSION.SDK_INT >= 26) settings.setSafeBrowsingEnabled(true);
            web.setBackgroundColor(Color.BLACK);
            web.setWebViewClient(new WebViewClient() {
                @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                    if (!request.isForMainFrame()) return false;
                    Uri uri = request.getUrl();
                    if ("https".equals(uri.getScheme())
                            && "toonstvclassicremastered.netlify.app".equals(uri.getHost())) return false;
                    if ("https".equals(uri.getScheme()) || "http".equals(uri.getScheme())) openBrowser(uri);
                    return true;
                }

                @Override public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                    if (request.isForMainFrame()) showError("No se pudo cargar Toons.TV. Revisa tu conexión e inténtalo de nuevo.");
                }

                @Override public void onReceivedHttpError(WebView view, WebResourceRequest request,
                        android.webkit.WebResourceResponse response) {
                    if (request.isForMainFrame() && response.getStatusCode() >= 400)
                        showError("La restauración de Toons.TV no está disponible en este momento.");
                }

                @Override public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                    content.removeView(view);
                    view.destroy();
                    if (web == view) web = null;
                    showError("El visor se cerró. Puedes volver a cargar Toons.TV.");
                    return true;
                }
            });
            web.setWebChromeClient(new WebChromeClient() {
                @Override public void onProgressChanged(WebView view, int value) {
                    progress.setProgress(value);
                    if (value == 100 || mainFrameFailed) progress.setVisibility(View.GONE);
                }

                @Override public void onShowCustomView(View view, CustomViewCallback callback) {
                    if (fullVideo != null) { callback.onCustomViewHidden(); return; }
                    fullVideo = view;
                    fullVideoCallback = callback;
                    panel.setVisibility(View.GONE);
                    root.addView(view, new FrameLayout.LayoutParams(-1, -1));
                    root.setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
                }

                @Override public void onHideCustomView() { hideFullVideo(); }
            });
            content.addView(web, new FrameLayout.LayoutParams(-1, -1));
            web.loadUrl(HOME);
        } catch (RuntimeException error) {
            android.util.Log.e("StellaRevamped", "Toons WebView unavailable", error);
            showError("Actualiza Android System WebView o abre la restauración en tu navegador.");
        }
    }

    private void showError(String message) {
        if (isFinishing()) return;
        mainFrameFailed = true;
        progress.setVisibility(View.GONE);
        LinearLayout error = new LinearLayout(this);
        error.setOrientation(LinearLayout.VERTICAL);
        error.setGravity(Gravity.CENTER);
        error.setPadding(dp(24), dp(16), dp(24), dp(16));
        error.setBackgroundColor(Color.rgb(24, 17, 35));
        TextView text = new TextView(this);
        text.setText(message);
        text.setTextColor(Color.WHITE);
        text.setTextSize(18);
        text.setGravity(Gravity.CENTER);
        error.addView(text);
        Button retry = button("Reintentar", "Reintentar la conexión");
        retry.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View view) { loadHome(); }
        });
        error.addView(retry);
        Button browser = button("Abrir en navegador", "Abrir la restauración en el navegador");
        browser.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View view) { openBrowser(Uri.parse(HOME)); }
        });
        error.addView(browser);
        content.addView(error, new FrameLayout.LayoutParams(-1, -1));
    }

    private void openBrowser(Uri uri) {
        try { startActivity(new Intent(Intent.ACTION_VIEW, uri).addCategory(Intent.CATEGORY_BROWSABLE)); }
        catch (RuntimeException error) { Toast.makeText(this, "No hay un navegador disponible", Toast.LENGTH_LONG).show(); }
    }

    private void hideFullVideo() {
        if (fullVideo == null) return;
        root.removeView(fullVideo);
        fullVideo = null;
        panel.setVisibility(View.VISIBLE);
        root.setSystemUiVisibility(View.SYSTEM_UI_FLAG_VISIBLE);
        if (fullVideoCallback != null) {
            fullVideoCallback.onCustomViewHidden();
            fullVideoCallback = null;
        }
    }

    @Override public void onBackPressed() {
        if (fullVideo != null) hideFullVideo();
        else if (web != null && web.canGoBack()) web.goBack();
        else finish();
    }

    @Override public void onResume() {
        super.onResume();
        if (web != null) { web.onResume(); web.resumeTimers(); }
    }

    @Override public void onPause() {
        if (web != null) {
            web.evaluateJavascript("document.querySelectorAll('video,audio').forEach(function(v){v.pause()});"
                + "document.querySelectorAll('iframe').forEach(function(f){try{var u=new URL(f.src);"
                + "if(u.hostname==='www.youtube.com'||u.hostname==='www.youtube-nocookie.com')"
                + "f.contentWindow.postMessage(JSON.stringify({event:'command',func:'pauseVideo',args:[]}),u.origin)}catch(e){}});", null);
            web.onPause();
            web.pauseTimers();
        }
        super.onPause();
    }

    @Override public void onDestroy() {
        hideFullVideo();
        if (web != null) {
            content.removeView(web);
            web.stopLoading();
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }
}
