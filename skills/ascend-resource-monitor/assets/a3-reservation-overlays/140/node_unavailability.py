"""Recurring node loan windows, evaluated in the configured local timezone."""
from datetime import date, datetime, time, timedelta
import re
from zoneinfo import ZoneInfo


class NodeUnavailability:
    def __init__(self, nodes, rules=None, timezone='UTC'):
        self.timezone = ZoneInfo(str(timezone))
        self.rules = []
        if rules is None:
            rules = []
        if not isinstance(rules, list):
            raise ValueError('node_unavailability must be a list')
        for rule in rules:
            if not isinstance(rule, dict) or rule.get('node') not in nodes:
                raise ValueError('invalid unavailable node')
            for key in ('start', 'end'):
                if not isinstance(rule.get(key), str) or not re.fullmatch(r'[0-2][0-9]:[0-5][0-9]', rule[key]):
                    raise ValueError('unavailability times must be HH:MM')
            start, end = time.fromisoformat(rule['start']), (None if rule['end']=='24:00' and rule.get('continuous') is True else time.fromisoformat(rule['end']))
            first = date.fromisoformat(rule['from_date'])
            last = date.fromisoformat(rule['through_date']) if rule.get('through_date') else date.max
            continuous = rule.get('continuous', False)
            if type(continuous) is not bool or (continuous and (last == date.max or end is not None)):
                raise ValueError('continuous loans require a through_date and exclusive end 24:00')
            if (end is not None and start >= end) or first > last:
                raise ValueError('invalid unavailability range')
            reason = rule.get('reason', '机器借用')
            if not isinstance(reason, str) or len(reason) > 120:
                raise ValueError('invalid unavailability reason')
            self.rules.append(dict(node=rule['node'], start=start, end=end,
                                   first=first, last=last, continuous=continuous, reason=reason))

    def intervals(self, begin, end):
        result = []
        if end <= begin:
            return result
        first = datetime.fromtimestamp(begin, self.timezone).date()
        last = datetime.fromtimestamp(end, self.timezone).date()
        for rule in self.rules:
            if rule['continuous']:
                start = datetime.combine(rule['first'], rule['start'], self.timezone).timestamp()
                finish = datetime.combine(rule['last'] + timedelta(days=1), time.min, self.timezone).timestamp()
                if start < end and begin < finish:
                    result.append(dict(node=rule['node'], start=start, end=finish, reason=rule['reason']))
                continue
            day, final = max(first, rule['first']), min(last, rule['last'])
            while day <= final:
                start = datetime.combine(day, rule['start'], self.timezone).timestamp()
                finish = datetime.combine(day if rule['end'] else day + timedelta(days=1), rule['end'] or time.min, self.timezone).timestamp()
                if start < end and begin < finish:
                    result.append(dict(node=rule['node'], start=start, end=finish, reason=rule['reason']))
                day += timedelta(days=1)
        return sorted(result, key=lambda item: (item['start'], item['node']))

    def active(self, node, now):
        return any(item['node'] == node for item in self.intervals(now, now + 0.001))

    def cutoff(self, nodes, begin, end):
        return min([end] + [max(begin, item['start']) for item in self.intervals(begin, end)
                            if item['node'] in nodes])

    def public(self, now):
        today = datetime.fromtimestamp(now, self.timezone).date()
        return [dict(node=r['node'], start=r['start'].strftime('%H:%M'), end=r['end'].strftime('%H:%M') if r['end'] else '24:00', continuous=r['continuous'],
                     from_date=r['first'].isoformat(), through_date=None if r['last'] == date.max else r['last'].isoformat(),
                     reason=r['reason'], active=self.active(r['node'], now), timezone=str(self.timezone))
                for r in self.rules if r['last'] >= today]
