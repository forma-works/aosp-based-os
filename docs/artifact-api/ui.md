---
layout: guide
title: UI
nav_order: 30
nav_parent: artifact-api
---

# UI

An artifact describes what to render using components the host supports. The host validates that description and renders it on the Android surface it owns.

The first planned Settings experiment needs a title and one button. The artifact would provide the button label and respond to its activation. A revised artifact could change the label from “10 minutes” to “20 minutes” without reinstalling Settings. The timer itself would require a separate Android action.

A host decides which layouts and controls it offers and preserves the interactions it owns. For Settings, that includes search, existing destinations, and access to recovery controls. If a description is invalid or a script stalls, a built-in screen should remain available.

## Home lab

The [experimental launcher](../home-lab/) accepts an ordered list of string arrays. Its reviewed Luau recipe composes a complete layout for Android to validate. These operations apply only to this lab.

| Operation | Fields and behavior |
| --- | --- |
| `title` | One title of up to 36 UTF-16 units |
| `theme` | One of `blue`, `mint`, `plum` or `night` |
| `add` | Kind, new ID, label and argument. Append a card. |
| `update` | Kind, existing ID, label and argument. Preserve kind and progress. |
| `first` | Move an existing ID to the top. |
| `remove` | Remove one existing ID. Undo can restore the card. |

Cards use `clock` with a time zone recognized by the guest, `count` with a decimal goal from 1 to 999, or `check` and `note` with a literal `-` argument. IDs match `[a-z][a-z0-9_]{0,23}`. Labels allow 36 UTF-16 units, notes allow 100. Control characters and embedded line breaks are rejected. At most eight cards can be displayed. A model reply can contain up to 20 operations subject to the 16 KiB runner input budget.

One optional `ledger` card selects a view of the [guest’s expense list](../spending/). It shares the normal card fields. The argument is a string of up to 100 characters.

~~~json
["add","ledger","trip","Gastos","ARS|category|food:Comida,ride:Transporte"]
~~~

- Choose `ARS` or `EUR` for the display currency. The source amounts are always in pesos.
- Group the chart by `category`, `payment` or `day`.
- Provide one to five comma-separated pairs. Each ID uses 1–10 lowercase ASCII letters. Each distinct label uses letters with single spaces between words and fits in 16 UTF-16 units. Preserve the ID on rename.
- Android owns the input form, cash and card choices, dates, rate, entries and all calculations. A layout cannot set them. Removing a card hides the list.

The wire format starts with `v1`, theme and title, followed by one line per card. Fields are separated by tabs. Only the private disk record adds the value of each card. See [state ownership](state.html) for the distinction between an edit and a live action.

**Open design questions.** Define the component schema, how labels and focus work, how screen updates preserve ongoing interactions, and how invalid descriptions are reported.

See [hosts and runtime](hosts.html) and [state](state.html).
