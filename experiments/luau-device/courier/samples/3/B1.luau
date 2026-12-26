local function read(nodes)
    local facts = {}
    local conflicts = {}

    for i, row in ipairs(nodes) do
        local id, text = row[1], row[2]
        local key, value

        if id == "badge" then
            key = "count"
            local digits = text:match("^([0-9]+) unread$")
            if digits then
                local canonical = digits:gsub("^0+", "")
                if canonical == "" then
                    canonical = "0"
                end
                local number = tonumber(canonical)
                if number and string.format("%.0f", number) == canonical then
                    value = number
                end
            end
        elseif id == "bell" then
            key = "muted"
            if text == "Muted" then
                value = true
            elseif text == "Sound on" then
                value = false
            end
        elseif id == "byline" then
            key = "sender"
            value = text:match("^From (.+)$")
        elseif id == "topic" then
            key = "topic"
            value = text:match("^Topic: (.*)$")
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
