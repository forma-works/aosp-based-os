local function read(nodes)
    local facts = {}
    local conflicts = {}

    for i, row in ipairs(nodes) do
        local id, text = row[1], row[2]
        local key, value

        if id == "badge" then
            local digits = text:match("^(%d+) unread$")
            if digits then
                local count = tonumber(digits)
                if count and count - count == 0 then
                    local normalized = digits:gsub("^0+", "")
                    if normalized == "" then
                        normalized = "0"
                    end
                    if ("%.0f"):format(count) == normalized then
                        key, value = "count", count
                    end
                end
            end
        elseif id == "bell" then
            if text == "Muted" then
                key, value = "muted", true
            elseif text == "Sound on" then
                key, value = "muted", false
            end
        elseif id == "byline" then
            key, value = "sender", text:match("^From (.+)$")
        elseif id == "topic" then
            key, value = "topic", text:match("^Topic: (.+)$")
        end

        if key and value ~= nil and conflicts[key] == nil then
            local previous = facts[key]
            if previous ~= nil and previous ~= value then
                facts[key] = nil
                conflicts[key] = true
            else
                facts[key] = value
            end
        end
    end

    return facts
end
