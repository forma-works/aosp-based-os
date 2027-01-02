package works.forma.home;

import java.nio.charset.StandardCharsets;

/** Exercise the app's actual preview, local progress, persistence and undo in memory. */
public final class PreviewProbe {
    private static void check(boolean ok) {
        if (!ok) throw new AssertionError("Layout or progress changed unexpectedly");
    }

    public static void main(String[] args) throws Exception {
        Layout initial = Layout.parse(args[0]);
        for (Layout.Card c : initial.cards) {
            if (c.kind.equals("check")) initial = initial.tap(c.id, 0);
            if (c.kind.equals("count")) initial = initial.tap(c.id, 1).tap(c.id, 1);
        }
        String starting = initial.encode(true);
        String[] disk = {starting};
        Journal j = new Journal(value -> disk[0] = value, starting);
        String definition = new String(System.in.readAllBytes(), StandardCharsets.UTF_8);
        try {
            j.propose(definition);
        } catch (IllegalArgumentException rejected) {
            check(!j.reviewing() && disk[0].equals(starting));
            System.exit(3);
        }
        String preview = j.visible().encode(true);
        check(disk[0].equals(starting) && j.context().equals(args[0]));
        for (Layout.Card card : j.visible().cards) {
            Layout.Card before = initial.find(card.id);
            check(card.value == (before == null ? 0 : before.value));
        }
        j.discard();
        check(j.visible().encode(true).equals(starting) && !j.canUndo() && disk[0].equals(starting));
        j.propose(definition);
        j.save();
        j = new Journal(value -> disk[0] = value, disk[0]);
        check(j.visible().encode(true).equals(preview) && j.context().equals(definition));
        j.undo();
        check(disk[0].equals(starting) && !j.canUndo());
        System.out.write(definition.getBytes(StandardCharsets.UTF_8));
    }
}
