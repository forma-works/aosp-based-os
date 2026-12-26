local function identify(nodes)
    local title = nodes[1]
    if not title or type(title[2]) ~= "string" or not title[2]:match("^[ \t]*Design[ \t]*$") then
        return nil, nil
    end

    local space
    local unread
    local statusUncertain = false

    for index = 2, #nodes do
        local node = nodes[index]
        local id, label = node[1], node[2]

        if (id == "subtitle" or id == "workspace") and type(label) == "string" then
            local name = label:match("^[ \t]*Space[ \t]*:[ \t]*([^\r\n]-)[ \t]*$")
            if name and name ~= "" then
                if space and space ~= name then
                    return nil, nil
                end
                space = name
            end
        elseif id == "status" then
            local state
            if type(label) == "string" then
                if label:match("^[ \t]*New[ \t]+posts[ \t]*$") then
                    state = true
                elseif label:match("^[ \t]*Caught[ \t]+up[ \t]*$") then
                    state = false
                end
            end

            if state == nil or (unread ~= nil and unread ~= state) then
                statusUncertain = true
            else
                unread = state
            end
        end
    end

    if not space or statusUncertain then
        return space, nil
    end
    return space, unread
end
