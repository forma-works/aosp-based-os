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
    private LinearLayout page;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        if (state != null) day = state.getInt("day");
        render();
    }

    @Override public void onSaveInstanceState(Bundle state) {
        state.putInt("day", day);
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

    private void render() {
        page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(40, 100, 40, 80);
        page.setBackgroundColor(0xfff1f7f6);
        text(0, "Design", 24);
        text(R.id.status, COUNT[day] > 0 ? "New posts" : "Caught up", 16);
        text(R.id.workspace, "Space: " + ACCOUNT[day], 16);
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
