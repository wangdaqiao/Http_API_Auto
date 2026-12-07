# -*- coding: utf-8 -*-
'''
@Time    : 2024/4/10 19:03
@Author  : Daqiao Wang
@File    : write_csv.py
'''

import os
import csv
import time
import threading
from contextlib import contextmanager
from loguru import logger

if os.name == 'nt':
    import msvcrt
else:
    import fcntl

_csv_write_lock = threading.Lock()


@contextmanager
def _locked_csv_file(csvfile_path: str, timeout: float = 10.0):
    """
    Open ``csvfile_path`` in append+read mode with a cross-platform
    inter-thread & inter-process lock directly on the CSV file itself
    (no sidecar ``.lock`` file created).
    """
    parent_dir = os.path.dirname(os.path.abspath(csvfile_path))
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)
    with _csv_write_lock:
        with open(csvfile_path, 'a+', encoding='utf-8', newline='') as csvfile:
            if os.name == 'nt':
                csvfile.seek(0)
                deadline = time.monotonic() + timeout
                while True:
                    try:
                        msvcrt.locking(csvfile.fileno(), msvcrt.LK_NBLCK, 1)
                        break
                    except OSError:
                        if time.monotonic() >= deadline:
                            raise TimeoutError(f'Timed out acquiring lock for {csvfile_path}')
                        time.sleep(0.02)
                try:
                    yield csvfile
                    csvfile.flush()
                finally:
                    csvfile.seek(0)
                    msvcrt.locking(csvfile.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(csvfile.fileno(), fcntl.LOCK_EX)
                try:
                    yield csvfile
                    csvfile.flush()
                finally:
                    fcntl.flock(csvfile.fileno(), fcntl.LOCK_UN)


def record_request_csv(csvfile_path=None, csv_row_data: dict = None, csv_headers: list = None):
    """
    Record http request data to csv file safely across threads and processes.
    """
    if not csvfile_path:
        logger.error('csvfile_path is None')
        return
    try:
        with _locked_csv_file(csvfile_path) as csvfile:
            csvfile.seek(0, os.SEEK_END)
            need_header = csvfile.tell() == 0
            writer = csv.DictWriter(csvfile, fieldnames=csv_headers, extrasaction='ignore')
            if need_header:
                writer.writeheader()
            writer.writerow(csv_row_data)
    except Exception as err:
        logger.error(f'Failed to record request csv {csvfile_path}: {err}')


if __name__ == '__main__':
    import json
    csvheaders = ['request_url', 'payload', 'length']

    request_url1 = '/v1/getNewUpdatesList'
    payload_dct1 = {"start": "0", "limit": "10", "offset": False, "selectedId": None}
    payload_str1 = json.dumps(payload_dct1, indent=None, ensure_ascii=False)
    api_content1 = [request_url1, payload_str1, 144]
    res_info_dct1 = dict(zip(csvheaders, api_content1))
    logger.info(res_info_dct1)
    record_request_csv(csvfile_path='demo_write.csv', csv_row_data=res_info_dct1, csv_headers=csvheaders)
    record_request_csv(csvfile_path='demo_write.csv', csv_row_data=res_info_dct1, csv_headers=['request_url', 'payload'])
