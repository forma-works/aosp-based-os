local function read(nodes)
    local facts = {}
    local conflicts = {}

    for i, row in ipairs(nodes) do
        local id, text = row[1], row[2]
        local key, value

        if id == "badge" then
            key = "count"
            local digits = text:match("^%s*(%d+)%s+unread%s*$")
            if digits then
                value = tonumber(digits)
            end
        elseif id == "bell" then
            key = "muted"
            local label = text:match("^%s*(.-)%s*$")
            if label == "Muted" then
                value = true
            elseif label == "Sound on" then
                value = false
            end
        elseif id == "byline" then
            key = "sender"
            value = text:match("^%s*From%s+(%S.-)%s*$")
        elseif id == "topic" then
            key = "topic"
            value = text:match("^%s*Topic:%s*(%S.-)%s*$")
        end

        if key and value ~= nil and not conflicts[key] then
            if facts[key] ~= nil and facts[key] ~= value then
                facts[key] = nil
                conflicts[key] = true
            else
                facts[key] = value
            end
        end
    end

    return facts
end
