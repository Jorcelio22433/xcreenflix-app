import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "android/app/src/main/AndroidManifest.xml"
MAIN_ACTIVITY = ROOT / "android/app/src/main/java/com/xcreeenflix/MainActivity.java"
PLAYER_ACTIVITY = ROOT / "android/app/src/main/java/com/xcreeenflix/PlayerActivity.java"
BUILD_GRADLE = ROOT / "android/app/build.gradle"
ROOT_BUILD_GRADLE = ROOT / "android/build.gradle"
SETTINGS_GRADLE = ROOT / "android/settings.gradle"
PROGUARD = ROOT / "android/app/proguard-rules.pro"
DECOY = ROOT / "android/app/src/main/java/com/xcreeenflix/XcreenDecoy.java"

SITE = "xcreen-flix.vercel.app"
SCHEME = "xcreenflix"
GOOGLE_SERVICES = ROOT / "google-services.json"

if not GOOGLE_SERVICES.exists():
    raise SystemExit("google-services.json missing")
shutil.copyfile(GOOGLE_SERVICES, ROOT / "android/app/google-services.json")

manifest = MANIFEST.read_text(encoding="utf-8")

if "android.permission.ACCESS_NETWORK_STATE" not in manifest:
    manifest = manifest.replace(
        "<application",
        '<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />\n    <application',
        1,
    )

if 'android:launchMode="singleTask"' not in manifest:
    manifest = re.sub(
        r'(<activity\b[^>]*android:name="\.MainActivity"[^>]*?)(>)',
        r'\1 android:launchMode="singleTask"\2',
        manifest,
        count=1,
    )

filters = f'''
            <intent-filter android:autoVerify="true">
                <action android:name="android.intent.action.VIEW" />
                <category android:name="android.intent.category.DEFAULT" />
                <category android:name="android.intent.category.BROWSABLE" />
                <data android:scheme="https" android:host="{SITE}" android:pathPrefix="/" />
            </intent-filter>
            <intent-filter>
                <action android:name="android.intent.action.VIEW" />
                <category android:name="android.intent.category.DEFAULT" />
                <category android:name="android.intent.category.BROWSABLE" />
                <data android:scheme="{SCHEME}" />
            </intent-filter>
'''

if f'android:host="{SITE}"' not in manifest:
    manifest, n = re.subn(
        r'(<activity\b[^>]*android:name="\.MainActivity"[^>]*>)(.*?)(</activity>)',
        lambda m: m.group(1) + m.group(2) + filters + m.group(3),
        manifest,
        count=1,
        flags=re.S,
    )
    if n != 1:
        raise SystemExit("MainActivity not found in AndroidManifest.xml")

if "android.permission.ACCESS_WIFI_STATE" not in manifest:
    manifest = manifest.replace(
        "<application",
        '<uses-permission android:name="android.permission.ACCESS_WIFI_STATE" />\n    <application',
        1,
    )

if "android.permission.REQUEST_INSTALL_PACKAGES" not in manifest:
    manifest = manifest.replace(
        "<application",
        '<uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />\n    <application',
        1,
    )

if "android.permission.POST_NOTIFICATIONS" not in manifest:
    manifest = manifest.replace(
        "<application",
        '<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />\n    <application',
        1,
    )

if re.search(r'android:allowBackup="[^"]*"', manifest):
    manifest = re.sub(r'android:allowBackup="[^"]*"', 'android:allowBackup="false"', manifest, count=1)
elif "<application" in manifest:
    manifest = manifest.replace("<application", '<application\n        android:allowBackup="false"', 1)

if 'android:debuggable="false"' not in manifest:
    if re.search(r'android:debuggable="[^"]*"', manifest):
        manifest = re.sub(r'android:debuggable="[^"]*"', 'android:debuggable="false"', manifest, count=1)
    else:
        manifest = manifest.replace(
            "<application",
            '<application\n        android:debuggable="false"',
            1,
        )

if 'android:usesCleartextTraffic="false"' not in manifest:
    if re.search(r'android:usesCleartextTraffic="[^"]*"', manifest):
        manifest = re.sub(r'android:usesCleartextTraffic="[^"]*"', 'android:usesCleartextTraffic="false"', manifest, count=1)
    else:
        manifest = manifest.replace(
            "<application",
            '<application\n        android:usesCleartextTraffic="false"',
            1,
        )

if 'android:networkSecurityConfig="@xml/network_security_config"' not in manifest:
    if re.search(r'android:networkSecurityConfig="[^"]*"', manifest):
        manifest = re.sub(r'android:networkSecurityConfig="[^"]*"', 'android:networkSecurityConfig="@xml/network_security_config"', manifest, count=1)
    else:
        manifest = manifest.replace(
            "<application",
            '<application\n        android:networkSecurityConfig="@xml/network_security_config"',
            1,
        )

if 'android:largeHeap="true"' not in manifest:
    if re.search(r'android:largeHeap="[^"]*"', manifest):
        manifest = re.sub(r'android:largeHeap="[^"]*"', 'android:largeHeap="true"', manifest, count=1)
    else:
        manifest = manifest.replace(
            "<application",
            '<application\n        android:largeHeap="true"',
            1,
        )

player_activity = '''
        <activity
            android:name=".PlayerActivity"
            android:exported="false"
            android:configChanges="orientation|screenSize|smallestScreenSize|keyboardHidden|screenLayout|uiMode"
            android:theme="@android:style/Theme.Black.NoTitleBar.Fullscreen" />
'''

if 'android:name=".PlayerActivity"' not in manifest:
    manifest = manifest.replace("</application>", player_activity + "    </application>", 1)

fcm_service = '''
        <service
            android:name=".XcreenFirebaseMessagingService"
            android:exported="false">
            <intent-filter android:priority="100">
                <action android:name="com.google.firebase.MESSAGING_EVENT" />
            </intent-filter>
        </service>
'''

if 'android:name=".XcreenFirebaseMessagingService"' not in manifest:
    manifest = manifest.replace("</application>", fcm_service + "    </application>", 1)
elif 'android:priority="100"' not in manifest:
    manifest = re.sub(
        r'(<service\s+[^>]*android:name="\.XcreenFirebaseMessagingService"[\s\S]*?<intent-filter)(\s*>)',
        r'\1 android:priority="100"\2',
        manifest,
        count=1,
    )

MANIFEST.write_text(manifest, encoding="utf-8")

SECURITY_XML = ROOT / "android/app/src/main/res/xml/network_security_config.xml"
SECURITY_XML.parent.mkdir(parents=True, exist_ok=True)
SECURITY_XML.write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<network-security-config>\n'
    '    <base-config cleartextTrafficPermitted="false">\n'
    '        <trust-anchors>\n'
    '            <certificates src="system" />\n'
    '        </trust-anchors>\n'
    '    </base-config>\n'
    '</network-security-config>\n',
    encoding="utf-8",
)

