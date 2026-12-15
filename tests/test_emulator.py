import csv
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from src.emulator import Shell, Terminal, parse_args

BASE = Path(__file__).resolve().parents[1]
EXAMPLES = BASE / 'examples'


class ShellTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.log = Path(self.tmp.name) / 'log.csv'
        self.source = EXAMPLES / 'nested.json'
        self.before = self.source.read_bytes()
        self.shell = Shell(self.source, self.log)

    def ok(self, line):
        result, error = self.shell.execute(line)
        self.assertEqual(error, '', line)
        return result

    def bad(self, line):
        result, error = self.shell.execute(line)
        self.assertTrue(error, line)
        return error

    def test_listing_and_quotes(self):
        self.assertIn('home', self.ok('ls').splitlines())
        self.assertNotIn('.hidden', self.ok('ls').splitlines())
        self.assertIn('.hidden', self.ok('ls -a').splitlines())
        self.assertEqual(
            self.ok('ls "/home/user/docs/my file.txt"'),
            'my file.txt'
        )
        self.assertEqual(
            self.ok("ls '/home/user/docs/my file.txt'"),
            'my file.txt'
        )
        self.assertEqual(
            self.ok(r'ls /home/user/docs/my\ file.txt'),
            'my file.txt'
        )

    def test_navigation(self):
        self.ok('cd /home/user')
        self.ok('cd "my folder"')
        self.assertEqual(self.shell.cwd, '/home/user/my folder')
        self.ok('cd ../docs')
        self.assertEqual(self.shell.cwd, '/home/user/docs')
        self.ok('cd .')
        self.ok('cd')
        self.ok('cd ../../..')
        self.assertEqual(self.shell.cwd, '/')
        self.bad('cd /missing/../home')
        self.bad('cd /readme.txt')
        self.bad('ls /readme.txt/')

    def test_commands_and_errors(self):
        self.assertEqual(self.ok('uname'), 'VFS-UNIX')
        self.assertIn('nested', self.ok('uname -a'))
        self.assertRegex(self.ok('uptime'), r'^up \d+d \d\d:\d\d:\d\d$')
        for line in ['unknown', 'ls "unclosed', 'cd a b', 'ls -z', 'ls / /tmp',
                     'uname -z', 'uptime 1', 'exit extra', 'cp a', 'cp -z a b']:
            self.bad(line)
        self.assertTrue(self.shell.running)
        self.ok('exit')
        self.assertFalse(self.shell.running)

    def test_csv(self):
        self.ok('ls')
        error = self.bad('unknown')
        self.bad('ls "unclosed')
        with self.log.open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]['command'], 'ls')
        self.assertEqual(rows[0]['error'], '')
        self.assertTrue(rows[0]['datetime'])
        self.assertEqual(rows[1]['error'], error)
        self.assertEqual(rows[2]['command'], 'ls "unclosed')

    def test_vfs_variants_and_motd(self):
        for name in ['minimal', 'files', 'nested']:
            shell = Shell(EXAMPLES / (name + '.json'))
            self.assertFalse(shell.startup_errors)
            self.assertEqual(bool(shell.vfs.motd()), name != 'minimal')
        shell = Shell(EXAMPLES / 'files.json')
        self.assertEqual(
            shell.vfs.resolve('/binary.bin')[1]['content'],
            'AAEC/w=='
        )

    def test_bad_vfs(self):
        path = Path(self.tmp.name) / 'bad.json'
        path.write_text('{', encoding='utf-8')
        shell = Shell(path, self.log)
        self.assertTrue(shell.startup_errors)
        self.assertTrue(shell.execute('ls')[1])
        shell = Shell(Path(self.tmp.name) / 'absent.json')
        self.assertTrue(shell.startup_errors)

    def test_protect_source(self):
        shell = Shell(self.source, self.source)
        self.assertTrue(shell.startup_errors)
        self.assertEqual(self.source.read_bytes(), self.before)

    def test_copy_files_and_binary(self):
        self.ok('cd /home/user/docs')
        self.ok('cp "my file.txt" copy.txt')
        self.ok('cp copy.txt /tmp')
        self.ok('cp notes.txt copy.txt')
        self.assertEqual(
            self.shell.vfs.resolve('/tmp/copy.txt')[1]['content'],
            'Файл с пробелом в имени'
        )
        self.assertEqual(
            self.shell.vfs.resolve('copy.txt', self.shell.cwd)[1]['content'],
            'Учебные заметки'
        )
        self.ok('cp /home/user/pictures/binary.bin /tmp/binary.bin')
        self.assertEqual(
            self.shell.vfs.resolve('/tmp/binary.bin')[1]['content'],
            'AAEC/w=='
        )
        self.assertEqual(self.source.read_bytes(), self.before)
        self.assertNotIn('copy.txt', Shell(self.source).execute('ls /tmp')[0])

    def test_recursive_and_conflicts(self):
        self.ok('cp -r /home/user/docs /tmp')
        self.ok('cp -R /home/user/docs /tmp')
        self.assertIn('notes.txt', self.ok('ls /tmp/docs'))
        self.ok('cp -r /home/user/docs /tmp/renamed')
        self.ok('cp /readme.txt /tmp/renamed/extra.txt')
        self.assertNotIn('extra.txt', self.ok('ls /home/user/docs'))
        for line in ['cp /home /tmp', 'cp /readme.txt /readme.txt',
                     'cp -r /home /home/user',
                     'cp /missing /tmp', 'cp /readme.txt /missing/a',
                     'cp /readme.txt /missing/',
                     'cp -r /home /readme.txt', 'cp -r / /tmp']:
            self.bad(line)
        self.assertEqual(self.source.read_bytes(), self.before)

    def test_cli(self):
        args = parse_args(
            ['--vfs', 'x.json', '--log', 'x.csv', '--script', 'x.txt']
        )
        self.assertEqual(args.vfs, Path('x.json'))
        self.assertEqual(args.log, Path('x.csv'))
        self.assertEqual(args.script, Path('x.txt'))


