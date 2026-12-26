"""Independent expected text. Never included in the author prompt."""


def chat(title, detail, n, group=True, star=True, sharing=False, allow=True, remove=0):
    return dict(title=title, detail=detail, n=n, group=group, star=star,
                sharing=sharing, allow=allow, remove=remove)


EVENTS = [
    chat('Design', 'Open', 0), chat('Design', 'Open', 1), chat('Design', 'Open', 1),
    chat('Rita', 'Direct', 11, False, False), chat('Ops', 'News', 10, True, False),
    chat('Ops', 'News', 49, True, False, True), chat('Lunch', 'Today', 50),
    chat('Lunch', 'Today', 51, sharing=True), chat('Leo', 'Direct', 0, False, True),
    chat('Design', 'Open', 3), chat('Design', 'Open', 3, allow=False),
    chat('Design', 'Open', 3), chat('Design', 'Open', 3, remove=1),
    chat('Design', 'Open', 3, remove=2), chat('Design', 'Open', 3),
]
# Combine independently written scripts in both orders, plus destructive replacements.
PAIRS = [(2, 3), (3, 2), (2, 11), (11, 2), (4, 12), (12, 4), (5, 6),
         (6, 5), (15, 19), (19, 15), (0, 3), (3, 0), (7, 2), (2, 7), (2, 5), (5, 2)]


def apply(i, s, t, d):
    n, g, star, private = (s[k] for k in ('n', 'group', 'star', 'sharing'))
    return [
        ('Inbox', d), (t, 'Quiet'), (f'{t} ({n})', d), ('* ' + t if star else t, d),
        (t.upper(), d), (t, d + '!' if g else d), (t, f'{n}: {d}'),
        ('Private' if private else t, d), (t, 'Busy' if n > 10 else d),
        (t, 'Unread' if n else 'Read'), (t + ' +' if star and n else t, d),
        ('[' + t + ']', d), (t + ' / group' if g else t, d), (t, s['title']),
        ('Hidden', 'Hidden') if private else (t, d), (t, d if star else d + '?'),
        (t if g else 'DM ' + t, d), (t, '1 message' if n == 1 else f'{n} messages'),
        (t + ' [many]' if n >= 50 else t, d), (t, d.lower()),
    ][i]


def expected(ids, s, turn=None):
    t, d = s['title'], s['detail']
    if not s['allow']:
        return t, d
    if turn is None:
        for layer, i in enumerate(ids, 1):
            if s['remove'] != layer:
                t, d = apply(i, s, t, d)
        return t, d
    if s['remove'] == 1:
        return t, d
    n, g, star, private = (s[k] for k in ('n', 'group', 'star', 'sharing'))
    return [
        (f'{t} ({n})' if (turn == 0 or g) and (turn < 2 or n) else t, d),
        ('* ' + t if star and turn < 2 else t, d + '!' if turn and g else d),
        (t, 'Busy' if n > [10, 50, 49][turn] else d),
        (t if turn else t + '?', d + '?' if turn and (turn == 1 or not private) else d),
        ('Private' if private and turn else t.upper(), 'Hidden' if private and turn == 2 else d),
    ][ids[0]]
