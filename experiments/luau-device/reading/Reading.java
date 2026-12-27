package works.forma.reading;

/** State for one test screen. Times use Android's monotonic clock. */
final class Reading {
    private int minutes;
    private int previous;
    private int pending;
    private long sequence;
    private long deadline;

    Reading(int initial, int undo) {
        minutes = valid(initial) ? initial : 20;
        previous = valid(undo) ? undo : minutes;
    }

    private static boolean valid(int value) { return value >= 1 && value <= 120; }
    int minutes() { return minutes; }
    int previous() { return previous; }
    int pending() { return pending; }
    long sequence() { return sequence; }
    long deadline() { return deadline; }

    boolean edit(String proposal) {
        if (proposal == null || !proposal.matches("[1-9][0-9]{0,2}")) return false;
        int value = Integer.parseInt(proposal);
        if (!valid(value)) return false;
        if (minutes != value) {
            previous = minutes;
            minutes = value;
        }
        return true;
    }

    void undo() { minutes = previous; }

    void start() {
        if (pending != 0 || deadline != 0) return;
        ++sequence;
        pending = minutes;
    }

    // Only the test service supplies the effective deadline. Zero means denied.
    void reply(long id, long end, long now) {
        if (pending == 0 || id != sequence) return;
        pending = 0;
        deadline = end > now ? end : 0;
    }

    void stop() { pending = 0; deadline = 0; }
    void tick(long now) { if (deadline <= now) deadline = 0; }
}