class GUITests(unittest.TestCase):
    def test_interactive_and_script(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f'Нет графического дисплея: {exc}')
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / 'script.txt'
            script.write_text(
                'cd /home/user/docs\nls "bad\ncp notes.txt test.txt\nls\n',
                encoding='utf-8'
            )
            shell = Shell(
                EXAMPLES / 'nested.json', Path(tmp) / 'log.csv', script
            )
            term = Terminal(root, shell)
            try:
                root.update()
                output = term.output.get('1.0', 'end')
                self.assertIn('nested', root.title())
                self.assertIn('Добро пожаловать', output)
                self.assertIn('Строка 2 пропущена', output)
                self.assertIn('test.txt', output)
                self.assertIn('docs$', term.label.cget('text'))
                term.entry.insert(0, 'uname')
                term.on_enter()
                self.assertIn('VFS-UNIX', term.output.get('1.0', 'end'))
                term.on_up()
                self.assertEqual(term.entry.get(), 'uname')
                term.on_down()
                self.assertEqual(term.entry.get(), '')
                term.entry.insert(0, 'exit')
                term.on_enter()
                self.assertFalse(shell.running)
            finally:
                root.destroy()

    def test_missing_startup_script(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f'Нет графического дисплея: {exc}')
        with tempfile.TemporaryDirectory() as tmp:
            shell = Shell(
                EXAMPLES / 'minimal.json', Path(tmp) / 'log.csv',
                Path(tmp) / 'missing.txt'
            )
            term = Terminal(root, shell)
            try:
                root.update()
                self.assertIn(
                    'Не удалось прочитать стартовый скрипт',
                    term.output.get('1.0', 'end')
                )
                self.assertTrue(shell.running)
            finally:
                root.destroy()


if __name__ == '__main__':
    unittest.main()
