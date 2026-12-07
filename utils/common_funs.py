#!/usr/bin/env python3
# -*- coding: UTF-8 -*-
'''
@Project ：Http_API_Automation_PY3
@File    ：common_funs.py
@Author  ：Daqiao Wang
@Date    ：2021/4/20
'''

import os
import sys
from datetime import datetime
import socket
import pandas as pd
from loguru import logger
cur_dir = os.path.dirname(__file__)
project_root_dir = os.path.dirname(cur_dir)
sys.path.append(project_root_dir)
from config import base_config

_registered_logfile_handlers: dict[str, int] = {}


def add_file_logger(logfile: str, level: str = 'INFO', enqueue: bool = True) -> int:
    """
    Add a loguru file handler that writes to ``logfile``, without touching any
    other handler of the current process.

    The test modules used to call ``logger.remove()`` before ``logger.add(...)``.
    ``logger.remove()`` removes ALL loguru handlers of the process -- including
    the summary logger registered by ``run_api_cases.py`` in the main process,
    and file handlers added by other test modules -- which silently breaks the
    main summary log as soon as the first test module runs in-process.

    This helper:
    * never calls ``logger.remove()`` (handlers of other callers stay intact);
    * registers at most one handler per logfile per process (idempotent), so
      collecting the same module more than once does not duplicate log lines.

    Returns:
        int: the loguru handler id (for later use with logger.remove(handler_id)).
    """
    normalized_logfile = os.path.normcase(os.path.abspath(logfile))
    registered_handler_id = _registered_logfile_handlers.get(normalized_logfile)
    if registered_handler_id is not None:
        return registered_handler_id
    handler_id = logger.add(logfile, level=level, enqueue=enqueue)
    _registered_logfile_handlers[normalized_logfile] = handler_id
    logger.debug(f'loguru file handler added: {logfile} (handler_id={handler_id})')
    return handler_id


def remove_file_logger(logfile: str) -> None:
    """
    Remove the loguru file handler previously registered for ``logfile`` via
    ``add_file_logger``, leaving all other handlers untouched.
    """
    normalized_logfile = os.path.normcase(os.path.abspath(logfile))
    handler_id = _registered_logfile_handlers.pop(normalized_logfile, None)
    if handler_id is None:
        return
    try:
        logger.remove(handler_id)
    except ValueError:
        # Handler was already removed externally; ignore safely.
        pass


def get_host_ip() -> str:
    """
    Return the IP address of the host.
    Falls back to '127.0.0.1' if network is unreachable or socket connection fails.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(('8.8.8.8', 80))
            return s.getsockname()[0]
    except Exception as err:
        logger.warning(f'Failed to get host IP: {err}, fallback to 127.0.0.1')
        return '127.0.0.1'


def case_ids_define(data_total):
    """
    Build a unique pytest case id for every CSV row.

    The 1-based index is prepended on purpose: several rows in the same CSV may share the
    same request_url & http_method (e.g. the same endpoint demoed with different payloads),
    and duplicated ids make logs / allure reports unable to distinguish those cases.
    """
    case_ids = ['-'.join([str(index), x['request_url'], x['http_method']])
                for index, x in enumerate(data_total, start=1)]
    return case_ids


def find_latest_file(root_dir: str = '', extension_name: str|None = None):
    """
    Find the latest modified file in the directory.

    Args:
        root_dir (str): The root directory to search for files. Default is current directory.
        extension_name (str): The file extension to filter files. Default is None.

    Returns:
        str: The path of the latest modified file, or None if no file is found.
    """
    latest_file = None
    latest_time = datetime(1970, 1, 1)
    for x in filelist_dir(root_dir=root_dir):
        if extension_name is None or x.endswith(extension_name):
            mod_stamptime = os.path.getmtime(x)
            mod_datetime = datetime.fromtimestamp(mod_stamptime)
            # logger.debug(f'{x=}, {mod_stamptime=} {mod_datetime=}')
            if mod_datetime > latest_time:
                latest_time = mod_datetime
                latest_file = x
    return latest_file


def filelist_dir(root_dir=''):
    if os.path.isdir(root_dir):
        for root, dirs, files in os.walk(root_dir, topdown=True):
            for name in files:
                yield os.path.join(root, name)
    else:
        logger.warning(f'{root_dir} is not a dir.')
        return


def csv_to_df(csv_files: str | list):
    """
        Reads a CSV file (or a list of CSV files) and converts it into a pandas DataFrame.

        Parameters:
            csv_files (str|list): The path to the CSV file.

        Returns:
            pandas.DataFrame: The DataFrame containing the data from the CSV file.
        """
    if isinstance(csv_files, str):
        csv_files = [csv_files,]
    logger.info(f'{csv_files=}')
    keep_cols = ['request_url', 'method', 'status_code', 'params', 'payload', 'response_time', 'finish_time']
    dfs = []
    for csv_file in csv_files:
        try:
            df_tmp = pd.read_csv(csv_file, index_col=False, keep_default_na=False, on_bad_lines='skip')
            if not df_tmp.empty:
                dfs.append(df_tmp)
        except pd.errors.EmptyDataError:
            logger.warning(f'empty csv file skipped: {csv_file}')
    if not dfs:
        return pd.DataFrame(columns=keep_cols)
    combined_df = pd.concat(dfs, ignore_index=True)
    # logger.info(f'{len(combined_df)=}')
    df1 = combined_df[keep_cols]
    df_final = df1.copy()
    df_final['response_time'] = pd.to_numeric(df_final['response_time'], errors='coerce')
    df_final['status_code'] = pd.to_numeric(df_final['status_code'], errors='coerce').fillna(-1).astype(int)
    df_final = df_final[(df_final['status_code'] != 200) | (df_final['response_time'] > 3.0)]
    df_final = df_final.sort_values(by=['status_code', 'response_time'], ascending=False).head(30)
    return df_final


def df_to_html(df):
    """
    Convert a pandas dataframe to HTML code.

    Args:
        df (pandas.DataFrame): The dataframe to be converted.

    Returns:
        str: The HTML code representing the dataframe.
    """
    # Pandas DataFrame to HTML
    html_table = df.to_html(index=False, na_rep='', justify='center')
    html_head = """<!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>CSV to HTML</title>
        <style>
            table {
                border-collapse: collapse;
                width: 100%;
            }
            td {
                border: 2px solid #dddddd; 
                padding: 4px 8px;
                white-space: nowrap;
                overflow: auto; /* Displays a horizontal scroll bar when the cell content exceeds the width */
                max-width: 280px;
                max-height: 200px;
            }
            tr:nth-child(even) {
              background-color: #f2f2f2;
            }
            tr:nth-child(even) td {
                background-color: #e6f2ff;
            }
        </style>
    </head>
    <body>
    """
    html_tail = """
    </body>
    </html>
    """
    html_code = html_head + html_table + html_tail
    return html_code


if __name__ == '__main__':
    latest_file = find_latest_file(root_dir=base_config.logs_dir, extension_name='.csv')
    logger.debug(f'{latest_file=}')
