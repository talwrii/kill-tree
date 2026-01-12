#!/usr/bin/env python3
"""
kill-tree - Kill a process and all its descendants

Usage:
    kill-tree <pid>          Politely kill parent, clean up children
    kill-tree --hard <pid>   Try politely, then force kill
    kill-tree --now <pid>    Force kill everything immediately
"""
import sys
import os
import signal
import time
import argparse

TIMEOUT = 5  # seconds to wait for polite death


def get_children(pid):
    """Get all child PIDs of a process"""
    children = []
    try:
        with open(f'/proc/{pid}/task/{pid}/children', 'r') as f:
            children = [int(p) for p in f.read().split()]
    except (FileNotFoundError, ProcessLookupError, PermissionError):
        pass
    return children


def get_all_descendants(pid):
    """Recursively get all descendants of a process"""
    descendants = []
    children = get_children(pid)
    for child in children:
        descendants.append(child)
        descendants.extend(get_all_descendants(child))
    return descendants


def is_alive(pid):
    """Check if process is still running"""
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ProcessLookupError):
        return False


def wait_for_death(pid, timeout):
    """Wait for a process to die, return True if it died"""
    start = time.time()
    while time.time() - start < timeout:
        if not is_alive(pid):
            return True
        time.sleep(0.1)
    return False


def kill_pid(pid, sig):
    """Send signal to a process, return True if successful"""
    try:
        os.kill(pid, sig)
        return True
    except (OSError, ProcessLookupError):
        return False


def kill_tree_now(pid):
    """Force kill everything immediately"""
    descendants = get_all_descendants(pid)
    all_pids = [pid] + descendants
    
    for p in all_pids:
        kill_pid(p, signal.SIGKILL)
    
    # Wait briefly for all to die
    for p in all_pids:
        wait_for_death(p, 1)
    
    return True


def kill_tree_polite(pid, hard=False):
    """
    Politely kill parent, clean up children.
    Returns (success, had_to_clean_children)
    """
    # Record all descendants before we start
    descendants = get_all_descendants(pid)
    
    # Try to politely kill parent
    kill_pid(pid, signal.SIGTERM)
    
    if wait_for_death(pid, TIMEOUT):
        # Parent died politely
        # Check if children are still around
        surviving_children = [p for p in descendants if is_alive(p)]
        
        if surviving_children:
            # Clean up orphans
            for child in surviving_children:
                kill_pid(child, signal.SIGTERM)
            
            time.sleep(0.5)
            
            # Check again, force kill if needed
            still_alive = [p for p in surviving_children if is_alive(p)]
            if still_alive:
                if hard:
                    for p in still_alive:
                        kill_pid(p, signal.SIGKILL)
                    for p in still_alive:
                        wait_for_death(p, 1)
                else:
                    for p in still_alive:
                        kill_pid(p, signal.SIGTERM)
            
            print(f"Note: cleaned up {len(surviving_children)} orphaned child process(es)", file=sys.stderr)
            return True, True
        
        return True, False
    
    else:
        # Parent didn't die politely
        if hard:
            # Force kill everything
            kill_pid(pid, signal.SIGKILL)
            wait_for_death(pid, 1)
            
            surviving = [p for p in descendants if is_alive(p)]
            for p in surviving:
                kill_pid(p, signal.SIGKILL)
            for p in surviving:
                wait_for_death(p, 1)
            
            print(f"Note: parent required SIGKILL", file=sys.stderr)
            if surviving:
                print(f"Note: cleaned up {len(surviving)} child process(es)", file=sys.stderr)
            return True, True
        else:
            print(f"Error: process {pid} did not die after SIGTERM (use --hard to force)", file=sys.stderr)
            return False, False


def main():
    parser = argparse.ArgumentParser(
        description='Kill a process and all its descendants',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  kill-tree 1234          Politely kill, fail if parent doesn't die
  kill-tree --hard 1234   Try politely, then force kill
  kill-tree --now 1234    SIGKILL everything immediately
"""
    )
    parser.add_argument('pid', type=int, help='Process ID to kill')
    parser.add_argument('--hard', action='store_true', 
                        help='Try SIGTERM first, then SIGKILL if needed')
    parser.add_argument('--now', action='store_true',
                        help='SIGKILL everything immediately')
    parser.add_argument('--timeout', type=float, default=TIMEOUT,
                        help=f'Seconds to wait for polite death (default: {TIMEOUT})')
    
    args = parser.parse_args()
    
    global TIMEOUT
    TIMEOUT = args.timeout
    
    if not is_alive(args.pid):
        print(f"Process {args.pid} is not running", file=sys.stderr)
        sys.exit(1)
    
    if args.now:
        kill_tree_now(args.pid)
        sys.exit(0)
    
    success, had_children = kill_tree_polite(args.pid, hard=args.hard)
    
    if success:
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == '__main__':
    main()