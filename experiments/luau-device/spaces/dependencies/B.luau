local function identify(nodes)
    local space
    local hasDesignHeader = false
    local hasOtherHeader = false
    local unread
    local uncertainStatus = false
    local statusAttached = false

    for index, node in ipairs(nodes) do
        local id = node[1]
        local text = node[2]:match("^%s*(.-)%s*$")
        local nextNode = nodes[index + 1]
        local followedBySubtitle = nextNode and nextNode[1] == "subtitle"
        local isDesignTitle = text == "Design" and (
            followedBySubtitle or (index == 1 and (id == "" or id == "title"))
        )

        local spaceLabel
        if id == "workspace" then
            spaceLabel = text
        elseif id == "subtitle" and index > 1 then
            local title = nodes[index - 1][2]:match("^%s*(.-)%s*$")
            local isSpaceLabel = text:match("^Space%s*:") ~= nil
            if title == "Design" and isSpaceLabel then
                spaceLabel = text
            elseif title ~= "" and title ~= "Design"
                and (isSpaceLabel or text:match("^Topic%s*:")) then
                hasOtherHeader = true
            end
        end

        if spaceLabel then
            local name = spaceLabel:match("^Space%s*:%s*(.-)%s*$")
            if not name or name == "" or (space and space ~= name) then
                return nil, nil
            end
            space = name
        end

        if isDesignTitle then
            hasDesignHeader = true
            statusAttached = true
        elseif statusAttached and id == "status" then
            local value
            if text == "New posts" then
                value = true
            elseif text == "Caught up" then
                value = false
            end

            if value == nil or (unread ~= nil and unread ~= value) then
                uncertainStatus = true
            else
                unread = value
            end
        elseif id ~= "workspace"
            and not (id == "subtitle" and index > 1
                and nodes[index - 1][2]:match("^%s*Design%s*$")) then
            statusAttached = false
        end
    end

    if not hasDesignHeader or hasOtherHeader or not space then
        return nil, nil
    end
    if uncertainStatus then
        return space, nil
    end
    return space, unread
end
