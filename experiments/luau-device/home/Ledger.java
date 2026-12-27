package works.forma.home;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

import static works.forma.home.Layout.require;

/** One immutable, private list. A public ViewSpec selects a projection, never a file. */
final class Ledger {
    static final int LIMIT = 250;

    static final class ViewSpec {
        final String currency, group;
        final Map<String, String> labels;

        ViewSpec(String arg) {
            String[] parts = arg.split("\\|", -1);
            require(arg.length() <= 100 && parts.length == 3);
            currency = parts[0];
            group = parts[1];
            require(currency.equals("ARS") || currency.equals("EUR"));
            require(group.equals("category") || group.equals("payment") || group.equals("day"));
            Map<String, String> map = new LinkedHashMap<>();
            Set<String> used = new HashSet<>();
            for (String pair : parts[2].split(",", -1)) {
                String[] fields = pair.split(":", -1);
                require(fields.length == 2 && validCategory(fields[0], fields[1]));
                require(map.put(fields[0], fields[1]) == null && used.add(fields[1].toLowerCase(Locale.ROOT)));
            }
            require(map.size() <= 5);
            labels = Collections.unmodifiableMap(map);
        }

        String label(Entry e) {
            return labels.getOrDefault(e.category, e.original + " (archived)");
        }
    }

    private static boolean validCategory(String id, String label) {
        return id.matches("[a-z]{1,10}") && label.matches("\\p{L}+( \\p{L}+)*") && label.length() <= 16;
    }

    static BigDecimal number(String raw, boolean isRate) {
        require(raw != null && raw.matches("[0-9]{1,9}([.,][0-9]{1," + (isRate ? 4 : 2) + "})?"));
        BigDecimal value = new BigDecimal(raw.replace(',', '.'));
        require(value.signum() > 0);
        return isRate ? value : value.setScale(2);
    }

    static final class Entry {
        final LocalDate day;
        final String category, original, payment;
        final BigDecimal pesos;

        Entry(LocalDate day, String category, String original, String payment, String amount) {
            require(day != null && validCategory(category, original));
            require(payment.equals("Cash") || payment.equals("Card"));
            this.day = day;
            this.category = category;
            this.original = original;
            this.payment = payment;
            pesos = number(amount, false);
        }

        String encode() {
            return String.join("\t", day.toString(), category, original, payment, pesos.toPlainString());
        }
    }

    final List<Entry> entries;
    final BigDecimal rate;
    Ledger() { this(Collections.emptyList(), null); }
    private Ledger(List<Entry> entries, BigDecimal rate) {
        require(entries.size() <= LIMIT);
        this.entries = Collections.unmodifiableList(entries);
        this.rate = rate;
    }

    Ledger withRate(String raw) { return new Ledger(entries, number(raw, true)); }

    Ledger add(ViewSpec view, String category, String payment, String amount, LocalDate day) {
        require(view.labels.containsKey(category));
        List<Entry> next = new ArrayList<>(entries);
        next.add(new Entry(day, category, view.labels.get(category), payment, amount));
        return new Ledger(next, rate);
    }

    Ledger undo() {
        require(!entries.isEmpty());
        return new Ledger(new ArrayList<>(entries.subList(0, entries.size() - 1)), rate);
    }

    static final class Report {
        final String currency;
        final Map<String, BigDecimal> groups;
        final BigDecimal total;
        final boolean needsRate;
        Report(Ledger book, ViewSpec view) {
            needsRate = view.currency.equals("EUR") && book.rate == null;
            currency = needsRate ? "ARS" : view.currency;
            BigDecimal sum = new BigDecimal("0.00");
            Map<String, BigDecimal> rows = new LinkedHashMap<>();
            for (Entry e : book.entries) {
                BigDecimal value = currency.equals("ARS") ? e.pesos :
                        e.pesos.divide(book.rate, 2, RoundingMode.HALF_UP);
                String key = view.group.equals("payment") ? e.payment :
                        view.group.equals("day") ? e.day.toString() : view.label(e);
                rows.merge(key, value, BigDecimal::add);
                sum = sum.add(value);
            }
            total = sum;
            groups = Collections.unmodifiableMap(rows);
        }
        String money(BigDecimal value) { return currency + " " + value.toPlainString(); }
    }

    String encode() {
        StringBuilder text = new StringBuilder("expenses1\t").append(entries.size()).append('\t')
                .append(rate == null ? "-" : rate.toPlainString());
        for (Entry entry : entries) text.append('\n').append(entry.encode());
        return text.append("\nEND").toString();
    }

    static Ledger read(String text) {
        String[] lines = text.split("\n", -1);
        require(lines.length >= 2 && lines.length <= LIMIT + 2 && lines[lines.length-1].equals("END"));
        String[] header = lines[0].split("\t", -1);
        require(header.length == 3 && header[0].equals("expenses1")
                && header[1].equals(Integer.toString(lines.length - 2)));
        List<Entry> entries = new ArrayList<>();
        for (int i = 1; i < lines.length-1; i++) {
            String[] fields = lines[i].split("\t", -1);
            require(fields.length == 5);
            try {
                entries.add(new Entry(LocalDate.parse(fields[0]), fields[1], fields[2], fields[3], fields[4]));
            } catch (DateTimeParseException e) {
                throw new IllegalArgumentException("Invalid day", e);
            }
        }
        return new Ledger(entries, header[2].equals("-") ? null : number(header[2], true));
    }
}