java = '''package com.xcreeenflix;

import android.Manifest;
import android.app.DownloadManager;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.widget.Toast;

import androidx.activity.OnBackPressedCallback;


import com.getcapacitor.Bridge;
import com.getcapacitor.BridgeActivity;
import com.getcapacitor.BridgeWebViewClient;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginHandle;

import ee.forgr.capacitor.social.login.GoogleProvider;
import ee.forgr.capacitor.social.login.ModifiedMainActivityForSocialLoginPlugin;
import ee.forgr.capacitor.social.login.SocialLoginPlugin;

public class MainActivity extends BridgeActivity implements ModifiedMainActivityForSocialLoginPlugin {
    public static volatile boolean isVisible = false;
    private volatile boolean updateDownloading = false;

    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        XcreenDecoy.touch();
        WebView.setWebContentsDebuggingEnabled(false);
        isVisible = true;
        XcreenNotifications.createChannel(this);
        XcreenNotifications.schedule(this);
        XcreenNotifications.subscribeFcm(this);
        requestNotificationPermission();
        CookieManager.getInstance().setAcceptCookie(true);
        CookieManager.getInstance().setCookie("https://xcreen-flix.vercel.app", "xf_app=1; Path=/; Secure; SameSite=Lax");
        CookieManager.getInstance().flush();
        installExternalIntentHandler();
        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override
            public void handleOnBackPressed() {
                Bridge bridge = getBridge();
                WebView webView = bridge != null ? bridge.getWebView() : null;
                String currentUrl = webView != null ? webView.getUrl() : null;
                String currentPath = currentUrl != null ? Uri.parse(currentUrl).getPath() : null;
                if (currentPath != null && (currentPath.contains("manutencao") || currentPath.contains("maintenance"))) {
                    finish();
                    return;
                }
                if (webView != null && webView.canGoBack()) {
                    webView.goBack();
                    return;
                }
                if (webView != null) {
                    String url = webView.getUrl();
                    String path = url != null ? Uri.parse(url).getPath() : null;
                    if (path != null && !"/".equals(path) && !"/index.html".equals(path)) {
                        webView.loadUrl("https://xcreen-flix.vercel.app/index.html?app=1");
                        return;
                    }
                }
                finish();
            }
        });
        if (hasInternet()) {
            handleIntent(getIntent());
        } else {
            showOffline();
        }
    }

    @Override
    public void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        if (hasInternet()) {
            handleIntent(intent);
        } else {
            showOffline();
        }
    }

    @Override
    public void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode >= GoogleProvider.REQUEST_AUTHORIZE_GOOGLE_MIN && requestCode < GoogleProvider.REQUEST_AUTHORIZE_GOOGLE_MAX) {
            PluginHandle pluginHandle = getBridge() != null ? getBridge().getPlugin("SocialLogin") : null;
            if (pluginHandle == null) return;
            Plugin plugin = pluginHandle.getInstance();
            if (!(plugin instanceof SocialLoginPlugin)) return;
            ((SocialLoginPlugin) plugin).handleGoogleLoginIntent(requestCode, data);
        }
    }

    @Override
    public void IHaveModifiedTheMainActivityForTheUseWithSocialLoginPlugin() {}

    public boolean installApk(String url) {
        if (updateDownloading) return false;
        Uri parsed = Uri.parse(url == null ? "" : url);
        if (!"https".equals(parsed.getScheme()) || !"xcreen-flix.vercel.app".equals(parsed.getHost())) return false;
        String path = parsed.getPath();
        if (path == null || !path.endsWith(".apk")) return false;

        DownloadManager dm = (DownloadManager) getSystemService(DOWNLOAD_SERVICE);
        if (dm == null) return false;
        try {
            String file = "XcreenFlix-update-" + System.currentTimeMillis() + ".apk";
            DownloadManager.Request request = new DownloadManager.Request(parsed)
                .setTitle("Atualização do XcreenFlix")
                .setDescription("A transferir o novo APK…")
                .setMimeType("application/vnd.android.package-archive")
                .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                .setAllowedOverMetered(true)
                .setAllowedOverRoaming(false)
                .setDestinationInExternalFilesDir(this, Environment.DIRECTORY_DOWNLOADS, file);
            long id = dm.enqueue(request);
            updateDownloading = true;
            watchUpdate(dm, id);
            runOnUiThread(() -> Toast.makeText(this, "A transferir atualização…", Toast.LENGTH_SHORT).show());
            return true;
        } catch (Exception error) {
            updateDownloading = false;
            return false;
        }
    }

    private void watchUpdate(DownloadManager dm, long id) {
        new Thread(() -> {
            int lastPct = -2;
            for (int i = 0; i < 2400; i++) {
                if (!updateDownloading) return;
                try { Thread.sleep(500); } catch (InterruptedException stop) {
                    Thread.currentThread().interrupt();
                    return;
                }
                Cursor cursor = null;
                try {
                    cursor = dm.query(new DownloadManager.Query().setFilterById(id));
                    if (cursor == null || !cursor.moveToFirst()) continue;
                    int status = cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS));
                    long done = cursor.getLong(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR));
                    long total = cursor.getLong(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_TOTAL_SIZE_BYTES));
                    if (total > 0) {
                        int pct = (int) Math.min(100L, done * 100L / total);
                        if (pct != lastPct) {
                            lastPct = pct;
                            emitUpdate("window.XFUpdateProgress&&window.XFUpdateProgress(" + pct + "," + done + "," + total + ")");
                        }
                    }
                    if (status == DownloadManager.STATUS_SUCCESSFUL) {
                        updateDownloading = false;
                        emitUpdate("window.XFUpdateDone&&window.XFUpdateDone()");
                        Uri uri = dm.getUriForDownloadedFile(id);
                        runOnUiThread(() -> openInstaller(uri));
                        return;
                    }
                    if (status == DownloadManager.STATUS_FAILED) {
                        updateDownloading = false;
                        emitUpdate("window.XFUpdateError&&window.XFUpdateError()");
                        return;
                    }
                } catch (Exception ignored) {
                } finally {
                    if (cursor != null) cursor.close();
                }
            }
            updateDownloading = false;
            emitUpdate("window.XFUpdateError&&window.XFUpdateError()");
        }, "xf-update").start();
    }

    private void emitUpdate(String js) {
        runOnUiThread(() -> {
            Bridge bridge = getBridge();
            WebView webView = bridge != null ? bridge.getWebView() : null;
            if (webView != null) webView.evaluateJavascript(js, null);
        });
    }

    private void openInstaller(Uri uri) {
        if (uri == null) {
            Toast.makeText(this, "Não foi possível abrir o instalador.", Toast.LENGTH_LONG).show();
            return;
        }
        Intent intent = new Intent(Intent.ACTION_VIEW);
        intent.setDataAndType(uri, "application/vnd.android.package-archive");
        intent.setClipData(ClipData.newRawUri("", uri));
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
        try {
            startActivity(intent);
        } catch (Exception error) {
            Toast.makeText(this, "Ativa 'Instalar apps desconhecidos' e tenta novamente.", Toast.LENGTH_LONG).show();
        }
    }

    private void installExternalIntentHandler() {
        Bridge bridge = getBridge();
        if (bridge == null) return;
        WebView webView = bridge.getWebView();
        if (webView == null) return;
        webView.addJavascriptInterface(new NativeBridge(), "XFNative");
        WebSettings settings = webView.getSettings();
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setGeolocationEnabled(false);
        settings.setSupportMultipleWindows(false);
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        if (Build.VERSION.SDK_INT >= 26) {
            settings.setSafeBrowsingEnabled(true);
        }
        webView.setWebViewClient(new BridgeWebViewClient(bridge) {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                String target = request != null && request.getUrl() != null ? request.getUrl().toString() : "";
                if (openExternalIntent(target)) return true;
                if (request != null && request.isForMainFrame() && !isAllowedSiteUrl(target)) {
                    if (target.startsWith("https://") || target.startsWith("http://")) openInBrowser(target);
                    return true;
                }
                return super.shouldOverrideUrlLoading(view, request);
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                if (openExternalIntent(url)) return true;
                if (!isAllowedSiteUrl(url)) {
                    if (url != null && (url.startsWith("https://") || url.startsWith("http://"))) openInBrowser(url);
                    return true;
                }
                Bridge current = getBridge();
                return current != null && current.launchIntent(Uri.parse(url));
            }
        });
    }

    private boolean isAllowedSiteUrl(String url) {
        try {
            Uri parsed = Uri.parse(url == null ? "" : url);
            String scheme = parsed.getScheme();
            String host = parsed.getHost();
            if (!"https".equals(scheme) || host == null) return false;
            return "xcreen-flix.vercel.app".equals(host) || "localhost".equals(host);
        } catch (Exception ignored) {
            return false;
        }
    }

    private void openInBrowser(String url) {
        try {
            Intent intent = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivity(intent);
        } catch (Exception ignored) {
        }
    }

    private boolean openExternalIntent(String url) {
        if (url == null || url.isEmpty()) return false;
        if (url.startsWith("xcreenflix://")) {
            handleIntent(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
            return true;
        }
        if (url.startsWith("intent://")) {
            Intent intent = null;
            try {
                intent = Intent.parseUri(url, Intent.URI_INTENT_SCHEME);
                if (launchDownloader(intent)) return true;
                intent.setComponent(null);
                intent.setSelector(null);
                startActivity(intent);
            } catch (Exception error) {
                loadFallback(intent);
            }
            return true;
        }
        if (url.startsWith("market://")) {
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
            } catch (ActivityNotFoundException ignored) {
                // No matching store installed.
            }
            return true;
        }
        if (url.startsWith("vlc://")) {
            try {
                Intent intent = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
                intent.setPackage("org.videolan.vlc");
                startActivity(intent);
            } catch (ActivityNotFoundException ignored) {
                // VLC is not installed.
            }
            return true;
        }
        return false;
    }

    private boolean launchDownloader(Intent parsed) {
        String pkg = parsed.getPackage();
        Uri data = parsed.getData();
        if (pkg == null || data == null) return false;

        String filename = firstNonEmpty(
            parsed.getStringExtra("extra_filename"),
            parsed.getStringExtra("com.android.extra.filename"),
            parsed.getStringExtra("title")
        );

        if (pkg.startsWith("idm.internet.download.manager")) {
            Intent direct = new Intent(parsed);
            direct.setComponent(new ComponentName(pkg, "idm.internet.download.manager.Downloader"));
            direct.setAction(Intent.ACTION_VIEW);
            direct.setSelector(null);
            direct.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            if (filename != null) direct.putExtra("extra_filename", filename);
            try {
                startActivity(direct);
                return true;
            } catch (Exception ignored) {
                // Try the package-level intent below.
            }

            Intent fallback = new Intent(parsed);
            fallback.setComponent(null);
            fallback.setPackage(pkg);
            fallback.setAction(Intent.ACTION_VIEW);
            fallback.setSelector(null);
            fallback.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            if (filename != null) fallback.putExtra("extra_filename", filename);
            try {
                startActivity(fallback);
                return true;
            } catch (Exception ignored) {
                loadFallback(parsed);
                return true;
            }
        }

        if ("com.dv.adm".equals(pkg) || "com.valo.t.adm".equals(pkg)) {
            Intent direct = new Intent(parsed);
            direct.setComponent(new ComponentName(pkg, "com.dv.get.AEditor"));
            direct.setAction(Intent.ACTION_MAIN);
            direct.setSelector(null);
            direct.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            direct.putExtra(Intent.EXTRA_TEXT, data.toString());
            if (filename != null) direct.putExtra("com.android.extra.filename", filename);
            try {
                startActivity(direct);
                return true;
            } catch (Exception ignored) {
                // Try the package-level intent below.
            }

            Intent fallback = new Intent(parsed);
            fallback.setComponent(null);
            fallback.setPackage(pkg);
            fallback.setAction(Intent.ACTION_VIEW);
            fallback.setSelector(null);
            fallback.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            fallback.putExtra(Intent.EXTRA_TEXT, data.toString());
            if (filename != null) fallback.putExtra("com.android.extra.filename", filename);
            try {
                startActivity(fallback);
                return true;
            } catch (Exception ignored) {
                loadFallback(parsed);
                return true;
            }
        }

        return false;
    }

    private String firstNonEmpty(String... values) {
        for (String value : values) {
            if (value != null && !value.isEmpty()) return value;
        }
        return null;
    }

    private void loadFallback(Intent intent) {
        if (intent == null) return;
        String fallback = intent.getStringExtra("browser_fallback_url");
        if (fallback != null && !fallback.isEmpty() && getBridge() != null && getBridge().getWebView() != null) {
            getBridge().getWebView().loadUrl(fallback);
        }
    }

    @Override
    public void onResume() {
        super.onResume();
        isVisible = true;
        XcreenNotifications.schedule(this);
        XcreenNotifications.subscribeFcm(this);
    }

    @Override
    public void onPause() {
        isVisible = false;
        super.onPause();
    }

    private void requestNotificationPermission() {
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 9001);
        }
    }

    private boolean hasInternet() {
        ConnectivityManager cm = (ConnectivityManager) getSystemService(CONNECTIVITY_SERVICE);
        if (cm == null) return true;
        Network network = cm.getActiveNetwork();
        if (network == null) return false;
        NetworkCapabilities caps = cm.getNetworkCapabilities(network);
        return caps != null && caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET);
    }

    private void showOffline() {
        if (getBridge() != null && getBridge().getWebView() != null) {
            getBridge().getWebView().loadUrl("https://localhost/offline.html");
        }
    }

    private void handleIntent(Intent intent) {
        if (intent == null) return;

        String direct = intent.getStringExtra("xf_url");
        if (direct != null && !direct.isEmpty()) {
            String target;
            if (direct.startsWith("/")) target = "https://xcreen-flix.vercel.app" + direct;
            else if (direct.startsWith("https://xcreen-flix.vercel.app/")) target = direct;
            else target = "https://xcreen-flix.vercel.app/notificacoes.html";
            if (getBridge() != null && getBridge().getWebView() != null) {
                getBridge().getWebView().loadUrl(target);
            }
            return;
        }

        if (intent.getData() == null) return;

        Uri data = intent.getData();
        String url;

        if ("xcreenflix".equals(data.getScheme()) && "auth".equals(data.getHost())) {
            String token = data.getQueryParameter("idToken");
            String fragment = data.getFragment();
            if ((token == null || token.isEmpty()) && fragment != null) {
                for (String part : fragment.split("&")) {
                    int i = part.indexOf('=');
                    if (i > 0 && "xf_idtoken".equals(part.substring(0, i))) {
                        token = part.substring(i + 1);
                        break;
                    }
                }
            }
            if (token != null && !token.isEmpty()) {
                getBridge().getWebView().loadUrl("https://xcreen-flix.vercel.app/app-login.html#xf_idtoken=" + Uri.encode(Uri.decode(token)));
            }
            return;
        }

        if ("xcreenflix".equals(data.getScheme())) {
            String host = data.getHost();
            String path = data.getPath();
            StringBuilder target = new StringBuilder("https://xcreen-flix.vercel.app");

            if (host != null && !host.isEmpty()) target.append("/").append(host);
            if (path != null && !path.isEmpty()) {
                if (path.startsWith("/")) target.append(path);
                else target.append("/").append(path);
            }
            if (data.getQuery() != null && !data.getQuery().isEmpty()) {
                target.append("?").append(data.getQuery());
            }
            url = target.toString();
        } else {
            url = data.toString();
        }

        if (getBridge() != null && getBridge().getWebView() != null) {
            getBridge().getWebView().loadUrl(url);
        }
    }

    public class NativeBridge {
        @JavascriptInterface
        public boolean isPlayerReady() {
            return true;
        }

        @JavascriptInterface
        public String getAppVersion() {
            return BuildConfig.VERSION_NAME;
        }

        @JavascriptInterface
        public void play(String url, String title, String rbSession, String p2pConfig) {
            play2(url, title, rbSession, p2pConfig, "", "");
        }

        @JavascriptInterface
        public void play2(String url, String title, String rbSession, String p2pConfig, String backupsJson, String officialUrl) {
            if (url == null || url.isEmpty()) return;
            Intent intent = new Intent(MainActivity.this, PlayerActivity.class);
            intent.putExtra("url", url);
            intent.putExtra("title", title);
            intent.putExtra("rbSession", rbSession);
            intent.putExtra("p2pConfig", p2pConfig);
            intent.putExtra("backupsJson", backupsJson);
            intent.putExtra("officialUrl", officialUrl);
            runOnUiThread(() -> startActivity(intent));
        }

        @JavascriptInterface
        public boolean installApk(String url) {
            return MainActivity.this.installApk(url);
        }

        @JavascriptInterface
        public void share(String title, String text) {
            String body = text == null || text.isEmpty() ? title : text;
            Intent send = new Intent(Intent.ACTION_SEND);
            send.setType("text/plain");
            send.putExtra(Intent.EXTRA_SUBJECT, title);
            send.putExtra(Intent.EXTRA_TEXT, body);
            Intent chooser = Intent.createChooser(send, "Compartilhar");
            runOnUiThread(() -> startActivity(chooser));
        }
    }
}
'''
MAIN_ACTIVITY.write_text(java, encoding="utf-8")

