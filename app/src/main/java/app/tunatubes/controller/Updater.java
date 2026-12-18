package app.tunatubes.controller;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInstaller;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.concurrent.ExecutorService;

/**
 * Updates the app from its own GitHub releases.
 *
 * It asks GitHub for the newest release, compares that version with the one installed,
 * downloads TunaTubes.apk and hands it to Android's installer. Android only accepts the
 * file when it carries the same signing key as the installed app, so a file from
 * anywhere else cannot be installed over it.
 *
 * The rack's own Wi-Fi has no internet, so every request here goes out on whichever of
 * the phone's networks does have internet (usually mobile data on the boat).
 */
final class Updater {

    static final String LATEST = "https://api.github.com/repos/samhawkins29/Bonita-Tubes/releases/latest";
    static final String APK_NAME = "TunaTubes.apk";
    static final String DOWNLOAD_PREFIX = "https://github.com/samhawkins29/Bonita-Tubes/releases/download/";
    static final String ACTION_INSTALL_STATUS = "app.tunatubes.controller.INSTALL_STATUS";

    private final Activity act;
    private final ExecutorService io;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private boolean busy;
    private String offered;      // version already offered during this run of the app

    Updater(Activity act, ExecutorService io) {
        this.act = act;
        this.io = io;
    }

    private String installed() {
        try {
            return act.getPackageManager().getPackageInfo(act.getPackageName(), 0).versionName;
        } catch (Exception e) {
            return "0";
        }
    }

    /** True when version a is newer than version b. Compares the numbers between the dots. */
    static boolean newer(String a, String b) {
        String[] x = a.split("\\."), y = b.split("\\.");
        for (int i = 0; i < Math.max(x.length, y.length); i++) {
            int p = num(i < x.length ? x[i] : "0"), q = num(i < y.length ? y[i] : "0");
            if (p != q) return p > q;
        }
        return false;
    }

    private static int num(String s) {
        String d = s.replaceAll("[^0-9].*$", "");
        try { return d.isEmpty() ? 0 : Integer.parseInt(d); } catch (NumberFormatException e) { return 0; }
    }

