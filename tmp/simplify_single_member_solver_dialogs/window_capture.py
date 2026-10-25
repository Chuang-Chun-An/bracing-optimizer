"""Capture only the test-owned Tk client window when desktop capture is unavailable."""
import ctypes as c
from ctypes import wintypes as w
from PIL import Image


def capture_client(hwnd, width, height):
    user = c.WinDLL('user32', use_last_error=True)
    gdi = c.WinDLL('gdi32', use_last_error=True)
    user.GetDC.argtypes, user.GetDC.restype = [w.HWND], w.HDC
    user.ReleaseDC.argtypes = [w.HWND, w.HDC]
    user.PrintWindow.argtypes, user.PrintWindow.restype = [w.HWND, w.HDC, w.UINT], w.BOOL
    gdi.CreateCompatibleDC.argtypes, gdi.CreateCompatibleDC.restype = [w.HDC], w.HDC
    gdi.CreateCompatibleBitmap.argtypes, gdi.CreateCompatibleBitmap.restype = [w.HDC, c.c_int, c.c_int], w.HBITMAP
    gdi.SelectObject.argtypes, gdi.SelectObject.restype = [w.HDC, w.HANDLE], w.HANDLE
    gdi.DeleteObject.argtypes = [w.HANDLE]
    gdi.DeleteDC.argtypes = [w.HDC]

    class Header(c.Structure):
        _fields_ = [('size',w.DWORD),('width',w.LONG),('height',w.LONG),('planes',w.WORD),
                    ('bits',w.WORD),('compression',w.DWORD),('image_size',w.DWORD),
                    ('xppm',w.LONG),('yppm',w.LONG),('used',w.DWORD),('important',w.DWORD)]

    gdi.GetDIBits.argtypes = [w.HDC,w.HBITMAP,w.UINT,w.UINT,c.c_void_p,c.c_void_p,w.UINT]
    dc = user.GetDC(hwnd)
    mem = gdi.CreateCompatibleDC(dc)
    bitmap = gdi.CreateCompatibleBitmap(dc,width,height)
    previous = gdi.SelectObject(mem,bitmap)
    try:
        if not user.PrintWindow(hwnd,mem,1):
            raise OSError('PrintWindow failed')
        header = Header(c.sizeof(Header),width,-height,1,32,0,width*height*4,0,0,0,0)
        buffer = c.create_string_buffer(width*height*4)
        if not gdi.GetDIBits(mem,bitmap,0,height,buffer,c.byref(header),0):
            raise OSError('GetDIBits failed')
        image = Image.frombuffer('RGB',(width,height),buffer.raw,'raw','BGRX',0,1)
        if max(high-low for low,high in image.getextrema()) < 10:
            raise OSError('PrintWindow returned a blank image')
        return image
    finally:
        gdi.SelectObject(mem,previous)
        gdi.DeleteObject(bitmap)
        gdi.DeleteDC(mem)
        user.ReleaseDC(hwnd,dc)
