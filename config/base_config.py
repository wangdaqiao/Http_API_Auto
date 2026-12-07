#!/usr/bin/env python3
# -*- coding: UTF-8 -*-

import os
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
if not os.path.isfile(yml_file):
    sample_file = os.path.join(cur_dir, 'config_sample.yaml')
    raise FileNotFoundError(
        f'Config file not found: {yml_file}. '
        f'Please create it by copying and editing {sample_file}.'
    )

with open(yml_file, 'r', encoding='utf-8') as f:
    dct = yaml.safe_load(f)

if not isinstance(dct, dict):
    raise ValueError(f'Invalid config file {yml_file}: expected a YAML mapping at top level.')

run_env_from_sys_argv = os.environ.get('run_env')
if run_env_from_sys_argv:
    env_name = run_env_from_sys_argv.strip().lower()
else:
    env_name = str(dct.get('run_env') or 'test').strip().lower()
os.environ['run_env'] = env_name

env_info = dct.get(env_name)
if not isinstance(env_info, dict):
    available_envs = [k for k, v in dct.items() if isinstance(v, dict)]
    raise ValueError(
        f'Environment "{env_name}" is not configured (or not a mapping) in {yml_file}. '
        f'Available environments: {available_envs}'
    )

is_CI_server = dct.get('is_CI_server', False)
skip_urls = dct.get('skip_urls') or []
alert_mention = dct.get('alert_mention') or ''
allure_report_base_url = (dct.get('allure_report_base_url') or '').rstrip('/')

verify_ssl = env_info.get('verify_ssl', dct.get('verify_ssl', False))
request_timeout = env_info.get('request_timeout', dct.get('request_timeout', 60))
login_timeout = env_info.get('login_timeout', dct.get('login_timeout', 5))
login_url = env_info.get('login_url', dct.get('login_url', '/v1/users/login'))

case_pytest_lst = dct.get('case_pytest_lst', [])
priorities = dct.get('priorities', ['p0'])
priorities = env_info.get('priorities', priorities)
skip_urls = env_info.get('skip_urls', skip_urls) or []

base_url = env_info.get('base_url')
if not base_url:
    raise ValueError(f'Missing required "base_url" for environment "{env_name}" in {yml_file}.')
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

