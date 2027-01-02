package works.forma.home;

import android.app.Application;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.util.AtomicFile;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.UUID;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Only the worker touches the journal or files. The UI sees immutable snapshots. */
public final class Session extends Application {
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final Handler main = new Handler(Looper.getMainLooper());
    private Journal journal;
    private AtomicFile saved, request, expenses;
    private Ledger ledger;
    private String pending;
    // Keep at most one submitted draft in memory. Never put it in the layout or journal.
    private String requestText;
    private static final String CLARIFY = "Which card do you mean? Include its name.";
    private static final String DECLINED = "No supported change. Your home is unchanged.";
    private static final String DISCARDED = "Discarded";
    private long expires;
    private Home screen;
    private final Runnable poll = () -> submit(this::receive);

    interface Command { String run() throws IOException; }

    @Override public void onCreate() {
        super.onCreate();
        saved = new AtomicFile(new File(getFilesDir(), "home"));
        expenses = new AtomicFile(new File(getFilesDir(), "expenses"));
        request = new AtomicFile(new File(getFilesDir(), "ask"));
        submit(() -> {
            try {
                ledger = expenses.getBaseFile().exists() ? Ledger.read(read(expenses)) : new Ledger();
            } catch (IOException | IllegalArgumentException badRecord) {
                // Keep a damaged book untouched. Home and normal recovery remain available.
                ledger = null;
            }
            clearRequest();
            File[] stale = getFilesDir().listFiles((dir, name) -> name.startsWith("reply-"));
            if (stale != null) for (File file : stale) file.delete();
            String snapshot = saved.getBaseFile().exists() ? read(saved) : Layout.DEFAULT;
            journal = new Journal(this::persist, snapshot);
            return "";
        });
    }

    private static String read(AtomicFile file) throws IOException {
        if (file.getBaseFile().length() > 32768) throw new IOException("Oversized record");
        return StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(file.readFully())).toString();
    }

    private static void write(AtomicFile file, String text) throws IOException {
        FileOutputStream out = file.startWrite();
        try {
            out.write(text.getBytes(StandardCharsets.UTF_8));
            file.finishWrite(out);
        } catch (IOException e) {
            file.failWrite(out);
            throw e;
        }
        if (!text.equals(read(file))) throw new IOException("Storage mismatch");
    }

    private void persist(String text) throws IOException { write(saved, text); }

    void attach(Home view) {
        screen = view;
        submit(() -> null);
    }

    void detach(Home view) {
        if (view == screen) {
            screen = null;
            main.removeCallbacks(poll);
        }
    }

    private String status = "";

    private void submit(Command command) {
        main.removeCallbacks(poll);
        worker.execute(() -> {
            String result;
            try {
                result = command.run();
            } catch (IllegalArgumentException e) {
                result = "This change is unsupported. Your home is unchanged.";
            } catch (IOException e) {
                result = "Storage unavailable. Please try again.";
            }
            if (result != null) status = result;
            String message = status;
            boolean broken = journal == null;
            Layout layout = broken ? Layout.parse(Layout.DEFAULT) : journal.visible();
            Ledger book = ledger;
            boolean review = !broken && journal.reviewing();
            boolean undo = !broken && journal.canUndo();
            boolean waiting = pending != null;
            boolean canRevise = !waiting && !broken && !review
                    && (CLARIFY.equals(message) || DECLINED.equals(message) || DISCARDED.equals(message));
            if (!waiting && !review && !canRevise) requestText = null;
            String revision = canRevise ? requestText : null;
            main.post(() -> {
                if (screen == null) return;
                main.removeCallbacks(poll);
                screen.show(layout, message, review, undo, waiting, broken, book, revision);
                if (waiting) main.postDelayed(poll, 500);
            });
        });
    }

    void ask(String prompt) {
        submit(() -> {
            Layout.require(journal != null && pending == null && !journal.reviewing()
                    && !prompt.isEmpty() && prompt.length() <= 240
                    && !prompt.contains("\n") && !prompt.contains("\r"));
            String id = UUID.randomUUID().toString();
            clearRequest();
            write(request, id + "\n" + prompt + "\n" + journal.context());
            pending = id;
            requestText = prompt;
            expires = SystemClock.elapsedRealtime() + 240000;
            return "Waiting for the connected author…";
        });
    }

    private void clearRequest() {
        request.delete();
        if (pending != null) new File(getFilesDir(), "reply-" + pending).delete();
        pending = null;
    }

    private String receive() throws IOException {
        if (pending == null) return null;
        if (SystemClock.elapsedRealtime() >= expires) {
            clearRequest();
            return "No reply. Your home is unchanged.";
        }
        File reply = new File(getFilesDir(), "reply-" + pending);
        if (!reply.exists()) return null;
        String text;
        try {
            text = read(new AtomicFile(reply));
        } catch (IOException error) {
            clearRequest();
            throw error;
        }
        if (!text.startsWith(pending + "\n")) return null;
        String body = text.substring(pending.length() + 1);
        clearRequest();
        if (body.equals("clarify")) return CLARIFY;
        // Repeating the current layout gives the user nothing to review.
        if (body.equals("declined") || body.equals(journal.context())) return DECLINED;
        journal.propose(body);
        // A label like "Wi-Fi" does not make a checkbox a system toggle.
        return "Saving changes Home only. Apps, alerts and device settings stay as they are.";
    }

    void cancel() {
        submit(() -> {
            // Cancel was tapped while waiting, even if a reply just won the race.
            clearRequest();
            if (journal != null) journal.discard();
            return "Request cancelled";
        });
    }

    void discard() {
        submit(() -> {
            if (journal == null || !journal.reviewing()) return null;
            journal.discard();
            return DISCARDED;
        });
    }

    void save() { submit(() -> { journal.save(); return "Saved on this device"; }); }
    void undo() { submit(() -> {
        Layout.require(pending == null);
        journal.undo();
        return "Previous layout restored";
    }); }
    void tap(String id, int delta) {
        submit(() -> {
            Layout.require(pending == null);
            journal.tap(id, delta);
            return "";
        });
    }
    interface Change { Ledger apply(Ledger book, Ledger.ViewSpec view); }

    void edit(Ledger observed, Layout.Card card, Change change) {
        submit(() -> {
            Layout.require(pending == null && journal != null && !journal.reviewing()
                    && ledger != null && ledger == observed && card.kind.equals("ledger")
                    && journal.visible().find(card.id) == card);
            Ledger next = change.apply(ledger, new Ledger.ViewSpec(card.arg));
            write(expenses, next.encode());
            ledger = next;
            return "Saved on this device";
        });
    }

    void reset() {
        submit(() -> {
            Layout.require(journal == null);
            persist(Layout.DEFAULT);
            journal = new Journal(this::persist, Layout.DEFAULT);
            return "Original home restored";
        });
    }
}
