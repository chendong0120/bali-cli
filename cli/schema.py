"""
Generate Pydantic models from compiled protobuf (`*_pb2.py`) file

It replaced the unmaintained `protobuf2pydantic`, which is incompatible with
recent protobuf.

usage: python cli/schema.py greeter_pb2.py > greeter_schema.py
"""
import sys
from importlib import import_module
from pathlib import Path

from google.protobuf.descriptor import Descriptor, FieldDescriptor

INDENT = ' ' * 4

HEADER = """from typing import List, Dict, Any
from enum import IntEnum

from pydantic import BaseModel, Field
"""

SCALAR_TYPES = {
    FieldDescriptor.TYPE_DOUBLE: 'float',
    FieldDescriptor.TYPE_FLOAT: 'float',
    FieldDescriptor.TYPE_INT64: 'int',
    FieldDescriptor.TYPE_UINT64: 'int',
    FieldDescriptor.TYPE_INT32: 'int',
    FieldDescriptor.TYPE_FIXED64: 'int',
    FieldDescriptor.TYPE_FIXED32: 'int',
    FieldDescriptor.TYPE_BOOL: 'bool',
    FieldDescriptor.TYPE_STRING: 'str',
    FieldDescriptor.TYPE_BYTES: 'str',
    FieldDescriptor.TYPE_UINT32: 'int',
    FieldDescriptor.TYPE_SFIXED32: 'int',
    FieldDescriptor.TYPE_SFIXED64: 'int',
    FieldDescriptor.TYPE_SINT32: 'int',
    FieldDescriptor.TYPE_SINT64: 'int',
}

# Well known types represented by builtin types: (annotation, default factory)
WELL_KNOWN_TYPES = {
    'google.protobuf.Struct': ('Dict[str, Any]', 'dict'),
    'google.protobuf.ListValue': ('List[Any]', 'list'),
    'google.protobuf.Value': ('Any', 'lambda: None'),
}


def indent(lines):
    return [f'{INDENT}{line}' if line else line for line in lines]


def enum_lines(enum_type):
    return [
        f'class {enum_type.name}(IntEnum):',
        *indent(f'{v.name} = {v.number}' for v in enum_type.values),
    ]


def resolve_type(field: FieldDescriptor):
    """Returns annotation, default factory and nested class definition"""
    if field.type == FieldDescriptor.TYPE_ENUM:
        return field.enum_type.name, 'int', enum_lines(field.enum_type)

    if field.type in (FieldDescriptor.TYPE_MESSAGE, FieldDescriptor.TYPE_GROUP):
        message = field.message_type
        if message.full_name in WELL_KNOWN_TYPES:
            return *WELL_KNOWN_TYPES[message.full_name], []
        return message.name, message.name, message_lines(message)

    name = SCALAR_TYPES[field.type]
    return name, name, []


def field_lines(field: FieldDescriptor):
    message = field.message_type
    if message is not None and message.GetOptions().map_entry:
        key, _, _ = resolve_type(message.fields_by_name['key'])
        value, _, nested = resolve_type(message.fields_by_name['value'])
        annotation, factory = f'Dict[{key}, {value}]', 'dict'
    else:
        annotation, factory, nested = resolve_type(field)
        if field.is_repeated:
            annotation, factory = f'List[{annotation}]', 'list'

    default = '' if field.is_required else f' = Field(default_factory={factory})'
    lines = [f'{field.name}: {annotation}{default}']
    return ['', *nested, '', *lines] if nested else lines


def message_lines(message: Descriptor):
    body = []
    for field in message.fields:
        body.extend(field_lines(field))
    return [f'class {message.name}(BaseModel):', *indent(body or ['pass'])]


def generate(module) -> str:
    """Generate source code of all top level messages"""
    messages = module.DESCRIPTOR.message_types_by_name
    models = ['\n'.join(message_lines(messages[i])) for i in sorted(messages)]
    return '\n\n\n'.join([HEADER.rstrip(), *models]) + '\n'


def main():
    path = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(path.parent))
    sys.stdout.write(generate(import_module(path.stem)))


if __name__ == '__main__':
    main()