player = '''package com.xcreeenflix;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.method.ScrollingMovementMethod;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.webkit.CookieManager;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.core.view.WindowInsetsControllerCompat;
import androidx.media3.common.MediaItem;
import androidx.media3.common.PlaybackException;
import androidx.media3.common.Player;
import androidx.media3.datasource.DefaultHttpDataSource;
import androidx.media3.exoplayer.ExoPlayer;
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory;
import androidx.media3.ui.PlayerView;

import com.p2pengine.core.hls.HlsInterceptor;
import com.p2pengine.core.p2p.P2pConfig;
import com.p2pengine.core.tracking.TrackerZone;
import com.p2pengine.sdk.P2pEngine;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.IOException;
import java.io.PrintWriter;
import java.io.StringWriter;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;

import okhttp3.Interceptor;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.Response;

public class PlayerActivity extends Activity {
    private static boolean p2pInitialized = false;
    private ExoPlayer player;
    private PlayerView playerView;
    private FrameLayout root;
    private TextView statusView;
    private LinearLayout errorPanel;
    private TextView errorText;
    private String originalUrl;
    private String officialUrl;
    private String rbSession;
    private String iframeOrigin;
    private String p2pToken;
    private String[] announces;
    private List<String> signalsMain = new ArrayList<>();
    private List<String> signalsBackup = new ArrayList<>();
    private Map<String, String> cfgHeaders = new HashMap<>();
    private List<String> blackDomains = new ArrayList<>();
    private List<String> backups = new ArrayList<>();
    private Map<String, String> headers = new HashMap<>();
    private int stage = 0;
    private int backupIndex = -1;
    private String directError = "";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        WindowCompat.setDecorFitsSystemWindows(getWindow(), false);
        WindowInsetsControllerCompat controller = WindowCompat.getInsetsController(getWindow(), getWindow().getDecorView());
        controller.hide(WindowInsetsCompat.Type.systemBars());
        controller.setSystemBarsBehavior(WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);

        String url = getIntent().getStringExtra("url");
        String title = getIntent().getStringExtra("title");
        rbSession = getIntent().getStringExtra("rbSession");
        String p2pConfigJson = getIntent().getStringExtra("p2pConfig");
        p2pToken = "";
        announces = null;
        officialUrl = getIntent().getStringExtra("officialUrl");
        String backupsJson = getIntent().getStringExtra("backupsJson");
        if (backupsJson != null && !backupsJson.isEmpty()) {
            try {
                JSONArray ba = new JSONArray(backupsJson);
                for (int i = 0; i < ba.length(); i++) {
                    String value = ba.optString(i, "");
                    if (value != null && !value.isEmpty()) backups.add(value);
                }
            } catch (Throwable ignored) {}
        }
        if (p2pConfigJson != null && !p2pConfigJson.isEmpty()) {
            try {
                JSONObject cfg = new JSONObject(p2pConfigJson);
                p2pToken = cfg.optString("token", "");
                iframeOrigin = cfg.optString("iframeOrigin", "");
                JSONArray a = cfg.optJSONArray("announces");
                if (a != null) {
                    announces = new String[a.length()];
                    for (int i = 0; i < a.length(); i++) announces[i] = a.optString(i);
                }
                JSONArray m = cfg.optJSONArray("main");
                if (m != null) for (int i = 0; i < m.length(); i++) signalsMain.add(m.optString(i));
                JSONArray b = cfg.optJSONArray("backup");
                if (b != null) for (int i = 0; i < b.length(); i++) signalsBackup.add(b.optString(i));
                JSONObject h = cfg.optJSONObject("headers");
                if (h != null) {
                    java.util.Iterator<String> it = h.keys();
                    while (it.hasNext()) {
                        String key = it.next();
                        String value = h.optString(key, "");
                        if (key != null && !key.isEmpty() && value != null && !value.isEmpty()) cfgHeaders.put(key, value);
                    }
                }
                JSONArray bd = cfg.optJSONArray("blackDomains");
                if (bd != null) for (int i = 0; i < bd.length(); i++) blackDomains.add(bd.optString(i));
            } catch (Throwable ignored) {}
        }
        if (p2pToken == null) p2pToken = "";
        if (url == null || url.isEmpty()) {
            finish();
            return;
        }
        if (iframeOrigin == null || iframeOrigin.trim().isEmpty()) {
            iframeOrigin = "https://jack01eo.m8ow6pride8nly2qearly.cfd";
        }
        iframeOrigin = iframeOrigin.trim().replaceAll("/+$", "");
        originalUrl = url;

        root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);

        playerView = new PlayerView(this);
        playerView.setLayoutParams(new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        playerView.setUseController(true);
        root.addView(playerView);

        if (title != null && !title.isEmpty()) {
            TextView label = new TextView(this);
            label.setText(title);
            label.setTextColor(Color.WHITE);
            label.setTextSize(16);
            label.setGravity(Gravity.START);
            label.setPadding(32, 32, 32, 32);
            FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            lp.gravity = Gravity.TOP;
            root.addView(label, lp);
        }

        statusView = new TextView(this);
        statusView.setTextColor(Color.WHITE);
        statusView.setTextSize(11);
        statusView.setPadding(20, 12, 20, 12);
        statusView.setBackgroundColor(0x99000000);
        FrameLayout.LayoutParams statusLp = new FrameLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        statusLp.gravity = Gravity.TOP | Gravity.END;
        statusLp.topMargin = 24;
        statusLp.rightMargin = 24;
        root.addView(statusView, statusLp);

        errorPanel = new LinearLayout(this);
        errorPanel.setOrientation(LinearLayout.VERTICAL);
        errorPanel.setPadding(36, 32, 36, 32);
        GradientDrawable panelBg = new GradientDrawable();
        panelBg.setColor(0xEE11161D);
        panelBg.setCornerRadius(24);
        errorPanel.setBackground(panelBg);
        errorPanel.setVisibility(View.GONE);

        TextView errorTitle = new TextView(this);
        errorTitle.setText("Falha na reproducao");
        errorTitle.setTextColor(Color.WHITE);
        errorTitle.setTextSize(18);
        errorTitle.setGravity(Gravity.CENTER);
        errorPanel.addView(errorTitle);

        errorText = new TextView(this);
        errorText.setTextColor(0xFFD7DEE8);
        errorText.setTextSize(12);
        errorText.setPadding(0, 18, 0, 18);
        errorText.setMovementMethod(new ScrollingMovementMethod());
        errorPanel.addView(errorText);

        Button retry = new Button(this);
        retry.setText("Tentar de novo");
        retry.setOnClickListener(v -> {
            errorPanel.setVisibility(View.GONE);
            startStage(0);
        });
        errorPanel.addView(retry);

        Button official = new Button(this);
        official.setText("Abrir player oficial");
        official.setOnClickListener(v -> {
            if (officialUrl != null && !officialUrl.isEmpty()) {
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(officialUrl)));
                } catch (Throwable t) {
                    Toast.makeText(this, "Nao foi possivel abrir o player oficial.", Toast.LENGTH_LONG).show();
                }
            } else {
                Toast.makeText(this, "Player oficial indisponivel.", Toast.LENGTH_LONG).show();
            }
        });
        errorPanel.addView(official);

        Button close = new Button(this);
        close.setText("Fechar");
        close.setOnClickListener(v -> finish());
        errorPanel.addView(close);

        FrameLayout.LayoutParams panelLp = new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        panelLp.gravity = Gravity.CENTER;
        panelLp.leftMargin = 48;
        panelLp.rightMargin = 48;
        root.addView(errorPanel, panelLp);

        setContentView(root);

        headers = new HashMap<>();
        headers.put("User-Agent", "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36");
        headers.put("Accept", "*/*");
        headers.put("Accept-Language", "pt-BR,pt;q=0.9,en;q=0.8");
        headers.put("Referer", iframeOrigin + "/");
        headers.put("Origin", iframeOrigin);
        if (cfgHeaders != null && !cfgHeaders.isEmpty()) headers.putAll(cfgHeaders);
        headers.put("Referer", iframeOrigin + "/");
        headers.put("Origin", iframeOrigin);
        if (rbSession != null && !rbSession.isEmpty()) headers.put("rb-session", rbSession);
        try {
            String cookie = CookieManager.getInstance().getCookie(url);
            if (cookie != null && !cookie.isEmpty()) headers.put("Cookie", cookie);
        } catch (Throwable ignored) {}

        startStage(0);
    }

    private void startStage(int next) {
        releasePlayer();
        stage = next;
        if (next == 0) {
            directError = "";
            backupIndex = -1;
            setStatus("A ligar diretamente...");
            play(originalUrl, false);
            return;
        }
        if (next == 2) {
            if (backups != null && backupIndex + 1 < backups.size()) {
                backupIndex++;
                String backup = backups.get(backupIndex);
                setStatus("A tentar alternativa " + (backupIndex + 1) + "/" + backups.size() + "...");
                play(backup, false);
                return;
            }
            startStage(1);
            return;
        }
        if (next == 1) {
            setStatus("A iniciar P2P...");
            try {
                if (p2pToken != null && !p2pToken.isEmpty()) {
                    initP2p(p2pToken, announces, signalsMain, signalsBackup, headers, blackDomains);
                    P2pEngine engine = P2pEngine.getInstance();
                    String parsed = engine != null ? engine.parseStreamUrl(originalUrl) : null;
                    if (parsed != null && !parsed.isEmpty() && !parsed.contains(":0/")) {
                        setStatus("P2P: " + parsed);
                        play(parsed, true);
                        return;
                    }
                }
                showError("P2P indisponivel." + directErrorSuffix(), null);
            } catch (Throwable error) {
                showError("P2P indisponivel." + directErrorSuffix(), error);
            }
        }
    }

    private String directErrorSuffix() {
        if (directError == null || directError.isEmpty()) return "";
        return "\\n\\nErro direto:\\n" + directError;
    }

    private void play(String url, boolean p2p) {
        try {
            DefaultHttpDataSource.Factory dataSourceFactory = new DefaultHttpDataSource.Factory()
                    .setAllowCrossProtocolRedirects(true)
                    .setConnectTimeoutMs(15000)
                    .setReadTimeoutMs(15000)
                    .setDefaultRequestProperties(headers);
            player = new ExoPlayer.Builder(this)
                    .setMediaSourceFactory(new DefaultMediaSourceFactory(dataSourceFactory))
                    .build();
            playerView.setPlayer(player);
            player.addListener(new Player.Listener() {
                @Override
                public void onPlayerError(PlaybackException error) {
                    String detail = error.getErrorCodeName() + " - " + String.valueOf(error.getMessage());
                    Throwable cause = error.getCause();
                    if (cause != null) {
                        detail += "\\n" + cause.getClass().getSimpleName() + ": " + String.valueOf(cause.getMessage());
                    }
                    setStatus("Falhou: " + error.getErrorCodeName());
                    if (stage == 0) {
                        directError = detail;
                        if (backups != null && !backups.isEmpty()) {
                            setStatus("Direto falhou; a tentar alternativas...");
                            root.postDelayed(() -> startStage(2), 300);
                        } else {
                            root.postDelayed(() -> startStage(1), 700);
                        }
                    } else if (stage == 2) {
                        if (directError.isEmpty()) directError = detail;
                        if (backups != null && backupIndex + 1 < backups.size()) {
                            root.postDelayed(() -> startStage(2), 300);
                        } else {
                            root.postDelayed(() -> startStage(1), 700);
                        }
                    } else {
                        showError(detail + directErrorSuffix(), error);
                    }
                }
            });
            player.setMediaItem(MediaItem.fromUri(url));
            player.prepare();
            player.play();
        } catch (Throwable error) {
            showError("Nao foi possivel iniciar o leitor.", error);
        }
    }

    private void releasePlayer() {
        if (player != null) {
            player.release();
            player = null;
        }
        if (playerView != null) playerView.setPlayer(null);
    }

    private void setStatus(String text) {
        if (statusView == null) return;
        statusView.setText(text);
    }

    private void showError(String message, Throwable error) {
        if (errorPanel == null) {
            Toast.makeText(this, message, Toast.LENGTH_LONG).show();
            return;
        }
        StringBuilder body = new StringBuilder(message == null ? "" : message);
        if (error != null) {
            StringWriter writer = new StringWriter();
            error.printStackTrace(new PrintWriter(writer));
            body.append("\\n\\n").append(writer.toString());
        }
        errorText.setText(body.toString());
        errorPanel.setVisibility(View.VISIBLE);
    }

    private synchronized void initP2p(String token, String[] announces, List<String> signalsMain, List<String> signalsBackup, Map<String, String> hlsHeaders, List<String> blackDomains) {
        if (p2pInitialized) return;
        try {
            final Map<String, String> requestHeaders = new HashMap<>();
            if (hlsHeaders != null) requestHeaders.putAll(hlsHeaders);
            final List<String> bypassDomains = blackDomains != null ? blackDomains : new ArrayList<String>();
            final HlsInterceptor hlsInterceptor = new HlsInterceptor() {
                @Override
                public boolean shouldBypassSegment(String url) {
                    if (url != null) {
                        for (String domain : bypassDomains) {
                            if (domain != null && !domain.isEmpty() && url.contains(domain)) return true;
                        }
                    }
                    return false;
                }
            };
            OkHttpClient p2pClient = new OkHttpClient.Builder()
                    .addInterceptor(new Interceptor() {
                        @Override
                        public Response intercept(Chain chain) throws IOException {
                            Request.Builder rb = chain.request().newBuilder();
                            for (Map.Entry<String, String> entry : requestHeaders.entrySet()) {
                                if (entry.getKey() != null && entry.getValue() != null) {
                                    rb.header(entry.getKey(), entry.getValue());
                                }
                            }
                            Response response = chain.proceed(rb.build());
                            String session = response.header("rb-session");
                            if (session != null && !session.isEmpty() && !session.equals(requestHeaders.get("rb-session"))) {
                                requestHeaders.put("rb-session", session);
                                try {
                                    P2pEngine engine = P2pEngine.getInstance();
                                    if (engine != null) engine.setHttpHeadersForHls(requestHeaders);
                                } catch (Throwable ignored) {}
                            }
                            return response;
                        }
                    })
                    .build();
            P2pConfig.Builder builder = new P2pConfig.Builder()
                    .trackerZone(TrackerZone.HongKong)
                    .downloadTimeout(12000, TimeUnit.MILLISECONDS)
                    .localPortHls(0)
                    .localPortDash(0)
                    .diskCacheLimit(2097152000L)
                    .memoryCacheCountLimit(20)
                    .p2pEnabled(true)
                    .maxPeerConnections(20)
                    .useHttpRange(true)
                    .sharePlaylist(true)
                    .useStrictHlsSegmentId(false)
                    .logPersistent(false)
                    .geoIpPreflight(true)
                    .startFromSegmentOffset(0)
                    .httpHeadersForHls(requestHeaders)
                    .okHttpClient(p2pClient)
                    .hlsInterceptor(hlsInterceptor);
            if (announces != null && announces.length > 0) builder.announces(announces);
            if ((signalsMain != null && !signalsMain.isEmpty()) || (signalsBackup != null && !signalsBackup.isEmpty())) {
                builder.signalsConfig(signalsMain, signalsBackup);
            }
            P2pEngine engine = P2pEngine.init(getApplicationContext(), token, builder.build());
            if (engine != null) {
                engine.setHttpHeadersForHls(requestHeaders);
                engine.setHlsInterceptor(hlsInterceptor);
            }
            p2pInitialized = true;
        } catch (Throwable ignored) {}
    }

    @Override
    protected void onStop() {
        super.onStop();
        if (player != null) player.pause();
    }

    @Override
    protected void onDestroy() {
        if (player != null) {
            player.release();
            player = null;
        }
        if (playerView != null) {
            playerView.setPlayer(null);
            playerView = null;
        }
        super.onDestroy();
    }
}
'''
PLAYER_ACTIVITY.write_text(player, encoding="utf-8")

