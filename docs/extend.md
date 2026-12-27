---
layout: guide
title: Add a Luau binding
permalink: /extend/
nav_order: 16
nav_title: Add a binding
---

# Add a Luau binding

Use this exercise to expose a single read-only value on a test branch. `device.platform()` below is an example you implement locally. The current host ships only `device.model()` on the device table.

## Define the boundary

Start with a behavior the script cannot express. Formatting the model requires no new binding. Reading the Android release string does. Limit the contract to zero arguments, a nonempty string, and an error if the fixed property is absent. Treat the result as display text. A release label cannot establish API availability.

## Register the operation

Run the [existing baseline](../device-model/) first. In `experiments/luau-device/device.cpp`, add this function beside `model` inside the anonymous namespace. The constant property name prevents callers from selecting other keys.

~~~cpp
int platform(lua_State* L) {
    if (lua_gettop(L) != 0)
        luaL_error(L, "device.platform takes no arguments");
    const prop_info* info = __system_property_find("ro.build.version.release");
    if (!info) luaL_error(L, "release unavailable");
    __system_property_read_callback(info,
        [](void* state, const char*, const char* release, uint32_t) {
            lua_pushstring(static_cast<lua_State*>(state), release);
        }, L);
    if (lua_objlen(L, -1) == 0) luaL_error(L, "release unavailable");
    return 1;
}
~~~

Inside `registerDevice`, insert these lines immediately before `lua_setreadonly`. Each `lua_setfield` consumes the function on top of the stack and leaves the table in place.

~~~cpp
lua_pushcfunction(L, platform, "device.platform");
lua_setfield(L, -2, "platform");
~~~

## Test the binding independently

In `verify.py`, inside `exercise`, insert the following after the first successful `cycle(src)` while the guest executable still exists. Keep the existing model controls intact. The helper `prop` uses ADB directly.

~~~python
release = prop("ro.build.version.release")
require(bool(release), "Missing release reference")
result = run(*shell, remote, data=b"return device.platform()", timeout=5)
require(result.stdout == release, "Wrong release")
bad_call = run(*shell, remote, data=b"return device.platform(1)",
               check=False, timeout=5)
require(bad_call.returncode == 1 and b"no arguments" in bad_call.stderr,
        "Expected an argument error")
~~~

~~~sh
python3 experiments/luau-device/verify.py --serial "$ANDROID_SERIAL" --runs 2
~~~

Change only the new callback to push `"WRONG"` temporarily. Expect `Wrong release`. Restore `release` and run again. To test missing data, temporarily substitute a nonexistent property in the new function and assert the `release unavailable` error with `check=False`. Restore the fixed property before review.

## Decide whether to keep it

A test registration gives no authority to other Android components. Before extending the public contract, identify a second caller, write down who can grant and revoke access and specify what a denied call returns. For any write, test cancellation, user overrides and restoration in the owning app. Keep an experiment private to its host until those checks exist.

Include the caller fixture, binding, independent assertion and failure case in the same change. Record the guest fingerprint and distinguish changes to native code from script-only changes. See [evaluate a capability](../self-improvement/).
