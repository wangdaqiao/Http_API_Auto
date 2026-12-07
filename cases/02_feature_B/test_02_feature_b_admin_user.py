#!/usr/bin/env python3
# -*- coding: UTF-8 -*-
"""
@Project ：Http_API_Automation_PY3
@File    ：test_01_homepage.py
@Author  ：Daqiao Wang
@Date    ：2021/3/1
"""

import os
import time
import pytest
from loguru import logger
from bases.jsonschema_handle import (
    attach_request_response,
    jsonschema_validate,
    schema_from_jsonfile,
)
from utils import csv_parse
from utils import common_funs
from utils import handle_request
from config import base_config

cur_dir = os.path.dirname(__file__)

username = base_config.admin_account
password = base_config.admin_password

cur_filename, _ = os.path.splitext(os.path.basename(__file__))
logfile = os.path.join(base_config.logs_dir, f'API_{base_config.date_hour_minute_str}_{cur_filename}.log')
cases_total: list = csv_parse.cases_from_csv_dir(csv_dir=cur_dir, username=username)
case_ids = common_funs.case_ids_define(cases_total)
vars_dct = {}
_module_start_time: float | None = None


def setup_module():
    global _module_start_time
    _module_start_time = time.time()
    common_funs.add_file_logger(logfile)
    logger.info(f'{cases_total=}')
    logger.info(f'case number: {len(cases_total)}')
    logger.info('setup_module starts.')


def teardown_module():
    logger.info('teardown_module starts.')
    logger.info(f'{username=}')
    if _module_start_time is not None:
        logger.info(f'cost time: {time.time() - _module_start_time} s')
    common_funs.remove_file_logger(logfile)


# @pytest.mark.flaky(reruns=1, reruns_delay=3)
@pytest.mark.part2
@pytest.mark.parametrize('case_data', cases_total, ids=case_ids)
class TestSuite_01_FeatureB_Admin_User(object):
    @staticmethod
    @pytest.mark.runall
    @pytest.mark.m1
    def test_01_feature_b_admin_user_api(case_data):
        logger.info(f'test_01_feature_b_admin_user_api begin. {case_data=}')
        # step 1: send http request
        json_schema_file: str = case_data.get('json_schema_file')
        # 仅当 json_schema_file 非空时才加载并校验 json schema；
        schema: dict | None = (
            schema_from_jsonfile(json_schema_file, subdir=os.path.basename(cur_dir))
            if json_schema_file
            else None
        )
        status_code_expect_lst = case_data.get('status_code')
        var_extract: str = case_data.get('var_extract')
        logger.debug(f'extract vars before {vars_dct=}')
        request_info = handle_request.preprocess_send_request(case_data,
                                                              username=username,
                                                              password=password,
                                                              vars_dct=vars_dct,
                                                              caller_file=__file__)
        response_data: dict = request_info.get('response_data')
        attach_request_response(request_info=request_info, response_data=response_data)
        # step 2: json schema validate
        schema_check_result, schema_err_msg = (
            jsonschema_validate(response_data=response_data, schema=schema)
            if schema is not None
            else (True, '')
        )
        # step 3: assertions
        assert request_info.get('status_code') in status_code_expect_lst, (
            f"status code is {request_info.get('status_code')}, it should be in {status_code_expect_lst}, "
            f"url: {case_data.get('request_url')}"
        )
        assert schema_check_result, (
            f'response data does not match json schema, url: {case_data.get("request_url")}, '
            f'json_schema_file: {json_schema_file}\n{schema_err_msg}'
        )
        # step 4: extract variables only after response assertions pass
        if var_extract:
            logger.info(f'before {vars_dct=}')
            # extract_vars 原地写入 vars_dct（返回值就是 vars_dct 本身），无需再 update 一次
            handle_request.extract_vars(response_data=response_data, var_extract=var_extract, vars_dct=vars_dct)
            # If any other special process -> TODO
            logger.info(f'extract vars after: {vars_dct=}')
        # assert request_info.get('response_time') <= 10.0
        time.sleep(0.1)
        logger.debug('*' * 10)


if __name__ == '__main__':
    pytest.main(['-v', '-s', "--alluredir=demo_report/xml", "--clean-alluredir", __file__])
    os.system('allure serve demo_report/xml')
    pass
