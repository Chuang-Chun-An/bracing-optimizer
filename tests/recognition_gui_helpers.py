"""Deterministic wait for real worker completion while pumping the Tk loop."""

import time
import tkinter as tk


def wait_for_recognition(dialog, timeout=60):
    if not getattr(dialog, "_recognition_running", False):
        return
    done = tk.BooleanVar(master=dialog.window, value=False)
    deadline = time.monotonic() + timeout
    timed_out = False
    def check():
        nonlocal timed_out
        if not dialog._recognition_running:
            done.set(True)
        elif time.monotonic() >= deadline:
            timed_out = True
            done.set(True)
        else:
            dialog.window.after(10, check)
    dialog.window.after_idle(check)
    dialog.window.wait_variable(done)
    if timed_out:
        raise AssertionError("Recognition did not reach a terminal state")
    dialog.window.update_idletasks()


def recognize_and_wait(dialog):
    dialog._perform_conversion()
    wait_for_recognition(dialog)
