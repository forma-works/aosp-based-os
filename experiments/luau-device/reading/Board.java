package works.forma.reading;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.Gravity;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.ScrollView;
import java.io.FileDescriptor;
import java.io.PrintWriter;

/** Test-only local timer. The service buttons simulate replies without touching DND. */
public final class Board extends Activity {
    private Reading state;
    private SharedPreferences prefs;
    private TextView next, status, feedback;
    private Button start;
    // A configuration change keeps this local session. A process restart starts idle.
    private static final class Session {
        final Reading state;
        long cancelled;
        Session(Reading state) { this.state = state; }
    }
    private Session session;
    private final Runnable clock = this::refresh;

    private void refresh() {
        render();
        status.postDelayed(clock, 1000);
    }

    private TextView label(LinearLayout layout, String text) {
        TextView view = new TextView(this);
        view.setTextSize(20);
        view.setGravity(Gravity.CENTER);
        view.setText(text);
        layout.addView(view, -1, -2);
        return view;
    }

    private Button button(LinearLayout layout, String name, Runnable action) {
        Button view = new Button(this);
        view.setAllCaps(false);
        view.setText(name);
        view.setOnClickListener(v -> {
            action.run();
            render();
        });
        layout.addView(view, -1, -2);
        return view;
    }

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        prefs = getPreferences(MODE_PRIVATE);
        session = (Session) getLastNonConfigurationInstance();
        if (session == null)
            session = new Session(new Reading(prefs.getInt("minutes", 20), prefs.getInt("previous", 20)));
        state = session.state;
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setGravity(Gravity.CENTER);
        layout.setPadding(48, 0, 48, 0);
        TextView heading = label(layout, "Reading lab");
        heading.setTextSize(34);
        heading.setTextColor(0xff133c69);
        label(layout, "Notifications unchanged").setTextSize(15);
        next = label(layout, "");
        status = label(layout, "");
        status.setTextSize(26);
        status.setTextColor(0xff165abc);
        feedback = label(layout, "Local preview");
        feedback.setTextSize(15);
        start = button(layout, "Start", () -> {
            state.start();
            feedback.setText("Local preview");
        });
        button(layout, "Stop", () -> {
            if (state.pending() != 0) session.cancelled = state.sequence();
            state.stop();
        });
        button(layout, "Undo edit", () -> {
            state.undo();
            save("Restored");
        });
        label(layout, "Simulated service").setTextSize(15);
        button(layout, "Allow", () -> {
            long now = SystemClock.elapsedRealtime();
            state.reply(state.sequence(), now + state.pending() * 60000L, now);
        });
        button(layout, "Deny", () -> {
            if (state.pending() > 0) {
                state.reply(state.sequence(), 0, SystemClock.elapsedRealtime());
                feedback.setText("Request denied");
            }
        });
        button(layout, "Late reply", () -> {
            long now = SystemClock.elapsedRealtime();
            state.reply(session.cancelled, now + 60000, now);
        });
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.addView(layout);
        setContentView(scroll);
        if (saved == null) applyEdit(getIntent());
    }

    @Override public Object onRetainNonConfigurationInstance() { return session; }

    @Override public void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        applyEdit(intent);
    }

    @Override public void onResume() { super.onResume(); refresh(); }
    @Override public void onPause() { status.removeCallbacks(clock); super.onPause(); }

    private void applyEdit(Intent intent) {
        if (intent.hasExtra("minutes")) {
            if (state.edit(intent.getStringExtra("minutes"))) save("Saved");
            else feedback.setText("Invalid edit");
        }
        render();
    }

    private void save(String message) {
        prefs.edit().putInt("minutes", state.minutes()).putInt("previous", state.previous()).apply();
        feedback.setText(message);
    }

    private void render() {
        long now = SystemClock.elapsedRealtime();
        state.tick(now);
        String value = "Next: " + state.minutes() + " min";
        if (!value.contentEquals(next.getText())) next.setText(value);
        start.setEnabled(state.pending() == 0 && state.deadline() == 0);
        String text = "Idle";
        if (state.pending() > 0) text = "Pending: " + state.pending() + " min";
        else if (state.deadline() > 0)
            text = "Active: " + ((state.deadline() - now + 59999) / 60000) + " min";
        if (!text.contentEquals(status.getText())) status.setText(text);
    }

    @Override public void dump(String prefix, FileDescriptor fd, PrintWriter writer, String[] args) {
        super.dump(prefix, fd, writer, args);
        writer.println(prefix + "ReadingState " + state.sequence() + " " + state.pending()
                + " " + state.deadline() + " " + state.minutes());
    }
}
