"""Describe the cause of a stale snapshot without changing its lifecycle."""


def solver_stale_message(reason: str, *, running: bool, finished: bool = False) -> str:
    if reason == "engineering_input_change":
        if finished:
            return "工程資訊已修改，計算已停止；請關閉後重新開啟 Solver"
        if running:
            return "工程資訊已修改，正在停止計算；停止後請關閉並重新開啟 Solver"
        return "工程資訊已修改；請關閉後重新開啟 Solver"
    return ("CAD 更新，計算已停止；請關閉後重新開啟 Solver" if running or finished
            else "CAD 已更新；請關閉後重新開啟 Solver")
