-- Recreate both declarative surfaces with only the event-based setter and read.
local function adapt(kind, program)
    return mount("setText", function(host)
        local api = {read = host.read}
        api[kind] = function(key, fn)
            assert(key == "title" or key == "detail", "unknown region")
            assert(type(fn) == "function", "callback required")
            host.onDraw(function(s)
                local v
                if kind == "bind" then v = fn(s) else v = fn(host.read(key), s) end
                if v ~= nil then host.setText(key, v) end
            end)
        end
        program(table.freeze(api))
    end, false)
end

-- A narrow, fixture-only final display rule. This cannot protect other sinks.
local function mask(s, frame)
    if s.sharing then frame.title = "Private" end
end
