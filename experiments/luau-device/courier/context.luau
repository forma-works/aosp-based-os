-- Courier 5 only. A matching version and view IDs are insufficient.
local details = read
local function read(nodes)
    local current = false
    for _, node in ipairs(nodes) do
        if node[1] == "section" then
            if current or node[2] ~= "Current conversation" then return {} end
            current = true
        end
    end
    if not current then return {} end
    return details(nodes)
end
