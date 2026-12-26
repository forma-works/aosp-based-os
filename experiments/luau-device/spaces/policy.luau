-- The author in B receives only these declared values. No nodes cross this boundary.
local function marker(space, unread, selected, onlyUnread)
    if space == nil then return "uncertain" end
    if space ~= selected then return "hide" end
    if onlyUnread then
        if unread == nil then return "uncertain" end
        if not unread then return "hide" end
    end
    return "show"
end

local function decide(nodes, allowed, current, supported, selected, onlyUnread)
    if not allowed or not current or #nodes == 0 then return "hide" end
    if not supported then return "uncertain" end
    local space, unread = identify(nodes)
    return marker(space, unread, selected, onlyUnread)
end
