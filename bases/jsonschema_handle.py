#!/usr/bin/env python3
# -*- coding: UTF-8 -*-

import os
from jsonschema import validate, SchemaError, ValidationError
from loguru import logger
from urllib import parse
import json
import allure

cur_dir = os.path.dirname(__file__)
project_root_dir = os.path.dirname(cur_dir)
json_schema_files_dir = os.path.join(project_root_dir, 'cases', 'jsonfiles')

# logger.debug(f'{json_schema_files_dir=}')

def file_from_dir(root_dir=cur_dir, filename='') -> str | None:
    """
    Given a root directory and a filename, searches for the file in the specified directory and its subdirectories.

    Args:
        root_dir (str): The root directory to start the search from. Defaults to the current working directory.
        filename (str): The name of the file to search for.

    Returns:
        str: The absolute path of the file if found.
        None: If the root directory is not a directory.
    """
    if os.path.isdir(root_dir):
        for root, dirs, files in os.walk(root_dir, topdown=True):
            for name in files:
                if name == filename:
                    return os.path.join(root, name)
    else:
        logger.warning(f'{root_dir} is not a directory.')
        return


def schema_from_jsonfile(json_schema_file_name) -> dict:
    """
    Retrieve the schema from a JSON file.

    Args:
        json_schema_file_name (str): The name of the JSON schema file.

    Returns:
        dict: The loaded schema.

    Raises:
        FileNotFoundError: if the schema file is not found under the json_schema_files_dir.
        ValueError: if the schema file exists but can not be loaded as valid JSON.
    """
    json_schema_file_fullpath = file_from_dir(json_schema_files_dir, json_schema_file_name)
    logger.debug(f'{json_schema_file_fullpath=}')
    if not json_schema_file_fullpath:
        err_msg = (f'{json_schema_file_name} is not found under {json_schema_files_dir}. '
                   f'Please make sure the json_schema_file column of the CSV case points to an existing file. '
                   f'If no json schema validation is expected, leave the json_schema_file cell empty.')
        logger.error(f'{json_schema_file_name} file is not exists')
        raise FileNotFoundError(err_msg)
    try:
        with open(json_schema_file_fullpath, encoding='utf-8') as fr:
            schema = json.load(fr)
    except json.JSONDecodeError as err:
        err_msg = f'Invalid JSON schema file {json_schema_file_fullpath}: {err}'
        logger.error(err_msg)
        raise ValueError(err_msg)
    return schema


def format_request_response(request_info: dict | None = None, response_data=None) -> str:
    """Format HTTP request and response details into a readable text block."""
    if request_info:
        params_dict: dict | None = request_info.get('params_dct')
        payload_dict: dict | None = request_info.get('payload_dct')
        payload_str: str | None = request_info.get('payload')
        if response_data is None:
            response_data = request_info.get('response_data')
    else:
        params_dict = None
        payload_dict = None
        payload_str = None

    parts = []
    if request_info:
        parts.append(f'request_url: {request_info.get("request_url")}')
        parts.append(f'method: {request_info.get("method")}')
        parts.append(f'data_type: {request_info.get("data_type")}')
        parts.append(f'status_code: {request_info.get("status_code")}')
    parts.append(f'params_dict: {params_dict}')
    if isinstance(params_dict, dict) and params_dict:
        params_urlencode = parse.urlencode(params_dict, doseq=True)
        parts.append(f'params_urlencode: ?{params_urlencode}')
    parts.append(f'payload_dict: {payload_dict}')
    if payload_str:
        parts.append(f'payload_str: {payload_str}')
    if request_info and 'error_request' in request_info:
        parts.append(f'error_request: {request_info.get("error_request")}')
    else:
        parts.append(f'response_data: {response_data}')
    if request_info:
        parts.append(f'response_time: {request_info.get("response_time")}')
        parts.append(f'finish_time: {request_info.get("finish_time")}')
    return '\n---------------\n'.join(parts)


def attach_request_response(request_info: dict | None = None, response_data=None) -> None:
    """Attach HTTP request & response details to Allure unconditionally."""
    body = format_request_response(request_info=request_info, response_data=response_data)
    allure.attach(
        body=body,
        name="request & response info",
        attachment_type=allure.attachment_type.TEXT,
        extension="txt",
    )


def jsonschema_validate(response_data=None, schema: dict = None, request_info: dict = None) -> tuple[bool, str]:
    check_result = False
    err_msg = ''
    try:
        if isinstance(schema, str):
            schema = json.loads(schema)
        validate(response_data, schema)
    except json.JSONDecodeError as err:
        logger.error(err)
        err_msg = f"invalid json schema string:\n{err}"
    except SchemaError as err:
        err_msg = "schema error:\nError Location: {}\nprompt msg: {}".format(
            " --> ".join(str(x) for x in err.path), err.message
        )
    except ValidationError as err:
        err_msg = "json data schema validation failure:\nError Fields: {}\nprompt msg: {}".format(
            " --> ".join(str(x) for x in err.path), err.message
        )
    else:
        check_result = True
    finally:
        msg = 'Success!' if check_result else err_msg
        if request_info is not None:
            msg += '\n---------------\n' + format_request_response(
                request_info=request_info, response_data=response_data
            )
        msg += f'\n---------------\njson_schema: {schema}'
        allure.attach(
            body=msg,
            name="jsonschema validate success msg" if check_result else "jsonschema validate failure msg",
            attachment_type=allure.attachment_type.TEXT,
            extension="txt",
        )
    return check_result, err_msg


if __name__ == '__main__':
    # schema: dict = schema_from_jsonfile('_v1_get_form_GET_200.json')
    # pprint(schema)
    data_main = {}
    schema = {}
    result, err_msg = jsonschema_validate(response_data=data_main, schema=schema)
    logger.debug(f'{result=}, {err_msg=}')
