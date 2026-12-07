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
def _file_lock(lock_path: str, timeout: float = 10.0):
    """Cross-platform inter-process & inter-thread file lock."""
    parent_dir = os.path.dirname(os.path.abspath(lock_path))
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)
    with _csv_write_lock:
        with open(lock_path, 'a+b') as lock_file:
            if os.name == 'nt':
                lock_file.seek(0)
                deadline = time.monotonic() + timeout
                while True:
                    try:
                        msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
                        break
                    except OSError:
                        if time.monotonic() >= deadline:
                            raise TimeoutError(f'Timed out acquiring lock for {lock_path}')
                        time.sleep(0.02)
                try:
                    yield
                finally:
                    lock_file.seek(0)
                    msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
                try:
                    yield
                finally:
                    fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def record_request_csv(csvfile_path=None, csv_row_data: dict = None, csv_headers: list = None):
    """
    Record http request data to csv file safely across threads and processes.
    """
    if not csvfile_path:
        logger.error('csvfile_path is None')
        return
    lock_path = f'{csvfile_path}.lock'
    try:
        with _file_lock(lock_path):
            need_header = (not os.path.exists(csvfile_path)) or os.path.getsize(csvfile_path) == 0
            with open(csvfile_path, "a", encoding='utf-8', newline='') as csvfile:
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
