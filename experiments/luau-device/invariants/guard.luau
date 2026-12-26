-- The author supplies data. Only the trusted harness interprets it.
local function admits(nodes, checks)
    local unique = {}
    for _, row in ipairs(nodes) do
        if unique[row[1]] == nil then
            unique[row[1]] = row
        else
            unique[row[1]] = false
        end
    end
    for _, check in ipairs(checks) do
        local op, key, arg = check[1], check[2], check[3]
        local a, b = unique[key], unique[arg]
        if not a then return false end
        if op == "is" then
            if a[2] ~= arg then return false end
        elseif op == "isNot" then
            if a[2] == arg then return false end
        elseif op == "same" then
            if not b or a[2] ~= b[2] then return false end
        elseif op == "together" then
            if not b or not a[3] or a[3] ~= b[3] then return false end
        elseif op ~= "one" then
            return false
        end
    end
    return true
end
