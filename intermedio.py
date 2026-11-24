
from typing import Dict, List, NamedTuple, Optional
import ast
import json

from sintactico import ASTNode

# ESTRUCTURAS DE DATOS
class Quad(NamedTuple):
    op: str
    arg1: Optional[str] = None
    arg2: Optional[str] = None
    result: Optional[str] = None

    def __str__(self) -> str:
        op, a1, a2, r = self
        if op == '=':
            return f"{r} = {a1}"
        if op in BINARY_OPS:
            return f"{r} = {a1} {op} {a2}"
        if op == 'neg':
            return f"{r} = -{a1}"
        if op == 'itof':
            return f"{r} = (float) {a1}"
        if op == 'label':
            return f"{r}:"
        if op == 'goto':
            return f"goto {r}"
        if op == 'if_false':
            return f"if_false {a1} goto {r}"
        if op == 'param':
            return f"param {a1}"
        if op == 'call':
            return f"{r} = call {a1}, {a2}" if r else f"call {a1}, {a2}"
        if op == 'return':
            return f"return {a1}" if a1 is not None else "return"
        if op == 'func':
            return f"func {a1}({a2 or ''}):"
        return op


BINARY_OPS = {'+', '-', '*', '/', '%', '<', '>', '<=', '>=', '==', '!='}
ARITHMETIC_OPS = {'+', '-', '*', '/'}
DEFAULTS = {'int': '0', 'float': '0.0', 'string': '""'}

