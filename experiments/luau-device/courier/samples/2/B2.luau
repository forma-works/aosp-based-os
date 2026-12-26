local function read(nodes)
    local facts = {}
    local conflicts = {}

    for i, row in ipairs(nodes) do
        local id, text = row[1], row[2]
        local key, value, digits

        if id == "badge" then
            digits = text:match("^0*([0-9]+) unread$")
        elseif id == "total" then
            digits = text:match("^Unread: 0*([0-9]+)$")
        elseif id == "bell" or id == "alerts" then
            key = "muted"
            if (id == "bell" and text == "Muted") or (id == "alerts" and text == "Silent") then
                value = true
            elseif (id == "bell" and text == "Sound on") or (id == "alerts" and text == "Audible") then
                value = false
            end
        elseif id == "byline" then
            key = "sender"
            value = text:match("^From (.+)$")
        elseif id == "author" then
            key = "sender"
            value = text:match("^(.+)$")
        elseif id == "topic" then
            key = "topic"
            value = text:match("^Topic: (.+)$")
        elseif id == "subject" then
            key = "topic"
            value = text:match("^About (.+)$")
        end

        if digits then
            key = "count"
            value = tonumber(digits)
            if value == nil or ("%.0f"):format(value) ~= digits then
                conflicts[key] = true
            end
        end

        if key then
            local previous = facts[key]
            if value ~= nil and previous ~= nil and value ~= previous then
                conflicts[key] = true
            end
            if conflicts[key] then
                facts[key] = nil
            elseif value ~= nil then
                facts[key] = value
            end
        end
    end

    return facts
end
