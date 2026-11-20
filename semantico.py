
from typing import Dict, List, NamedTuple, Optional, Tuple

from sintactico import ASTNode

# ESTRUCTURAS DE DATOS
class Symbol(NamedTuple):
    name: str
    category: str
    type: str
    scope: str
    line: int
    params: Tuple[str, ...] = ()
    variadic: bool = False

    def type_label(self) -> str:
        if self.category == 'funcion':
            return f"{self.type}({', '.join(self.params)})"
        return self.type


class SemanticError(NamedTuple):
    message: str
    line: int
    column: int

# TABLA DE SÍMBOLOS
class SymbolTable:

    def __init__(self):
        self.scopes: List[Tuple[str, Dict[str, Symbol]]] = [('global', {})]
        self.all_symbols: List[Symbol] = []

    @property
    def current_scope(self) -> str:
        return self.scopes[-1][0]

    def open_scope(self, name: str):
        self.scopes.append((name, {}))

    def close_scope(self):
        self.scopes.pop()

    def declare(self, symbol: Symbol) -> Optional[Symbol]:
        current = self.scopes[-1][1]
        if symbol.name in current:
            return current[symbol.name]
        current[symbol.name] = symbol
        if symbol.scope != '-':
            self.all_symbols.append(symbol)
        return None

    def lookup(self, name: str) -> Optional[Symbol]:
        for _, scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None


ERROR = 'error'
NUMERIC = ('int', 'float')

# REGLAS DE TIPOS
def normalize_type(name: str) -> str:
    return {'double': 'float', 'str': 'string', 'char': 'string',
            'boolean': 'int'}.get(name, name)


def assignable(target: str, value: str) -> bool:
    return target == value or target == 'float' and value == 'int'


def binary_result(op: str, left: str, right: str) -> str:
    if left == ERROR or right == ERROR or left == 'void' or right == 'void':
        return ERROR
    if op in ('&&', '||'):
        return 'int' if left in NUMERIC and right in NUMERIC else ERROR
    if op == '%':
        return 'int' if left == right == 'int' else ERROR
    if op in ('+', '-', '*', '/'):
        if op == '+' and left == right == 'string':
            return 'string'
        if left in NUMERIC and right in NUMERIC:
            return 'float' if 'float' in (left, right) else 'int'
        return ERROR
    if op in ('<', '>', '<=', '>='):
        return 'int' if left in NUMERIC and right in NUMERIC else ERROR
    if op in ('==', '!='):
        if left in NUMERIC and right in NUMERIC or left == right == 'string':
            return 'int'
        return ERROR
    return ERROR

