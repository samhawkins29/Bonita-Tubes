package app.tunatubes.controller;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Insets;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.NetworkRequest;
import android.net.Uri;
import android.net.wifi.WifiManager;
import android.net.wifi.WifiNetworkSpecifier;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PatternMatcher;
import android.provider.MediaStore;
import android.provider.Settings;
import android.text.InputType;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.webkit.JsResult;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Bonita Bullets controller app (the product was first called Tuna Tubes; the package
 * name, the APK file name and the rack's Wi-Fi name keep the old words so updates and
 * pairing go on working).
 *
 * The controller (an ESP32 in the rack's control pod) makes its own Wi-Fi network
 * named TunaTubes-XXXX and serves its control page at http://192.168.4.1. This app
 * does the three things a plain phone browser does badly on that network:
 *
 *  1. It joins the rack's Wi-Fi from inside the app (no trip to Settings).
 *  2. It ties itself to that Wi-Fi, so Android does not send the requests out over
 *     mobile data just because the rack's network has no internet.
 *  3. It shows the controller's own page full screen, so the app always matches
 *     whatever firmware version is on the rack.
 *
 * With no rack in reach, "Test mode" opens a built-in copy of the page that runs
 * on simulated tubes.
 */
public class MainActivity extends Activity {

    static final String POD_HOST = "192.168.4.1";
    static final String POD_URL = "http://" + POD_HOST + "/";
    static final String DEMO_URL = "file:///android_asset/index.html";
    static final String SSID_PREFIX = "TunaTubes-";

    /** Blue colours laid over the controller page's own (teal) colour variables. */
    static final String BLUE_CSS =
        ":root{--bg:#eef3fb;--card:#ffffff;--ink:#0a1f3d;--mute:#566a85;--line:#d3deee;"
        + "--accent:#0b5fd1;--accent-ink:#ffffff;--track:#e0e8f5}"
        + "@media (prefers-color-scheme: dark){:root{--bg:#061226;--card:#0d2140;--ink:#eef4ff;"
        + "--mute:#9db0cc;--line:#213a61;--accent:#4f9dff;--accent-ink:#031530;--track:#17305a}}";

    private enum Showing { PANEL, LIVE, DEMO }

    private ConnectivityManager cm;
    private SharedPreferences prefs;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ExecutorService io = Executors.newCachedThreadPool();

    private WebView web;
    private View panel, busy;
    private TextView status, hint, other, password, version;
    private Button primary, demoBtn;

    private Showing showing = Showing.PANEL;
    private Network podNet;            // Wi-Fi network a controller answered on, or null
    private String podName = "";       // that controller's name, e.g. TunaTubes-3F9A
    private boolean joining;           // a "join the rack's Wi-Fi" request is in progress
    private boolean destroyed;
    private boolean freshStart;        // forget earlier pages once the next one has loaded, so Back is predictable
    private ConnectivityManager.NetworkCallback wifiWatch;   // whatever Wi-Fi the phone is on
    private ConnectivityManager.NetworkCallback joinRequest; // Wi-Fi this app asked to join
    private Updater updater;

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        setContentView(R.layout.main);
        cm = (ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE);
        prefs = getSharedPreferences("tunatubes", MODE_PRIVATE);

        FrameLayout root = findViewById(R.id.root);
        web = findViewById(R.id.web);
        panel = findViewById(R.id.panel);
        busy = findViewById(R.id.busy);
        status = findViewById(R.id.status);
        hint = findViewById(R.id.hint);
        other = findViewById(R.id.other);
        password = findViewById(R.id.password);
        version = findViewById(R.id.version);
        primary = findViewById(R.id.primary);
        demoBtn = findViewById(R.id.demo);

        // Keep the page clear of the status bar, the camera cut-out, the gesture bar and the keyboard.
        root.setOnApplyWindowInsetsListener((v, insets) -> {
            Insets i = insets.getInsets(WindowInsets.Type.systemBars()
                | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
            v.setPadding(i.left, i.top, i.right, i.bottom);
            return WindowInsets.CONSUMED;
        });

        try {
            version.setText("App version " + getPackageManager().getPackageInfo(getPackageName(), 0).versionName);
        } catch (Exception e) {
            version.setText("");
        }

        setUpWebView();

        primary.setOnClickListener(v -> {
            if (podNet != null) openLive();
            else joinRack(false);
        });
        demoBtn.setOnClickListener(v -> openDemo());
        other.setOnClickListener(v -> joinRack(true));
        password.setOnClickListener(v -> askPassword(null));
        updater = new Updater(this, io);
        findViewById(R.id.update).setOnClickListener(v -> updater.check(false));
        // Look for a newer version shortly after launch. Says nothing unless there is one.
        ui.postDelayed(() -> updater.check(true), 1500);

        showPanel("Looking for your rack\u2026", "");
        setBusy(true);
        watchWifi();
        // If the phone is not on a rack's Wi-Fi, nothing answers: say so after a moment.
        ui.postDelayed(() -> {
            if (showing == Showing.PANEL && podNet == null && !joining) notConnected(null);
        }, 4000);
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        updater.onInstallStatus(intent);   // Android's installer reporting back on an update
    }

    @Override
    protected void onDestroy() {
        destroyed = true;
        ui.removeCallbacksAndMessages(null);
        dropJoinRequest();
        if (wifiWatch != null) {
            try { cm.unregisterNetworkCallback(wifiWatch); } catch (Exception ignored) { }
            wifiWatch = null;
        }
        try { cm.bindProcessToNetwork(null); } catch (Exception ignored) { }
        io.shutdownNow();
        web.destroy();
        super.onDestroy();
    }

    @Override
    public void onBackPressed() {
        if (showing == Showing.LIVE && web.canGoBack()) {
            web.goBack();                 // e.g. back from the controller's bench test page
        } else if (showing != Showing.PANEL) {
            if (podNet != null) showPanel("Connected to " + podName, "The pumps keep running on their own. You can close the app.");
            else notConnected(null);
        } else {
            super.onBackPressed();
        }
    }

    /* ------------------------------------------------------------------ screens */

    private void showPanel(String title, String detail) {
        showing = Showing.PANEL;
        web.setVisibility(View.GONE);
        panel.setVisibility(View.VISIBLE);
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        status.setText(title);
        hint.setText(detail);
        hint.setVisibility(detail.isEmpty() ? View.GONE : View.VISIBLE);
        setBusy(false);
        primary.setText(podNet != null ? "Open rack controls" : "Connect to rack");
        other.setVisibility(prefs.getString("ssid", null) != null ? View.VISIBLE : View.GONE);
    }

    private void notConnected(String why) {
        showPanel(why != null ? why : "Not connected to a rack",
            "Power up the rack, stand near the live well and tap Connect. "
            + "The rack's Wi-Fi is named " + SSID_PREFIX + "XXXX.");
    }

    private void setBusy(boolean on) {
        busy.setVisibility(on ? View.VISIBLE : View.INVISIBLE);
        primary.setEnabled(!on);
        primary.setAlpha(on ? 0.6f : 1f);
    }

    private void openLive() {
        if (podNet == null) return;
        showing = Showing.LIVE;
        cm.bindProcessToNetwork(podNet);
        panel.setVisibility(View.GONE);
        web.setVisibility(View.VISIBLE);
        // On the boat the phone sits on the console showing flow numbers: do not let it sleep.
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        freshStart = true;
        web.loadUrl(POD_URL);
    }

    private void openDemo() {
        showing = Showing.DEMO;
        panel.setVisibility(View.GONE);
        web.setVisibility(View.VISIBLE);
        freshStart = true;
        web.loadUrl(DEMO_URL);
    }

    /* ------------------------------------------------------------------ Wi-Fi */

    private static NetworkRequest.Builder wifiRequest() {
        // The rack's network has no internet, so the request must not ask for internet.
        return new NetworkRequest.Builder()
            .addTransportType(NetworkCapabilities.TRANSPORT_WIFI)
            .removeCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET);
    }

    /** Watches whatever Wi-Fi the phone is on. If the user joined the rack in Settings, this finds it. */
    private void watchWifi() {
        wifiWatch = new ConnectivityManager.NetworkCallback() {
            @Override public void onAvailable(Network n) { probe(n, false); }
            @Override public void onLost(Network n) { ui.post(() -> lost(n)); }
        };
        try {
            cm.requestNetwork(wifiRequest().build(), wifiWatch);
        } catch (Exception e) {
            try { cm.registerNetworkCallback(wifiRequest().build(), wifiWatch); } catch (Exception ignored) { }
        }
    }

    /** Asks Android to join the rack's Wi-Fi. Android shows its own sheet to pick and confirm the rack. */
    private void joinRack(boolean pickAnother) {
        WifiManager wm = (WifiManager) getApplicationContext().getSystemService(Context.WIFI_SERVICE);
        if (wm != null && !wm.isWifiEnabled()) {
            notConnected("Wi-Fi is off");
            hint.setText("Turn Wi-Fi on, then come back and tap Connect.");
            try { startActivity(new Intent(Settings.Panel.ACTION_WIFI)); } catch (Exception ignored) { }
            return;
        }
        // The rack's Wi-Fi password is typed in once and kept on this phone only.
        final String pass = prefs.getString("pass", null);
        if (pass == null) {
            askPassword(() -> joinRack(pickAnother));
            return;
        }
        dropJoinRequest();
        String saved = pickAnother ? null : prefs.getString("ssid", null);
        WifiNetworkSpecifier.Builder spec = new WifiNetworkSpecifier.Builder();
        if (saved != null) spec.setSsid(saved);
        else spec.setSsidPattern(new PatternMatcher(SSID_PREFIX, PatternMatcher.PATTERN_PREFIX));
        try {
            spec.setWpa2Passphrase(pass);
        } catch (IllegalArgumentException e) {
            askPassword(null);
            return;
        }
        final ConnectivityManager.NetworkCallback cb = new ConnectivityManager.NetworkCallback() {
            @Override public void onAvailable(Network n) { probe(n, true); }
            @Override public void onLost(Network n) { ui.post(() -> lost(n)); }
            @Override public void onUnavailable() {
                ui.post(() -> {
                    if (joinRequest != this) return;
                    dropJoinRequest();
                    if (showing != Showing.PANEL) return;
                    notConnected("Could not join the rack's Wi-Fi");
                    hint.setText("Check the rack has power and you are close to it. If the rack's Wi-Fi "
                        + "password was changed, set it under \"Rack Wi-Fi password\".");
                });
            }
        };
        joinRequest = cb;
        joining = true;
        showPanel(saved != null ? "Joining " + saved + "\u2026" : "Looking for racks\u2026", "");
        setBusy(true);
        try {
            cm.requestNetwork(wifiRequest().setNetworkSpecifier(spec.build()).build(), cb);
        } catch (Exception e) {
            dropJoinRequest();
            notConnected("This phone would not start the Wi-Fi search");
            hint.setText("Join " + SSID_PREFIX + "XXXX in the phone's Wi-Fi settings instead, then reopen the app.");
        }
    }

    private void dropJoinRequest() {
        joining = false;
        if (joinRequest != null) {
            try { cm.unregisterNetworkCallback(joinRequest); } catch (Exception ignored) { }
            joinRequest = null;
        }
    }

    /** Asks the controller for its state over one particular network. Runs off the main thread. */
    private void probe(final Network n, final boolean fromJoin) {
        if (destroyed) return;
        io.execute(() -> {
            String name = null;
            for (int attempt = 0; attempt < 4 && name == null && !destroyed; attempt++) {
                if (attempt > 0) {
                    try { Thread.sleep(700); } catch (InterruptedException e) { return; }
                }
                name = askName(n);
            }
            final String found = name;
            ui.post(() -> {
                if (destroyed) return;
                if (found != null) {
                    found(n, found);
                } else if (fromJoin) {
                    dropJoinRequest();
                    if (showing == Showing.PANEL) {
                        notConnected("The controller did not answer");
                        hint.setText("The phone joined the rack's Wi-Fi but got no reply. Tap Connect to try again.");
                    }
                }
            });
        });
    }

    /** Returns the controller's name if a Bonita Bullets controller answers on this network, else null. */
    private String askName(Network n) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) n.openConnection(new URL(POD_URL + "api/state"));
            c.setConnectTimeout(2500);
            c.setReadTimeout(4000);
            c.setUseCaches(false);
            if (c.getResponseCode() != 200) return null;
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            try (InputStream in = c.getInputStream()) {
                byte[] buf = new byte[4096];
                int k;
                while ((k = in.read(buf)) > 0 && out.size() < 262144) out.write(buf, 0, k);
            }
            JSONObject j = new JSONObject(out.toString("UTF-8"));
            if (!j.has("name") || !j.has("ver")) return null;
            return j.getString("name");
        } catch (Exception e) {
            return null;
        } finally {
            if (c != null) c.disconnect();
        }
    }

    private void found(Network n, String name) {
        joining = false;
        boolean same = n.equals(podNet);
        podNet = n;
        podName = name;
        if (name.startsWith(SSID_PREFIX)) prefs.edit().putString("ssid", name).apply();
        if (showing == Showing.DEMO) return;              // do not yank the user out of the demo
        if (showing == Showing.LIVE && same) return;      // already showing this rack
        openLive();
    }

    private void lost(Network n) {
        if (!n.equals(podNet)) return;
        podNet = null;
        try { cm.bindProcessToNetwork(null); } catch (Exception ignored) { }
        if (showing == Showing.DEMO) return;
        showPanel("Lost the connection to " + podName,
            "The pumps keep running on their last settings. Move closer to the live well and tap Connect.");
    }

    /** Asks for the rack's Wi-Fi password, then runs {@code then} if one was saved. */
    private void askPassword(final Runnable then) {
        final EditText box = new EditText(this);
        box.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD);
        box.setText(prefs.getString("pass", ""));
        box.setHint("Password");
        box.setSelection(box.getText().length());
        FrameLayout wrap = new FrameLayout(this);
        int pad = (int) (22 * getResources().getDisplayMetrics().density);
        wrap.setPadding(pad, pad / 2, pad, 0);
        wrap.addView(box);
        new AlertDialog.Builder(this)
            .setTitle("Rack Wi-Fi password")
            .setMessage("The password of the rack's " + SSID_PREFIX + "XXXX Wi-Fi. It is WIFI_PASS in the "
                + "controller firmware's config.h. It is kept on this phone only.")
            .setView(wrap)
            .setPositiveButton("Save", (d, w) -> {
                String p = box.getText().toString();
                boolean ascii = p.matches("[\\x20-\\x7E]{8,63}");
                if (!ascii) {
                    Toast.makeText(this, "A Wi-Fi password is 8 to 63 plain characters", Toast.LENGTH_LONG).show();
                    return;
                }
                prefs.edit().putString("pass", p).apply();
                if (then != null) then.run();
            })
            .setNegativeButton("Cancel", null)
            .show();
    }

    /* ------------------------------------------------------------------ the page */

    private void setUpWebView() {
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setCacheMode(WebSettings.LOAD_NO_CACHE);   // always the page the rack serves right now
        s.setTextZoom(100);
        s.setSupportZoom(false);
        s.setAllowContentAccess(false);
        web.setBackgroundColor(0xFF082A5E);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);

        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                if ("file".equals(u.getScheme())) return false;
                if (!POD_HOST.equals(u.getHost())) return true;           // nothing else belongs in here
                String path = u.getPath() == null ? "" : u.getPath();
                if (path.endsWith(".csv")) { download(u.toString()); return true; }
                return false;
            }

            @Override public void onPageCommitVisible(WebView v, String url) { tintBlue(); }
            @Override public void onPageFinished(WebView v, String url) {
                tintBlue();
                if (freshStart) { freshStart = false; v.clearHistory(); }
            }

            @Override
            public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
                if (!r.isForMainFrame() || showing != Showing.LIVE) return;
                showPanel("The controller did not answer",
                    "Check the rack has power and you are near the live well, then tap the button.");
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onJsConfirm(WebView v, String url, String message, JsResult result) {
                new AlertDialog.Builder(MainActivity.this)
                    .setMessage(message)
                    .setPositiveButton("OK", (d, w) -> result.confirm())
                    .setNegativeButton("Cancel", (d, w) -> result.cancel())
                    .setOnCancelListener(d -> result.cancel())
                    .show();
                return true;
            }

            @Override
            public boolean onJsAlert(WebView v, String url, String message, JsResult result) {
                new AlertDialog.Builder(MainActivity.this)
                    .setMessage(message)
                    .setPositiveButton("OK", (d, w) -> result.confirm())
                    .setOnCancelListener(d -> result.confirm())
                    .show();
                return true;
            }
        });

        // "Download flow log" and "Download trials" on the Setup tab.
        web.setDownloadListener((url, userAgent, disposition, mime, length) -> download(url));
    }

    private void tintBlue() {
        web.evaluateJavascript(
            "(function(){if(document.getElementById('tt-blue'))return;var s=document.createElement('style');"
            + "s.id='tt-blue';s.textContent=" + JSONObject.quote(BLUE_CSS) + ";"
            + "(document.head||document.documentElement).appendChild(s);"
            + "var m=document.querySelector('meta[name=theme-color]');if(m)m.content='#082a5e';})()", null);
    }

    /** Saves a CSV from the controller into the phone's Downloads folder and offers to share it. */
    private void download(final String url) {
        final Network n = podNet;
        if (n == null || !url.startsWith(POD_URL)) return;
        Toast.makeText(this, "Downloading\u2026", Toast.LENGTH_SHORT).show();
        io.execute(() -> {
            String base = url.contains("trials") ? "tuna_trials" : "tuna_flow_log";
            String name = base + "_" + new SimpleDateFormat("yyyy-MM-dd_HHmm", Locale.US).format(new Date()) + ".csv";
            ContentResolver cr = getContentResolver();
            Uri item = null;
            HttpURLConnection c = null;
            try {
                c = (HttpURLConnection) n.openConnection(new URL(url));
                c.setConnectTimeout(5000);
                c.setReadTimeout(20000);
                if (c.getResponseCode() != 200) throw new Exception("HTTP " + c.getResponseCode());
                ContentValues cv = new ContentValues();
                cv.put(MediaStore.Downloads.DISPLAY_NAME, name);
                cv.put(MediaStore.Downloads.MIME_TYPE, "text/csv");
                cv.put(MediaStore.Downloads.IS_PENDING, 1);
                item = cr.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, cv);
                if (item == null) throw new Exception("no file");
                try (InputStream in = c.getInputStream(); OutputStream out = cr.openOutputStream(item)) {
                    if (out == null) throw new Exception("no file");
                    byte[] buf = new byte[8192];
                    int k;
                    while ((k = in.read(buf)) > 0) out.write(buf, 0, k);
                }
                cv.clear();
                cv.put(MediaStore.Downloads.IS_PENDING, 0);
                cr.update(item, cv, null, null);
                final Uri done = item;
                ui.post(() -> saved(done, name));
            } catch (Exception e) {
                if (item != null) {
                    try { cr.delete(item, null, null); } catch (Exception ignored) { }
                }
                ui.post(() -> Toast.makeText(this, "Download failed. Try again near the rack.", Toast.LENGTH_LONG).show());
            } finally {
                if (c != null) c.disconnect();
            }
        });
    }

    private void saved(Uri item, String name) {
        if (destroyed || isFinishing()) return;
        new AlertDialog.Builder(this)
            .setTitle("Saved to Downloads")
            .setMessage(name)
            .setPositiveButton("Share", (d, w) -> {
                Intent send = new Intent(Intent.ACTION_SEND)
                    .setType("text/csv")
                    .putExtra(Intent.EXTRA_STREAM, item)
                    .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                startActivity(Intent.createChooser(send, "Share " + name));
            })
            .setNegativeButton("Done", null)
            .show();
    }
}
