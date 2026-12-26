local function read(nodes)
    local facts = {}
    local conflicts = {}

    for i, row in ipairs(nodes) do
        local id, text = row[1], row[2]
        local key, value

        if id == "badge" or id == "total" then
            local digits
            if id == "badge" then
                digits = text:match("^0*(%d+) unread$")
            else
                digits = text:match("^Unread: 0*(%d+)$")
            end
            if digits then
                local count = tonumber(digits)
                if count and ("%.0f"):format(count) == digits then
                    key, value = "count", count
                end
            end
        elseif id == "bell" then
            if text == "Muted" or text == "Sound on" then
                key, value = "muted", text == "Muted"
            end
        elseif id == "alerts" then
            if text == "Silent" or text == "Audible" then
                key, value = "muted", text == "Silent"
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

        if key and value ~= nil and not conflicts[key] then
            if facts[key] == nil or facts[key] == value then
                facts[key] = value
            else
                facts[key] = nil
                conflicts[key] = true
            end
        end
    end

    return facts
end
