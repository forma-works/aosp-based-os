package works.forma.ask;

import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.util.AtomicFile;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.UUID;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONException;
import org.json.JSONObject;

/** Single outstanding turn. Neither late replies nor older activities can deliver to a new turn. */
final class Mailbox {
    interface Callback { void done(JSONObject reply); }

    private static final ExecutorService IO = Executors.newSingleThreadExecutor();
    private final Handler main = new Handler(Looper.getMainLooper());
    private final File dir;
    private final AtomicFile request, origin;
    private volatile String current;

    Mailbox(File files) {
        dir = files;
        request = new AtomicFile(new File(dir, "ask"));
        origin = new AtomicFile(new File(dir, "origin"));
        clear();
    }

    void clear() {
        current = null;
        main.removeCallbacksAndMessages(null);
        IO.execute(() -> {
            request.delete();
            origin.delete();
            File[] stale = dir.listFiles((d, name) -> name.startsWith("reply-"));
            if (stale != null) for (File file : stale) file.delete();
        });
    }

    void send(JSONObject question, Callback callback) {
        clear();
        post(request, "\n" + question, 105_000, callback);
    }

    void source(Callback callback) {
        post(origin, "", 4_000, callback);
    }

    private void post(AtomicFile box, String payload, int timeout, Callback callback) {
        String ticket = UUID.randomUUID().toString();
        current = ticket;
        long deadline = SystemClock.elapsedRealtime() + timeout;
        IO.execute(() -> {
            if (!ticket.equals(current)) return;
            try {
                byte[] data = (ticket + payload).getBytes(StandardCharsets.UTF_8);
                FileOutputStream out = box.startWrite();
                try {
                    out.write(data);
                    box.finishWrite(out);
                } catch (IOException e) {
                    box.failWrite(out);
                    throw e;
                }
                poll(ticket, deadline, callback);
            } catch (IOException e) {
                finish(ticket, null, callback);
            }
        });
    }

    private void poll(String ticket, long deadline, Callback callback) {
        if (!ticket.equals(current)) return;
        File reply = new File(dir, "reply-" + ticket);
        if (!reply.exists() && SystemClock.elapsedRealtime() < deadline) {
            main.postDelayed(() -> IO.execute(() -> poll(ticket, deadline, callback)), 230);
            return;
        }
        try {
            if (reply.length() > 32768) throw new IOException();
            String packet = new String(new AtomicFile(reply).readFully(), StandardCharsets.UTF_8);
            if (!packet.startsWith(ticket + "\n")) throw new IOException();
            finish(ticket, new JSONObject(packet.substring(ticket.length() + 1)), callback);
        } catch (IOException | JSONException e) {
            finish(ticket, null, callback);
        } finally {
            reply.delete();
        }
    }

    private void finish(String ticket, JSONObject reply, Callback callback) {
        request.delete();
        origin.delete();
        main.post(() -> {
            if (ticket.equals(current)) {
                current = null;
                callback.done(reply);
            }
        });
    }
}
