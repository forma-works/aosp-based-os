package works.forma.home;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.provider.Settings;
import android.text.InputFilter;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsetsController;
import android.view.WindowInsets;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextClock;
import android.widget.TextView;
import android.widget.Toast;

/** Lab launcher. Chrome, review and recovery are always owned by the host. */
public final class Home extends Activity {
    private Session session;
    private LinearLayout panel, cards;
    private ScrollView scroll;
    private int accent, ink, card;
    private boolean waiting;
    private AlertDialog editor;
    private EditText draft;
    private String incoming;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        session = (Session) getApplication();
        panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setOnApplyWindowInsetsListener((v, insets) -> {
            android.graphics.Insets edges = insets.getInsets(WindowInsets.Type.systemBars()
                    | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
            v.setPadding(edges.left + dp(20), edges.top + dp(12), edges.right + dp(20), edges.bottom + dp(12));
            return insets;
        });
        setContentView(panel);
        if (getLastNonConfigurationInstance() instanceof String) {
            ask((String) getLastNonConfigurationInstance());
        } else if (state == null) {
            receive(getIntent());
        }
    }

    @Override public void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        receive(intent);
    }

    // Any app could send this intent. Never replace an open draft, submit a
    // request, or accept a saved layout from it. Check state after attach.
    private void receive(Intent intent) {
        incoming = null;
        if (!"works.forma.home.REVIEW_DRAFT".equals(intent.getAction())) return;
        setIntent(new Intent(this, Home.class));
        if ((intent.getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) != 0) return;
        String text = intent.getStringExtra(Intent.EXTRA_TEXT);
        if (text == null || text.trim().isEmpty() || text.length() > 240
                || text.matches("(?s).*[\\p{Cntrl}\\p{Cf}].*")) {
            Toast.makeText(this, "Use a single line of up to 240 characters.", Toast.LENGTH_LONG).show();
            return;
        }
        incoming = text;
    }

    @Override public Object onRetainNonConfigurationInstance() {
        return editor != null && editor.isShowing() ? draft.getText().toString() : null;
    }

    @Override public void onDestroy() {
        if (editor != null) editor.dismiss();
        super.onDestroy();
    }

    @Override public void onResume() { super.onResume(); session.attach(this); }
    @Override public void onPause() { session.detach(this); super.onPause(); }

    int dp(int value) { return Math.round(value * getResources().getDisplayMetrics().density); }

    private GradientDrawable rounded(int fill, int radius) {
        GradientDrawable background = new GradientDrawable();
        background.setColor(fill);
        background.setCornerRadius(dp(radius));
        return background;
    }

    private LinearLayout row(LinearLayout parent) {
        LinearLayout row = new LinearLayout(this);
        row.setGravity(Gravity.CENTER_VERTICAL);
        parent.addView(row, -1, -2);
        return row;
    }

    TextView text(LinearLayout parent, String value, int size, boolean bold) {
        TextView t = new TextView(this);
        t.setText(value);
        t.setTextColor(ink);
        t.setTextSize(size);
        if (bold) t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setPadding(0, dp(4), 0, dp(4));
        if (parent.getOrientation() == LinearLayout.HORIZONTAL)
            parent.addView(t, new LinearLayout.LayoutParams(0, -2, 1));
        else parent.addView(t, -1, -2);
        return t;
    }

    Button action(LinearLayout parent, String name, boolean primary, Runnable fn) {
        Button b = new Button(this);
        b.setAllCaps(false);
        b.setText(name);
        b.setTextSize(16);
        b.setTextColor(primary ? 0xffffffff : ink);
        b.setBackground(rounded(primary ? accent : card, 24));
        b.setMinWidth(dp(48));
        b.setMinimumWidth(dp(48));
        b.setMinHeight(dp(48));
        b.setPadding(dp(12), dp(6), dp(12), dp(6));
        b.setOnClickListener(v -> fn.run());
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-2, -2);
        params.setMarginStart(dp(5));
        parent.addView(b, params);
        return b;
    }

    private void renderCard(Layout.Card c, boolean editable, Ledger book) {
        LinearLayout box = row(cards);
        ((LinearLayout.LayoutParams) box.getLayoutParams()).bottomMargin = dp(12);
        box.setBackground(rounded(card, 22));
        box.setPadding(dp(16), dp(12), dp(12), dp(12));
        switch (c.kind) {
            case "ledger":
                box.setOrientation(LinearLayout.VERTICAL);
                new ExpenseView(this, session, book, c, accent, ink).show(box, editable);
                break;
            case "note":
                text(box, c.label, 18, false);
                break;
            case "clock":
                LinearLayout place = new LinearLayout(this);
                place.setOrientation(LinearLayout.VERTICAL);
                box.addView(place, new LinearLayout.LayoutParams(0, -2, 1));
                text(place, c.label, 19, true);
                text(place, c.arg.replace('_', ' '), 12, false);
                TextClock clock = new TextClock(this);
                clock.setTimeZone(c.arg);
                clock.setFormat12Hour("HH:mm");
                clock.setFormat24Hour("HH:mm");
                clock.setTextColor(ink);
                clock.setTextSize(28);
                box.addView(clock);
                break;
            case "check":
                CheckBox check = new CheckBox(this);
                check.setText(c.label);
                check.setTextSize(18);
                check.setTextColor(ink);
                check.setButtonTintList(android.content.res.ColorStateList.valueOf(ink));
                check.setChecked(c.value == 1);
                check.setEnabled(editable);
                check.setMinHeight(dp(48));
                check.setOnClickListener(v -> session.tap(c.id, 0));
                box.addView(check, -1, -2);
                break;
            case "count":
                LinearLayout values = new LinearLayout(this);
                values.setOrientation(LinearLayout.VERTICAL);
                box.addView(values, new LinearLayout.LayoutParams(0, -2, 1));
                text(values, c.label, 17, false);
                text(values, c.value + " / " + c.arg, 28, true);
                for (int delta : new int[]{-1, 1}) {
                    Button step = action(box, delta > 0 ? "+" : "−", delta > 0, () -> session.tap(c.id, delta));
                    step.setContentDescription((delta > 0 ? "Add " : "Subtract ") + c.label);
                    step.setEnabled(editable && (delta == 1 ? c.value < 999 : c.value > 0));
                    if (!step.isEnabled()) step.setAlpha(.45f);
                }
                break;
        }
    }

    private void ask(String original) {
        EditText input = new EditText(this);
        draft = input;
        input.setInputType(android.text.InputType.TYPE_CLASS_TEXT
                | android.text.InputType.TYPE_TEXT_FLAG_MULTI_LINE
                | android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        input.setMaxLines(4);
        input.setPadding(dp(24), dp(12), dp(24), dp(12));
        input.setFilters(new InputFilter[]{new InputFilter.LengthFilter(240)});
        input.setHint("Add a clock for Buenos Aires");
        input.setText(original);
        input.setSelection(input.length());
        editor = new AlertDialog.Builder(this).setTitle("Shape your home")
                .setMessage("The connected author can share this request and your layout with AI. Expense entries, rates, counts and ticks stay here. Use sample data.")
                .setView(input).setNegativeButton("Cancel", null)
                .setPositiveButton("Request preview", (d, w) -> session.ask(input.getText().toString()
                        .replace('\n', ' ').replace('\r', ' ').trim()))
                .show();
        editor.setOnDismissListener(d -> {
            if (editor == d) {
                editor = null;
                draft = null;
            }
        });
    }

    void show(Layout layout, String message, boolean preview, boolean undo, boolean busy, boolean broken,
              Ledger book, String revision) {
        if (incoming != null) {
            String text = incoming;
            incoming = null;
            if (editor == null && !preview && !busy && !broken) ask(text);
            else Toast.makeText(this, "Finish your current Home edit first.", Toast.LENGTH_LONG).show();
        }
        if (waiting && busy) return;
        waiting = busy;
        int offset = scroll == null ? 0 : scroll.getScrollY();
        panel.removeAllViews();
        boolean dark = layout.theme.equals("night");
        int paper = dark ? 0xff121927 : 0xffeef3ff;
        accent = 0xff2754dc;
        if (layout.theme.equals("mint")) { paper = 0xffdef5e9; accent = 0xff00684d; }
        if (layout.theme.equals("plum")) { paper = 0xfff6eafa; accent = 0xff783794; }
        ink = dark ? 0xfff8fbff : 0xff172236;
        card = dark ? 0xff25354c : 0xffffffff;
        panel.setBackgroundColor(paper);
        int light = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS;
        getWindow().getInsetsController().setSystemBarsAppearance(dark ? 0 : light, light);
        LinearLayout top = row(panel);
        Intent assistant = getPackageManager().getLaunchIntentForPackage("works.forma.ask");
        if (assistant != null && !preview && !busy && !broken) {
            assistant.putExtra("origin", getPackageName());
            Button general = action(top, "Ask Forma", true, () -> {
                try {
                    startActivity(assistant);
                } catch (android.content.ActivityNotFoundException | SecurityException unavailable) {
                    Toast.makeText(this, "Ask Forma is unavailable.", Toast.LENGTH_SHORT).show();
                }
            });
            general.setLayoutParams(new LinearLayout.LayoutParams(0, -2, 1));
        } else {
            text(top, preview ? "PREVIEW" : "forma", preview ? 16 : 24, true);
        }
        action(top, "Apps", false, () -> startActivity(new Intent(this, Apps.class)));
        action(top, "Settings", false, () -> startActivity(new Intent(Settings.ACTION_SETTINGS)));
        LinearLayout feedback = revision == null ? panel : row(panel);
        TextView status = text(feedback, broken ? "Could not read the saved layout." : message, 14, false);
        status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        if (revision != null) {
            feedback.setPadding(0, dp(8), 0, 0);
            action(feedback, "Edit request", false, () -> ask(revision));
        }
        scroll = new ScrollView(this);
        cards = new LinearLayout(this);
        cards.setOrientation(LinearLayout.VERTICAL);
        scroll.addView(cards);
        panel.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));
        TextClock today = new TextClock(this);
        today.setFormat12Hour("EEEE, MMMM d");
        today.setFormat24Hour("EEEE, MMMM d");
        today.setTextColor(ink);
        today.setTextSize(16);
        today.setPadding(0, dp(12), 0, dp(4));
        cards.addView(today);
        text(cards, layout.title, 33, true).setPadding(0, 0, 0, dp(22));
        if (layout.cards.isEmpty()) {
            TextClock now = new TextClock(this);
            now.setTextSize(50);
            now.setTextColor(ink);
            cards.addView(now);
            text(cards, "Ask for a clock, a counter, a checklist, a note or an expense tracker.", 18, false);
        }
        for (Layout.Card c : layout.cards) renderCard(c, !preview && !busy, book);
        LinearLayout bar = row(panel);
        bar.setGravity(Gravity.CENTER);
        if (broken) {
            action(bar, "Reset storage", false, () -> new AlertDialog.Builder(this)
                    .setMessage("Erase this damaged layout and its progress?")
                    .setNegativeButton("Cancel", null)
                    .setPositiveButton("Reset", (d,w) -> session.reset()).show());
        } else if (preview) {
            action(bar, "Discard", false, session::discard);
            action(bar, "Save layout", true, session::save);
        } else if (busy) {
            action(bar, "Cancel request", false, session::cancel);
        } else {
            if (undo) action(bar, "Undo layout", false, session::undo);
            action(bar, assistant == null ? "Ask Forma" : "Edit Home", true, () -> ask(""));
        }
        if (!preview && message.isEmpty()) scroll.post(() -> scroll.scrollTo(0, offset));
    }
}
