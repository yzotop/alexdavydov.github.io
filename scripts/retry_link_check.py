#!/usr/bin/env python3
"""Repeat transient external link failures from the pinned Lychee JSON report."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import re
import subprocess
import tomllib
from pathlib import Path
from time import sleep
from urllib.parse import urlsplit


RETRYABLE_CODES = {408, 429, 500, 502, 503, 504}
RETRY_DELAYS = (3, 8)
ROOT = Path(__file__).resolve().parent.parent


def read_report(path, exit_code, expected_total=None):
    if exit_code not in (0, 2):
        raise ValueError(f'Lychee did not complete its link check (exit {exit_code})')
    report = json.loads(path.read_text())
    if report['total'] <= 0:
        raise ValueError('Lychee did not check any links')

    failures = []
    for section, count in [('error_map', 'errors'), ('timeout_map', 'timeouts')]:
        entries = [
            (source, link['url'], link['status'], section == 'timeout_map')
            for source, links in report[section].items()
            for link in links
        ]
        if len(entries) != report[count]:
            raise ValueError(f'Incomplete Lychee report for {count}')
        failures.extend(entries)
    if bool(failures) != (exit_code == 2):
        raise ValueError('Lychee exit code and report disagree')
    if report['successful'] + len(failures) + report.get('excludes', 0) != report['total']:
        raise ValueError('Incomplete Lychee report totals')
    if expected_total is not None and (
        report['total'] != expected_total or report['successful'] + len(failures) != expected_total
    ):
        raise ValueError('Lychee did not recheck every requested URL')
    return failures


def retryable(url, status, timed_out):
    if urlsplit(url).scheme not in {'http', 'https'}:
        return False
    return (
        timed_out
        or status.get('code') in RETRYABLE_CODES
        or status['text'].startswith(('Connection failed.', 'Network error:'))
    )


def recheck(urls):
    # Retry the exact failed URLs with HTTP/1.1: some otherwise live servers
    # reject Lychee's HTTP/2 client. TLS and the existing accepted codes stay
    # mandatory. A transport failure is never turned into a successful status.
    config = tomllib.loads((ROOT / 'lychee.toml').read_text())
    accepted = {int(code) for code in config['accept']}
    timeout = config.get('timeout', 20)
    hosts = {}
    for url in sorted(urls):
        if urlsplit(url).scheme not in {'http', 'https'}:
            raise ValueError(f'Cannot retry non-HTTP URL: {url}')
        hosts.setdefault(urlsplit(url).netloc, []).append(url)

    def check_host(group):
        failures = []
        host = config.get('hosts', {}).get(urlsplit(group[0]).hostname, {})
        interval = host.get('request_interval', '1s')
        duration = re.fullmatch(r'(\d+(?:\.\d+)?)(ms|s)', interval)
        if not duration:
            raise ValueError(f'Unsupported host request interval: {interval}')
        pause = max(1, float(duration[1]) / (1000 if duration[2] == 'ms' else 1))
        for index, url in enumerate(group):
            if index:
                sleep(pause)
            try:
                run = subprocess.run(
                    ['curl', '--http1.1', '--silent', '--show-error', '--location',
                     '--proto', '=http,https', '--proto-redir', '=http,https',
                     '--max-redirs', str(config.get('max_redirects', 10)),
                     '--max-time', str(timeout),
                     '--output', '/dev/null', '--write-out', '%{http_code}', '--url', url],
                    capture_output=True, text=True, timeout=timeout + 5, check=False,
                )
            except subprocess.TimeoutExpired:
                failures.append(('HTTP/1.1 retry', url, {'text': 'Timeout'}, True))
                continue
            code = int(run.stdout) if run.stdout.strip().isdigit() else 0
            if run.returncode:
                status = {'text': f'Network error: curl exit {run.returncode}: {run.stderr.strip()}'}
                failures.append(('HTTP/1.1 retry', url, status, run.returncode == 28))
                print(f'{url} — {status["text"]}', flush=True)
            else:
                print(f'{url} — HTTP/1.1 {code}', flush=True)
                if code not in accepted:
                    failures.append(('HTTP/1.1 retry', url, {'code': code, 'text': f'HTTP {code}'}, False))
        return failures

    # Only one request at a time per host, with a pause between its URLs.
    with ThreadPoolExecutor(max_workers=4) as pool:
        return [failure for group in pool.map(check_host, hosts.values()) for failure in group]


def verify(report_path, exit_code):
    pending = {}
    blocked = False
    failures = read_report(report_path, exit_code)
    transient = {url for _, url, status, timed_out in failures if retryable(url, status, timed_out)}
    for source, url, status, timed_out in failures:
        # Lychee reports a repeated failed URL as "Error (cached)" without its
        # original cause. Retry it only when that same URL has a known transient
        # failure in this report; cached 404s and unknown causes still fail.
        cached_transient = status['text'] == 'Error (cached)' and url in transient
        if retryable(url, status, timed_out) or cached_transient:
            pending.setdefault(url, set()).add(source)
        else:
            print(f'{source}: {url} — {status["text"]}', flush=True)
            blocked = True
    if blocked:
        return 1

    for delay in RETRY_DELAYS:
        if not pending:
            break
        print(f'Rechecking {len(pending)} external URL(s) after {delay}s', flush=True)
        sleep(delay)
        unresolved = {}
        for _, url, status, timed_out in recheck(pending):
            sources = pending[url]
            print(f'{", ".join(sorted(sources))}: {url} — {status["text"]}', flush=True)
            if retryable(url, status, timed_out):
                unresolved[url] = sources
            else:
                blocked = True
        pending = unresolved
    if blocked or pending:
        return 1
    print('Link check passed', flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    parser.add_argument('exit_code', type=int)
    args = parser.parse_args()
    return verify(args.report, args.exit_code)


if __name__ == '__main__':
    raise SystemExit(main())
