package works.forma.home;

import java.io.IOException;

public final class JournalTest {
    private static final String HOME = "v1\tmint\tViaje\ncount\twater\tAgua\t6\ncheck\tbag\tMochila\t-";
    private static final class Disk implements Journal.Store {
        String text = Layout.DEFAULT;
        boolean fail;
        public void write(String record) throws IOException {
            if (fail) throw new IOException("Full disk");
            text = record;
        }
    }

    private static void reject(Journal journal, String input) {
        String before = journal.context();
        try { journal.propose(input); throw new AssertionError(input); }
        catch (IllegalArgumentException expected) {
            assert !journal.reviewing() && journal.context().equals(before);
        }
    }

    public static void main(String[] args) throws IOException {
        if (!JournalTest.class.desiredAssertionStatus()) throw new IllegalStateException("Use -ea");
        Disk disk = new Disk();
        Journal j = new Journal(disk, disk.text);
        for (String invalid : new String[]{HOME + "\ncheck\tbag\tExtra\t-", HOME + "\t1",
                HOME + "\nclock\tcity\tCity\tUnknown", HOME.replace("mint", "coffee"),
                HOME.replace("Agua", "A\u202egua"), HOME.replace("count", "exec"),
                HOME.replace("6", "0"), HOME.replace("6", "1000"), HOME.replace("v1", "v2"),
                HOME.replace("bag", "../"), HOME + "\n", "", Layout.DEFAULT}) reject(j, invalid);
        String many = HOME;
        for (int n = 0; n < 6; n++) many += "\nnote\tn" + n + "\tHello\t-";
        assert Layout.parse(many).cards.size() == Layout.LIMIT;
        reject(j, many + "\nnote\tn9\tExtra\t-");
        j.propose(HOME);
        assert disk.text.equals(Layout.DEFAULT);
        try { j.tap("bag", 0); throw new AssertionError(); }
        catch (IllegalArgumentException expected) { assert j.reviewing(); }
        j.discard();
        assert !j.canUndo() && j.context().equals(Layout.DEFAULT);
        j.propose(HOME);
        disk.fail = true;
        try { j.save(); throw new AssertionError(); }
        catch (IOException expected) { assert j.reviewing() && j.context().equals(Layout.DEFAULT); }
        disk.fail = false;
        j.save();
        reject(j, "v1\tplum\tTrip\nnote\twater\tWrong type\t-");
        j.tap("bag", 0);
        for (int n = 0; n < 1002; n++) j.tap("water", 1);
        assert j.visible().find("water").value == 999;
        assert j.context().equals(HOME);
        j.propose("v1\tnight\tEvening\ncount\twater\tDrinks\t4");
        j.save();
        j.tap("water", -1);
        j = new Journal(disk, disk.text);
        assert j.visible().find("bag") == null;
        j.undo();
        assert j.context().equals(HOME) && !j.canUndo();
        assert j.visible().find("water").value == 998 && j.visible().find("bag").value == 1;
        for (int n = 0; n < 1000; n++) j.tap("water", -1);
        assert j.visible().find("water").value == 0;
        System.out.println("Layout, storage failure, privacy, progress and undo passed");
    }
}
