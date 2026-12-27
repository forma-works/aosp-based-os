package works.forma.home;

import java.time.LocalDate;
import java.math.BigDecimal;

public final class LedgerTest {
    private static void reject(Runnable op) {
        try {
            op.run();
            throw new AssertionError("Invalid input accepted");
        } catch (IllegalArgumentException expected) { }
    }

    public static void main(String[] args) throws Exception {
        if (!LedgerTest.class.desiredAssertionStatus()) throw new IllegalStateException("Use -ea");
        String base = "ARS|category|food:Food,ride:Transit";
        String changed = "EUR|payment|food:Meals,ride:Transit,hotel:Lodging";
        String layout = "v1\tmint\tTrip\nledger\ttrip\tMy trip\t";
        String[] disk = {Layout.DEFAULT};
        Journal j = new Journal(s -> disk[0] = s, disk[0]);
        for (String invalid : new String[]{"", "USD|category|food:Food", "ARS|bank|a:Bank",
                "ARS|day|a:A,a:B", "ARS|day|a:A,b:a", "ARS|day|x: ", "ARS|day|a:123",
                "ARS|payment|a:A,b:B,c:C,d:D,e:E,f:F", base + "|1500", base + "\t1"})
            reject(() -> j.propose(layout + invalid));
        reject(() -> j.propose(layout + base + "\nledger\tsecond\tOther\t" + changed));
        for (String invalid : new String[]{"", "0", "0.00", "-1", "5.001", "1,000.50",
                "1e9", "1.2.3", "1000000000", "NaN", "1\n"}) reject(() -> Ledger.number(invalid, false));
        for (String invalid : new String[]{"0", "-2", "1.00001", "1e3"})
            reject(() -> new Ledger().withRate(invalid));
        LocalDate day = LocalDate.of(2026, 12, 27);
        Ledger.ViewSpec ars = new Ledger.ViewSpec(base), eur = new Ledger.ViewSpec(changed);
        Ledger empty = new Ledger();
        reject(empty::undo);
        reject(() -> empty.add(ars, "unknown", "Card", "10", day));
        reject(() -> empty.add(ars, "food", "Transfer", "10", day));
        j.propose(layout + base);
        j.save();
        Ledger book = empty.add(ars, "food", "Cash", "1800", day).add(ars, "ride", "Card", "2700", day);
        assert empty.entries.isEmpty();
        Ledger.Report pending = new Ledger.Report(book, eur);
        assert pending.needsRate && pending.currency.equals("ARS");
        assert pending.total.toPlainString().equals("4500.00");
        Ledger rated = book.withRate("1500");
        Ledger.Report converted = new Ledger.Report(rated, eur);
        assert converted.total.toPlainString().equals("3.00");
        assert converted.groups.get("Cash").toPlainString().equals("1.20");
        assert converted.groups.get("Card").toPlainString().equals("1.80");
        j.propose(layout + changed);
        assert j.context().equals(layout + base);
        j.save();
        Ledger three = rated.add(eur, "hotel", "Card", "750,00", day.plusDays(1));
        String record = three.encode();
        reject(() -> Ledger.read(record.substring(0, record.length()-2)));
        reject(() -> Ledger.read(record.replace("2026-12-27", "not-a-date")));
        reject(() -> Ledger.read(record.replace("expenses1\t3", "expenses1\t2")));
        Ledger restored = Ledger.read(record);
        Journal reopened = new Journal(s -> disk[0] = s, disk[0]);
        assert reopened.context().equals(layout + changed);
        assert !disk[0].contains("1500") && !reopened.context().contains("1800");
        reopened.undo();
        assert reopened.context().equals(layout + base);
        Ledger.Report after = new Ledger.Report(restored, ars);
        assert after.total.toPlainString().equals("5250.00");
        assert after.groups.containsKey("Lodging (archived)");
        assert restored.undo().encode().equals(rated.encode());
        assert new Ledger.Report(restored, new Ledger.ViewSpec("ARS|day|food:Meals")).groups.size() == 2;
        assert new Ledger.Report(restored, new Ledger.ViewSpec("ARS|category|food:Meals")).groups.containsKey("Meals");
        assert new Ledger.Report(restored.withRate("3000"), eur).total.toPlainString().equals("1.75");
        assert new Ledger.Report(empty.add(ars, "food", "Cash", "0.01", day).withRate("2"), eur)
                .total.toPlainString().equals("0.01");
        Ledger many = empty.withRate("1234.5678");
        for (int i=1; i<=Ledger.LIMIT; i++) {
            many = many.add(ars, i % 2 == 0 ? "ride" : "food", i % 3 == 0 ? "Cash" : "Card",
                    Integer.toString(i), day.plusDays(i % 7));
            for (String group : new String[]{"payment", "category", "day"}) {
                Ledger.Report r = new Ledger.Report(many, new Ledger.ViewSpec("EUR|" + group + "|food:Meals"));
                assert r.total.equals(r.groups.values().stream().reduce(BigDecimal.ZERO, BigDecimal::add));
            }
        }
        Ledger full = Ledger.read(many.encode());
        reject(() -> full.add(ars, "ride", "Card", "1", day));
        assert full.entries.size() == Ledger.LIMIT;
        System.out.println("Expense persistence, privacy, currency, 750 grouped reports and undo passed");
    }
}
