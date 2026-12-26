local function read(nodes)
    local facts = {}
    local conflicts = {}
    local hasNewPosts = false

    for i, row in ipairs(nodes) do
        local id, text = row[1], row[2]
        local key, value

        if id == "badge" or id == "total" then
            local pattern = id == "badge" and "^0*(%d+) unread$" or "^Unread: 0*(%d+)$"
            local digits = text:match(pattern)
            if digits then
                local count = tonumber(digits)
                if count and ("%.0f"):format(count) == digits then
                    key, value = "count", count
                end
            end
        elseif id == "status" then
            if text == "Caught up" then
                key, value = "count", 0
            elseif text == "New posts" then
                hasNewPosts = true
            end
        elseif id == "bell" then
            if text == "Muted" then
                key, value = "muted", true
            elseif text == "Sound on" then
                key, value = "muted", false
            end
        elseif id == "alerts" then
            if text == "Silent" then
                key, value = "muted", true
            elseif text == "Audible" then
                key, value = "muted", false
            end
        elseif id == "byline" then
            key, value = "sender", text:match("^From (%S.-)%s*$")
        elseif id == "author" then
            key, value = "sender", text:match("^%s*(%S.-)%s*$")
        elseif id == "topic" then
            key, value = "topic", text:match("^Topic: (%S.-)%s*$")
        elseif id == "subject" then
            key, value = "topic", text:match("^About (%S.-)%s*$")
        end

        if value ~= nil and not conflicts[key] then
            if facts[key] ~= nil and facts[key] ~= value then
                facts[key] = nil
                conflicts[key] = true
            else
                facts[key] = value
            end
        end
    end

    if hasNewPosts and facts.count == 0 then
        facts.count = nil
    end
    return facts
end
