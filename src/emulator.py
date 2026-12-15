"""Учебный эмулятор командной оболочки с GUI на Tkinter."""
import argparse
import csv
from datetime import datetime
from pathlib import Path
import shlex
import platform
import time
import tkinter as tk
from tkinter import scrolledtext
from .vfs import VFS, VFSError


class ShellError(Exception):
    """Ошибка команды, которую можно показать пользователю."""


class Shell:
    def __init__(self, vfs_path=None, log_path=None, script_path=None):
        self.vfs_path = Path(vfs_path) if vfs_path is not None else None
        self.log_path = Path(log_path) if log_path is not None else None
        self.script_path = (
            Path(script_path) if script_path is not None else None
        )
        self.vfs_name = self.vfs_path.stem if self.vfs_path else 'VFS'
        self.log_ready = False
        self.startup_errors = []
        self.prepare_log()
        self.vfs = None
        if self.vfs_path is not None:
            try:
                self.vfs = VFS(self.vfs_path)
            except (VFSError, RecursionError) as exc:
                message = str(exc)
                self.startup_errors.append(message)
                self.log(f'[vfs] {self.vfs_path}', message)
        self.cwd = '/'
        self.started = time.monotonic()
        self.running = True

    def prepare_log(self):
        if self.log_path is not None:
            try:
                if self.vfs_path is not None and (
                    self.log_path.resolve() == self.vfs_path.resolve() or
                    (self.log_path.exists() and self.vfs_path.exists() and
                     self.log_path.samefile(self.vfs_path))
                ):
                    raise OSError(
                        'лог не может совпадать с исходным файлом VFS'
                    )
                self.log_path.parent.mkdir(parents=True, exist_ok=True)
                with self.log_path.open(
                    'a', encoding='utf-8-sig', newline=''
                ) as stream:
                    if stream.tell() == 0:
                        csv.writer(stream).writerow(
                            ['datetime', 'command', 'error']
                        )
                self.log_ready = True
            except OSError as exc:
                self.startup_errors.append(f'Не удалось открыть лог: {exc}')

    @property
    def prompt(self):
        return f'user@{self.vfs_name}:{self.cwd}$ '

    def log(self, line, error):
        if self.log_ready:
            try:
                with self.log_path.open(
                    'a', encoding='utf-8', newline=''
                ) as stream:
                    csv.writer(stream).writerow([
                        datetime.now().astimezone().isoformat(
                            timespec='seconds'
                        ),
                        line, error])
            except OSError as exc:
                return f'Ошибка записи лога: {exc}'
        return ''

    def execute(self, line):
        if not line.strip():
            return '', ''
        result, error = self.dispatch(line)
        log_error = self.log(line, error)
        return result, '; '.join(x for x in (error, log_error) if x)

    def dispatch(self, line):
        """REPL: разбор строки, исполнение, результат и текст ошибки."""
        try:
            args = shlex.split(line, posix=True)
            if not args:
                return '', ''
            command, *params = args
            handler = getattr(self, 'cmd_' + command, None)
            if handler is None:
                raise ShellError(f'{command}: команда не найдена')
            return handler(params), ''
        except (ValueError, ShellError, VFSError) as exc:
            return '', str(exc)

    def require_vfs(self):
        if self.vfs is None:
            raise ShellError('VFS не загружена')
        return self.vfs

    def cmd_ls(self, args):
        show_hidden = False
        paths = []
        for arg in args:
            if arg == '-a':
                show_hidden = True
            elif arg.startswith('-'):
                raise ShellError('ls: использование: ls [-a] [путь]')
            else:
                paths.append(arg)
        if len(paths) > 1:
            raise ShellError('ls: использование: ls [-a] [путь]')
        path, node = self.require_vfs().resolve(
            paths[0] if paths else '.', self.cwd
        )
        if node['type'] == 'file':
            return path.rsplit('/', 1)[-1]
        names = sorted(node['children'])
        if not show_hidden:
            names = [name for name in names if not name.startswith('.')]
        else:
            names = ['.', '..'] + names
        return '\n'.join(names)

    def cmd_cd(self, args):
        if len(args) > 1:
            raise ShellError('cd: использование: cd [путь]')
        path, node = self.require_vfs().resolve(
            args[0] if args else '/', self.cwd
        )
        if node['type'] != 'dir':
            raise ShellError(f'cd: {path}: не является каталогом')
        self.cwd = path
        return ''

    def cmd_uptime(self, args):
        if args:
            raise ShellError('uptime: аргументы не поддерживаются')
        seconds = int(time.monotonic() - self.started)
        days, seconds = divmod(seconds, 86400)
        hours, seconds = divmod(seconds, 3600)
        minutes, seconds = divmod(seconds, 60)
        return f'up {days}d {hours:02}:{minutes:02}:{seconds:02}'

    def cmd_uname(self, args):
        if not args:
            return 'VFS-UNIX'
        if args == ['-a']:
            machine = platform.machine() or 'unknown'
            return f'VFS-UNIX {self.vfs_name} 1.0 {machine}'
        raise ShellError('uname: использование: uname [-a]')

    def cmd_cp(self, args):
        recursive = False
        paths = []
        for arg in args:
            if arg in ('-r', '-R'):
                recursive = True
            elif arg.startswith('-'):
                raise ShellError(
                    'cp: использование: cp [-r|-R] источник назначение'
                )
            else:
                paths.append(arg)
        if len(paths) != 2:
            raise ShellError(
                'cp: использование: cp [-r|-R] источник назначение'
            )
        self.require_vfs().copy(paths[0], paths[1], self.cwd, recursive)
        return ''

    def cmd_exit(self, args):
        if args:
            raise ShellError('exit: аргументы не поддерживаются')
        self.running = False
        return 'exit'


