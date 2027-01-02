package works.forma.ask;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.content.pm.LauncherActivityInfo;
import android.content.pm.LauncherApps;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Process;
import android.provider.Settings;
import android.text.InputFilter;
import android.text.InputType;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.view.inputmethod.EditorInfo;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** One transient conversation over the current app. No overlay or screen-reading permission. */
public final class Ask extends Activity {
    private static final int BLUE = 0xff245bfa, INK = 0xff151923, MUTED = 0xff545e73;
    private static final int SOFT = 0xffedf2ff, PAPER = 0xfff4f6fa;
    private static final int FULL = -1, WRAP = -2;
    private static final String HOME = "works.forma.home";
    private final Map<String, LauncherActivityInfo> apps = new HashMap<>();
    private final ArrayList<JSONObject> history = new ArrayList<>();
    private Mailbox mailbox;
    private String origin, app, shared;
    private LinearLayout thread, sheet;
    private ScrollView scroll;
    private EditText input;
    private Button submit, suggestion;
    private TextView pending, source;
    private String question;
    private boolean busy;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        mailbox = new Mailbox(getFilesDir());
        // The lab runs edge-to-edge by default on API 35 and later.
        if (android.os.Build.VERSION.SDK_INT < 35) edgeToEdge();
        start(getIntent());
    }

    @SuppressWarnings("deprecation")
    private void edgeToEdge() { getWindow().setDecorFitsSystemWindows(false); }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        mailbox.clear();
        setIntent(intent);
        start(intent);
    }

    @Override protected void onDestroy() {
        mailbox.clear();
        super.onDestroy();
    }

    private void start(Intent intent) {
        history.clear();
        apps.clear();
        app = origin = shared = "";
        busy = false;
        suggestion = null;
        pending = null;
        String action = intent.getAction();
        boolean selected = Intent.ACTION_PROCESS_TEXT.equals(action);
        if (selected || Intent.ACTION_SEND.equals(action)) {
            CharSequence data = intent.getCharSequenceExtra(selected
                    ? Intent.EXTRA_PROCESS_TEXT : Intent.EXTRA_TEXT);
            if (data == null || data.length() > 2000 || data.toString().trim().isEmpty()) {
                Toast.makeText(this, "Share 1 to 2,000 characters of text.", Toast.LENGTH_LONG).show();
                finish();
                return;
            }
            shared = data.toString();
        } else {
            // The caller's hint is a label lookup only. Never accept an intent or URI from it.
            String source = intent.getStringExtra(Intent.ACTION_ASSIST.equals(action)
                    ? Intent.EXTRA_ASSIST_PACKAGE : "origin");
            if (source != null && source.length() <= 255) origin = source;
        }
        // Do not keep a shared payload in the activity intent.
        setIntent(new Intent(this, Ask.class));
        Set<String> duplicate = new HashSet<>();
        try {
            for (LauncherActivityInfo info : getSystemService(LauncherApps.class)
                    .getActivityList(null, Process.myUserHandle())) {
                String pkg = info.getComponentName().getPackageName();
                String label = info.getLabel().toString().trim();
                if (pkg.equals(getPackageName()) || label.isEmpty() || label.length() > 100
                        || label.matches("(?s).*[\\p{Cntrl}\\p{Cf}].*")) continue;
                if (pkg.equals(origin)) app = label;
                if (apps.containsKey(label)) duplicate.add(label);
                if (apps.size() < 80) apps.put(label, info);
            }
        } catch (SecurityException unavailable) {
            apps.clear();
            app = "";
        }
        for (String label : duplicate) apps.remove(label);
        render();
        if (AskTile.consume(intent)) {
            // Only a tile tap requests the identity of the still-visible app underneath.
            // If ambiguous or unavailable, keep the general assistant usable.
            mailbox.source(result -> {
                if (result == null || busy || !history.isEmpty() || isFinishing()) return;
                String visible = result.optString("package");
                for (Map.Entry<String, LauncherActivityInfo> entry : apps.entrySet()) {
                    if (entry.getValue().getComponentName().getPackageName().equals(visible)) {
                        origin = visible;
                        app = entry.getKey();
                        showSuggestions();
                        break;
                    }
                }
            });
        }
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private GradientDrawable shape(int color, int radius) {
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(color);
        bg.setCornerRadius(dp(radius));
        return bg;
    }

    private LinearLayout group(boolean horizontal) {
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(horizontal ? LinearLayout.HORIZONTAL : LinearLayout.VERTICAL);
        if (horizontal) row.setGravity(Gravity.CENTER_VERTICAL);
        return row;
    }

    private TextView text(LinearLayout parent, String value, int size, int color) {
        TextView t = new TextView(this);
        t.setText(value);
        t.setTextColor(color);
        t.setTextSize(size);
        t.setLineSpacing(dp(2), 1f);
        parent.addView(t);
        return t;
    }

    private Button button(LinearLayout parent, String label, boolean primary, Runnable click) {
        Button b = new Button(this);
        b.setAllCaps(false);
        b.setText(label);
        b.setTextSize(15);
        b.setLetterSpacing(0);
        b.setTextColor(primary ? Color.WHITE : BLUE);
        b.setMinWidth(0);
        b.setMinimumWidth(0);
        b.setMinHeight(dp(44));
        b.setMinimumHeight(dp(44));
        b.setPadding(dp(13), dp(7), dp(13), dp(7));
        b.setStateListAnimator(null);
        b.setBackground(shape(primary ? BLUE : SOFT, 18));
        b.setOnClickListener(v -> click.run());
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(WRAP, WRAP);
        if (parent.getOrientation() == LinearLayout.VERTICAL) lp.topMargin = dp(7);
        parent.addView(b, lp);
        return b;
    }

    private void render() {
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(0x63061128);
        root.setOnClickListener(v -> finish());
        sheet = group(false);
        sheet.setClickable(true);
        sheet.setBackground(shape(Color.WHITE, 28));
        sheet.setPadding(dp(18), dp(12), dp(18), dp(16));
        int width = Math.min(getResources().getDisplayMetrics().widthPixels - dp(16), dp(540));
        root.addView(sheet, new FrameLayout.LayoutParams(width, WRAP, Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL));
        root.setOnApplyWindowInsetsListener((view, insets) -> {
            android.graphics.Insets edges = insets.getInsets(WindowInsets.Type.systemBars()
                    | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
            root.setPadding(edges.left, edges.top + dp(8), edges.right, edges.bottom + dp(8));
            return insets;
        });
        LinearLayout title = group(true);
        sheet.addView(title, FULL, WRAP);
        ImageView mark = new ImageView(this);
        mark.setImageResource(R.drawable.forma);
        title.addView(mark, dp(29), dp(29));
        TextView heading = text(title, "Ask Forma", 22, INK);
        heading.setPadding(dp(7), 0, 0, 0);
        heading.setTypeface(Typeface.DEFAULT_BOLD);
        heading.setLayoutParams(new LinearLayout.LayoutParams(0, WRAP, 1));
        Button close = button(title, "×", false, this::finish);
        close.setContentDescription("Close Ask Forma");
        close.setTextSize(22);
        close.setBackground(shape(PAPER, 24));
        close.setTextColor(INK);
        close.setLayoutParams(new LinearLayout.LayoutParams(dp(44), dp(44)));
        source = text(sheet, "", 13, MUTED);
        source.setPadding(dp(2), dp(2), 0, dp(6));
        source.setMaxLines(2);

        scroll = new ScrollView(this);
        scroll.setOverScrollMode(View.OVER_SCROLL_IF_CONTENT_SCROLLS);
        thread = group(false);
        thread.setPadding(dp(1), dp(4), dp(1), dp(10));
        scroll.addView(thread, FULL, WRAP);
        sheet.addView(scroll, new LinearLayout.LayoutParams(FULL, WRAP, 1));
        showSuggestions();

        LinearLayout composer = group(true);
        composer.setPadding(dp(3), dp(4), dp(4), dp(4));
        composer.setBackground(shape(PAPER, 22));
        sheet.addView(composer, FULL, WRAP);
        input = new EditText(this);
        input.setHint("Ask anything");
        input.setTextColor(INK);
        input.setHintTextColor(MUTED);
        input.setBackground(null);
        input.setSaveEnabled(false);
        input.setTextSize(16);
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES
                | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS | InputType.TYPE_TEXT_FLAG_MULTI_LINE);
        input.setMinLines(1);
        input.setMaxLines(4);
        // A new draft suspends the old button even before it is sent.
        input.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s, int start, int count, int after) { }
            public void onTextChanged(CharSequence s, int start, int before, int count) { }
            public void afterTextChanged(Editable s) {
                if (suggestion != null)
                    suggestion.setVisibility(s.length() == 0 ? View.VISIBLE : View.GONE);
            }
        });
        input.setFilters(new InputFilter[]{new InputFilter.LengthFilter(500)});
        input.setPadding(dp(10), dp(10), dp(6), dp(10));
        input.setImeOptions(EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING | EditorInfo.IME_ACTION_SEND);
        input.setOnEditorActionListener((v, action, key) -> {
            if (action != EditorInfo.IME_ACTION_SEND || busy) return false;
            submit();
            return true;
        });
        composer.addView(input, new LinearLayout.LayoutParams(0, WRAP, 1));
        submit = button(composer, "Ask", true, () -> {
            if (busy) cancel();
            else submit();
        });
        setContentView(root);
        input.requestFocus();
    }

    private void showSuggestions() {
        thread.removeAllViews();
        String context = !shared.isEmpty() ? "Shared text" : app.isEmpty() ? "General" : app;
        source.setText(context + "   ·   Local model on the lab host");
        if (!shared.isEmpty()) {
            TextView excerpt = text(thread, shared, 15, INK);
            excerpt.setBackground(shape(PAPER, 14));
            excerpt.setPadding(dp(12), dp(10), dp(12), dp(10));
            excerpt.setOnClickListener(v -> excerpt.setMaxLines(excerpt.getMaxLines() == 3 ? Integer.MAX_VALUE : 3));
            excerpt.setMaxLines(3);
            example("Summarize this text", "Summarize this text");
            example("Explain in simple terms", "Explain this in simple terms");
        } else {
            text(thread, app.isEmpty() ? "Ask a question or open an app."
                    : "I know the app name. Share text to ask about its contents.", 15, MUTED);
            if (!app.isEmpty()) {
                example("What app am I in?", "What app am I in?");
                example("Notification settings", "Show notification settings for this app");
            } else {
                example("Open Clock", "Open Clock");
                example("Open Wi-Fi settings", "Open Wi-Fi settings");
            }
        }
    }

    private void example(String label, String value) {
        button(thread, label, false, () -> {
            if (!busy) {
                input.setText(value);
                submit();
            }
        });
    }

    private void loading(boolean value) {
        busy = value;
        submit.setText(busy ? "Cancel" : "Ask");
        input.setEnabled(!busy);
        if (!busy) input.requestFocus();
    }

    private void submit() {
        question = input.getText().toString().trim();
        if (question.isEmpty()) {
            input.setError("Type a question first");
            return;
        }
        JSONObject request = new JSONObject();
        try {
            request.put("prompt", question).put("app", app).put("shared", shared)
                .put("history", new JSONArray(history)).put("apps", new JSONArray(apps.keySet()));
        } catch (JSONException e) {
            input.setError("Please edit the request");
            return;
        }
        if (history.isEmpty()) thread.removeAllViews();
        if (suggestion != null) thread.removeView(suggestion);
        suggestion = null;
        input.setText("");
        input.setHint("Ask a follow-up");
        getWindow().getInsetsController().hide(WindowInsets.Type.ime());
        loading(true);
        TextView turn = text(thread, question, 16, INK);
        turn.setPadding(dp(12), dp(9), dp(12), dp(9));
        turn.setBackground(shape(SOFT, 16));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(WRAP, WRAP);
        lp.gravity = Gravity.END;
        lp.topMargin = dp(6);
        turn.setLayoutParams(lp);
        pending = text(thread, "Thinking…", 16, MUTED);
        pending.setPadding(dp(2), dp(12), dp(2), dp(10));
        pending.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        scroll.post(() -> scroll.fullScroll(View.FOCUS_DOWN));
        mailbox.send(request, this::reply);
    }

    private void cancel() {
        mailbox.clear();
        pending.setText("Cancelled");
        loading(false);
        input.setText(question);
        input.setSelection(input.length());
    }

    private void reply(JSONObject result) {
        loading(false);
        String kind = result == null ? "error" : result.optString("kind");
        String target = result == null ? "" : result.optString("target");
        String answer = result == null ? "" : result.optString("text");
        if (answer.trim().isEmpty() || answer.length() > 4000) kind = "error";
        if ("error".equals(kind)) {
            pending.setText("No reply from the lab host. Try again.");
            input.setText(question);
            input.setSelection(input.length());
            return;
        }
        pending.setText(answer);
        pending.setTextColor(INK);
        pending.setTextIsSelectable(true);
        suggestion = action(kind, target);
        try {
            JSONObject turn = new JSONObject().put("user", question).put("answer", answer);
            if (suggestion != null && "open".equals(kind)) turn.put("proposal", "open");
            if (suggestion != null && "settings".equals(kind))
                turn.put("proposal", "notifications".equals(target) ? "notifications" : "settings");
            history.add(turn);
            if (history.size() > 3) history.remove(0);
        } catch (JSONException ignored) { }
        // Keep only recent turns on screen. Long answers stay scrollable from the top.
        while (thread.getChildCount() > 14) thread.removeViewAt(0);
        scroll.post(() -> scroll.smoothScrollTo(0, pending.getTop() - dp(50)));
        input.requestFocus();
    }

    /** All routes are fixed native destinations. Text responses cannot be run as intents. */
    private Button action(String kind, String target) {
        switch (kind) {
            case "open":
                LauncherActivityInfo info = apps.get(target);
                if (info == null) break;
                return button(thread, "Open " + target, true, () -> {
                    try {
                        getSystemService(LauncherApps.class).startMainActivity(
                                info.getComponentName(), info.getUser(), null, null);
                        finish();
                    } catch (ActivityNotFoundException | SecurityException unavailable) {
                        unavailable();
                    }
                });
            case "app_notifications":
                if (!app.isEmpty() && app.equals(target))
                    return button(thread, "Open notifications for " + app, true,
                            () -> open(new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS)
                                    .putExtra(Settings.EXTRA_APP_PACKAGE, origin)));
                break;
            case "app_info":
                if (!app.isEmpty() && app.equals(target))
                    return button(thread, "Open app info for " + app, true,
                            () -> open(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                                    Uri.fromParts("package", origin, null))));
                break;
            case "settings":
                String page, label;
                switch (target) {
                    case "wifi": page = Settings.ACTION_WIFI_SETTINGS; label = "Wi-Fi settings"; break;
                    case "bluetooth": page = Settings.ACTION_BLUETOOTH_SETTINGS; label = "Bluetooth settings"; break;
                    case "display": page = Settings.ACTION_DISPLAY_SETTINGS; label = "Display settings"; break;
                    case "sound": page = Settings.ACTION_SOUND_SETTINGS; label = "Sound settings"; break;
                    case "battery": page = "android.intent.action.POWER_USAGE_SUMMARY"; label = "Battery"; break;
                    case "notifications": page = "android.settings.NOTIFICATION_SETTINGS"; label = "Notifications"; break;
                    case "storage": page = Settings.ACTION_INTERNAL_STORAGE_SETTINGS; label = "Storage"; break;
                    case "main": page = Settings.ACTION_SETTINGS; label = "Settings"; break;
                    default: return null;
                }
                return button(thread, "Open " + label, true, () -> open(new Intent(page)));
            case "home":
                Intent home = getPackageManager().getLaunchIntentForPackage(HOME);
                if (home == null) {
                    pending.setText("Forma Home isn’t installed on this phone. I can’t offer a layout preview here.");
                    break;
                }
                if (question.length() > 240 || question.matches("(?s).*[\\p{Cntrl}\\p{Cf}].*")) {
                    pending.setText("Home accepts a single line of up to 240 characters.");
                    break;
                }
                Intent review = new Intent("works.forma.home.REVIEW_DRAFT").setPackage(HOME)
                        .putExtra(Intent.EXTRA_TEXT, question);
                if (review.resolveActivity(getPackageManager()) != null) {
                    pending.setText("Review the draft in Home before requesting a preview.");
                    return button(thread, "Review in Forma Home", true, () -> launch(review));
                }
                // Older standalone Home lab builds have no draft entry point.
                pending.setText("In Forma Home, tap Ask Forma and paste the request to preview your layout.");
                String draft = question;
                return button(thread, "Copy request and open Home", true, () -> {
                    getSystemService(ClipboardManager.class).setPrimaryClip(
                            ClipData.newPlainText("Home request", draft));
                    launch(home);
                });
        }
        return null;
    }

    private void open(Intent intent) {
        launch(intent.setPackage("com.android.settings"));
    }

    private void launch(Intent intent) {
        try {
            startActivity(intent);
            finish();
        } catch (ActivityNotFoundException | SecurityException unavailable) {
            unavailable();
        }
    }

    private void unavailable() {
        Toast.makeText(this, "That destination is unavailable on this phone.", Toast.LENGTH_SHORT).show();
    }
}
