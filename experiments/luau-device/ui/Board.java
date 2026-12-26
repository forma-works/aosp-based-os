package works.forma.fixture;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.LinearLayout;
import android.widget.TextView;

/** A disposable two-region surface for screenshot tests. No permissions. */
public final class Board extends Activity {
    private TextView title, detail;

    private TextView region(LinearLayout parent, int background, int foreground) {
        TextView view = new TextView(this);
        view.setBackgroundColor(background);
        view.setTextColor(foreground);
        view.setGravity(Gravity.CENTER);
        view.setTextSize(28);
        parent.addView(view, new LinearLayout.LayoutParams(-1, 0, 1));
        return view;
    }

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        LinearLayout board = new LinearLayout(this);
        board.setOrientation(LinearLayout.VERTICAL);
        title = region(board, 0xff132c42, 0xffffffff);
        detail = region(board, 0xffd5f6ea, 0xff123b36);
        setContentView(board);
        update(getIntent());
    }

    @Override public void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        update(intent);
    }

    private void update(Intent intent) {
        String key = intent.getStringExtra("region");
        String text = intent.getStringExtra("text");
        if (text == null || text.length() > 80) return;
        if ("title".equals(key)) title.setText(text);
        if ("detail".equals(key)) detail.setText(text);
    }
}
