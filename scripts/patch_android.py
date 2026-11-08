import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "android/app/src/main/AndroidManifest.xml"
MAIN_ACTIVITY = ROOT / "android/app/src/main/java/com/xcreenflix/MainActivity.java"
BUILD_GRADLE = ROOT / "android/app/build.gradle"

SITE = "xcreenflix.vercel.app"
SCHEME = "xcreenflix"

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
                <data android:scheme="https" android:host="{SITE}" />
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

MANIFEST.write_text(manifest, encoding="utf-8")

java = '''package com.xcreenflix;

import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.CookieManager;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;

import com.getcapacitor.Bridge;
import com.getcapacitor.BridgeActivity;
import com.getcapacitor.BridgeWebViewClient;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        CookieManager.getInstance().setAcceptCookie(true);
        CookieManager.getInstance().setCookie("https://xcreenflix.vercel.app", "xf_app=1; Path=/; Secure; SameSite=Lax");
        CookieManager.getInstance().flush();
        installExternalIntentHandler();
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

    private void installExternalIntentHandler() {
        Bridge bridge = getBridge();
        if (bridge == null) return;
        WebView webView = bridge.getWebView();
        if (webView == null) return;
        webView.setWebViewClient(new BridgeWebViewClient(bridge) {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                if (openExternalIntent(request.getUrl().toString())) return true;
                return super.shouldOverrideUrlLoading(view, request);
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                if (openExternalIntent(url)) return true;
                Bridge current = getBridge();
                return current != null && current.launchIntent(Uri.parse(url));
            }
        });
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
                intent.setComponent(null);
                intent.setSelector(null);
                startActivity(intent);
            } catch (Exception error) {
                if (intent != null) {
                    String fallback = intent.getStringExtra("browser_fallback_url");
                    if (fallback != null && !fallback.isEmpty() && getBridge() != null && getBridge().getWebView() != null) {
                        getBridge().getWebView().loadUrl(fallback);
                    }
                }
            }
            return true;
        }
        if (url.startsWith("market://") || url.startsWith("vlc://")) {
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
            } catch (ActivityNotFoundException ignored) {
                // No matching store/player installed.
            }
            return true;
        }
        return false;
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
        if (intent == null || intent.getData() == null) return;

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
                getBridge().getWebView().loadUrl("https://xcreenflix.vercel.app/app-login.html#xf_idtoken=" + Uri.encode(Uri.decode(token)));
            }
            return;
        }

        if ("xcreenflix".equals(data.getScheme())) {
            String host = data.getHost();
            String path = data.getPath();
            StringBuilder target = new StringBuilder("https://xcreenflix.vercel.app");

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
}
'''
MAIN_ACTIVITY.write_text(java, encoding="utf-8")

gradle = BUILD_GRADLE.read_text(encoding="utf-8")
gradle = re.sub(r"versionCode\s+1\b", "versionCode 8", gradle, count=1)
gradle = re.sub(r'versionName\s+"1\.0"', 'versionName "1.7"', gradle, count=1)
BUILD_GRADLE.write_text(gradle, encoding="utf-8")

print("patched manifest, MainActivity and build.gradle")
