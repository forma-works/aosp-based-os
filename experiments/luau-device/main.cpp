// Test executable for trusted Luau fixtures on an Android development device.
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <iterator>
#include <string>
#include "lua.h"
#include "lualib.h"
#include "luacode.h"

void registerDevice(lua_State* L);
#ifdef FORMA_UI_FIXTURE
void registerUi(lua_State* L);
#endif

int main() {
    const std::string source(std::istreambuf_iterator<char>{std::cin}, {});
    if (source.empty() || source.size() > 16384) {
        std::fputs("Expected 1 to 16384 bytes of Luau source on stdin.\n", stderr);
        return 2;
    }
    lua_State* L = luaL_newstate();
    if (!L) return 2;
    luaL_openlibs(L);
    registerDevice(L);
#ifdef FORMA_UI_FIXTURE
    registerUi(L);
#endif
    luaL_sandbox(L);
    luaL_sandboxthread(L);
    size_t size = 0;
    char* code = luau_compile(source.data(), source.size(), nullptr, &size);
    int rc = luau_load(L, "fixture", code, size, 0);
    std::free(code);
    if (!rc) rc = lua_pcall(L, 0, 1, 0);
    if (rc || lua_type(L, -1) != LUA_TSTRING) {
        const char* error = rc ? lua_tostring(L, -1) : "Expected a string result";
        std::fprintf(stderr, "%s\n", error ? error : "Luau error");
        lua_close(L);
        return 1;
    }
    size_t length = 0;
    const char* result = lua_tolstring(L, -1, &length);
    std::fwrite(result, 1, length, stdout);
    lua_close(L);
    return 0;
}
