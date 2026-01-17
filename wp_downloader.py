#!/usr/bin/env python3
"""
Generic WordPress plugin/theme downloader.

Defaults to plugins. Use --themes to download themes.

Requirements implemented:
- Uses basename naming for saved files
- Skips existing files
- Requires --output and --min; optional --max
"""
import argparse
import os
import sys
import time
import json
import logging
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
from concurrent.futures import ThreadPoolExecutor, as_completed


API_PLUGINS = 'https://api.wordpress.org/plugins/info/1.2/?action=query_plugins&request[fields][active_installs]=1&request[per_page]={per_page}&request[page]={page}'
API_THEMES = 'https://api.wordpress.org/themes/info/1.2/?action=query_themes&request[fields][active_installs]=1&request[page]={page}'
API_THEME_INFO = 'https://api.wordpress.org/themes/info/1.2/?action=theme_information&slug={slug}'

# logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s')
logger = logging.getLogger(__name__)


def fetch_json(url, timeout=30):
    req = Request(url, headers={'User-Agent': 'wp_downloader/1.0'})
    try:
        with urlopen(req, timeout=timeout) as r:
            data = r.read()
            return json.loads(data.decode('utf-8', errors='replace'))
    except (HTTPError, URLError) as e:
        raise


def download_file(url, dest_path, retries=2, timeout=60):
    # skip if exists
    if os.path.exists(dest_path):
        return 'skipped'

    for attempt in range(0, retries + 1):
        try:
            req = Request(url, headers={'User-Agent': 'wp_downloader/1.0'})
            with urlopen(req, timeout=timeout) as r:
                tmp_path = dest_path + '.part'
                with open(tmp_path, 'wb') as out:
                    while True:
                        chunk = r.read(8192)
                        if not chunk:
                            break
                        out.write(chunk)
                os.replace(tmp_path, dest_path)
            return 'downloaded'
        except (HTTPError, URLError, OSError) as e:
            last_exc = e
            time.sleep(1 + attempt * 2)
            continue
    raise last_exc


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def iter_plugins(min_installs, max_installs, per_page=100):
    page = 1
    while True:
        url = API_PLUGINS.format(per_page=per_page, page=page)
        logger.info('Fetching %s', url)
        data = fetch_json(url)
        for p in data.get('plugins', []):
            ai = p.get('active_installs', 0)
            if ai >= min_installs and (max_installs is None or ai <= max_installs):
                yield p.get('download_link')

        info = data.get('info', {})
        if info.get('pages', 0) <= page:
            break
        page += 1


def iter_themes(min_installs, max_installs, per_page=100):
    page = 1
    while True:
        url = API_THEMES.format(page=page)
        logger.info('Fetching %s', url)
        data = fetch_json(url)
        for t in data.get('themes', []):
            ai = t.get('active_installs', 0)
            if ai >= min_installs and (max_installs is None or ai <= max_installs):
                # need to fetch theme_information to get download_link
                info_url = API_THEME_INFO.format(slug=t.get('slug'))
                try:
                    info = fetch_json(info_url)
                except Exception:
                    logger.warning('Failed to fetch theme info for %s', t.get('slug'))
                    continue
                yield info.get('download_link')

        info = data.get('info', {})
        if info.get('pages', 0) <= page:
            break
        page += 1


def main(argv=None):
    p = argparse.ArgumentParser(description='Download WordPress plugins (default) or themes')
    p.add_argument('--output', '-o', required=True, help='Target output directory')
    p.add_argument('--themes', '-t', action='store_true', help='Download themes instead of plugins')
    p.add_argument('--min', '-n', required=True, type=int, help='Minimum active_installs (integer >=1)')
    p.add_argument('--max', '-x', type=int, help='Optional maximum active_installs (must be >= min)')
    p.add_argument('--threads', '-j', type=int, default=5, help='Number of downloader threads (default 5)')
    p.add_argument('--pagesize', type=int, default=500, help='API page size (1..500)')
    args = p.parse_args(argv)

    if args.min < 1:
        p.error('--min must be >= 1')
    if args.max is not None and args.max < args.min:
        p.error('--max must be >= --min')
    if args.pagesize < 100 or args.pagesize > 500:
        p.error('--pagesize must be between 100 and 500')
    if args.threads < 1:
        p.error('--threads must be >= 1')

    outdir = args.output
    ensure_dir(outdir)

    if args.themes:
        generator = iter_themes(args.min, args.max, per_page=args.pagesize)
    else:
        generator = iter_plugins(args.min, args.max, per_page=args.pagesize)

    tasks = []
    for link in generator:
        if not link:
            continue
        name = os.path.basename(link)
        dest = os.path.join(outdir, name)
        if os.path.exists(dest):
            logger.info('Skipping existing %s', name)
            continue
        tasks.append((link, dest))

    if not tasks:
        logger.info('No items to download (check filters).')
        return 0

    downloaded = 0
    skipped = 0
    failed = 0

    with ThreadPoolExecutor(max_workers=args.threads) as ex:
        future_to_task = {ex.submit(download_file, link, dest): (link, dest) for (link, dest) in tasks}
        for fut in as_completed(future_to_task):
            link, dest = future_to_task[fut]
            try:
                res = fut.result()
                if res == 'downloaded':
                    logger.info('Saved %s', os.path.basename(dest))
                    downloaded += 1
                elif res == 'skipped':
                    skipped += 1
            except Exception as e:
                logger.error('Failed %s -> %s', link, e)
                failed += 1

    logger.info('Downloaded: %d, Skipped: %d, Failed: %d', downloaded, skipped, failed)
    return 0


if __name__ == '__main__':
    sys.exit(main())
