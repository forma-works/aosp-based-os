package example.readiness;

import android.app.Instrumentation;
import android.app.UiAutomation;
import android.graphics.Bitmap;
import android.graphics.Rect;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import java.util.Arrays;
import java.util.concurrent.atomic.AtomicInteger;
import org.json.JSONObject;

/** Disposable Android test only. No instrumentation in either messaging app. */
public final class Reader extends Instrumentation {
    private UiAutomation ui;
    private String target;
    private final AtomicInteger contentEvents = new AtomicInteger();
    private final AtomicInteger windowEvents = new AtomicInteger();

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        target = args.getString("fixture");
        start();
    }

    private static long now() { return SystemClock.uptimeMillis(); }

    private AccessibilityNodeInfo find(String label) {
        AccessibilityNodeInfo root = ui.getRootInActiveWindow();
        if (root == null || !target.contentEquals(root.getPackageName())) return null;
        for (AccessibilityNodeInfo node : root.findAccessibilityNodeInfosByText(label)) {
            if (node.refresh() && target.contentEquals(node.getPackageName())
                    && node.isVisibleToUser() && node.getText() != null
                    && node.getText().toString().startsWith(label)) return node;
        }
        return null;
    }

    private AccessibilityNodeInfo await(String label) {
        long end = now() + 2500;
        do {
            AccessibilityNodeInfo n = find(label);
            if (n != null) return n;
            SystemClock.sleep(25);
        } while (now() < end);
        throw new IllegalStateException("Missing synthetic view " + label);
    }

    private void tap(String label) {
        AccessibilityNodeInfo node = await(label);
        if (!label.contentEquals(node.getText()) || !node.isClickable()) {
            throw new IllegalStateException("Unexpected control");
        }
        Rect b = new Rect();
        node.getBoundsInScreen(b);
        long down = now();
        for (int action : new int[]{MotionEvent.ACTION_DOWN, MotionEvent.ACTION_UP}) {
            MotionEvent e = MotionEvent.obtain(down, now(), action, b.centerX(), b.centerY(), 0);
            e.setSource(InputDevice.SOURCE_TOUCHSCREEN);
            boolean ok = ui.injectInputEvent(e, true);
            e.recycle();
            if (!ok) throw new IllegalStateException("Tap failed");
            if (action == MotionEvent.ACTION_DOWN) SystemClock.sleep(55);
        }
    }

    private JSONObject sample(long start) throws Exception {
        AccessibilityNodeInfo node = await("Unread: ");
        Rect r = new Rect();
        node.getBoundsInScreen(r);
        String text = node.getText().toString();
        int n = Integer.parseInt(text.substring("Unread: ".length()));
        // Retain a comparison fingerprint only for the synthetic count label.
        Bitmap image = ui.takeScreenshot();
        if (image == null || r.isEmpty()) throw new IllegalStateException("No pixels");
        Bitmap pixels = image.copy(Bitmap.Config.ARGB_8888, false);
        image.recycle();
        int[] data = new int[r.width()*r.height()];
        pixels.getPixels(data, 0, r.width(), r.left, r.top, r.width(), r.height());
        pixels.recycle();
        if (!text.contentEquals(await("Unread: ").getText())) {
            throw new IllegalStateException("Changed while sampling");
        }
        return new JSONObject().put("ms", now()-start).put("window", node.getWindowId())
            .put("count", n).put("pixels", Arrays.hashCode(data))
            .put("state", String.valueOf(node.getStateDescription()))
            .put("contentEvents", contentEvents.get()).put("windowEvents", windowEvents.get());
    }

    private void observe(int index, boolean twins) throws Exception {
        String select = twins ? "Open chat" : "Next / " + (2*index+1);
        String back = twins ? "Return" : "Next / " + (2*index+2);
        await(select);
        ui.waitForIdle(500, 3000);
        JSONObject row = new JSONObject().put("trial", index).put("before", sample(now()));
        contentEvents.set(0);
        windowEvents.set(0);
        long start = now();
        tap(select);
        await(back); // Confirm navigation before testing for a quiet event stream.
        row.put("navigatedMs", now()-start);
        ui.waitForIdle(500, 2500);
        row.put("idleMs", now()-start).put("idle", sample(start));
        SystemClock.sleep(650);
        row.put("second", sample(start));
        // Evaluator-only checkpoint. This is not a proposed wait time for a reader.
        SystemClock.sleep(Math.max(0, (twins ? 4800 : 6300) - (now()-start)));
        row.put("late", sample(start));
        Bundle status = new Bundle();
        status.putString("record", row.toString());
        sendStatus(0, status);
        if (index + 1 < (twins ? 8 : 5)) tap(back);
    }

    @Override public void onStart() {
        Bundle result = new Bundle();
        try {
            boolean twins = "example.twins".equals(target);
            if (!Build.MODEL.contains("Cuttlefish") || !(twins || "example.courier".equals(target))) {
                throw new IllegalStateException("Only synthetic Cuttlefish fixtures");
            }
            ui = getUiAutomation();
            ui.setOnAccessibilityEventListener(e -> {
                if (e.getPackageName() == null || !target.contentEquals(e.getPackageName())) return;
                int type = e.getEventType();
                if (type == AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED) contentEvents.incrementAndGet();
                if (type == AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED) windowEvents.incrementAndGet();
            });
            for (int i = 0; i < (twins ? 8 : 5); ++i) observe(i, twins);
            result.putString("status", "completed");
            finish(-1, result);
        } catch (Throwable t) {
            result.putString("failure", android.util.Log.getStackTraceString(t));
            finish(0, result);
        }
    }
}
