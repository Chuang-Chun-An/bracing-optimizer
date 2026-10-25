from pathlib import Path
import ast
import shutil

BACKUP = Path(__file__).parent / 'before'


def read(name):
    p = Path(name)
    backup = BACKUP / p
    backup.parent.mkdir(parents=True, exist_ok=True)
    if not backup.exists():
        shutil.copyfile(p, backup)
    return p, p.read_text(encoding='utf-8')


def change(text, old, new):
    assert old in text, old
    return text.replace(old, new)


def annotate(source, mapping):
    lines = source.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    edits = []
    seen = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and node.lineno in mapping and isinstance(node.func, ast.Attribute) and node.func.attr == 'append':
            arg = node.args[0]
            # AST column offsets are UTF-8 bytes, not Unicode characters.
            start = offsets[arg.lineno-1] + len(lines[arg.lineno-1].encode('utf-8')[:arg.col_offset].decode('utf-8'))
            end = offsets[arg.end_lineno-1] + len(lines[arg.end_lineno-1].encode('utf-8')[:arg.end_col_offset].decode('utf-8'))
            expression = source[start:end]
            fields = mapping[node.lineno]
            replacement = (f'LocatedText({expression}, error_locations(exc, "RequiredJoints"))'
                           if fields == 'JOINT' else f'located({expression}, {fields})')
            edits.append((start, end, replacement))
            seen.add(node.lineno)
    assert seen == set(mapping), (seen, set(mapping))
    for start, end, replacement in sorted(edits, reverse=True):
        source = source[:start] + replacement + source[end:]
    return source


p,s=read('bracing_optimizer/application/project_validation.py')
s=annotate(s, {
 215:'"WalerID"',217:'"WalerID"',229:'"StartX", "StartY", "EndX", "EndY"',232:'"material_spec"',
 242:'"StrutID"',244:'"StrutID"',261:'endpoint',267:'"FromWaler", "ToWaler"',
 277:'"StartX", "StartY", "EndX", "EndY"',284:'"FromWaler", "StartX", "StartY"',292:'"ToWaler", "EndX", "EndY"',
 310:'"FromWaler", "ToWaler", "StartX", "StartY", "EndX", "EndY"',320:'field',325:'field',330:'field',340:'field',342:'field',
 353:'"JackCount", "TargetJackRegions"',357:'"material_spec"',362:'JOINT',
 371:'"SharedLayoutGroup"',379:'"Zoning"',385:'"material_spec"',405:'"JackCount", "TargetJackRegions"',416:'"FromWaler", "ToWaler"',
 436:'"BraceID"',438:'"BraceID"',446:'endpoint',453:'"FromWaler", "ToWaler"',460:'"StartX", "StartY", "EndX", "EndY"',
 467:'"FromWaler", "StartX", "StartY"',475:'"ToWaler", "EndX", "EndY"',
})
s=change(s,'from dataclasses import dataclass','from dataclasses import dataclass, field as dataclass_field')
s=change(s,'from .member_input_validation import', 'from .input_issue_locations import InputIssueLocation, LocatedText, located, error_locations\nfrom .member_input_validation import')
s=change(s,'    field: str | None = None','    field: str | None = None\n    locations: tuple[InputIssueLocation, ...] = dataclass_field(default=(), compare=False)')
s=change(s,'ValidationIssue(severity, table, row_index, message)','ValidationIssue(severity, table, row_index, str(message), locations=tuple(\n                location.resolve(table, row_index) for location in getattr(message, "locations", ())))')
s=change(s,'errors.append(f"{self._field_label(table, field)} 必須是數字")','errors.append(located(f"{self._field_label(table, field)} 必須是數字", field))')
s=change(s,'                        message,\n                        "SharedLayoutGroup",','                        str(message),\n                        "SharedLayoutGroup",\n                        tuple(location.resolve("struts", other_index)\n                              for other_index, _ in grouped_rows\n                              for location in getattr(message, "locations", ())),')
s=change(s,'f"支撐 {member.id}：{conflict.message}", "RequiredJoints",','f"支撐 {member.id}：{conflict.message}", "RequiredJoints",\n                    (InputIssueLocation("RequiredJoints", "struts", row_index, conflict.slot_index, "position"),\n                     InputIssueLocation("RequiredJoints", "struts", row_index, conflict.slot_index, "jack_side"),\n                     InputIssueLocation("TargetJackRegions", "struts", row_index)),')
p.write_text(s,encoding='utf-8')

p,s=read('bracing_optimizer/application/engineering_draft.py')
s=annotate(s,{71:'field',74:'field',79:'field',85:'"StartX", "StartY", "EndX", "EndY"',95:'field',103:'id_field',105:'id_field',108:'"FromWaler", "ToWaler"',116:'"JackCount", "TargetJackRegions"',123:'JOINT',128:'"CenterElevation"'})
s=change(s,'from dataclasses import dataclass','from dataclasses import dataclass, field as dataclass_field')
s=change(s,'from .member_input_validation import', 'from .input_issue_locations import LocatedText, located, error_locations\nfrom .project_validation import ValidationIssue\nfrom .member_input_validation import')
s=change(s,'    errors: tuple[str, ...] = ()','    errors: tuple[str, ...] = ()\n    issues: tuple[ValidationIssue, ...] = dataclass_field(default=(), compare=False)')
s=change(s,'return ParsedEngineeringDraft(row, elevation, tuple(errors))','return ParsedEngineeringDraft(row, elevation, tuple(str(message) for message in errors), tuple(\n        ValidationIssue("error", table, 0, str(message), locations=tuple(\n            location.resolve(table, 0) for location in getattr(message, "locations", ())))\n        for message in errors))')
p.write_text(s,encoding='utf-8')

p,s=read('bracing_optimizer/application/project_data.py')
s=change(s,'validate_required_joints, JACK_SIDES,','validate_required_joints, JACK_SIDES, RequiredJointInputError,')
s=change(s,'raise ValueError(f"斷點 {slot} 欄位不完整。")','raise RequiredJointInputError(f"斷點 {slot} 欄位不完整。", (slot - 1,))')
s=change(s,'raise ValueError(f"斷點 {slot} 的 Jack 側別不合法。")','raise RequiredJointInputError(f"斷點 {slot} 的 Jack 側別不合法。", (slot - 1,), "jack_side")')
s=change(s,'raise ValueError(f"斷點 {slot} 請輸入單一正整數 mm。")','raise RequiredJointInputError(f"斷點 {slot} 請輸入單一正整數 mm。", (slot - 1,), "position")')
s=change(s,'        settings.append(RequiredJointSetting(position, side))','        try:\n            settings.append(RequiredJointSetting(position, side))\n        except RequiredJointInputError as exc:\n            raise RequiredJointInputError(str(exc), (slot - 1,), exc.subfield) from exc')
p.write_text(s,encoding='utf-8')
print('Annotated original failure sites; preserved public text and error order')
