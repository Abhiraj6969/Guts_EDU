"""Reviewed illustrations and static checks. Student code is never executed."""
import ast
import re


ILLUSTRATIONS = (
    ("If greet() only runs print('Hi'), result = greet() displays Hi and stores None in result.",
     "If show() only runs print(8), print(show()) displays 8 and then None on the next line."),
    ("Inside a method, list.add(3) changes a shared mutable list. Assigning list = null only changes the local parameter.",
     "With an array parameter a, setting a[0] = 7 changes the shared array. Setting a = new int[1] leaves the caller pointing to the original array."),
    ("Students and Courses can each have a row with ID 7. If ID alone is the primary key of Students, a second student with ID 7 is rejected.",
     "An order and a product can each have ID 42. Their keys are checked separately because the rows are in different tables."),
)


def repair_output(answer):
    """Correct a print annotation only in a simple print-only function demonstration."""
    def repair(match):
        code = match["code"]
        try:
            tree = ast.parse(code)
        except (SyntaxError, ValueError, RecursionError):
            return match[0]
        if len(tree.body) != 3:
            return match[0]
        fn, assign, output = tree.body
        if not (isinstance(fn, ast.FunctionDef) and not fn.decorator_list
                and fn.name != "print" and isinstance(assign, ast.Assign)
                and len(assign.targets) == 1 and isinstance(assign.targets[0], ast.Name)
                and assign.targets[0].id != "print" and isinstance(assign.value, ast.Call)
                and isinstance(assign.value.func, ast.Name) and assign.value.func.id == fn.name
                and isinstance(output, ast.Expr) and isinstance(output.value, ast.Call)
                and isinstance(output.value.func, ast.Name) and output.value.func.id == "print"
                and not output.value.keywords and len(output.value.args) == 1
                and isinstance(output.value.args[0], ast.Name)
                and output.value.args[0].id == assign.targets[0].id):
            return match[0]
        if any(isinstance(node, (ast.Return, ast.Yield, ast.YieldFrom, ast.NamedExpr, ast.Raise))
               for node in ast.walk(fn)):
            return match[0]
        lines = code.splitlines(keepends=True)
        i = output.end_lineno - 1
        lines[i] = re.sub(r"(^\s*print\(\s*\w+\s*\)\s*#\s*output\s*:\s*)[^\r\n]+",
                          r"\g<1>None", lines[i], flags=re.I)
        return match["head"] + "".join(lines) + match["tail"]
    return re.sub(r"(?P<head>\x60{3}(?:python|py)?[ \t]*\r?\n)(?P<code>.*?)(?P<tail>\x60{3})",
                  repair, answer, flags=re.I | re.S)
