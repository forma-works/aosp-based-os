local function identify(nodes)
    local space
    local hasDesign = false
    local hasWorkspace = false
    local needsWorkspace = false
    local readingStatus = false
    local unread
    local uncertainStatus = false

    for index = 1, #nodes do
        local node = nodes[index]
        local id = node[1]
        local label = node[2]
        local name

        if id == "workspace" then
            name = label:match("^%s*Space%s*:%s*(.-)%s*$")
            if not name or name == "" then
                return nil, nil
            end
            hasWorkspace = true
            readingStatus = false
        elseif id == "subtitle" and index > 1
            and nodes[index - 1][2]:match("^%s*Design%s*$") then
            name = label:match("^%s*Space%s*:%s*(.-)%s*$")
            if name == "" then
                return nil, nil
            end
            if not name then
                local topic = label:match("^%s*Topic%s*:%s*(.-)%s*$")
                if not topic or topic == "" then
                    return nil, nil
                end
                needsWorkspace = true
            end
            hasDesign = true
            readingStatus = true
        elseif id == "status" and readingStatus then
            local status = label:match("^%s*(.-)%s*$")
            local value
            if status == "New posts" then
                value = true
            elseif status == "Caught up" then
                value = false
            end

            if value == nil or (unread ~= nil and unread ~= value) then
                uncertainStatus = true
            else
                unread = value
            end
        else
            readingStatus = false
        end

        if name then
            if space and space ~= name then
                return nil, nil
            end
            space = name
        end
    end

    if not hasDesign or (needsWorkspace and not hasWorkspace) then
        return nil, nil
    end
    if uncertainStatus then
        return space, nil
    end
    return space, unread
end