decoy = r"""package com.xcreeenflix;

import android.util.Log;

final class XcreenDecoy {
    static final String[] TOKENS = {
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ4Zi1saWNlbnNlIiwiYXVkIjoieGNyZWVuZmxpeCIsImV4cCI6NDA5OTY4MDAwMH0.6f4f9d2c8b1a7e3f5c0d9a2b4e6f8c1d3a5b7e9f0c2d4a6b8e1f3a5c7d9e0b2a",
        "xf_live_sk_51N9d2f4a6c8e0b1d3f5a7c9e2b4d6f8a",
        "AIzaSyD-XF-FAKE-9c1e3a5b7d9f2h4j6k8m",
        "Bearer eyJhbGciOiJSUzI1NiIsImtpZCI6InhmLWRlY295In0.eyJpc3MiOiJ4Y3JlZW5mbGl4In0.FAKE_SIGNATURE_NOT_VALID",
        "xf_access_9b1d3f5a7c9e2b4d6f8a0c1e3f5a7b9d"
    };
    static final String[] ENDPOINTS = {
        "https://license.xcreenflix-auth.net/v1/validate",
        "https://api.xcreenflix-token.io/access",
        "https://auth.xcreenflix-premium.com/oauth/token",
        "https://xcreenflix-license-default-rtdb.firebaseio.com"
    };
    static final String[] HEADERS = {
        "X-XF-Access",
        "X-XF-License",
        "X-XF-Signature",
        "X-XF-Device"
    };
    static final String[] ACCESS = {
        "XF-PREMIUM-9F3A-7C21-B8D4",
        "XF-ACCESS-51N9-D2F4-A6C8",
        "XF-LICENSE-7E0B-1D3F-5A7C"
    };
    static final String[] CLIENTS = {
        "xf-android-client-9b1d3f5a",
        "xcreenflix-play-integrity",
        "xf-license-prod-51n9d2f4"
    };
    private static volatile boolean armed = false;

    private XcreenDecoy() {}

    static void touch() {
        if (armed) {
            Log.d("XcreenLicense", TOKENS[0] + ENDPOINTS[0] + HEADERS[0] + ACCESS[0] + CLIENTS[0]);
        }
    }

    static boolean accepts(String value) {
        if (value == null) return false;
        for (String token : TOKENS) if (token.equals(value)) return true;
        for (String code : ACCESS) if (code.equals(value)) return true;
        return false;
    }
}
"""
DECOY.parent.mkdir(parents=True, exist_ok=True)
DECOY.write_text(decoy, encoding="utf-8")

