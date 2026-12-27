package rezelos.port;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.UriPermission;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageInfo;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.ParcelFileDescriptor;
import android.provider.DocumentsContract;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

/** The game in one full-screen WebView, and before it, once, the screen that asks for the media file. */
public final class MainActivity extends Activity {
    private static final int PICK_DATA = 1, PICK_FILE = 2, SAVE_FILE = 3;
    private static final String DATA = "rezelos-veri.dat", KEY = "data";
    private static final int OLDEST_WEBVIEW = 88;             // what the viewer is built for, with what boot.js adds

    private FrameLayout root;
    private WebView web;
    private volatile WebServer server;
    private ValueCallback<Uri[]> picking;
    private long backAt;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if (Build.VERSION.SDK_INT >= 28) {
            WindowManager.LayoutParams p = getWindow().getAttributes();
            p.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            getWindow().setAttributes(p);
        }
        root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);
        setContentView(root);
        wholeScreen();
        openData(null);
    }

    // ---- the media: in the apk itself, else a file beside the app's (copied there over USB) or where the player showed it ----

    private void openData(Uri picked) {
        TextView wait = text("Oyun hazırlanıyor…", 16, 0xffb9b2cc);
        root.removeAllViews();
        root.addView(wait, new FrameLayout.LayoutParams(-2, -2, Gravity.CENTER));
        new Thread(() -> {
            if (server == null) {
                WebServer s = startServer();
                if (s == null) {
                    runOnUiThread(() -> ask("Oyun başlatılamadı. Uygulamayı kapatıp yeniden aç, olmazsa telefonu yeniden başlat.", "Yeniden dene"));
                    return;
                }
                server = s;
                if (isDestroyed()) { s.stop(); return; }
            }
            PackFile found = null;
            String why = null;
            try {
                found = new PackFile(ParcelFileDescriptor.open(new File(getPackageCodePath()), ParcelFileDescriptor.MODE_READ_ONLY), PackFile.WITHIN);
            } catch (IOException ignored) { }                  // the small app: its media is a file of its own
            File beside = new File(getExternalFilesDir(null), DATA);
            String kept = prefs().getString(KEY, null);
            Uri uri = picked != null ? picked : kept != null ? Uri.parse(kept) : null;
            if (found == null && picked == null && beside.isFile()) {
                try {
                    found = new PackFile(ParcelFileDescriptor.open(beside, ParcelFileDescriptor.MODE_READ_ONLY), "");
                } catch (IOException e) { why = "Uygulama klasöründeki veri dosyası okunamadı. Eksik kopyalanmış olabilir."; }
            }
            if (found == null && uri != null) {
                try {
                    ParcelFileDescriptor fd = getContentResolver().openFileDescriptor(uri, "r");
                    if (fd == null) throw new IOException();
                    found = new PackFile(fd, "");
                    if (picked != null) keep(picked);
                } catch (IOException | RuntimeException e) {
                    why = picked != null ? "Bu dosya açılamadı. “" + DATA + "” dosyasını seçtiğinden ve dosyanın tamamının kopyalandığından emin ol."
                        : "Veri dosyası yerinde bulunamadı. Taşıdıysan ya da adını değiştirdiysen yeniden seç.";
                }
            }
            PackFile pack = found;
            String problem = why;
            runOnUiThread(() -> {
                if (isDestroyed()) { if (pack != null) pack.close(); return; }
                if (pack == null) { ask(problem, null); return; }
                server.pack = pack;
                play();
            });
        }, "data").start();
    }

    // The port is fixed (WebServer): the app left a moment ago may still hold it.
    private WebServer startServer() {
        for (int i = 0; i < 25; i++) {
            try {
                return new WebServer(getAssets());
            } catch (IOException e) {
                try { Thread.sleep(200); } catch (InterruptedException stop) { return null; }
            }
        }
        return null;
    }

    private void keep(Uri uri) {
        for (UriPermission p : getContentResolver().getPersistedUriPermissions()) {
            if (!p.getUri().equals(uri)) getContentResolver().releasePersistableUriPermission(p.getUri(), Intent.FLAG_GRANT_READ_URI_PERMISSION);
        }
        getContentResolver().takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION);
        prefs().edit().putString(KEY, uri.toString()).apply();
    }

    private SharedPreferences prefs() { return getSharedPreferences("rezelos", MODE_PRIVATE); }

    /** The screen before the game: asks for the media file, or, with `again`, only says what went wrong and tries once more. */
    private void ask(String problem, String again) {
        boolean pick = again == null;
        root.removeAllViews();
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER);
        box.setPadding(dp(32), dp(32), dp(32), dp(32));
        box.addView(text("Re:Zero\nLost in Memories", 26, Color.WHITE));
        if (pick) {
            box.addView(text("\nOyunun resim, ses ve videoları ayrı bir dosyada duruyor. “" + DATA
                + "” dosyasını telefona kopyala, sonra aşağıdaki düğmeyle seç. Bunu yalnızca bir kez yapman yeterli.\n\n"
                + "Dosyayı sonradan silme ya da taşıma, oyun onu yerinden okuyor.", 16, 0xffd5cfe4));
        }
        if (problem != null) box.addView(text("\n" + problem, 15, 0xffffb4a8));
        {
            Button b = new Button(this);
            b.setText(pick ? "Veri dosyasını seç" : again);
            b.setAllCaps(false);
            b.setTextSize(17);
            b.setTextColor(Color.WHITE);
            GradientDrawable face = new GradientDrawable();
            face.setColor(0xff6f57bd);
            face.setCornerRadius(dp(26));
            b.setBackground(face);
            b.setOnClickListener(v -> {
                if (!pick) { openData(null); return; }
                Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*")
                    .putExtra(Intent.EXTRA_LOCAL_ONLY, true);
                start(i, PICK_DATA);
            });
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, dp(52));
            p.topMargin = dp(32);
            box.addView(b, p);
        }
        root.addView(box, new FrameLayout.LayoutParams(-1, -1));
    }

    private TextView text(String s, int size, int color) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(size);
        t.setTextColor(color);
        t.setGravity(Gravity.CENTER);
        t.setLineSpacing(0, 1.15f);
        return t;
    }

    private int dp(int n) { return Math.round(n * getResources().getDisplayMetrics().density); }

    private boolean start(Intent i, int code) {
        try {
            startActivityForResult(i, code);
            return true;
        } catch (RuntimeException e) {
            Toast.makeText(this, "Telefonda dosya seçici bulunamadı", Toast.LENGTH_LONG).show();
            return false;
        }
    }

    // ---- the game ----

    private void play() {
        root.removeAllViews();
        PackageInfo p = WebView.getCurrentWebViewPackage();
        try {
            if (p != null && Integer.parseInt(p.versionName.split("\\.")[0]) < OLDEST_WEBVIEW) {
                new AlertDialog.Builder(this).setTitle("Eski WebView")
                    .setMessage("Telefondaki “Android System WebView” sürümü oyun için eski, oyun yarıda takılabilir. Play Store'dan güncelle.")
                    .setPositiveButton("Tamam", null).show();
            }
        } catch (NumberFormatException ignored) { }
        WebView.setWebContentsDebuggingEnabled((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0);
        web = new WebView(this);
        web.setBackgroundColor(Color.BLACK);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setVerticalScrollBarEnabled(false);
        web.setHorizontalScrollBarEnabled(false);
        web.setHapticFeedbackEnabled(false);
        web.setOnLongClickListener(v -> true);                 // a long press is the game's
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setUseWideViewPort(true);
        s.setTextZoom(100);
        s.setSupportZoom(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(true);                         // the backup file the player picks
        s.setCacheMode(WebSettings.LOAD_NO_CACHE);
        web.addJavascriptInterface(new Bridge(), "RezelosApp");
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return !r.getUrl().toString().startsWith(WebServer.ADDRESS);
            }

            // the phone took the page's memory back while another app was in front: begun again, at the last autosave
            @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
                if (v != web) return true;
                root.removeAllViews();
                web.destroy();
                web = null;
                play();
                return true;
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (picking != null) picking.onReceiveValue(null);
                picking = callback;
                if (!start(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), PICK_FILE)) {
                    picking = null;
                    return false;
                }
                return true;
            }
        });
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));
        web.loadUrl(WebServer.ADDRESS);
        web.requestFocus();
    }

    private final class Bridge {
        /** The player's backup (shell/backup.js): the phone asks where to; window.rezelosSaved(true or false) answers. */
        @JavascriptInterface public void saveFile(String name, String content) {
            runOnUiThread(() -> {
                // on the disk while the phone's dialog is in front: the app may be ended meanwhile
                try (OutputStream out = new FileOutputStream(backup())) {
                    out.write(content.getBytes(StandardCharsets.UTF_8));
                } catch (IOException e) { saved(false); return; }
                Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/json")
                    .putExtra(Intent.EXTRA_TITLE, name);
                if (!start(i, SAVE_FILE)) saved(false);
            });
        }
    }

    private File backup() { return new File(getCacheDir(), "yedek.json"); }

    private void saved(boolean ok) {
        backup().delete();
        if (web != null) web.evaluateJavascript("window.rezelosSaved && rezelosSaved(" + ok + ")", null);
    }

    @Override protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        Uri uri = result == RESULT_OK && data != null ? data.getData() : null;
        if (code == PICK_DATA) {
            if (uri != null) openData(uri);
        } else if (code == PICK_FILE) {
            if (picking != null) picking.onReceiveValue(uri == null ? null : new Uri[] {uri});
            picking = null;
        } else if (code == SAVE_FILE) {
            boolean ok = false;
            if (uri != null) {
                try (InputStream in = new FileInputStream(backup()); OutputStream out = getContentResolver().openOutputStream(uri, "wt")) {
                    byte[] b = new byte[65536];
                    for (int n; (n = in.read(b)) > 0; ) out.write(b, 0, n);
                    ok = true;
                } catch (IOException | RuntimeException e) {
                    Toast.makeText(this, "Dosya yazılamadı", Toast.LENGTH_LONG).show();
                    try { DocumentsContract.deleteDocument(getContentResolver(), uri); } catch (IOException | RuntimeException ignored) { }
                }
                // begun anew, the page no longer waits for the answer
                if (ok && web == null) Toast.makeText(this, "Yedek kaydedildi", Toast.LENGTH_LONG).show();
            }
            saved(ok);
        }
    }

    // ---- the phone ----

    @Override public void onBackPressed() {
        if (web == null) { super.onBackPressed(); return; }
        web.evaluateJavascript("window.rezelosBack ? rezelosBack() : 'exit'", answer -> {
            if (!"\"exit\"".equals(answer)) return;
            long now = System.currentTimeMillis();
            if (now - backAt < 2500) { finish(); return; }
            backAt = now;
            Toast.makeText(this, "Çıkmak için bir daha bas", Toast.LENGTH_SHORT).show();
        });
    }

    @Override protected void onPause() {
        super.onPause();
        if (isFinishing() && server != null) server.stop();    // the next start needs the port, onDestroy can be seconds away
        if (web != null) web.onPause();                        // the page turns hidden: mobile.js holds the sounds and the story
    }

    @Override protected void onResume() {
        super.onResume();
        if (web != null) web.onResume();
        wholeScreen();
    }

    @Override public void onWindowFocusChanged(boolean has) {
        super.onWindowFocusChanged(has);
        if (has) wholeScreen();
    }

    @SuppressWarnings("deprecation")
    private void wholeScreen() {
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            WindowInsetsController c = getWindow().getDecorView().getWindowInsetsController();
            if (c != null) {
                c.hide(WindowInsets.Type.systemBars());
                c.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
            }
        } else {
            getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        }
    }

    @Override protected void onDestroy() {
        if (web != null) {
            root.removeAllViews();
            web.destroy();
            web = null;
        }
        if (server != null) {
            server.stop();
            if (server.pack != null) server.pack.close();
        }
        super.onDestroy();
    }
}
