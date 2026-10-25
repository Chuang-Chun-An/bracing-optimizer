from pathlib import Path

p = Path('main.py')
raw = p.read_bytes()
text = raw.decode('utf-8').replace('\r\n', '\n')


def edit(name, next_name, transform):
    global text
    start = text.index('    def ' + name + '(')
    end = text.index('    def ' + next_name + '(', start)
    old = text[start:end]
    text = text[:start] + transform(old) + text[end:]


def waler(old):
    old = old.replace('if not self.validate_data():', 'if not self._check_calculation_basics():')
    early = '''        operation_registry = self._ensure_solver_operation_registry()
        snapshot_handle = operation_registry.register_snapshot(
            SolverKind.SINGLE_WALER
        )
'''
    assert early in old
    old = old.replace(early, '')
    before, after = old.split('        try:\n            solver_dialog = WalerSolverDialog(', 1)
    before = before.replace('            operation_registry.close_snapshot(snapshot_handle)\n', '')
    before = before.replace('                operation_registry.close_snapshot(snapshot_handle)\n', '')
    start = before.index('        waler_input = eligible_by_id[selected_waler]')
    before = before[:start] + '''        if not self._check_calculation_preparation(CalculationOperation.SINGLE_WALER, selected_waler):
            return
        try:
            waler_input = waler_builder.build_all(self._ensure_project_data())[selected_waler]
        except (SolverInputBuildError, KeyError) as exc:
            self.show_result(f"無法建立目前圍令輸入：{exc}")
            return
''' + early
    return before + '        try:\n            solver_dialog = WalerSolverDialog(' + after


def global_waler(old):
    old = old.replace('if not self.validate_data():', 'if not self._check_calculation_basics():')
    early = '''        operation_registry = self._ensure_solver_operation_registry()
        snapshot_handle = operation_registry.register_snapshot(
            SolverKind.GLOBAL_WALER
        )
'''
    assert early in old
    old = old.replace(early, '')
    before, after = old.split('        try:\n            dialog = WalerGlobalSolverDialog(', 1)
    before = before.replace('            operation_registry.close_snapshot(snapshot_handle)\n', '')
    # The shared report owns material readiness; keep modified-result consent.
    start = before.index('        missing_inventory = [')
    end = before.index('        modified_waler_ids = [', start)
    before = before[:start] + before[end:]
    before += '''        if not self._check_calculation_preparation(CalculationOperation.GLOBAL_WALER):
            return
        try:
            eligible_inputs, _excluded_inputs = partition_waler_optimization_inputs(
                tuple(waler_builder.build_all(self._ensure_project_data()).values()))
        except SolverInputBuildError as exc:
            self.show_result(f"無法建立目前全部圍令輸入：{exc}")
            return
''' + early
    return before + '        try:\n            dialog = WalerGlobalSolverDialog(' + after


def single_support(old):
    marker = '        choices = {\n'
    old = old.replace(marker, '''        if not self._check_calculation_basics():
            return
''' + marker)
    marker = '        builder = SingleSupportInputBuilder()\n'
    old = old.replace(marker, '''        if not self._check_calculation_preparation(CalculationOperation.SINGLE_SUPPORT, choices[label]):
            return
''' + marker)
    marker = '                request = builder.build(self.project_data, self._ensure_project_results(), choices[label], source)\n'
    old = old.replace(marker, '''                if not self._check_calculation_preparation(CalculationOperation.SINGLE_SUPPORT, choices[label]):
                    return
''' + marker)
    return old


def support_zone(old):
    old = old.replace('if not self.validate_data():', 'if not self._check_calculation_basics():')
    marker = '        support_builder, _ = self._ensure_solver_input_builders()\n'
    old = old.replace(marker, '''        if not self._check_calculation_preparation(CalculationOperation.SUPPORT_ZONE, selected_zoning):
            return
''' + marker)
    start = old.index('        operation_registry = self._ensure_solver_operation_registry()')
    end = old.index('        try:\n            solver_dialog = SupportSolverDialog(', start)
    old = old[:start] + '''        operation_registry = self._ensure_solver_operation_registry()
        snapshot_handle = operation_registry.register_snapshot(SolverKind.SUPPORT)

''' + old[end:]
    return old


edit('_open_waler_solver', '_open_waler_global_solver', waler)
edit('_open_waler_global_solver', '_apply_waler_global_result', global_waler)
edit('_open_single_support_solver', '_apply_single_support_result', single_support)
edit('_open_support_solver', '_store_support_solution', support_zone)
compile(text, str(p), 'exec')
p.write_bytes(text.replace('\n', '\r\n' if b'\r\n' in raw else '\n').encode('utf-8'))
