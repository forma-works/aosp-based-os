#!/usr/bin/env bash
# Build the trusted Home recipe runner on a development host, without device bindings.
set -euo pipefail
out=${1:?Use a disposable build directory}
mkdir -p "$out"
out=$(cd "$out" && pwd)
cd "$(dirname "$0")/../.."
rev=$(python3 -B -c 'from verify import REV; print(REV)')
if [[ ! -d "$out/luau" ]]; then
    git init -q "$out/luau"
    git -C "$out/luau" fetch --depth=1 https://github.com/luau-lang/luau.git "$rev"
    git -C "$out/luau" checkout --detach "$rev"
fi
test "$(git -C "$out/luau" rev-parse HEAD)" = "$rev"
test -z "$(git -C "$out/luau" status --porcelain)"
cmake -S "$out/luau" -B "$out/build" -DLUAU_BUILD_TESTS=OFF -DLUAU_BUILD_CLI=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build "$out/build" --target Luau.Compiler Luau.VM -j4
echo 'struct lua_State; void registerDevice(lua_State*) {}' >"$out/empty.cpp"
"${CXX:-c++}" -std=c++17 -O1 -I"$out/luau/Compiler/include" -I"$out/luau/Common/include" -I"$out/luau/VM/include" \
    main.cpp "$out/empty.cpp" "$out"/build/libLuau.{Compiler,Ast,Bytecode,VM,Common}.a -o "$out/recipe"
javac --release 11 -d "$out" home/{Layout,Journal,Ledger}.java eval/home/PreviewProbe.java
