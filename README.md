# kill-tree
Kill a tree of processes on linux (and maybe mac)

Normally a parent process will kill its children when asked to terminate with a signal, but sometimes processes aren't so polite and the chidlren processes remain. This is annoying as you then need to track down the processes and kll them. This tool deals with this situation.

No easily installable tool to deal with this seemed to exist so I thought I would create one. This tool contains AI generated code.


## Installation
You can install this with pipx.
```
pipx install kill-tree
```

## Usage
Ask a process to exit and esnure all children are killed by sending them signals.
```
kill-tree $PID
```

Use SIGKILL cause immediate death with no cleanup after the current syscall finishes if the processes do not exist quickly enough
```
kill-tree --hard $PID
```

Use SIGKILL immediately
```
kill-tree --now $PID 
```
