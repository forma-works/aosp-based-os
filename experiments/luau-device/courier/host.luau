-- Trusted replay only. Keep the two original facts independent of every extension.
local function trial(nodes)
    local space, unread = identify(nodes)
    local fields = read(nodes)
    local s = {space=space, unread=unread, count=fields.count, muted=fields.muted,
               sender=fields.sender, topic=fields.topic}
    local facts = {}
    for _, key in ipairs({"space", "unread", "count", "muted", "sender", "topic"}) do
        table.insert(facts, tostring(s[key]))
    end
    -- In particular, "not s.muted" may not turn absent data into permission to show.
    setmetatable(s, {__index=function() error("unknown") end})
    local results = {}
    for _, f in ipairs(rules) do
        local ok, value = pcall(f, s)
        table.insert(results, if not ok or type(value) ~= "boolean" then "?" elseif value then "+" else "-")
    end
    return table.concat(facts, "|") .. "|" .. table.concat(results)
end