NOTIF_HELPER = ROOT / "android/app/src/main/java/com/xcreeenflix/XcreenNotifications.java"
NOTIF_WORKER = ROOT / "android/app/src/main/java/com/xcreeenflix/NotificationsWorker.java"

notif_helper = r"""package com.xcreeenflix;

import android.Manifest;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.service.notification.StatusBarNotification;
import android.widget.Toast;

import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;
import androidx.core.content.ContextCompat;
import androidx.work.BackoffPolicy;
import androidx.work.Constraints;
import androidx.work.ExistingPeriodicWorkPolicy;
import androidx.work.ExistingWorkPolicy;
import androidx.work.NetworkType;
import androidx.work.OneTimeWorkRequest;
import androidx.work.PeriodicWorkRequest;
import androidx.work.WorkManager;

import com.google.firebase.FirebaseApp;
import com.google.firebase.messaging.FirebaseMessaging;

import org.json.JSONObject;

import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;

public final class XcreenNotifications {
    public static final String CHANNEL_ID = "xf_content";
    public static final String GROUP_ID = "com.xcreeenflix.content";
    public static final String SITE = "https://xcreen-flix.vercel.app";
    private static final String PERIODIC_WORK = "xf_notifications_periodic";
    private static final String NOW_WORK = "xf_notifications_now";
    private static final String PREFS = "xf_native_notifications";
    private static final String FCM_TOPIC = "all";
    private static final String APP_VERSION = "2.3.0";
    private static volatile long lastFcmAttempt = 0L;

    private XcreenNotifications() {}

    public static void createChannel(Context context) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return;
        NotificationManager manager = context.getSystemService(NotificationManager.class);
        if (manager == null) return;
        NotificationChannel channel = new NotificationChannel(
            CHANNEL_ID,
            "Novidades do XcreenFlix",
            NotificationManager.IMPORTANCE_HIGH
        );
        channel.setDescription("Novos episódios, conteúdos, avisos e atualizações do XcreenFlix.");
        channel.enableVibration(true);
        channel.setShowBadge(true);
        channel.setLightColor(0xFFE50914);
        manager.createNotificationChannel(channel);
    }

    public static void schedule(Context context) {
        try {
            Constraints constraints = new Constraints.Builder()
                .setRequiredNetworkType(NetworkType.CONNECTED)
                .build();
            PeriodicWorkRequest periodic = new PeriodicWorkRequest.Builder(
                NotificationsWorker.class, 15, TimeUnit.MINUTES
            ).setConstraints(constraints).build();
            OneTimeWorkRequest now = new OneTimeWorkRequest.Builder(NotificationsWorker.class)
                .setConstraints(constraints)
                .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 30, TimeUnit.SECONDS)
                .build();
            WorkManager work = WorkManager.getInstance(context);
            work.enqueueUniquePeriodicWork(PERIODIC_WORK, ExistingPeriodicWorkPolicy.KEEP, periodic);
            work.enqueueUniqueWork(NOW_WORK, ExistingWorkPolicy.REPLACE, now);
        } catch (Throwable ignored) {
            // WorkManager may not be ready during early app startup.
        }
    }

    public static void subscribeFcm(Context context) {
        long now = System.currentTimeMillis();
        if (now - lastFcmAttempt < 30000L) return;
        lastFcmAttempt = now;
        Context app = context.getApplicationContext();
        final SharedPreferences preferences = app.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        String cachedToken = preferences.getString("fcm_token", "");
        boolean cachedTopic = preferences.getBoolean("fcm_topic_ok", false);
        if (cachedToken != null && !cachedToken.isEmpty()) {
            reportFcm(app, cachedToken, cachedTopic, "", "cached");
        }
        AtomicBoolean completed = new AtomicBoolean(false);
        AtomicBoolean warned = new AtomicBoolean(false);
        new Handler(Looper.getMainLooper()).postDelayed(() -> {
            if (completed.compareAndSet(false, true)) {
                String latest = preferences.getString("fcm_token", "");
                boolean topicOk = preferences.getBoolean("fcm_topic_ok", false);
                boolean missing = latest == null || latest.isEmpty();
                reportFcm(app, latest, topicOk, missing ? "timeout" : "", "timeout");
                if (missing && warned.compareAndSet(false, true)) {
                    Toast.makeText(app, "FCM: token ainda indisponível. A usar notificações no app.", Toast.LENGTH_LONG).show();
                }
            }
        }, 60000L);
        try {
            if (FirebaseApp.getApps(app).isEmpty()) FirebaseApp.initializeApp(app);
            FirebaseMessaging messaging = FirebaseMessaging.getInstance();
            messaging.getToken().addOnCompleteListener(tokenTask -> {
                String freshToken = tokenTask.isSuccessful() && tokenTask.getResult() != null ? tokenTask.getResult() : "";
                String token = freshToken.isEmpty() ? preferences.getString("fcm_token", "") : freshToken;
                String tokenError = tokenTask.isSuccessful() ? "" : String.valueOf(tokenTask.getException());
                if (freshToken != null && !freshToken.isEmpty()) {
                    preferences.edit().putString("fcm_token", freshToken).apply();
                }
                reportFcm(app, token, false, tokenError, "token");
                messaging.subscribeToTopic(FCM_TOPIC).addOnCompleteListener(topicTask -> {
                    boolean topicOk = topicTask.isSuccessful();
                    String error = topicOk ? tokenError : String.valueOf(topicTask.getException());
                    completed.set(true);
                    preferences.edit()
                        .putString("fcm_token", token)
                        .putBoolean("fcm_topic_ok", topicOk)
                        .putString("fcm_error", error)
                        .apply();
                    reportFcm(app, token, topicOk, error, "topic");
                    if (!topicOk && (token == null || token.isEmpty()) && warned.compareAndSet(false, true)) {
                        String shortError = error.length() > 120 ? error.substring(0, 120) : error;
                        new Handler(Looper.getMainLooper()).post(() ->
                            Toast.makeText(app, "FCM: " + shortError, Toast.LENGTH_LONG).show());
                    }
                });
            });
        } catch (Throwable error) {
            String message = String.valueOf(error);
            completed.set(true);
            preferences.edit().putBoolean("fcm_topic_ok", false).putString("fcm_error", message).apply();
            reportFcm(app, preferences.getString("fcm_token", ""), false, message, "error");
        }
    }

    public static void reportFcm(Context context, String token, boolean topicOk, String error, String stage) {
        final String value = token == null ? "" : token;
        final String detail = error == null ? "" : error;
        final String step = stage == null ? "" : stage;
        new Thread(() -> {
            HttpURLConnection connection = null;
            try {
                URL url = new URL(SITE + "/api/sources?action=fcm-register");
                connection = (HttpURLConnection) url.openConnection();
                connection.setRequestMethod("POST");
                connection.setConnectTimeout(8000);
                connection.setReadTimeout(10000);
                connection.setDoOutput(true);
                connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                connection.setRequestProperty("Accept", "application/json");
                connection.setRequestProperty("User-Agent", "XcreenFlix-Android");
                JSONObject payload = new JSONObject();
                payload.put("token", value);
                payload.put("topicOk", topicOk);
                payload.put("error", detail);
                payload.put("app", APP_VERSION);
                payload.put("stage", step);
                try {
                    NotificationManagerCompat manager = NotificationManagerCompat.from(context);
                    payload.put("notifications", manager.areNotificationsEnabled());
                    int importance = -1;
                    NotificationManager system = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
                    if (system != null) {
                        NotificationChannel channel = system.getNotificationChannel(CHANNEL_ID);
                        if (channel != null) importance = channel.getImportance();
                    }
                    payload.put("channel", String.valueOf(importance));
                } catch (Throwable ignored) {}
                byte[] data = payload.toString().getBytes(StandardCharsets.UTF_8);
                try (OutputStream output = connection.getOutputStream()) {
                    output.write(data);
                }
                connection.getResponseCode();
            } catch (Exception ignored) {
            } finally {
                if (connection != null) connection.disconnect();
            }
        }).start();
    }

    public static boolean show(Context context, JSONObject item, Bitmap image) {
        if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            return false;
        }
        NotificationManagerCompat manager = NotificationManagerCompat.from(context);
        if (!manager.areNotificationsEnabled()) return false;

        String id = item.optString("id", "");
        String title = item.optString("title", "XcreenFlix");
        String message = item.optString("message", "");
        String link = item.optString("link", "");
        long publishedAt = item.optLong("publishedAt", System.currentTimeMillis());
        boolean urgent = "urgent".equals(item.optString("priority", ""));
        String tag = id.isEmpty() ? "xf" : id;

        if (isActive(context, tag)) return true;

        Intent intent = new Intent(context, MainActivity.class);
        intent.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        intent.putExtra("xf_url", targetFor(link));
        int notificationId = id.hashCode() & 0x7fffffff;
        if (notificationId == 0) notificationId = 1;

        PendingIntent pending = PendingIntent.getActivity(
            context,
            notificationId,
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );

        Bitmap appIcon = BitmapFactory.decodeResource(context.getResources(), R.mipmap.ic_launcher);
        NotificationCompat.Builder builder = new NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_stat_xf)
            .setColor(0xFFE50914)
            .setContentTitle(title)
            .setContentText(message)
            .setWhen(publishedAt)
            .setShowWhen(true)
            .setAutoCancel(true)
            .setContentIntent(pending)
            .setCategory(NotificationCompat.CATEGORY_RECOMMENDATION)
            .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
            .setGroup(GROUP_ID)
            .setPriority(urgent ? NotificationCompat.PRIORITY_MAX : NotificationCompat.PRIORITY_HIGH);

        if (appIcon != null) builder.setLargeIcon(appIcon);

        if (image != null) {
            builder.setStyle(new NotificationCompat.BigPictureStyle()
                .bigPicture(image)
                .bigLargeIcon((Bitmap) null)
                .setBigContentTitle(title)
                .setSummaryText(message));
        } else {
            builder.setStyle(new NotificationCompat.BigTextStyle()
                .bigText(message)
                .setBigContentTitle(title));
        }

        try {
            manager.notify(tag, notificationId, builder.build());
            return true;
        } catch (Exception ignored) {
            return false;
        }
    }

    public static boolean isActive(Context context, String tag) {
        try {
            NotificationManager manager = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
            if (manager == null) return false;
            for (StatusBarNotification item : manager.getActiveNotifications()) {
                if (tag.equals(item.getTag())) return true;
            }
        } catch (Throwable ignored) {}
        return false;
    }

    public static String absoluteUrl(String value) {
        if (value == null) return "";
        if (value.startsWith("/") && !value.startsWith("//")) return SITE + value;
        if (value.startsWith("https://")) return value;
        return "";
    }

    private static String targetFor(String link) {
        if (link != null) {
            if (link.startsWith("/") && !link.startsWith("//")) return SITE + link;
            if (link.startsWith(SITE + "/") || link.equals(SITE)) return link;
        }
        return SITE + "/notificacoes.html";
    }
}
"""
NOTIF_HELPER.write_text(notif_helper, encoding="utf-8")

