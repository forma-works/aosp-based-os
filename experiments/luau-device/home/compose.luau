-- Input: base and edits are generated tables of quoted data, never source from the author.
local header = table.remove(base, 1)
assert(header[1] == "v1" and #header == 3)
local function index(id)
    for i, card in base do
        if card[2] == id then return i end
    end
end

local seen = {}
for _, edit in edits do
    local op = edit[1]
    if op == "title" or op == "theme" then
        assert(#edit == 2 and not seen[op])
        seen[op] = true
        header[if op == "theme" then 2 else 3] = edit[2]
    elseif op == "first" or op == "remove" then
        assert(#edit == 2)
        local pos = index(edit[2])
        assert(pos)
        local card = table.remove(base, pos)
        if op == "first" then
            table.insert(base, 1, card)
        else
            assert(not seen["id:" .. edit[2]])
            seen["id:" .. edit[2]] = true
        end
    else
        assert(#edit == 5 and (op == "add" or op == "update"))
        local _, kind, id, label, arg = table.unpack(edit)
        local pos = index(id)
        assert(not seen["id:" .. id])
        seen["id:" .. id] = true
        local card = {kind, id, label, arg}
        if op == "add" then
            assert(not pos)
            table.insert(base, card)
        else
            assert(pos and base[pos][1] == kind)
            base[pos] = card
        end
    end
end

assert(#base <= 8)
local rows = {table.concat(header, "\t")}
for _, card in base do table.insert(rows, table.concat(card, "\t")) end
return table.concat(rows, "\n")
