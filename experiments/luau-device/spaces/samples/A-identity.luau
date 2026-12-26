local function identify(nodes)
    local title = nodes[1]
    local subtitle = nodes[2]
    if not title or type(title[2]) ~= "string" or not title[2]:match("^[ \t]*Design[ \t]*$") then
        return nil
    end
    if not subtitle or subtitle[1] ~= "subtitle" then
        return nil
    end

    local space
    for index = 2, #nodes do
        local node = nodes[index]
        if node[1] == "subtitle" then
            local label = node[2]
            if type(label) ~= "string" then
                return nil
            end
            local name = label:match("^[ \t]*Space[ \t]*:[ \t]*([^\r\n]-)[ \t]*$")
            if not name or name == "" or (space and space ~= name) then
                return nil
            end
            space = name
        end
    end

    return space
end