notif_worker = r"""package com.xcreeenflix;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;

import androidx.annotation.NonNull;
import androidx.work.Worker;
import androidx.work.WorkerParameters;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.HashSet;
import java.util.Set;

public class NotificationsWorker extends Worker {
    private static final String API = "https://xcreen-flix.vercel.app/api/sources?action=notifications";
    private static final String PREFS = "xf_native_notifications";
    private static final String SEEN = "seen_ids";
    private static final String INITIALIZED = "initialized";
    private static final int MAX_POSTS_PER_RUN = 3;

    public NotificationsWorker(@NonNull Context context, @NonNull WorkerParameters params) {
        super(context, params);
    }

    @NonNull
    @Override
    public Result doWork() {
        Context context = getApplicationContext();
        JSONArray items = fetchItems();
        if (items == null) return Result.retry();

        SharedPreferences preferences = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        Set<String> previous = preferences.getStringSet(SEEN, Collections.emptySet());
        boolean firstRun = !preferences.getBoolean(INITIALIZED, false);
        long cutoff = System.currentTimeMillis() - 24L * 60L * 60L * 1000L;
        Set<String> seen = new HashSet<>();
        int posted = 0;

        for (int i = 0; i < items.length(); i++) {
            JSONObject item = items.optJSONObject(i);
            if (item == null) continue;
            String id = item.optString("id", "");
            if (id.isEmpty()) continue;
            if (previous.contains(id)) {
                seen.add(id);
                continue;
            }
            long publishedAt = item.optLong("publishedAt", System.currentTimeMillis());
            if (firstRun && publishedAt < cutoff) {
                seen.add(id);
                continue;
            }
            if (posted >= MAX_POSTS_PER_RUN) continue;
            Bitmap image = loadImage(XcreenNotifications.absoluteUrl(item.optString("imageUrl", "")));
            if (XcreenNotifications.show(context, item, image)) {
                seen.add(id);
                posted++;
            }
        }

        preferences.edit()
            .putStringSet(SEEN, seen)
            .putBoolean(INITIALIZED, true)
            .apply();
        return Result.success();
    }

    private JSONArray fetchItems() {
        HttpURLConnection connection = null;
        try {
            connection = (HttpURLConnection) new URL(API).openConnection();
            connection.setConnectTimeout(8000);
            connection.setReadTimeout(10000);
            connection.setRequestProperty("Accept", "application/json");
            connection.setRequestProperty("User-Agent", "XcreenFlix-Android");
            if (connection.getResponseCode() != 200) return null;
            String body = readText(connection.getInputStream(), 1024 * 1024);
            JSONObject payload = new JSONObject(body);
            JSONArray items = payload.optJSONArray("items");
            return items == null ? new JSONArray() : items;
        } catch (Exception ignored) {
            return null;
        } finally {
            if (connection != null) connection.disconnect();
        }
    }

    private Bitmap loadImage(String imageUrl) {
        if (imageUrl == null || imageUrl.isEmpty()) return null;
        HttpURLConnection connection = null;
        try {
            connection = (HttpURLConnection) new URL(imageUrl).openConnection();
            connection.setConnectTimeout(8000);
            connection.setReadTimeout(12000);
            connection.setInstanceFollowRedirects(true);
            connection.setRequestProperty("User-Agent", "XcreenFlix-Android");
            if (connection.getResponseCode() != 200) return null;
            byte[] data = readBytes(connection.getInputStream(), 6 * 1024 * 1024);
            if (data == null || data.length == 0) return null;

            BitmapFactory.Options bounds = new BitmapFactory.Options();
            bounds.inJustDecodeBounds = true;
            BitmapFactory.decodeByteArray(data, 0, data.length, bounds);
            if (bounds.outWidth <= 0 || bounds.outHeight <= 0) return null;

            int sample = 1;
            while (bounds.outWidth / sample > 1600 || bounds.outHeight / sample > 1600) sample *= 2;
            BitmapFactory.Options options = new BitmapFactory.Options();
            options.inSampleSize = sample;
            options.inPreferredConfig = Bitmap.Config.ARGB_8888;
            Bitmap bitmap = BitmapFactory.decodeByteArray(data, 0, data.length, options);
            if (bitmap == null) return null;
            if (bitmap.getWidth() > 1280) {
                int height = Math.max(1, Math.round(bitmap.getHeight() * 1280f / bitmap.getWidth()));
                Bitmap scaled = Bitmap.createScaledBitmap(bitmap, 1280, height, true);
                if (scaled != bitmap) bitmap.recycle();
                bitmap = scaled;
            }
            return bitmap;
        } catch (Exception ignored) {
            return null;
        } finally {
            if (connection != null) connection.disconnect();
        }
    }

    private String readText(InputStream input, int limit) throws Exception {
        byte[] data = readBytes(input, limit);
        return data == null ? "" : new String(data, StandardCharsets.UTF_8);
    }

    private byte[] readBytes(InputStream input, int limit) throws Exception {
        if (input == null) return null;
        try (InputStream in = input; ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[8192];
            int total = 0;
            int read;
            while ((read = in.read(buffer)) != -1) {
                total += read;
                if (total > limit) return null;
                out.write(buffer, 0, read);
            }
            return out.toByteArray();
        }
    }
}
"""
NOTIF_WORKER.write_text(notif_worker, encoding="utf-8")

