package works.forma.reading;

/** No Android dependencies. Run with java -ea. */
public final class ReadingTest {
    public static void main(String[] args) {
        if (!ReadingTest.class.desiredAssertionStatus()) throw new IllegalStateException("Use -ea");
        Reading r = new Reading(20, 20);
        r.start();
        r.start();
        assert r.sequence() == 1 && r.pending() == 20 && r.deadline() == 0;
        assert r.edit("30") && r.pending() == 20;
        r.reply(1, 1200000, 100);
        assert r.deadline() == 1200000 && r.minutes() == 30;
        r.reply(1, 1800000, 200);
        r.start();
        r.undo();
        assert r.minutes() == 20 && r.deadline() == 1200000 && r.sequence() == 1;
        r.tick(1199999);
        assert r.deadline() == 1200000;
        r.tick(1200000);
        assert r.deadline() == 0;
        assert r.edit("30");
        r.start();
        r.stop();
        r.start();
        r.reply(2, 2000000, 1300000);
        assert r.pending() == 30 && r.deadline() == 0;
        r.reply(3, 0, 1300000);
        assert r.pending() == 0 && r.deadline() == 0;
        r.start();
        r.reply(4, 100, 200);
        assert r.pending() == 0 && r.deadline() == 0;
        for (String bad : new String[]{null, "", "0", "121", "020", "-1", "3.5", "20\n", "99999999999"}) {
            assert !r.edit(bad) && r.minutes() == 30 && r.previous() == 20;
        }
        Reading restored = new Reading(r.minutes(), r.previous());
        assert restored.minutes() == 30 && restored.deadline() == 0 && restored.pending() == 0;
        restored.undo();
        assert restored.minutes() == 20;
        assert restored.edit("1") && restored.edit("120");
        System.out.println("Reading state checks passed");
    }
}
