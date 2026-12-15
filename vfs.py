"""Дерево VFS, загружаемое из JSON исключительно в память."""
import base64
import binascii
import json
from pathlib import Path


class VFSError(Exception):
    pass


def directory(children=None):
    return {'type': 'dir', 'children': {} if children is None else children}


def validate(node, path='/'):
    if not isinstance(node, dict):
        raise VFSError(f'{path}: ожидается объект JSON')
    kind = node.get('type')
    if kind == 'dir':
        children = node.get('children')
        if not isinstance(children, dict):
            raise VFSError(f'{path}: отсутствует объект children')
        for name, child in children.items():
            if not name or name in ('.', '..') or '/' in name or '\0' in name:
                raise VFSError(f'{path}: недопустимое имя {name!r}')
            validate(child, path.rstrip('/') + '/' + name)
    elif kind == 'file':
        content = node.get('content')
        encoding = node.get('encoding', 'text')
        if not isinstance(content, str):
            raise VFSError(f'{path}: content должен быть строкой')
        if encoding not in ('text', 'base64'):
            raise VFSError(f'{path}: неизвестная кодировка {encoding}')
        if encoding == 'base64':
            try:
                base64.b64decode(content, validate=True)
            except (ValueError, binascii.Error) as exc:
                raise VFSError(f'{path}: неверные данные base64') from exc
    else:
        raise VFSError(f'{path}: неизвестный тип узла {kind!r}')


class VFS:
    def __init__(self, path):
        try:
            self.root = json.loads(Path(path).read_text(encoding='utf-8-sig'))
        except (OSError, UnicodeError, ValueError, RecursionError) as exc:
            raise VFSError(f'Не удалось загрузить VFS: {exc}') from exc
        validate(self.root)
        if self.root['type'] != 'dir':
            raise VFSError('Корень VFS должен быть каталогом')

    def motd(self):
        node = self.root['children'].get('motd')
        if node is None or node['type'] != 'file':
            return ''
        if node.get('encoding', 'text') == 'base64':
            return base64.b64decode(node['content']).decode('utf-8', errors='replace')
        return node['content']

    def resolve(self, path, cwd='/'):
        """Возвращает канонический путь и узел; не обращается к диску."""
        if not path:
            raise VFSError('пустой путь')
        parts = [] if path.startswith('/') else cwd.strip('/').split('/') if cwd != '/' else []
        node = self.root
        for part in parts:
            node = node['children'][part]
        for part in path.split('/'):
            if not part:
                continue
            if node['type'] != 'dir':
                raise VFSError(f'{path}: не является каталогом')
            if part == '.':
                continue
            if part == '..':
                if parts:
                    parts.pop()
                node = self.root
                for name in parts:
                    node = node['children'][name]
                continue
            if part not in node['children']:
                raise VFSError(f'{path}: нет такого файла или каталога')
            node = node['children'][part]
            parts.append(part)
        if path.endswith('/') and node['type'] != 'dir':
            raise VFSError(f'{path}: не является каталогом')
        return '/' + '/'.join(parts), node
