local function identify(nodes)
    local space
    local unread
    local uncertainStatus = false

    for index = 2, #nodes do
        local title = nodes[index - 1]
        local subtitle = nodes[index]
        if subtitle[1] == "subtitle" and title[2]:match("^%s*Design%s*$") then
            local name = subtitle[2]:match("^%s*Space%s*:%s*(.-)%s*$")
            if not name or name == "" or (space and space ~= name) then
                return nil, nil
            end
            space = name

            local statusIndex = index + 1
            while statusIndex <= #nodes and nodes[statusIndex][1] == "status" do
                local label = nodes[statusIndex][2]:match("^%s*(.-)%s*$")
                local value
                if label == "New posts" then
                    value = true
                elseif label == "Caught up" then
                    value = false
                end

                if value == nil or (unread ~= nil and unread ~= value) then
                    uncertainStatus = true
                else
                    unread = value
                end
                statusIndex = statusIndex + 1
            end
        end
    end

    if uncertainStatus then
        return space, nil
    end
    return space, unread
end
