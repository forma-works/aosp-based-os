#include <sys/system_properties.h>
#include "lua.h"
#include "lualib.h"

namespace {
int model(lua_State* L) {
    if (lua_gettop(L) != 0) luaL_error(L, "device.model takes no arguments");
    const prop_info* info = __system_property_find("ro.product.model");
    if (!info) luaL_error(L, "model unavailable");
    __system_property_read_callback(info, [](void* ctx, const char*, const char* value, uint32_t) {
        lua_pushstring(static_cast<lua_State*>(ctx), value);
    }, L);
    if (lua_objlen(L, -1) == 0) luaL_error(L, "model unavailable");
    return 1;
}
} // namespace

void registerDevice(lua_State* L) {
    lua_newtable(L);
    lua_pushcfunction(L, model, "device.model");
    lua_setfield(L, -2, "model");
    lua_setreadonly(L, -1, true);
    lua_setglobal(L, "device");
}
