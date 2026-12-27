package works.forma.home;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.TimeZone;

/** Immutable rendering contract. Author input has no place to specify live values. */
final class Layout {
    static final String DEFAULT = "v1\tblue\tMy day";
    static final int LIMIT = 8;
    private static final Set<String> ZONES = new HashSet<>(Arrays.asList(TimeZone.getAvailableIDs()));
    final String theme, title;
    final List<Card> cards;

    static void require(boolean valid) {
        if (!valid) throw new IllegalArgumentException("Invalid home layout");
    }

    private static String label(String s, int max) {
        require(!s.trim().isEmpty() && s.equals(s.trim()) && s.length() <= max);
        for (int i = 0; i < s.length();) {
            int cp = s.codePointAt(i);
            require(!Character.isISOControl(cp) && Character.getType(cp) != Character.FORMAT
                    && Character.getType(cp) != Character.SURROGATE && cp != 0x2028 && cp != 0x2029);
            i += Character.charCount(cp);
        }
        return s;
    }

    static final class Card {
        final String kind, id, label, arg;
        final int value;

        Card(String[] fields, int value) {
            require(fields.length == 4 && fields[1].matches("[a-z][a-z0-9_]{0,23}"));
            kind = fields[0];
            id = fields[1];
            label = label(fields[2], kind.equals("note") ? 100 : 36);
            arg = fields[3];
            this.value = value;
            switch (kind) {
                case "clock": require(value == 0 && ZONES.contains(arg)); break;
                case "count": require(arg.matches("[1-9][0-9]{0,2}") && value >= 0 && value <= 999); break;
                case "check": require(arg.equals("-") && (value == 0 || value == 1)); break;
                case "ledger":
                    require(value == 0);
                    new Ledger.ViewSpec(arg);
                    break;
                case "note": require(arg.equals("-") && value == 0); break;
                default: throw new IllegalArgumentException("Unsupported card");
            }
        }

        String definition() { return String.join("\t", kind, id, label, arg); }
        Card withValue(int n) { return new Card(new String[]{kind, id, label, arg}, n); }
    }

    private Layout(String theme, String title, List<Card> cards) {
        require(Arrays.asList("blue", "mint", "plum", "night").contains(theme));
        this.theme = theme;
        this.title = label(title, 36);
        this.cards = Collections.unmodifiableList(cards);
    }

    static Layout parse(String source) { return parse(source, false); }

    static Layout parse(String source, boolean fromDisk) {
        require(source.length() <= 4096);
        String[] lines = source.split("\n", -1);
        require(lines.length <= 1 + LIMIT);
        String[] header = lines[0].split("\t", -1);
        require(header.length == 3 && header[0].equals("v1"));
        List<Card> cards = new ArrayList<>();
        Set<String> ids = new HashSet<>();
        int ledgers = 0;
        for (int i = 1; i < lines.length; i++) {
            String[] fields = lines[i].split("\t", -1);
            require(fields.length == (fromDisk ? 5 : 4));
            int value = 0;
            if (fromDisk) {
                require(fields[4].matches("0|[1-9][0-9]{0,2}"));
                value = Integer.parseInt(fields[4]);
            }
            Card card = new Card(Arrays.copyOf(fields, 4), value);
            require(ids.add(card.id));
            if (card.kind.equals("ledger")) require(++ledgers == 1);
            cards.add(card);
        }
        return new Layout(header[1], header[2], cards);
    }

    String encode(boolean withValues) {
        StringBuilder text = new StringBuilder("v1\t").append(theme).append('\t').append(title);
        for (Card c : cards) {
            text.append('\n').append(c.definition());
            if (withValues) text.append('\t').append(c.value);
        }
        return text.toString();
    }

    Card find(String id) {
        for (Card c : cards) if (c.id.equals(id)) return c;
        return null;
    }

    // Undo restores removed controls from their last snapshot. Shared controls keep live progress.
    Layout carrying(Layout live) {
        List<Card> result = new ArrayList<>();
        for (Card c : cards) {
            Card old = live.find(c.id);
            require(old == null || old.kind.equals(c.kind));
            result.add(old == null ? c : c.withValue(old.value));
        }
        return new Layout(theme, title, result);
    }

    Layout tap(String id, int delta) {
        Card c = find(id);
        require(c != null);
        int next;
        if (c.kind.equals("check") && delta == 0) next = 1 - c.value;
        else {
            require(c.kind.equals("count") && (delta == -1 || delta == 1));
            next = Math.max(0, Math.min(999, c.value + delta));
        }
        List<Card> result = new ArrayList<>(cards);
        result.set(result.indexOf(c), c.withValue(next));
        return new Layout(theme, title, result);
    }
}
