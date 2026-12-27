package works.forma.home;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.pm.LauncherActivityInfo;
import android.content.pm.LauncherApps;
import android.os.Bundle;
import android.os.Process;
import android.view.WindowInsets;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.TextView;
import android.widget.Toast;
import java.text.Collator;
import java.util.ArrayList;
import java.util.List;

/** A host-only app drawer. No package names, labels or launch actions cross the author boundary. */
public final class Apps extends Activity {
    private static final class Entry {
        final LauncherActivityInfo info;
        final String label;
        Entry(LauncherActivityInfo info) {
            this.info = info;
            label = info.getLabel().toString();
        }
        @Override public String toString() { return label; }
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setOnApplyWindowInsetsListener((v, insets) -> {
            android.graphics.Insets edges = insets.getInsets(WindowInsets.Type.systemBars()
                    | WindowInsets.Type.displayCutout());
            v.setPadding(edges.left, edges.top, edges.right, edges.bottom);
            return insets;
        });
        TextView title = new TextView(this);
        title.setText("All apps");
        title.setTextSize(25);
        int inset = Math.round(16 * getResources().getDisplayMetrics().density);
        title.setPadding(inset, inset, inset, inset);
        root.addView(title);
        ListView list = new ListView(this);
        root.addView(list, new LinearLayout.LayoutParams(-1, 0, 1));
        Button done = new Button(this);
        done.setText("Back to home");
        done.setAllCaps(false);
        done.setOnClickListener(v -> finish());
        root.addView(done);
        setContentView(root);

        LauncherApps launcher = getSystemService(LauncherApps.class);
        new Thread(() -> {
            List<Entry> entries = new ArrayList<>();
            try {
                for (LauncherActivityInfo info : launcher.getActivityList(null, Process.myUserHandle())) {
                    if (!getPackageName().equals(info.getComponentName().getPackageName()))
                        entries.add(new Entry(info));
                }
                Collator order = Collator.getInstance();
                entries.sort((a, b) -> order.compare(a.label, b.label));
            } catch (SecurityException unavailable) {
                entries.clear();
            }
            runOnUiThread(() -> {
                if (isDestroyed() || isFinishing()) return;
                if (entries.isEmpty()) title.setText("No apps available");
                list.setAdapter(new ArrayAdapter<>(this, android.R.layout.simple_list_item_1, entries));
                list.setOnItemClickListener((parent, view, index, id) -> {
                    LauncherActivityInfo app = entries.get(index).info;
                    try {
                        launcher.startMainActivity(app.getComponentName(), app.getUser(), null, null);
                        finish();
                    } catch (ActivityNotFoundException | SecurityException unavailable) {
                        Toast.makeText(this, "App unavailable", Toast.LENGTH_SHORT).show();
                    }
                });
            });
        }, "home-app-list").start();
    }
}
