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
    private final AtomicFile request;
    private volatile String current;

    Mailbox(File files) {
        dir = files;
        request = new AtomicFile(new File(dir, "ask"));
        clear();
    }

    void clear() {
        current = null;
        main.removeCallbacksAndMessages(null);
        IO.execute(() -> {
            request.delete();
            File[] stale = dir.listFiles((d, name) -> name.startsWith("reply-"));
            if (stale != null) for (File file : stale) file.delete();
        });
    }

    void send(JSONObject question, Callback callback) {
        String ticket = UUID.randomUUID().toString();
        current = ticket;
        long deadline = SystemClock.elapsedRealtime() + 105_000;
        IO.execute(() -> {
            if (!ticket.equals(current)) return;
            try {
                byte[] data = (ticket + "\n" + question).getBytes(StandardCharsets.UTF_8);
                FileOutputStream out = request.startWrite();
                try {
                    out.write(data);
                    request.finishWrite(out);
                } catch (IOException e) {
                    request.failWrite(out);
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
        main.post(() -> {
            if (ticket.equals(current)) {
                current = null;
                callback.done(reply);
            }
        });
    }
}
