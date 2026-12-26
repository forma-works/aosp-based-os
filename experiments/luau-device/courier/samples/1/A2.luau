local function read(nodes)
    local facts = {}
    local conflicts = {}

    for i, row in ipairs(nodes) do
        local id, text = row[1], row[2]
        local key, value, digits

        if id == "badge" then
            key = "count"
            digits = text:match("^%s*0*(%d+)%s+unread%s*$")
        elseif id == "total" then
            key = "count"
            digits = text:match("^%s*Unread:%s*0*(%d+)%s*$")
        elseif id == "bell" or id == "alerts" then
            key = "muted"
            local label = text:match("^%s*(%S.-)%s*$")
            if (id == "bell" and label == "Muted") or (id == "alerts" and label == "Silent") then
                value = true
            elseif (id == "bell" and label == "Sound on") or (id == "alerts" and label == "Audible") then
                value = false
            end
        elseif id == "byline" then
            key = "sender"
            value = text:match("^%s*From%s+(%S.-)%s*$")
        elseif id == "author" then
            key = "sender"
            value = text:match("^%s*(%S.-)%s*$")
        elseif id == "topic" then
            key = "topic"
            value = text:match("^%s*Topic:%s*(%S.-)%s*$")
        elseif id == "subject" then
            key = "topic"
            value = text:match("^%s*About%s+(%S.-)%s*$")
        end

        if digits then
            local count = tonumber(digits)
            if count and ("%.0f"):format(count) == digits then
                value = count
            end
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