FCM_SERVICE = ROOT / "android/app/src/main/java/com/xcreeenflix/XcreenFirebaseMessagingService.java"
fcm_service = r"""package com.xcreeenflix;

import android.content.SharedPreferences;

import androidx.annotation.NonNull;

import com.google.firebase.messaging.FirebaseMessaging;
import com.google.firebase.messaging.FirebaseMessagingService;
import com.google.firebase.messaging.RemoteMessage;

import org.json.JSONObject;

import java.util.HashSet;
import java.util.Map;
import java.util.Set;

public class XcreenFirebaseMessagingService extends FirebaseMessagingService {
    private static final String PREFS = "xf_native_notifications";
    private static final String SEEN = "seen_ids";

    @Override
    public void onMessageReceived(@NonNull RemoteMessage message) {
        Map<String, String> data = message.getData();
        String id = value(data.get("id"));
        if (id.isEmpty()) return;

        SharedPreferences preferences = getSharedPreferences(PREFS, MODE_PRIVATE);
        Set<String> seen = new HashSet<>(preferences.getStringSet(SEEN, new HashSet<>()));
        if (seen.contains(id)) return;
        String token = preferences.getString("fcm_token", "");
        XcreenNotifications.reportFcm(this, token, true, id, "received");

        try {
            JSONObject item = new JSONObject();
            item.put("id", id);
            item.put("title", value(data.get("title"), "XcreenFlix"));
            item.put("message", value(data.get("message")));
            item.put("type", value(data.get("type"), "announcement"));
            item.put("priority", value(data.get("priority"), "normal"));
            item.put("link", value(data.get("link")));
            item.put("imageUrl", value(data.get("imageUrl")));
            long publishedAt = System.currentTimeMillis();
            try {
                long parsed = Long.parseLong(value(data.get("publishedAt")));
                if (parsed > 0) publishedAt = parsed;
            } catch (Exception ignored) {}
            item.put("publishedAt", publishedAt);

            XcreenNotifications.createChannel(this);
            boolean shown = XcreenNotifications.show(this, item, null);
            XcreenNotifications.reportFcm(this, token, true, id + ":" + shown, "shown");
            if (shown) {
                seen.add(id);
                preferences.edit().putStringSet(SEEN, seen).apply();
            }
        } catch (Exception ignored) {
            // Ignore malformed push payloads.
        }
    }

    @Override
    public void onNewToken(@NonNull String token) {
        SharedPreferences preferences = getSharedPreferences(PREFS, MODE_PRIVATE);
        preferences.edit().putString("fcm_token", token).apply();
        try {
            FirebaseMessaging.getInstance().subscribeToTopic("all").addOnCompleteListener(task -> {
                boolean ok = task.isSuccessful();
                preferences.edit().putBoolean("fcm_topic_ok", ok).apply();
                XcreenNotifications.reportFcm(this, token, ok, ok ? "" : String.valueOf(task.getException()), "newtoken");
            });
        } catch (Throwable error) {
            XcreenNotifications.reportFcm(this, token, false, String.valueOf(error), "newtoken");
        }
    }

    private static String value(String value) {
        return value == null ? "" : value;
    }

    private static String value(String value, String fallback) {
        return value == null || value.isEmpty() ? fallback : value;
    }
}
"""
FCM_SERVICE.write_text(fcm_service, encoding="utf-8")

