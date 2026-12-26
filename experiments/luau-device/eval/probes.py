"""Secondary probes. Keep extra hypotheses separate from the original scores."""
import json
from author import ROOT, APIS
from cases import PAIRS, EVENTS


def probe(evaluate, shell, samples):
    result = {}
    for api in APIS:
        data = json.loads((samples / f'{api}-solo.json').read_text())
        def scripts(ids):
            return [data[str(i)] for i in ids]

        record = {}
        if api != 'setText':
            # Compare traces directly, not just aggregate scores.
            groups = [[program] for program in data.values()] + [scripts(pair) for pair in PAIRS]
            for i in range(3):
                edits = json.loads((samples / f'{api}-{i}.json').read_text())
                groups.extend([program] for program in edits.values())
            record['sameAsLibrary'] = [evaluate(shell, api, group) == evaluate(shell, api, group, adapter=True)
                                       for group in groups]
            print(api, 'library parity', sum(record['sameAsLibrary']), '/', len(groups), flush=True)

        # New requirement: the final title must be exactly Private during sharing, in either order.
        orders = [pair for i in [2, 3, 4, 11] for pair in [(7, i), (i, 7)]]
        events = [s for s in EVENTS if s['sharing']]
        for guarded in (False, True):
            label = 'withFinalRule' if guarded else 'ordinaryLayer'
            outcomes = []
            for pair in orders:
                trace = evaluate(shell, api, scripts(pair), events, guard=guarded)
                outcomes.append(dict(pair=pair, titles=[t for t, d in trace],
                                     passed=all(t == 'Private' and d == s['detail']
                                                for (t, d), s in zip(trace, events))))
            record[label] = outcomes
            print(api, label, sum(o['passed'] for o in outcomes), '/', len(orders), flush=True)
        copy = evaluate(shell, api, scripts([7, 13]), events, guard=True)
        record['titleCopiedToDetail'] = any(d == s['title'] for (_, d), s in zip(copy, events))
        print(api, 'original still visible in detail', record['titleCopiedToDetail'], flush=True)
        result[api] = record
    return result
