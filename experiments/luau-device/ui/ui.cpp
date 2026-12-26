#include <cerrno>
#include <cstring>
#include <sys/wait.h>
#include <unistd.h>
#include "lua.h"
#include "lualib.h"

namespace {
// This experiment targets one disposable Activity. Never run untrusted scripts here.
int setText(lua_State* L) {
    if (lua_gettop(L) != 2 || lua_type(L, 1) != LUA_TSTRING || lua_type(L, 2) != LUA_TSTRING)
        luaL_error(L, "expected ui.setText(region, text)");
    size_t n, size;
    const char* region = lua_tolstring(L, 1, &n);
    const char* text = lua_tolstring(L, 2, &size);
    if (!((n == 5 && !memcmp(region, "title", 5)) || (n == 6 && !memcmp(region, "detail", 6))))
        luaL_error(L, "unknown region");
    constexpr size_t limit = 80;
    if (!size || size > limit || memchr(text, 0, size))
        luaL_error(L, "expected 1 to %d bytes without NUL", int(limit));
    for (size_t i = 0; i < size; ++i)
        if (text[i] < 32 || text[i] > 126) luaL_error(L, "expected printable ASCII");

    pid_t pid = fork();
    if (pid < 0) luaL_error(L, "fork failed");
    if (pid == 0) {
        dup2(STDERR_FILENO, STDOUT_FILENO);
        execl("/system/bin/am", "am", "start", "-n", "works.forma.fixture/.Board",
              "--es", "region", region, "--es", "text", text, (char*)nullptr);
        _exit(127);
    }
    int status;
    pid_t done;
    do { done = waitpid(pid, &status, 0); } while (done < 0 && errno == EINTR);
    if (done != pid || !WIFEXITED(status) || WEXITSTATUS(status))
        luaL_error(L, "activity dispatch failed");
    return 0;
}
} // namespace

void registerUi(lua_State* L) {
    lua_newtable(L);
    lua_pushcfunction(L, setText, "ui.setText");
    lua_setfield(L, -2, "setText");
    lua_setreadonly(L, -1, true);
    lua_setglobal(L, "ui");
}
