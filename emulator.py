"""Учебный эмулятор командной оболочки с GUI на Tkinter."""
import shlex
import tkinter as tk
from tkinter import scrolledtext


class ShellError(Exception):
    """Ошибка команды, которую можно показать пользователю."""


class Shell:
    def __init__(self):
        self.vfs_name = 'VFS'
        self.cwd = '/'
        self.running = True

    @property
    def prompt(self):
        return f'user@{self.vfs_name}:{self.cwd}$ '

    def execute(self, line):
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
        except (ValueError, ShellError) as exc:
            return '', str(exc)

    def cmd_ls(self, args):
        return f'ls: {args!r}'

    def cmd_cd(self, args):
        if len(args) > 1:
            raise ShellError('cd: ожидается не более одного аргумента')
        return f'cd: {args!r}'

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


def main():
    root = tk.Tk()
    Terminal(root, Shell())
    root.mainloop()


if __name__ == '__main__':
    main()
