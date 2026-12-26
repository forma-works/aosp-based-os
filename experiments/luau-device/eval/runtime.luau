-- Test-only, synchronous rendering over host-supplied state. One install per layer.
local function mount(kind, program, baseOnly)
    local handlers, pending = {}, {}
    local frame = pending
    local function key(k)
        assert(k == "title" or k == "detail", "unknown region")
        return k
    end
    local function write(k, v)
        assert(type(v) == "string" and #v >= 1 and #v <= 80 and not v:find("[^ -~]"), "bad text")
        frame[key(k)] = v
    end
    local function register(fn)
        assert(type(fn) == "function" and frame == pending, "register at setup")
        table.insert(handlers, fn)
    end
    local ui = {}
    local state
    function ui.read(k)
        assert(state, "read during draw")
        return (baseOnly and state or frame)[key(k)]
    end
    if kind == "setText" then
        ui.onDraw = register
        ui.setText = write
    elseif kind == "bind" or kind == "transform" then
        ui[kind] = function(k, fn)
            key(k)
            assert(type(fn) == "function", "callback required")
            register(function(s)
                local v
                if kind == "bind" then v = fn(s) else v = fn(frame[k], s) end
                if v ~= nil then write(k, v) end
            end)
        end
    else
        error("unknown API")
    end
    program(table.freeze(ui))
    return function(s, target)
        frame, state = target, s
        for k, v in pending do write(k, v) end
        table.clear(pending)
        for _, fn in handlers do fn(s) end
        state = nil
    end
end

local function replay(layers, states)
    local result = {}
    for _, s in states do
        table.freeze(s)
        local out = {title=s.title, detail=s.detail}
        if s.allow then
            for i, draw in layers do
                if i ~= s.remove then draw(s, out) end
            end
        end
        table.insert(result, out.title)
        table.insert(result, out.detail)
    end
    return table.concat(result, string.char(10))
end
