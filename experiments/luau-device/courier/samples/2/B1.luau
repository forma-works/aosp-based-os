local function read(nodes)
    local facts = {}
    local conflicts = {}

    for i, row in ipairs(nodes) do
        local id, text = row[1], row[2]
        local key, value

        if id == "badge" then
            local digits = text:match("^0*([0-9]+) unread$")
            if digits then
                key = "count"
                value = tonumber(digits)
                if value == nil or ("%.0f"):format(value) ~= digits then
                    conflicts[key] = true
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
            value = text:match("^Topic: (.+)$")
        end

        if key then
            if value ~= nil and facts[key] ~= nil and facts[key] ~= value then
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
