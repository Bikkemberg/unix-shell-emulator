"""Дерево VFS, загружаемое из JSON исключительно в память."""
import base64
import binascii
from copy import deepcopy
import json
from pathlib import Path


class VFSError(Exception):
    pass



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
            data = base64.b64decode(node['content'])
            return data.decode('utf-8', errors='replace')
        return node['content']

    def resolve(self, path, cwd='/'):
        """Возвращает канонический путь и узел; не обращается к диску."""
        if not path:
            raise VFSError('пустой путь')
        parts = []
        if not path.startswith('/') and cwd != '/':
            parts = cwd.strip('/').split('/')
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

    def copy(self, source, destination, cwd='/', recursive=False):
        """Копирует узлы дерева; исходный JSON не записывается обратно."""
        src_path, src = self.resolve(source, cwd)
        if src_path == '/':
            raise VFSError('cp: копирование корня VFS не поддерживается')
        if src['type'] == 'dir' and not recursive:
            raise VFSError('cp: каталог требует параметра -r')
        if not destination:
            raise VFSError('cp: пустой путь назначения')
        parent_path, parent_node, name = self.copy_target(
            src_path, destination, cwd
        )
        if '\0' in name:
            raise VFSError('cp: недопустимое имя файла')
        target_path = parent_path.rstrip('/') + '/' + name
        if target_path == src_path:
            raise VFSError('cp: источник и назначение совпадают')
        if src['type'] == 'dir' and target_path.startswith(src_path + '/'):
            raise VFSError('cp: нельзя копировать каталог внутрь самого себя')
        existing = parent_node['children'].get(name)
        # Сначала формируем результат отдельно: при конфликте VFS не меняется.
        merged = self._merge(src, existing)
        parent_node['children'][name] = merged

    def copy_target(self, src_path, destination, cwd):
        basename = src_path.rsplit('/', 1)[-1]
        try:
            dest_path, dest_node = self.resolve(destination, cwd)
        except VFSError:
            if destination.endswith('/'):
                raise
            parent, _, name = destination.rpartition('/')
            if not name or name in ('.', '..'):
                raise
            default_parent = '/' if destination.startswith('/') else '.'
            parent_path, parent_node = self.resolve(
                parent or default_parent, cwd
            )
            if parent_node['type'] != 'dir':
                raise VFSError('cp: родитель назначения не является каталогом')
        else:
            if dest_node['type'] == 'dir':
                parent_path, parent_node, name = dest_path, dest_node, basename
            else:
                parent_path, _, name = dest_path.rpartition('/')
                parent_path, parent_node = self.resolve(parent_path or '/')
        return parent_path, parent_node, name

    @classmethod
    def _merge(cls, source, target):
        if target is None:
            return deepcopy(source)
        if source['type'] != target['type']:
            raise VFSError('cp: конфликт типов файла и каталога')
        if source['type'] == 'file':
            return deepcopy(source)
        result = deepcopy(target)
        for name, child in source['children'].items():
            result['children'][name] = cls._merge(
                child, result['children'].get(name)
            )
        return result