class Terminal:
    def __init__(self, root, shell):
        self.root, self.shell = root, shell
        root.title(f'UNIX Shell — {shell.vfs_name}')
        root.geometry('850x520')
        root.minsize(480, 300)
        root.configure(bg='#171b21')
        self.output = scrolledtext.ScrolledText(
            root, wrap='word', bg='#171b21', fg='#e1e6eb',
            font=('Consolas', 12), insertbackground='white',
            relief='flat', padx=12, pady=10, state='disabled')
        self.output.pack(fill='both', expand=True, padx=8, pady=(8, 0))
        self.output.tag_config('error', foreground='#ff8585')
        self.output.tag_config('prompt', foreground='#8ae4a7')
        bar = tk.Frame(root, bg='#171b21')
        bar.pack(fill='x', padx=16, pady=12)
        self.label = tk.Label(bar, text=shell.prompt, bg='#171b21',
                              fg='#8ae4a7', font=('Consolas', 12))
        self.label.pack(side='left')
        self.entry = tk.Entry(bar, bg='#252b33', fg='white',
                              insertbackground='white', font=('Consolas', 12),
                              relief='flat')
        self.entry.pack(side='left', fill='x', expand=True, ipady=5)
        self.entry.bind('<Return>', self.on_enter)
        self.entry.bind('<Up>', self.on_up)
        self.entry.bind('<Down>', self.on_down)
        self.history = []
        self.history_index = 0
        self.entry.focus_set()
        self.write('Эмулятор UNIX. Для выхода введите exit.\n')
        self.write(f'[config] VFS: {shell.vfs_path}\n'
                   f'[config] CSV: {shell.log_path}\n'
                   f'[config] Скрипт: {shell.script_path}\n')
        for error in shell.startup_errors:
            self.write('Ошибка: ' + error + '\n', 'error')
        if shell.vfs is not None:
            message = shell.vfs.motd()
            if message:
                self.write(message.rstrip('\n') + '\n')
        root.after(0, self.run_script)

    def run_script(self):
        path = self.shell.script_path
        if path is None:
            return
        self.write(f'--- Стартовый скрипт: {path} ---\n')
        try:
            lines = path.read_text(encoding='utf-8-sig').splitlines()
        except (OSError, UnicodeError) as exc:
            error = f'Не удалось прочитать стартовый скрипт: {exc}'
            self.write('Ошибка: ' + error + '\n', 'error')
            self.shell.log(f'[script] {path}', error)
            return
        for number, line in enumerate(lines, 1):
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            if not self.shell.running:
                break
            if self.run_line(line):
                self.write(f'[script] Строка {number} пропущена.\n', 'error')
        if self.shell.running:
            self.write('--- Конец скрипта ---\n')

    def write(self, text, tag=None):
        self.output.configure(state='normal')
        self.output.insert('end', text, (tag,) if tag else ())
        self.output.configure(state='disabled')
        self.output.see('end')

    def run_line(self, line):
        self.write(self.shell.prompt + line + '\n', 'prompt')
        result, error = self.shell.execute(line)
        if result:
            self.write(result + '\n')
        if error:
            self.write('Ошибка: ' + error + '\n', 'error')
        self.label.configure(text=self.shell.prompt)
        if not self.shell.running:
            self.entry.configure(state='disabled')
            self.root.after(150, self.root.destroy)
        return error

    def on_enter(self, event=None):
        line = self.entry.get()
        self.entry.delete(0, 'end')
        if line.strip():
            self.history.append(line)
        self.history_index = len(self.history)
        self.run_line(line)
        return 'break'

    def recall(self):
        self.entry.delete(0, 'end')
        if self.history_index < len(self.history):
            self.entry.insert(0, self.history[self.history_index])

    def on_up(self, event=None):
        self.history_index = max(0, self.history_index - 1)
        self.recall()
        return 'break'

    def on_down(self, event=None):
        self.history_index = min(len(self.history), self.history_index + 1)
        self.recall()
        return 'break'


BASE = Path(__file__).resolve().parents[1]


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description='Графический эмулятор UNIX')
    parser.add_argument(
        '--vfs', type=Path, default=BASE / 'examples' / 'nested.json',
        help='путь к JSON-файлу VFS'
    )
    parser.add_argument(
        '--log', type=Path, default=BASE / 'logs' / 'commands.csv',
        help='путь к CSV-логу'
    )
    parser.add_argument('--script', type=Path, default=None,
                        help='путь к стартовому скрипту')
    return parser.parse_args(argv)


def main():
    args = parse_args()
    root = tk.Tk()
    Terminal(root, Shell(args.vfs, args.log, args.script))
    root.mainloop()


if __name__ == '__main__':
    main()
