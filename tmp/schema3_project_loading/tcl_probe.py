import ctypes
from pathlib import Path
import sys
import tkinter

library = ctypes.CDLL(str(Path(sys.base_prefix) / "DLLs" / "tcl86t.dll"))
library.Tcl_CreateInterp.restype = ctypes.c_void_p
library.Tcl_Eval.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
library.Tcl_Eval.restype = ctypes.c_int
library.Tcl_GetStringResult.argtypes = [ctypes.c_void_p]
library.Tcl_GetStringResult.restype = ctypes.c_char_p
library.Tcl_DeleteInterp.argtypes = [ctypes.c_void_p]
interpreter = library.Tcl_CreateInterp()
for command in ("info patchlevel", "pwd", "file volumes", "file exists README.md",
                "file exists {tmp/schema3_project_loading/tcl/tcl8.6/init.tcl}",
                "source {tmp/schema3_project_loading/tcl/tcl8.6/init.tcl}",
                "source {" + str(Path(sys.base_prefix) / "tcl/tcl8.6/init.tcl").replace("\\", "/") + "}",
                "set errorInfo"):
    code = library.Tcl_Eval(interpreter, command.encode("utf-8"))
    print(code, library.Tcl_GetStringResult(interpreter).decode("utf-8", errors="replace"))
library.Tcl_DeleteInterp(interpreter)
