local function identify(nodes)
    local space
    for index = 2, #nodes do
        local title = nodes[index - 1]
        local subtitle = nodes[index]
        if subtitle[1] == "subtitle" and title[2]:match("^%s*Design%s*$") then
            local name = subtitle[2]:match("^%s*Space%s*:%s*(.-)%s*$")
            if not name or name == "" or (space and space ~= name) then
                return nil
            end
            space = name
        end
    end
    return space
end
