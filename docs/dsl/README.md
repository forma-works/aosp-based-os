# What can a Forma user change with Luau?

```mermaid
flowchart LR
    A[Developer edits Settings resources] --> B[Build and install Settings]
    B --> C[Updated screen on the phone]
    D[User generates Luau] --> E[No script entry point found in this build]
```

**Verified script capabilities at this revision: 0.** The Forma source reviewed here contains no Luau host that accepts a user script and gives it access to Android. A developer can change the product through source edits. A user cannot reproduce those changes by submitting Luau to this build.

## Trace a real change

Open Settings → Display → Dark theme with scheduling disabled. The English summary in the Forma fork reads **No schedule** whether dark theme is currently on or off.

1. Android selects one of two string resources according to the current theme state.
2. Both resources contain the same [English text in the pinned Settings source](https://github.com/forma-works/aosp-settings/blob/32e820e3b06bc04e22e09ec3d98f8bf5a2f54a15/res/values/strings.xml#L3334-L3344).
3. Editing that text requires rebuilding and installing Settings. The [change](https://github.com/forma-works/aosp-settings/commit/32e820e3b06bc04e22e09ec3d98f8bf5a2f54a15) affects the label only. Android still controls the schedule.

## Where the current behavior comes from

| Surface | Implementation | Access from generated Luau |
| --- | --- | --- |
| Settings home | [Android layouts](https://github.com/forma-works/aosp-settings/tree/32e820e3b06bc04e22e09ec3d98f8bf5a2f54a15/res/layout) and theme resources in the Settings fork | No exposed components, state or callbacks found |
| Dark theme | Settings resources and native Android controls | No exposed read or write action found |
| SystemUI | The [product manifest](../../default.xml) inherits the stock Android framework and overrides Settings. It supplies no Forma SystemUI integration. | No exposed events or actions found |
| Device identity | The [product makefile](../../aosp_os_cf.mk) sets the model name at build time | No script access found |

## Verification scope

Source review covered [product revision 1af605e](https://github.com/forma-works/aosp-based-os/tree/1af605e86367678b06352c82d2fe4f6a311376a0), its manifest and the pinned Settings tree at `32e820e`. No Luau script was run on Cuttlefish. The website's reading, cycling and voice-note screens are browser animations and provide no evidence of Android script support.
