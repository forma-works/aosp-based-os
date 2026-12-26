package example.twins;

import android.app.Activity;
import android.content.LocusId;
import android.os.Bundle;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Normal, independent UI. Both chats have the same title. No test RPCs. */
public final class Twins extends Activity {
    private int trial;
    private boolean open;
    private TextView count;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(40, 130, 40, 60);
        page.setBackgroundColor(0xfff1f7f6);
        TextView header = new TextView(this);
        header.setTextSize(25);
        header.setText("Design");
        page.addView(header);
        count = new TextView(this);
        count.setTextSize(20);
        page.addView(count);
        Button next = new Button(this);
        next.setAllCaps(false);
        next.setText("Open chat");
        page.addView(next);
        setContentView(page);
        home();
        next.setOnClickListener(v -> {
            if (open) {
                trial++;
                home();
                next.setText("Open chat");
                return;
            }
            open = true;
            next.setText("Return");
            // Identity is available at navigation, even if content has not caught up.
            setLocusContext(new LocusId("studio.second"), null);
            boolean announce = trial >= 4;
            boolean pending = trial % 2 == 1;
            show((trial % 4 < 2) ? 6 : 9, announce, pending);
            if (pending) {
                int request = trial;
                count.postDelayed(() -> {
                    if (open && trial == request) show(2, announce, false);
                }, 4000);
            }
        });
    }

    private void home() {
        open = false;
        setLocusContext(new LocusId("studio.first"), null);
        show(6, false, false);
    }

    private void show(int n, boolean announce, boolean pending) {
        count.setText("Unread: " + n);
        count.setStateDescription(announce ? (pending ? "Loading" : "Ready") : null);
    }
}
