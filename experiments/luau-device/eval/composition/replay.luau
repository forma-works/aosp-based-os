-- The host prepends validated numeric rules and states. No authored source runs.
local function read(state, operand)
    if operand < -100 then return state[-100 - operand] end
    return operand
end

local function enabled(state, rule)
    if rule[1] == 0 then return true end
    local a, cmp, b = state[rule[1]], rule[2], read(state, rule[3])
    if cmp == 1 then return a < b end
    if cmp == 2 then return a > b end
    if cmp == 3 then return a == b end
    if cmp == 4 then return a <= b end
    return a >= b
end

local function tap(state, rule)
    if not enabled(state, rule) then return state end
    local result = table.clone(state)
    for i = 4, #rule, 3 do
        -- Every read sees the same snapshot. A failed write cancels the tap.
        local dest, op, value = rule[i], rule[i + 1], read(state, rule[i + 2])
        if op == 2 then value = state[dest] + value end
        if op == 3 then value = state[dest] - value end
        if value < 0 or value > 99 then return state end
        result[dest] = value
    end
    return result
end

for _, state in states do
    for _, rule in rules do
        print(table.concat(tap(state, rule), ","))
    end
end
