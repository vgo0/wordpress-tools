#!/usr/bin/env python3
"""
Extract WordPress plugin/theme zip files.

Usage: wp_extract.py --input <input_dir> --output <output_dir>

Behavior:
- Scans input directory for .zip files (non-recursive)
- For each zip file, extracts into a subdirectory under output with the zip's stem
- Skips extraction when the target folder already exists
"""
import argparse
import zipfile
from pathlib import Path
import os
import sys
import logging


def extract_zips(input_dir, output_dir):
    inp = Path(input_dir)
    out = Path(output_dir)
    if not inp.exists() or not inp.is_dir():
        raise SystemExit(f'Input directory does not exist: {input_dir}')
    out.mkdir(parents=True, exist_ok=True)

    for f in inp.glob('*.zip'):
        target = out / f.stem
        if target.exists():
            logger.info('Skipping existing %s', target)
            continue
        try:
            with zipfile.ZipFile(f, 'r') as archive:
                archive.extractall(path=str(target))
                logger.info('Extracted %s -> %s', f.name, target)
        except zipfile.BadZipFile:
            logger.warning('Bad zip file %s', f)
        except Exception as e:
            logger.warning('Failed to extract %s -> %s', f, e)


def main(argv=None):
    p = argparse.ArgumentParser(description='Extract zip files to output directory')
    p.add_argument('--input', '-i', required=True, help='Input directory containing zip files')
    p.add_argument('--output', '-o', required=True, help='Output directory to extract into')
    args = p.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s')
    global logger
    logger = logging.getLogger(__name__)

    extract_zips(args.input, args.output)


if __name__ == '__main__':
    sys.exit(main())