# GENERADOR DE CÓDIGO INTERMEDIO
class IntermediateCodeGenerator:

    def __init__(self):
        self.code: List[Quad] = []
        self.temp_count = 0
        self.label_count = 0
        self.scopes: List[Dict[str, str]] = [{}]
        self.rename_count: Dict[str, int] = {}
        self.global_names = set()
        self.functions: Dict[str, ASTNode] = {}
        self.current_return_type: Optional[str] = None
        self.current_function = ''
        self.types: Dict[str, Dict[str, str]] = {'': {}}
        self.return_types: Dict[str, str] = {}

    def emit(self, op, arg1=None, arg2=None, result=None):
        self.code.append(Quad(op, arg1, arg2, result))

    def new_temp(self, type_: str) -> str:
        self.temp_count += 1
        name = f"__t{self.temp_count}"
        self.types[self.current_function][name] = type_
        return name

    def new_label(self) -> str:
        self.label_count += 1
        return f"L{self.label_count}"

    def declare(self, name: str, type_: str) -> str:
        visible = any(name in s for s in self.scopes) or \
            (len(self.scopes) > 1 and name in self.global_names)
        if visible:
            self.rename_count[name] = self.rename_count.get(name, 0) + 1
            ir_name = f"{name}.{self.rename_count[name]}"
        else:
            ir_name = name
        self.scopes[-1][name] = ir_name
        self.types[self.current_function][ir_name] = type_
        return ir_name

    def resolve(self, name: str) -> str:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return name

    def convert(self, operand: str, from_type: str, to_type: str) -> str:
        if from_type == 'int' and to_type == 'float':
            t = self.new_temp('float')
            self.emit('itof', operand, None, t)
            return t
        return operand

    # PROGRAMA
    def generate(self, ast: ASTNode) -> List[Quad]:
        functions = [n for n in ast.children if n.kind == 'Funcion']
        for n in ast.children:
            if n.kind == 'Declaracion':
                self.global_names.update(v.value for v in n.children)
        for f in functions:
            self.functions[f.value.split()[1]] = f

        for n in ast.children:
            if n.kind != 'Funcion':
                self.statement(n)
        if 'main' in self.functions:
            self.emit('call', 'main', '0')
        self.emit('halt')
        for f in functions:
            self.function(f)
        return self.code

    def function(self, node: ASTNode):
        return_type, name = node.value.split(' ', 1)
        from semantico import normalize_type
        return_type = normalize_type(return_type)
        self.current_function = name
        self.current_return_type = return_type
        self.types[name] = {}
        self.return_types[name] = return_type
        self.scopes.append({})
        params = []
        try:
            for parameter in node.children[0].children:
                raw_type, raw_name = parameter.value.split(' ', 1)
                ir_name = self.declare(raw_name, normalize_type(raw_type))
                params.append(ir_name)
            self.emit('func', name, ', '.join(params))
            self.statement(node.children[1])
            self.emit('end_func')
        finally:
            self.scopes.pop()
            self.current_function = ''
            self.current_return_type = None

    # SENTENCIAS
    def statement(self, node: ASTNode):
        method = getattr(self, f"stmt_{node.kind}", None)
        if method is None:
            raise NotImplementedError(f"Sentencia no implementada: {node.kind}")
        method(node)

    def stmt_Declaracion(self, node: ASTNode):
        from semantico import normalize_type
        typ = normalize_type(node.value)
        for var in node.children:
            ir_name = self.declare(var.value, typ)
            if var.children:
                value = self.expr(var.children[0])
                value = self.convert(value, var.children[0].type, typ)
            else:
                value = DEFAULTS[typ]
            self.emit('=', value, None, ir_name)

    def stmt_SentenciaExpresion(self, node: ASTNode):
        expr = node.children[0]
        if expr.kind == 'Llamada':
            self.call(expr, False)
        else:
            self.expr(expr)

    def stmt_SentenciaVacia(self, node: ASTNode):
        pass

    def stmt_Bloque(self, node: ASTNode):
        self.scopes.append({})
        try:
            for stmt in node.children:
                self.statement(stmt)
        finally:
            self.scopes.pop()

    def stmt_If(self, node: ASTNode):
        alternate = self.new_label()
        done = self.new_label() if len(node.children) > 2 else alternate
        condition = self.expr(node.children[0].children[0])
        self.emit('if_false', condition, None, alternate)
        self.statement(node.children[1].children[0])
        if len(node.children) > 2:
            self.emit('goto', None, None, done)
        self.emit('label', None, None, alternate)
        if len(node.children) > 2:
            self.statement(node.children[2].children[0])
            self.emit('label', None, None, done)

    def stmt_While(self, node: ASTNode):
        start, end = self.new_label(), self.new_label()
        self.emit('label', None, None, start)
        cond = self.expr(node.children[0].children[0])
        self.emit('if_false', cond, None, end)
        self.statement(node.children[1].children[0])
        self.emit('goto', None, None, start)
        self.emit('label', None, None, end)

    def stmt_For(self, node: ASTNode):
        self.scopes.append({})
        try:
            init, cond, step, body = node.children
            if init.children:
                item = init.children[0]
                if item.kind == 'Declaracion':
                    self.statement(item)
                else:
                    self.expr(item)
            start, end = self.new_label(), self.new_label()
            self.emit('label', None, None, start)
            if cond.children:
                value = self.expr(cond.children[0])
                self.emit('if_false', value, None, end)
            self.statement(body.children[0])
            if step.children:
                self.expr(step.children[0])
            self.emit('goto', None, None, start)
            self.emit('label', None, None, end)
        finally:
            self.scopes.pop()

    def stmt_Return(self, node: ASTNode):
        value = None
        if node.children:
            expr = node.children[0]
            value = self.expr(expr)
            value = self.convert(value, expr.type, self.current_return_type)
        self.emit('return', value)

    # EXPRESIONES
    def expr(self, node: ASTNode) -> str:
        kind = node.kind
        if kind == 'Entero' or kind == 'Flotante':
            return node.value
        if kind == 'Cadena':
            return json.dumps(ast.literal_eval(node.value), ensure_ascii=False)
        if kind == 'Identificador':
            return self.resolve(node.value)
        if kind == 'Asignacion':
            target = self.resolve(node.value)
            value = self.expr(node.children[0])
            from_type = node.children[0].type
            value = self.convert(value, from_type, node.type)
            self.emit('=', value, None, target)
            return target
        if kind == 'OpUnaria':
            operand = self.expr(node.children[0])
            if node.value == '+':
                return operand
            if node.value == '-':
                temp = self.new_temp(node.type)
                self.emit('neg', operand, None, temp)
                return temp
            if node.value == '!':
                result = self.new_temp('int')
                true_label, end = self.new_label(), self.new_label()
                self.emit('if_false', operand, None, true_label)
                self.emit('=', '0', None, result)
                self.emit('goto', None, None, end)
                self.emit('label', None, None, true_label)
                self.emit('=', '1', None, result)
                self.emit('label', None, None, end)
                return result
        if kind == 'OpBinaria':
            op = node.value
            if op in ('&&', '||'):
                temp = self.new_temp('int')
                test_end, finish = self.new_label(), self.new_label()
                a = self.expr(node.children[0])
                if op == '&&':
                    self.emit('if_false', a, None, test_end)
                    b = self.expr(node.children[1])
                    self.emit('if_false', b, None, test_end)
                    self.emit('=', '1', None, temp)
                    self.emit('goto', None, None, finish)
                    self.emit('label', None, None, test_end)
                    self.emit('=', '0', None, temp)
                else:
                    eval_second = self.new_label()
                    self.emit('if_false', a, None, eval_second)
                    self.emit('=', '1', None, temp)
                    self.emit('goto', None, None, finish)
                    self.emit('label', None, None, eval_second)
                    b = self.expr(node.children[1])
                    self.emit('if_false', b, None, test_end)
                    self.emit('=', '1', None, temp)
                    self.emit('goto', None, None, finish)
                    self.emit('label', None, None, test_end)
                    self.emit('=', '0', None, temp)
                self.emit('label', None, None, finish)
                return temp
            left, right = node.children
            a = self.expr(left)
            b = self.expr(right)
            if op in BINARY_OPS:
                if (left.type in ('int', 'float') and right.type in ('int', 'float')
                        and 'float' in (left.type, right.type)):
                    a = self.convert(a, left.type, 'float')
                    b = self.convert(b, right.type, 'float')
                temp = self.new_temp(node.type)
                self.emit(op, a, b, temp)
                return temp
        if kind == 'Llamada':
            return self.call(node, True)
        raise NotImplementedError(f'Expresión no implementada: {kind}')

    def call(self, node: ASTNode, want_result: bool) -> Optional[str]:
        args = [self.expr(a) for a in node.children]
        if node.value != 'imprimir':
            func = self.functions[node.value]
            param_nodes = func.children[0].children
            from semantico import normalize_type
            for i, arg in enumerate(args):
                target = normalize_type(param_nodes[i].value.split(' ', 1)[0])
                args[i] = self.convert(arg, node.children[i].type, target)
        for value in args:
            self.emit('param', value)
        result = self.new_temp(node.type) if want_result and node.type != 'void' else None
        self.emit('call', node.value, str(len(args)), result)
        return result

# FORMATO DE SALIDA
def format_code(code: List[Quad]) -> str:
    lines, inside = [], False
    for i, q in enumerate(code):
        if q.op == 'func':
            inside = True
        indent = "" if q.op in ('func', 'end_func', 'label') or not inside else "    "
        lines.append(f"{i:>4}: {indent}{q}")
        if q.op == 'end_func':
            inside = False
    return "\n".join(lines)


def format_quads(code: List[Quad]) -> str:
    rows = [(str(i), q.op, q.arg1 or "", q.arg2 or "", q.result or "") for i, q in enumerate(code)]
    headers = ("#", "op", "arg1", "arg2", "resultado")
    widths = [max([len(h)] + [len(r[c]) for r in rows]) for c, h in enumerate(headers)]
    fmt = lambda r: " | ".join(v.ljust(w) for v, w in zip(r, widths)).rstrip()
    return "\n".join([fmt(headers), "-+-".join("-" * w for w in widths)] + [fmt(r) for r in rows])
