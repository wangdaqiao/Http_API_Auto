#!/usr/bin/env python3
# -*- coding: UTF-8 -*-

import os
import sys
import time
from loguru import logger
import yaml
cur_dir = os.path.dirname(__file__)
project_root_dir = os.path.dirname(cur_dir)
now_minute_from_env: str = os.environ.get('RUN_TIMESTAMP')
if now_minute_from_env:
    date_hour_minute_str = now_minute_from_env
else:
    date_hour_minute_str = time.strftime("%Y%m%d_%H%M")
    os.environ['RUN_TIMESTAMP'] = date_hour_minute_str
logs_dir = os.path.join(project_root_dir, 'logs', date_hour_minute_str)
# logger.debug(f'{logs_dir=}')
allure_xml_dir = os.path.join(project_root_dir, 'report', f'xml_{date_hour_minute_str}')
allure_html_dir = os.path.join(project_root_dir, 'report', f'html_{date_hour_minute_str}')
for x in [logs_dir, allure_xml_dir]:
    os.makedirs(x, exist_ok=True)

yml_file = os.path.join(cur_dir, 'config.yaml')
with open(yml_file, 'r', encoding='utf-8') as f:
    dct = yaml.safe_load(f)
run_env_from_sys_argv = os.environ.get('run_env')
if run_env_from_sys_argv:
    env_name = run_env_from_sys_argv.lower()
else:
    env_name = dct.get('run_env', 'test').lower()
os.environ['run_env'] = env_name

assert env_name in ['test', 'prod'], f'{env_name=}'

is_CI_server = dct.get('is_CI_server', False)
skip_urls = dct.get('skip_urls') or []
alert_mention = dct.get('alert_mention') or ''
allure_report_base_url = (dct.get('allure_report_base_url') or '').rstrip('/')

case_pytest_lst = dct.get('case_pytest_lst', [])
env_info = dct.get(env_name)
priorities = dct.get('priorities', ['p0'])
priorities = env_info.get('priorities', priorities)
skip_urls = env_info.get('skip_urls', skip_urls) or []

base_url = env_info.get('base_url')
username = env_info.get('username')
password = env_info.get('password')
need_login = env_info.get('need_login')
admin_account = env_info.get('admin_account')
admin_password = env_info.get('admin_password')


if __name__ == '__main__':
    logger.debug(f'{env_name=}')
    logger.debug(f'{base_url=}')
    logger.debug(f'{username=}')
    logger.debug(f'{priorities=}')