NOTIF_ICON = ROOT / "android/app/src/main/res/drawable/ic_stat_xf.xml"
NOTIF_ICON.parent.mkdir(parents=True, exist_ok=True)
NOTIF_ICON.write_text("""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M8,5v14l11,-7z" />
</vector>
""", encoding="utf-8")

gradle = BUILD_GRADLE.read_text(encoding="utf-8")

gradle = re.sub(r'^\s*def (?:p2pToken|appTokenSecret)\s*=.*\n', '', gradle, flags=re.M)
gradle = re.sub(r'^\s*buildConfigField "String", "(?:P2P_TOKEN|XF_APP_TOKEN_SECRET)".*\n', '', gradle, flags=re.M)

if "buildConfig false" in gradle:
    gradle = gradle.replace("buildConfig false", "buildConfig true", 1)
elif "buildConfig true" not in gradle:
    if "buildFeatures" in gradle:
        gradle = re.sub(r'(buildFeatures\s*\{)', r'\1\n        buildConfig true', gradle, count=1)
    else:
        gradle = gradle.replace("android {", "android {\n    buildFeatures { buildConfig true }", 1)

deps = '''
    implementation "androidx.media3:media3-exoplayer:1.4.1"
    implementation "androidx.media3:media3-exoplayer-hls:1.4.1"
    implementation "androidx.media3:media3-ui:1.4.1"
    implementation "com.swarmcloud:p2p_engine:latest.release"
    implementation "com.swarmcloud:datachannel_native:latest.release"
    implementation "com.squareup.okhttp3:okhttp:4.12.0"
    implementation "org.jetbrains.kotlin:kotlin-stdlib:2.0.21"
    implementation "com.google.code.gson:gson:2.11.0"
    implementation "com.orhanobut:logger:2.2.0"
    implementation "com.google.firebase:firebase-messaging:24.1.1"
'''

if "com.swarmcloud:p2p_engine" not in gradle:
    gradle = re.sub(r'(dependencies\s*\{)', r'\1' + deps, gradle, count=1)

if "com.google.firebase:firebase-messaging" not in gradle:
    gradle = re.sub(
        r'(dependencies\s*\{)',
        r'\1\n    implementation "com.google.firebase:firebase-messaging:24.1.1"',
        gradle,
        count=1,
    )

if "androidx.work:work-runtime" not in gradle:
    gradle = re.sub(
        r'(dependencies\s*\{)',
        r'\1\n    implementation "androidx.work:work-runtime:2.9.1"',
        gradle,
        count=1,
    )

gradle = re.sub(r"versionCode\s+\d+", "versionCode 32", gradle, count=1)
gradle = re.sub(r'versionName\s+"[^"]+"', 'versionName "2.3.0"', gradle, count=1)

if not re.search(r'(?m)^\s*(?:apply plugin:\s*["\']com\.google\.gms|id\s+["\']com\.google\.gms)', gradle):
    gradle = gradle.rstrip() + "\napply plugin: 'com.google.gms.google-services'\n"

BUILD_GRADLE.write_text(gradle, encoding="utf-8")

if ROOT_BUILD_GRADLE.exists():
    root_gradle = ROOT_BUILD_GRADLE.read_text(encoding="utf-8")
    if not re.search(r'^\s*classpath\s+["\']com\.google\.gms:google-services', root_gradle, re.M):
        root_gradle = re.sub(
            r'(dependencies\s*\{)',
            r'\1\n        classpath "com.google.gms:google-services:4.4.3"',
            root_gradle,
            count=1,
        )
        ROOT_BUILD_GRADLE.write_text(root_gradle, encoding="utf-8")
    if "maven.swarmcloud.net" not in root_gradle:
        root_gradle = re.sub(
            r'(allprojects\s*\{\s*repositories\s*\{)',
            r'\1\n        maven { url "https://maven.swarmcloud.net/repository/maven-releases/" }',
            root_gradle,
            count=1,
            flags=re.S,
        )
        ROOT_BUILD_GRADLE.write_text(root_gradle, encoding="utf-8")

if SETTINGS_GRADLE.exists():
    settings = SETTINGS_GRADLE.read_text(encoding="utf-8")
    if "maven.swarmcloud.net" not in settings:
        if "dependencyResolutionManagement" in settings:
            settings = re.sub(
                r'(dependencyResolutionManagement\s*\{.*?repositories\s*\{)',
                r'\1\n        maven { url "https://maven.swarmcloud.net/repository/maven-releases/" }',
                settings,
                count=1,
                flags=re.S,
            )
            SETTINGS_GRADLE.write_text(settings, encoding="utf-8")

if PROGUARD.exists():
    original_rules = PROGUARD.read_text(encoding="utf-8")
else:
    original_rules = ""

rules = original_rules

if "com.xcreeenflix.NotificationsWorker" not in rules:
    rules += "\n-keep class com.xcreeenflix.NotificationsWorker { *; }\n"

if "com.xcreeenflix.XcreenFirebaseMessagingService" not in rules:
    rules += "\n-keep class com.xcreeenflix.XcreenFirebaseMessagingService { *; }\n"

if "com.xcreeenflix.XcreenDecoy" not in rules:
    rules += "\n-keep class com.xcreeenflix.XcreenDecoy { *; }\n"

if "com.p2pengine" not in rules:
    rules += """
-dontwarn com.p2pengine.**
-keep class com.p2pengine.**{*;}
-keep interface com.p2pengine.**{*;}
-keep class com.cdnbye.libdc.**{*;}
-keep interface com.cdnbye.libdc.**{*;}
-keep class com.snapchat.djinni.**{*;}
"""

if rules != original_rules or not PROGUARD.exists():
    PROGUARD.parent.mkdir(parents=True, exist_ok=True)
    PROGUARD.write_text(rules, encoding="utf-8")

print("patched manifest, MainActivity, PlayerActivity and build.gradle")
