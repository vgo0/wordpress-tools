# WordPress Tools

Small Python utilities to download WordPress plugins/themes from WordPress.org and extract downloaded zip files.

## Overview
- `wp_downloader.py`: query WordPress.org plugin/theme APIs and download matching ZIP archives into a directory.
- `wp_extract.py`: extract `.zip` files found in a directory into per-archive subfolders.

### wp_downloader.py
Command:

`wp_downloader.py -o OUTPUT -n MIN [-x MAX] [-t] [-j THREADS] [-p PAGESIZE]`

Examples:

- Download plugins with at least 1000 active installs into `./downloads`, 10 threads, pagesize 200:

```bash
python3 wp_downloader.py -o ./downloads -n 1000 -j 10 -p 200
```

- Download themes instead of plugins, filter between 5,000 and 20,000 active installs:

```bash
python3 wp_downloader.py -o ./themes -t -n 5000 -x 20000
```

Notes:

- `-o/--output` is the directory where ZIP files will be saved (must be writable).
- `-n/--min` is the minimum `active_installs` filter.
- `-t/--themes` toggles themes mode (default is plugins).
- The script skips files that already exist in the output directory (no overwrite).

### wp_extract.py
Command:

`wp_extract.py -i INPUT -o OUTPUT`

Examples:

- Extract all `.zip` files found in `./downloads` into `./extracted`:

```bash
python3 wp_extract.py -i ./downloads -o ./extracted
```

Notes:

- `-i/--input` is the directory containing `.zip` files (non-recursive by default).
- `-o/--output` is the directory where each archive will be extracted into a subfolder named after the zip's filename stem.
- Extraction is skipped when the target folder already exists.

## Example workflow (Download -> Extract)

1. Download plugin/theme archives into `./downloads`:

```bash
python3 wp_downloader.py -o ./downloads -n 1000
```

2. Extract the downloaded archives into `./extracted`:

```bash
python3 wp_extract.py -i ./downloads -o ./extracted
```
