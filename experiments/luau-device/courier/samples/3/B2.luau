local function read(nodes)
    local facts = {}
    local conflicts = {}

    for i, row in ipairs(nodes) do
        local id, text = row[1], row[2]
        local key, value, digits

        if id == "badge" then
            key = "count"
            digits = text:match("^([0-9]+) unread$")
        elseif id == "total" then
            key = "count"
            digits = text:match("^Unread: ([0-9]+)$")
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
        elseif id == "author" and text ~= "" then
            key = "sender"
            value = text
        elseif id == "topic" then
            key = "topic"
            value = text:match("^Topic: (.*)$")
        elseif id == "subject" then
            key = "topic"
            value = text:match("^About (.*)$")
        end

        if digits then
            local canonical = digits:gsub("^0+", "")
            if canonical == "" then
                canonical = "0"
            end
            local number = tonumber(canonical)
            if number and ("%.0f"):format(number) == canonical then
                value = number
            end
        end

        if value ~= nil and not conflicts[key] then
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