# ANALIZADOR SEMÁNTICO
class SemanticAnalyzer:

    def __init__(self):
        self.table = SymbolTable()
        self.errors: List[SemanticError] = []
        self.current_function: Optional[Symbol] = None
        self.table.declare(Symbol('imprimir', 'funcion', 'void', '-', 0, variadic=True))

    def error(self, message: str, node: ASTNode):
        self.errors.append(SemanticError(message, node.line, node.column))

    def analyze(self, ast: ASTNode) -> Tuple[SymbolTable, List[SemanticError]]:
        self.visit(ast)
        return self.table, self.errors

    def visit(self, node: ASTNode):
        method = getattr(self, f"visit_{node.kind}", None)
        if method is None:
            raise NotImplementedError(f"Nodo no soportado: visit_{node.kind}")
        return method(node)

    def visit_children(self, node: ASTNode):
        for child in node.children:
            self.visit(child)

    def visit_Programa(self, node: ASTNode):
        for child in node.children:
            if child.kind == 'Funcion':
                self._declare_function(child)
        for child in node.children:
            self.visit(child)

    def _declare_function(self, node: ASTNode):
        ret, name = node.value.split(' ', 1)
        ret = normalize_type(ret)
        params = tuple(normalize_type(p.value.split(' ', 1)[0])
                       for p in node.children[0].children)
        if name == 'main' and params:
            self.error("La función 'main' debe declararse sin parámetros", node)
        if any(t == 'void' for t in params):
            self.error('Un parámetro no puede tener tipo void', node)
        sym = Symbol(name, 'funcion', ret, 'global', node.line, params)
        prev = self.table.declare(sym)
        if prev:
            self.error(f"El nombre '{name}' ya fue declarado", node)
        return sym

    def visit_Entero(self, node):
        node.type = 'int'
        return 'int'

    def visit_Flotante(self, node):
        node.type = 'float'
        return 'float'

    def visit_Cadena(self, node):
        node.type = 'string'
        return 'string'

    def visit_Identificador(self, node):
        sym = self.table.lookup(node.value)
        if sym is None:
            self.error(f"La variable '{node.value}' no está declarada", node)
            node.type = ERROR
        elif sym.category == 'funcion':
            self.error(f"'{node.value}' es una función, no una variable", node)
            node.type = ERROR
        else:
            node.type = sym.type
        return node.type

    def visit_Funcion(self, node):
        ret, name = node.value.split(' ', 1)
        sym = self.table.scopes[0][1].get(name)
        if sym is None:
            self.error('Las funciones deben declararse en el ámbito global', node)
            return
        if sym.line != node.line or sym.category != 'funcion':
            return
        previous = self.current_function
        self.current_function = sym
        self.table.open_scope(f'funcion {name}')
        try:
            for param in node.children[0].children:
                self.visit_Parametro(param)
            for stmt in node.children[1].children:
                self.visit(stmt)
        finally:
            self.table.close_scope()
            self.current_function = previous

    def visit_Parametro(self, node):
        typ, name = node.value.split(' ', 1)
        typ = normalize_type(typ)
        symbol = Symbol(name, 'parametro', typ, self.table.current_scope, node.line)
        if self.table.declare(symbol):
            self.error(f"El parámetro '{name}' ya fue declarado", node)

    def visit_Declaracion(self, node):
        typ = normalize_type(node.value)
        for variable in node.children:
            sym = Symbol(variable.value, 'variable', typ, self.table.current_scope,
                         variable.line)
            if typ == 'void':
                self.error('No se puede declarar una variable void', variable)
            if self.table.declare(sym):
                self.error(f"La variable '{variable.value}' ya fue declarada en este ámbito", variable)
            if variable.children:
                src = self.visit(variable.children[0])
                if src != ERROR and not assignable(typ, src):
                    self.error(f"No se puede asignar '{src}' a '{variable.value}' ({typ})", variable)
            variable.type = typ

    def visit_Bloque(self, node):
        self.table.open_scope(f'bloque {node.line}:{node.column}')
        try:
            self.visit_children(node)
        finally:
            self.table.close_scope()

    def visit_SentenciaExpresion(self, node):
        self.visit(node.children[0])

    def visit_SentenciaVacia(self, node):
        return None

    def visit_Asignacion(self, node):
        value_type = self.visit(node.children[0])
        target = self.table.lookup(node.value)
        if target is None:
            self.error(f"La variable '{node.value}' no está declarada", node)
            node.type = ERROR
        elif target.category == 'funcion':
            self.error(f"No se puede asignar a la función '{node.value}'", node)
            node.type = ERROR
        else:
            node.type = target.type
            if value_type != ERROR and not assignable(target.type, value_type):
                self.error(f"No se puede asignar '{value_type}' a '{node.value}' ({target.type})", node)
                node.type = ERROR
        return node.type

    def visit_OpBinaria(self, node):
        left = self.visit(node.children[0])
        right = self.visit(node.children[1])
        node.type = binary_result(node.value, left, right)
        if node.type == ERROR and left != ERROR and right != ERROR:
            self.error(f"Operación '{node.value}' incompatible entre '{left}' y '{right}'", node)
        return node.type

    def visit_OpUnaria(self, node):
        operand = self.visit(node.children[0])
        if operand == ERROR:
            node.type = ERROR
        elif operand not in NUMERIC:
            self.error(f"El operador '{node.value}' requiere un valor numérico", node)
            node.type = ERROR
        else:
            node.type = 'int' if node.value == '!' else operand
        return node.type

    def visit_Llamada(self, node):
        argtypes = [self.visit(arg) for arg in node.children]
        sym = self.table.lookup(node.value)
        if sym is None:
            self.error(f"La función '{node.value}' no está declarada", node)
            node.type = ERROR
        elif sym.category != 'funcion':
            self.error(f"'{node.value}' no es una función", node)
            node.type = ERROR
        else:
            node.type = sym.type
            if not sym.variadic:
                if len(argtypes) != len(sym.params):
                    self.error(f"La función '{node.value}' espera {len(sym.params)} argumentos, "
                               f'se recibieron {len(argtypes)}', node)
                    node.type = ERROR
                for i, (given, expected) in enumerate(zip(argtypes, sym.params), 1):
                    if given != ERROR and not assignable(expected, given):
                        self.error(f"Argumento {i} de '{node.value}': se esperaba "
                                   f"'{expected}', llegó '{given}'", node)
                        node.type = ERROR
        return node.type

    def check_condition(self, cond: ASTNode, keyword: str):
        if not cond.children:
            return
        expr = cond.children[0]
        t = self.visit(expr)
        if t not in NUMERIC and t != ERROR:
            self.error(f"La condición del '{keyword}' debe ser numérica, se encontró '{t}'", expr)

    def visit_If(self, node):
        self.check_condition(node.children[0], 'if')
        for branch in node.children[1:]:
            self.visit(branch.children[0])

    def visit_While(self, node):
        self.check_condition(node.children[0], 'while')
        self.visit(node.children[1].children[0])

    def visit_For(self, node):
        self.table.open_scope(f'for {node.line}:{node.column}')
        try:
            init, cond, step, body = node.children
            if init.children:
                item = init.children[0]
                self.visit(item)
            self.check_condition(cond, 'for')
            if step.children:
                self.visit(step.children[0])
            self.visit(body.children[0])
        finally:
            self.table.close_scope()

    def visit_Return(self, node):
        actual = self.visit(node.children[0]) if node.children else 'void'
        if self.current_function is None:
            self.error("'return' fuera de una función", node)
        elif actual != ERROR and not assignable(self.current_function.type, actual):
            self.error(f"La función '{self.current_function.name}' debe retornar "
                       f"'{self.current_function.type}', no '{actual}'", node)

# FORMATO DE TABLA DE SÍMBOLOS
def format_table(table: SymbolTable) -> str:
    headers = ("Nombre", "Categoría", "Tipo", "Ámbito", "Línea")
    rows = [(s.name, s.category, s.type_label(), s.scope, str(s.line)) for s in table.all_symbols]
    widths = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    widths = [max(w, 6) for w in widths]
    fmt = lambda r: " | ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip()
    sep = "-+-".join("-" * w for w in widths)
    return "\n".join([fmt(headers), sep] + [fmt(r) for r in rows])
