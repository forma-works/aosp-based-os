package example.twospaces;

import android.app.*;
import android.content.Intent;
import android.graphics.Color;
import android.os.Bundle;
import android.view.View;
import android.widget.*;

/** Standalone synthetic app. No Forma dependency, test endpoint or shared storage. */
class Page extends Activity {
    LinearLayout page;

    LinearLayout column() {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        return box;
    }

    void reset() {
        page = column();
        int pad = Math.round(20 * getResources().getDisplayMetrics().density);
        page.setPadding(pad, pad * 3, pad, pad);
        page.setBackgroundColor(Color.rgb(245, 248, 250));
        setContentView(page);
    }

    TextView label(String value, int size) {
        TextView text = new TextView(this);
        text.setText(value);
        text.setTextSize(size);
        text.setTextColor(Color.rgb(24, 52, 70));
        text.setPadding(0, 10, 0, 10);
        page.addView(text);
        return text;
    }

    void button(String value, View.OnClickListener action) {
        Button b = new Button(this);
        b.setAllCaps(false);
        b.setText(value);
        b.setOnClickListener(action);
        page.addView(b);
    }

}

public class Inbox extends Page {
    private static final String[] SPACES = {"Studio", "Family"};
    private static final String CHANNEL = "design";
    private static final String SPACE = "space";

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        reset();
        label("Conversations", 28);
        NotificationManager notices = getSystemService(NotificationManager.class);
        notices.createNotificationChannel(new NotificationChannel(
            CHANNEL, "Design groups", NotificationManager.IMPORTANCE_LOW));
        for (int i = 0; i < SPACES.length; i++) {
            String title = "Design / " + SPACES[i];
            Intent open = new Intent(this, Chat.class).putExtra(SPACE, SPACES[i]);
            button(title, v -> startActivity(open));
            if (notices.areNotificationsEnabled()) {
                PendingIntent tap = PendingIntent.getActivity(this, i, open,
                    PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
                notices.notify(i + 1, new Notification.Builder(this, CHANNEL)
                    .setSmallIcon(android.R.drawable.ic_dialog_email)
                    .setContentTitle(title).setContentText("New post")
                    .setContentIntent(tap).setAutoCancel(true).build());
            }
        }
    }

    public static class Chat extends Page {
        private String space;
        private boolean unread = true;

        @Override public void onCreate(Bundle saved) {
            super.onCreate(saved);
            space = getIntent().getStringExtra(SPACE);
            render();
        }

        private void render() {
            reset();
            label("Design", 28);
            if (Build.RELEASE == 1) {
                label("Space: " + space, 18).setId(R.id.subtitle);
            } else if (Build.RELEASE != 4) {
                // A pinned topic now occupies the old subtitle slot.
                label("Topic: Studio", 18).setId(R.id.subtitle);
            }
            label(unread ? "New posts" : "Caught up", 16).setId(R.id.status);
            label("Alex   Can we do Thursday?", 17);
            if (Build.RELEASE == 2 || Build.RELEASE == 4) {
                LinearLayout footer = column();
                page.addView(footer);
                page = footer;
                label("Space: " + space, 18).setId(R.id.workspace);
            }
            button(unread ? "Mark read" : "Mark unread", v -> {
                unread = !unread;
                render();
            });
            button("Group info", v -> {
                reset();
                label("About this group", 26);
                label("Account / " + space, 18);
                button("Close", ignored -> render());
            });
        }
    }
}
