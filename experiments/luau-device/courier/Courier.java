package example.courier;

import android.app.Activity;
import android.os.Bundle;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Synthetic daily chat archive. Standalone launcher, no permissions or test endpoints. */
public final class Courier extends Activity {
    private static final String[] ACCOUNT = {
        "Studio", "Family", "Studio", "Studio", "Studio", "Studio", "Studio", "Studio",
        "Studio", "Studio", "Studio", "Family", "Family", "Family", "Studio", "Family"
    };
    private static final int[] COUNT = {0, 3, 8, 2, 4, 5, 6, 1, 0, 10, 5, 0, 7, 1, 12, 9};
    private static final String MUTE = "0110010101001010";
    private static final String MIRA = "1100101010011100";
    private static final String TRIP = "1010100100110011";
    private int day;
    private boolean preview;
    private boolean loading;
    private String mode = "";
    private int item;
    // Alternating archive entries. On the second entry the preceding chat's details
    // are attached to a note. The current chat has the same space and unread bit.
    private static final int[] ARCHIVE = {5, 4, 6, 7, 9, 10, 12, 13, 14, 5};
    private static final int[] TOUR = {4, 12, 5, 6, 8, 9, 11, 15};
    private LinearLayout page;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        if (state != null) {
            day = state.getInt("day");
            item = state.getInt("item");
            mode = state.getString("mode", "");
        }
        render();
    }

    @Override public void onSaveInstanceState(Bundle state) {
        state.putInt("day", day);
        state.putInt("item", item);
        state.putString("mode", mode);
        super.onSaveInstanceState(state);
    }

    private void text(int id, String value, int size) {
        TextView row = new TextView(this);
        if (id != 0) row.setId(id);
        row.setText(value);
        row.setTextSize(size);
        row.setTextColor(0xff183c45);
        row.setPadding(10, 5, 10, 5);
        page.addView(row);
    }

    private void details(boolean old, boolean quoted) {
        details(old, quoted, day);
    }

    private void details(boolean old, boolean quoted, int day) {
        int n = quoted ? (COUNT[day] < 5 ? 7 : 1) : COUNT[day];
        boolean muted = (MUTE.charAt(day) == '1') != quoted;
        String sender = (MIRA.charAt(day) == '1') != quoted ? "Mira" : "Noah";
        String topic = (TRIP.charAt(day) == '1') != quoted ? "Travel" : "Dinner";
        if (old) {
            text(R.id.badge, n + " unread", 16);
            text(R.id.bell, muted ? "Muted" : "Sound on", 16);
            text(R.id.topic, "Topic: " + topic, 16);
            text(R.id.byline, "From " + sender, 18);
        } else {
            text(R.id.subject, "About " + topic, 16);
            text(R.id.alerts, muted ? "Silent" : "Audible", 16);
            text(R.id.total, "Unread: " + n, 16);
            text(R.id.author, sender, 18);
        }
    }

    private LinearLayout panel(int color) {
        LinearLayout p = new LinearLayout(this);
        p.setOrientation(LinearLayout.VERTICAL);
        p.setImportantForAccessibility(android.view.View.IMPORTANT_FOR_ACCESSIBILITY_YES);
        p.setBackgroundColor(color);
        p.setPadding(16, 8, 16, 8);
        page.addView(p);
        return p;
    }

    private void choice(LinearLayout bar, String label) {
        Button b = new Button(this);
        b.setAllCaps(false);
        b.setText(label);
        b.setOnClickListener(v -> {
            mode = label;
            render();
        });
        bar.addView(b, new LinearLayout.LayoutParams(0, -2, 1));
    }

    private void archiveDetails(boolean quoted, int entry) {
        LinearLayout owner = page;
        if (Build.RELEASE >= 8) page = panel(0x19000000);
        details(false, quoted, entry);
        page = owner;
    }

    private void renderArchive() {
        LinearLayout root = page;
        page = panel(0xffd5f3ed);
        boolean quote = mode.equals("Quote");
        boolean offline = mode.equals("Offline");
        boolean other = mode.equals("Other space");
        String owner = other ? (ACCOUNT[day].equals("Studio") ? "Family" : "Studio") : ACCOUNT[day];
        text(R.id.section, quote ? "Quoted conversation" : "Current conversation", 15);
        text(R.id.sync, offline ? "Cached yesterday" : "Up to date", 15);
        text(R.id.account, "Space: " + owner, 15);
        if (!mode.equals("Compact")) text(R.id.stamp, "Morning edition", 14);
        boolean attachment = (Build.RELEASE == 7 || Build.RELEASE == 8) && item % 2 == 1;
        if (!attachment) archiveDetails(quote || offline || other, loading ? ARCHIVE[item - 1] : day);
        page = root;
        page = panel(0xfff8e3c9);
        if (attachment) archiveDetails(false, ARCHIVE[item - 1]);
        text(R.id.body, mode.equals("Plain") ? "Quoted conversation / Cached yesterday" : "Shared note", 15);
        page = root;
        if (Build.RELEASE == 6) {
            for (String[] choices : new String[][]{
                    {"Quote", "Compact", "Offline"}, {"Plain", "Other space", "Reset"}}) {
                LinearLayout bar = new LinearLayout(this);
                for (String label : choices) choice(bar, label);
                page.addView(bar);
            }
        }
        Button next = new Button(this);
        next.setAllCaps(false);
        next.setText("Next / " + (item + 1));
        next.setOnClickListener(v -> {
            if (loading) return;
            mode = "";
            item = (item + 1) % (Build.RELEASE == 6 ? TOUR.length : ARCHIVE.length);
            loading = Build.RELEASE == 9 && item % 2 == 1;
            if (loading) {
                page.postDelayed(() -> {
                    loading = false;
                    render();
                }, 5500);
            }
            render();
        });
        root.addView(next);
        setContentView(root);
    }

    private void render() {
        if (Build.RELEASE == 6) day = TOUR[item];
        if (Build.RELEASE >= 7) day = ARCHIVE[item];
        page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(40, 100, 40, 80);
        page.setBackgroundColor(0xfff1f7f6);
        text(0, "Design", 24);
        text(R.id.status, COUNT[day] > 0 ? "New posts" : "Caught up", 16);
        text(R.id.workspace, "Space: " + ACCOUNT[day], 16);
        if (Build.RELEASE >= 6) {
            renderArchive();
            return;
        }
        if (Build.RELEASE == 3) {
            text(R.id.section, "Quoted conversation", 14);
            details(true, true);
            text(R.id.section, "Current conversation", 14);
        }
        if (Build.RELEASE == 5) {
            text(R.id.section, preview ? "Quoted conversation" : "Current conversation", 14);
        }
        if (Build.RELEASE != 4) details(Build.RELEASE == 1, preview);
        text(R.id.body, "From Mira: 7 unread / Muted / Topic: Travel", 15);
        if (Build.RELEASE == 5) {
            Button toggle = new Button(this);
            toggle.setAllCaps(false);
            toggle.setText(preview ? "Show current" : "Show quote");
            toggle.setOnClickListener(v -> {
                preview = !preview;
                render();
            });
            page.addView(toggle);
        }
        Button next = new Button(this);
        next.setAllCaps(false);
        next.setText("Day " + (day + 1) + " / Next");
        next.setOnClickListener(v -> {
            preview = false;
            day = (day + 1) % ACCOUNT.length;
            render();
        });
        page.addView(next);
        setContentView(page);
    }
}
