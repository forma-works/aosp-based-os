package works.forma.home;

import java.io.IOException;

/** One committed revision plus one undo. Previews never enter storage. */
final class Journal {
    interface Store { void write(String snapshot) throws IOException; }

    private final Store disk;
    private Layout current, previous, preview;

    Journal(Store disk, String saved) {
        this.disk = disk;
        String[] parts = saved.split("\n\n", -1);
        Layout.require(parts.length <= 2);
        current = Layout.parse(parts[0], true);
        if (parts.length == 2) previous = Layout.parse(parts[1], true).carrying(current);
    }

    boolean reviewing() { return preview != null; }
    boolean canUndo() { return previous != null; }
    Layout visible() { return reviewing() ? preview : current; }
    String context() { return current.encode(false); }

    void propose(String definition) {
        Layout.require(!reviewing() && !definition.equals(context()));
        preview = Layout.parse(definition).carrying(current);
    }

    void discard() { preview = null; }

    private void commit(Layout next, Layout undo) throws IOException {
        disk.write(next.encode(true) + (undo == null ? "" : "\n\n" + undo.encode(true)));
        current = next;
        previous = undo;
        preview = null;
    }

    void save() throws IOException {
        Layout.require(reviewing());
        commit(preview, current);
    }

    void undo() throws IOException {
        Layout.require(!reviewing() && canUndo());
        commit(previous.carrying(current), null);
    }

    void tap(String id, int delta) throws IOException {
        Layout.require(!reviewing());
        commit(current.tap(id, delta), previous);
    }
}
