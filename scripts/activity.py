"""Generate a 28-day contribution strip from the public GitHub calendar."""
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
import os
import re
import urllib.request


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.counts = {}
        self.current = None

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if 'data-date' in data and 'data-level' in data:
            self.days[date.fromisoformat(data['data-date'])] = data['id']
        if tag == 'tool-tip':
            self.current = data.get('for')

    def handle_data(self, data):
        if self.current:
            match = re.match(r'(No|[\d,]+) contributions? on ', data.strip())
            if match:
                value = match[1].replace(',', '')
                self.counts[self.current] = 0 if value == 'No' else int(value)

    def handle_endtag(self, tag):
        if tag == 'tool-tip':
            self.current = None

    def recent(self):
        end = max(self.days)
        return [self.counts[self.days[end - timedelta(days=i)]] for i in range(27, -1, -1)]


def render(values):
    peak = max(max(values), 1)
    total = sum(values)
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="86" viewBox="0 0 760 86">',
        f'<title>GitHub · 28 gün / days · {total} katkı / contributions</title>',
        '<defs><linearGradient id="violet" x2="0" y2="1">'
        '<stop stop-color="#79f9e4"/><stop offset=".6" stop-color="#a99aff"/>'
        '<stop offset="1" stop-color="#8854fc"/></linearGradient></defs>',
        '<rect width="760" height="86" rx="16" fill="#101019"/>',
        '<g font-family="Arial, sans-serif" text-anchor="middle" fill="#f5f4ff">',
        f'<text x="58" y="43" font-weight="700" font-size="{32 if total < 1000 else 23}">{total}</text>',
        '<text x="58" y="63" font-size="11" letter-spacing="1.6" fill="#bdb3ea">GITHUB</text></g>',
        '<path stroke="#353047" d="M114 17v52"/>',
    ]
    for i, count in enumerate(values):
        x = 138 + 21 * i + (i // 7) * 7
        h = 5 if not count else 9 + round(41 * count / peak)
        color = 'url(#violet)' if count else '#39354e'
        parts.append(f'<rect x="{x}" y="{67-h}" width="14" height="{h}" rx="3" fill="{color}"/>')
    return '\n'.join(parts) + '\n</svg>\n'


if __name__ == '__main__':
    owner = os.environ['GITHUB_REPOSITORY_OWNER']
    if not re.fullmatch('[A-Za-z0-9-]+', owner):
        raise ValueError('Invalid GitHub handle')
    request = urllib.request.Request(f'https://github.com/users/{owner}/contributions',
                                     headers={'Accept-Language': 'en-US'})
    calendar = Calendar()
    with urllib.request.urlopen(request, timeout=30) as response:
        calendar.feed(response.read().decode())
    # A missing date or tooltip must fail before replacing the last valid SVG.
    values = calendar.recent()
    Path('assets/activity.svg').write_bytes(render(values).encode())
