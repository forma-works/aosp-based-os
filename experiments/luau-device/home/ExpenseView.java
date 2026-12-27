package works.forma.home;

import android.app.AlertDialog;
import android.content.DialogInterface;
import android.content.res.ColorStateList;
import android.text.InputFilter;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.RadioButton;
import android.widget.RadioGroup;
import android.widget.ScrollView;
import android.widget.TextView;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.util.Map;
import java.util.function.Consumer;

/** Android owns every input and confirmation. The author only chooses a view. */
final class ExpenseView {
    private final Home host;
    private final Session session;
    private final Ledger book;
    private final Layout.Card card;
    private final Ledger.ViewSpec spec;
    private final int accent, ink;

    ExpenseView(Home host, Session session, Ledger book, Layout.Card card, int accent, int ink) {
        this.host = host;
        this.session = session;
        this.book = book;
        this.card = card;
        this.spec = new Ledger.ViewSpec(card.arg);
        this.accent = accent;
        this.ink = ink;
    }

    private Button control(LinearLayout parent, String label, boolean primary, boolean editable, Runnable action) {
        Button button = host.action(parent, label, primary, action);
        button.setEnabled(editable);
        if (!editable) button.setAlpha(.5f);
        return button;
    }

    void show(LinearLayout box, boolean editable) {
        host.text(box, card.label, 19, true);
        if (book == null) {
            host.text(box, "Expense history unavailable. Original file kept.", 16, false);
            return;
        }
        Ledger.Report report = new Ledger.Report(book, spec);
        host.text(box, report.money(report.total), 30, true);
        String heading = "By " + spec.group + "  ·  " + book.entries.size()
                + (book.entries.size() == 1 ? " expense" : " expenses");
        host.text(box, heading, 15, false);
        if (report.needsRate) host.text(box, "Set a rate for EUR. Showing pesos for now.", 15, true);
        if (book.rate != null) host.text(box, "1 EUR = " + book.rate.toPlainString() + " ARS", 14, false);
        host.text(box, String.join("  ·  ", spec.labels.values()), 15, false);
        if (book.entries.isEmpty()) host.text(box, "Your chart starts with the first expense.", 15, false);
        int colorIndex = 0;
        int[] colors = {accent, 0xff198f88, 0xffac6633, 0xff905aaa, 0xff537dbc};
        for (Map.Entry<String, BigDecimal> row : report.groups.entrySet()) {
            String label = row.getKey() + "   " + report.money(row.getValue());
            host.text(box, label, 16, true);
            ProgressBar bar = new ProgressBar(host, null, android.R.attr.progressBarStyleHorizontal);
            bar.setMax(1000);
            int share = report.total.signum() == 0 ? 0 : row.getValue().multiply(BigDecimal.valueOf(1000))
                    .divide(report.total, 0, RoundingMode.HALF_UP).intValueExact();
            bar.setProgress(share);
            bar.setProgressTintList(ColorStateList.valueOf(colors[colorIndex++ % colors.length]));
            bar.setProgressBackgroundTintList(ColorStateList.valueOf((ink & 0x00ffffff) | 0x22000000));
            bar.setContentDescription(row.getKey() + " " + share / 10.0 + "%");
            box.addView(bar, -1, host.dp(18));
        }
        LinearLayout row = new LinearLayout(host);
        row.setGravity(Gravity.CENTER);
        box.addView(row, -1, -2);
        control(row, "Add expense", true, editable && book.entries.size() < Ledger.LIMIT, this::add);
        control(row, book.rate == null ? "Set rate" : "Edit rate", false, editable, this::rate);
        if (book.entries.size() == Ledger.LIMIT)
            host.text(box, "List full. Undo an expense to add another.", 14, false);
        if (!book.entries.isEmpty()) {
            row = new LinearLayout(host);
            row.setGravity(Gravity.CENTER);
            box.addView(row, -1, -2);
            control(row, "History", false, editable, this::history);
            control(row, "Undo expense", false, editable, this::undo);
        }
    }