    /** A network that really reaches the internet, or null. The rack's Wi-Fi never qualifies. */
    @SuppressWarnings("deprecation")
    private Network internet() {
        ConnectivityManager cm = (ConnectivityManager) act.getSystemService(Context.CONNECTIVITY_SERVICE);
        for (Network n : cm.getAllNetworks()) {
            NetworkCapabilities c = cm.getNetworkCapabilities(n);
            if (c != null && c.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                && c.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)) return n;
        }
        return null;
    }

    /**
     * Looks for a newer release. With quiet set (the check at launch) it says nothing unless
     * there is an update; without it (the button) it always reports what it found.
     */
    void check(final boolean quiet) {
        if (busy) return;
        final Network net = internet();
        if (net == null) {
            if (!quiet) say("No internet right now. On the rack's Wi-Fi the phone needs mobile data to check for updates.");
            return;
        }
        busy = true;
        if (!quiet) Toast.makeText(act, "Checking for updates\u2026", Toast.LENGTH_SHORT).show();
        io.execute(() -> {
            String version = null, url = null, error = null;
            HttpURLConnection c = null;
            try {
                c = (HttpURLConnection) net.openConnection(new URL(LATEST));
                c.setConnectTimeout(8000);
                c.setReadTimeout(8000);
                c.setRequestProperty("Accept", "application/vnd.github+json");
                c.setRequestProperty("User-Agent", "TunaTubes-Android");
                if (c.getResponseCode() != 200) throw new Exception("GitHub answered " + c.getResponseCode());
                JSONObject j = new JSONObject(new String(readAll(c.getInputStream(), 1 << 20), "UTF-8"));
                version = j.getString("tag_name").replaceFirst("^v", "");
                JSONArray assets = j.getJSONArray("assets");
                for (int i = 0; i < assets.length(); i++) {
                    JSONObject a = assets.getJSONObject(i);
                    if (APK_NAME.equals(a.getString("name"))) url = a.getString("browser_download_url");
                }
                if (url == null || !url.startsWith(DOWNLOAD_PREFIX)) throw new Exception("the release has no " + APK_NAME);
            } catch (Exception e) {
                error = e.getMessage() == null ? "no answer from GitHub" : e.getMessage();
            } finally {
                if (c != null) c.disconnect();
            }
            final String v = version, u = url, err = error;
            ui.post(() -> {
                busy = false;
                if (act.isFinishing() || act.isDestroyed()) return;
                if (err != null) {
                    if (!quiet) say("Could not check for updates: " + err + ".");
                } else if (newer(v, installed())) {
                    if (quiet && v.equals(offered)) return;
                    offered = v;
                    offer(v, u);
                } else if (!quiet) {
                    say("You have the newest version (" + installed() + ").");
                }
            });
        });
    }

    private void offer(final String version, final String url) {
        new AlertDialog.Builder(act)
            .setTitle("Update available")
            .setMessage("Version " + version + " is ready. You have " + installed() + ".\n\n"
                + "The rack keeps running while the app updates.")
            .setPositiveButton("Update now", (d, w) -> download(version, url))
            .setNegativeButton("Later", null)
            .show();
    }

    private void download(final String version, final String url) {
        final Network net = internet();
        if (net == null) { say("No internet right now. Try again when the phone has a signal."); return; }
        if (busy) return;
        busy = true;
        final AlertDialog wait = new AlertDialog.Builder(act)
            .setMessage("Downloading version " + version + "\u2026")
            .setCancelable(false)
            .show();
        io.execute(() -> {
            String error = null;
            File dir = new File(act.getCacheDir(), "update");
            File apk = new File(dir, APK_NAME);
            HttpURLConnection c = null;
            try {
                dir.mkdirs();
                c = (HttpURLConnection) net.openConnection(new URL(url));
                c.setConnectTimeout(10000);
                c.setReadTimeout(20000);
                c.setRequestProperty("User-Agent", "TunaTubes-Android");
                if (c.getResponseCode() != 200) throw new Exception("GitHub answered " + c.getResponseCode());
                try (InputStream in = c.getInputStream(); OutputStream out = new FileOutputStream(apk)) {
                    byte[] buf = new byte[16384];
                    int k;
                    while ((k = in.read(buf)) > 0) out.write(buf, 0, k);
                }
                if (apk.length() < 10000) throw new Exception("the download was cut short");
                install(apk);
            } catch (Exception e) {
                error = e.getMessage() == null ? "the download failed" : e.getMessage();
            } finally {
                if (c != null) c.disconnect();
            }
            final String err = error;
            ui.post(() -> {
                busy = false;
                if (act.isFinishing() || act.isDestroyed()) return;
                wait.dismiss();
                if (err != null) say("Could not update: " + err + ".");
            });
        });
    }

    /** Gives the downloaded file to Android's installer. Android then asks the user to confirm. */
    private void install(File apk) throws Exception {
        PackageInstaller pi = act.getPackageManager().getPackageInstaller();
        PackageInstaller.SessionParams params =
            new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
        params.setAppPackageName(act.getPackageName());
        params.setSize(apk.length());
        if (Build.VERSION.SDK_INT >= 31) {
            // Lets Android skip its confirm screen where it is willing to (an app updating itself).
            params.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED);
        }
        int id = pi.createSession(params);
        try (PackageInstaller.Session session = pi.openSession(id)) {
            try (InputStream in = new FileInputStream(apk);
                 OutputStream out = session.openWrite("TunaTubes", 0, apk.length())) {
                byte[] buf = new byte[16384];
                int k;
                while ((k = in.read(buf)) > 0) out.write(buf, 0, k);
                session.fsync(out);
            }
            Intent back = new Intent(act, MainActivity.class).setAction(ACTION_INSTALL_STATUS);
            int flags = PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0);
            session.commit(PendingIntent.getActivity(act, 7, back, flags).getIntentSender());
        }
    }

    /** Called from the activity when Android's installer reports back. Returns true if it was ours. */
    boolean onInstallStatus(Intent intent) {
        if (intent == null || !ACTION_INSTALL_STATUS.equals(intent.getAction())) return false;
        int status = intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
        if (status == PackageInstaller.STATUS_PENDING_USER_ACTION) {
            Intent confirm = intent.getParcelableExtra(Intent.EXTRA_INTENT);
            if (confirm != null) {
                try { act.startActivity(confirm); } catch (Exception e) { say("Android would not open its install screen."); }
            }
        } else if (status == PackageInstaller.STATUS_FAILURE_ABORTED) {
            Toast.makeText(act, "Update cancelled", Toast.LENGTH_SHORT).show();
        } else if (status != PackageInstaller.STATUS_SUCCESS) {
            String why = intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE);
            say("Android did not install the update" + (why == null ? "." : ": " + why));
        }
        return true;
    }

    private void say(String message) {
        if (act.isFinishing() || act.isDestroyed()) return;
        new AlertDialog.Builder(act).setMessage(message).setPositiveButton("OK", null).show();
    }

    private static byte[] readAll(InputStream in, int limit) throws Exception {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        try (InputStream s = in) {
            byte[] buf = new byte[8192];
            int k;
            while ((k = s.read(buf)) > 0 && out.size() < limit) out.write(buf, 0, k);
        }
        return out.toByteArray();
    }
}
