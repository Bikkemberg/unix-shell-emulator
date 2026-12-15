# Эмулятор UNIX — этап 1
Python 3, Tkinter. Запуск: `python emulator.py`.
В терминале проверьте `ls`, `ls "my folder"`, `cd /`, `cd a b`, `unknown`, `ls "bad`, `exit extra`, `exit`.

## Этап 2
Параметры `--vfs`, `--log`, `--script`; проверка через `launchers/config_1.bat` и `config_2.bat` (Linux/macOS: одноимённые `.sh`). CSV создаётся автоматически. На этом этапе VFS ещё не читается.

## Этап 3
VFS загружается из JSON без распаковки. Каталоги имеют тип `dir` и объект `children`, файлы — тип `file`, строку `content` и необязательное поле `encoding` (`text` или `base64`). При запуске выводится корневой `motd`. Три варианта VFS проверяются через `launchers/vfs_minimal`, `vfs_files`, `vfs_nested`.