    private RadioGroup options(LinearLayout parent, Map<String, String> labels, boolean horizontal) {
        RadioGroup group = new RadioGroup(host);
        if (horizontal) group.setOrientation(RadioGroup.HORIZONTAL);
        parent.addView(group, -1, -2);
        for (Map.Entry<String, String> option : labels.entrySet()) {
            RadioButton radio = new RadioButton(host);
            radio.setId(View.generateViewId());
            radio.setTag(option.getKey());
            radio.setText(option.getValue());
            radio.setMinHeight(host.dp(44));
            radio.setTextSize(17);
            group.addView(radio);
        }
        group.check(group.getChildAt(0).getId());
        return group;
    }

    private String selected(RadioGroup group) {
        return (String) group.findViewById(group.getCheckedRadioButtonId()).getTag();
    }

    private LinearLayout form() {
        LinearLayout box = new LinearLayout(host);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(host.dp(20), host.dp(8), host.dp(20), host.dp(8));
        return box;
    }

    private void numberDialog(LinearLayout content, boolean rate, Consumer<String> submit) {
        EditText amount = new EditText(host);
        amount.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        amount.setHint(rate ? "ARS per EUR" : "Amount in ARS");
        amount.setFilters(new InputFilter[]{new InputFilter.LengthFilter(20)});
        content.addView(amount, 0, new LinearLayout.LayoutParams(-1, -2));
        ScrollView scroll = new ScrollView(host);
        scroll.addView(content);
        AlertDialog.Builder builder = new AlertDialog.Builder(host)
                .setTitle(rate ? "Conversion rate" : "New expense")
                .setView(scroll).setNegativeButton("Cancel", null)
                .setPositiveButton(rate ? "Save rate" : "Record expense", null);
        if (rate) builder.setMessage("Use a manual rate for all entries. Original pesos stay unchanged.");
        AlertDialog dialog = builder.show();
        dialog.getButton(DialogInterface.BUTTON_POSITIVE).setOnClickListener(v -> {
            String raw = amount.getText().toString().trim();
            try {
                Ledger.number(raw, rate);
            } catch (IllegalArgumentException error) {
                amount.setError(rate ? "Enter a positive rate with up to 4 decimals."
                        : "Enter a positive amount with up to 2 decimals. No thousands separators.");
                return;
            }
            submit.accept(raw);
            dialog.dismiss();
        });
    }

    private void add() {
        LinearLayout box = form();
        RadioGroup category = options(box, spec.labels, false);
        Map<String, String> methods = new java.util.LinkedHashMap<>();
        methods.put("Cash", "Cash");
        methods.put("Card", "Card");
        RadioGroup method = options(box, methods, true);
        numberDialog(box, false, raw -> {
            String id = selected(category), pay = selected(method);
            LocalDate day = LocalDate.now();
            session.edit(book, card, (old, view) -> old.add(view, id, pay, raw, day));
        });
    }

    private void rate() {
        numberDialog(form(), true, raw -> session.edit(book, card, (old, view) -> old.withRate(raw)));
    }

    private String line(Ledger.Entry e) {
        return e.day + "   " + spec.label(e) + "\n" + e.payment + "   ARS " + e.pesos.toPlainString();
    }

    private void history() {
        String[] lines = new String[book.entries.size()];
        for (int i = 0; i < lines.length; i++) lines[i] = line(book.entries.get(lines.length - 1 - i));
        new AlertDialog.Builder(host).setTitle("Original amounts")
                .setItems(lines, null).setNegativeButton("Close", null).show();
    }

    private void undo() {
        new AlertDialog.Builder(host).setTitle("Undo last expense?")
                .setMessage(line(book.entries.get(book.entries.size() - 1)))
                .setNegativeButton("Cancel", null)
                .setPositiveButton("Remove expense", (dialog, button) ->
                        session.edit(book, card, (old, view) -> old.undo())).show();
    }
}
