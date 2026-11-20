from typing import List, Optional, Tuple

from lexer import Token

# ESTRUCTURAS DE DATOS
class ASTNode:
    def __init__(self, kind: str, value: Optional[str] = None,
                 children: Optional[List['ASTNode']] = None,
                 line: int = 0, column: int = 0):
        self.kind = kind
        self.value = value
        self.children = children if children is not None else []
        self.line = line
        self.column = column

    def pretty(self, prefix: str = '', is_last: bool = True, is_root: bool = True) -> str:
        label = self.kind if self.value is None else f'{self.kind}: {self.value}'
        if is_root:
            lines, child_prefix = [label], ''
        else:
            lines = [prefix + ('└── ' if is_last else '├── ') + label]
            child_prefix = prefix + ('    ' if is_last else '│   ')
        for i, child in enumerate(self.children):
            lines.append(child.pretty(child_prefix, i == len(self.children) - 1, False))
        return '\n'.join(lines)


class ParseError(Exception):
    def __init__(self, message: str, line: int, column: int):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column


# CONSTANTES DE LA GRAMÁTICA
LITERALS = {'INT_LITERAL': 'Entero', 'FLOAT_LITERAL': 'Flotante',
            'STRING_LITERAL': 'Cadena'}
TYPES = {'int', 'float', 'double', 'char', 'boolean', 'str', 'string', 'void'}
STATEMENT_START = TYPES | {'if', 'else', 'while', 'for', 'return', 'print', '{'}


# ANALIZADOR SINTÁCTICO
class Parser:
    def __init__(self, tokens: List[Token]):
        last = tokens[-1] if tokens else Token('EOF', '', 1, 0)
        self.tokens = list(tokens) + [Token('EOF', '', last.line,
                                            last.column + len(last.value))]
        self.pos = 0
        self.errors: List[ParseError] = []
        self._block_depth = 0

    @property
    def current(self) -> Token:
        return self.tokens[self.pos]

    def peek(self, k: int = 1) -> Token:
        return self.tokens[min(self.pos + k, len(self.tokens) - 1)]

    def check(self, *values: str) -> bool:
        tok = self.current
        return tok.type not in ('ID', 'EOF') and tok.type not in LITERALS and tok.value in values

    def at_end(self) -> bool:
        return self.current.type == 'EOF'

    def advance(self) -> Token:
        tok = self.current
        if not self.at_end():
            self.pos += 1
        return tok

    @staticmethod
    def describe(tok: Token) -> str:
        return 'fin de archivo' if tok.type == 'EOF' else repr(tok.value)

    def error(self, message: str, tok: Optional[Token] = None) -> ParseError:
        tok = tok or self.current
        return ParseError(message, tok.line, tok.column)

    def expect(self, value: str, context: str = '') -> Token:
        if self.check(value):
            return self.advance()
        msg = (f"Se esperaba '{value}'{' ' + context if context else ''} "
               f'pero se encontró {self.describe(self.current)}')
        if value in (';', ')') and self.pos > 0:
            prev = self.tokens[self.pos - 1]
            raise ParseError(msg, prev.line, prev.column + len(prev.value))
        raise self.error(msg)

    def expect_id(self, context: str = '') -> Token:
        if self.current.type == 'ID':
            return self.advance()
        raise self.error(f'Se esperaba un identificador {context} y se encontró '
                         f'{self.describe(self.current)}')

    # RECUPERACIÓN DE ERRORES
    def synchronize(self, start_pos: Optional[int] = None):
        if self.at_end():
            return
        start = self.pos if start_pos is None else start_pos
        if self.check('}'):
            if not self._block_depth:
                self.advance()
            return
        if self.check(';'):
            self.advance()
            return
        if self.pos > start and (self.current.type == 'ID' or
                                 self.check(*STATEMENT_START)):
            return
        if self.pos == start:
            self.advance()
        while not self.at_end():
            if self.check(';'):
                self.advance()
                return
            if self.check('}'):
                if not self._block_depth:
                    self.advance()
                return
            if self.current.type == 'ID' or self.check(*STATEMENT_START):
                return
            self.advance()

    def parse(self) -> Tuple[ASTNode, List[ParseError]]:
        ast = ASTNode('Programa')
        while not self.at_end():
            start = self.pos
            try:
                ast.children.append(self.statement())
            except ParseError as exc:
                self.errors.append(exc)
                self.synchronize(start)
        return ast, self.errors

    # SENTENCIAS
    def statement(self) -> ASTNode:
        if self.check('if'):
            return self.if_statement()
        if self.check('while'):
            return self.while_statement()
        if self.check('for'):
            return self.for_statement()
        if self.check('return'):
            return self.return_statement()
        if self.check('{'):
            return self.block()
        if self.check(';'):
            t = self.advance()
            return ASTNode('SentenciaVacia', line=t.line, column=t.column)
        if self.check(*TYPES):
            if self.peek().type == 'ID' and self.peek(2).value == '(':
                return self.function_declaration()
            return self.declaration()
        if self.check('print'):
            t = self.advance()
            self.expect('(', "después de 'print'")
            args = self.argument_list()
            self.expect(')', "al cerrar 'print'")
            self.expect(';', "después de 'print'")
            call = ASTNode('Llamada', 'imprimir', args, t.line, t.column)
            return ASTNode('SentenciaExpresion', children=[call], line=t.line, column=t.column)
        if self.current.type == 'ID':
            expr = self.expression()
            self.expect(';', 'al terminar la expresión')
            return ASTNode('SentenciaExpresion', children=[expr], line=expr.line,
                           column=expr.column)
        raise self.error(f'Sentencia no válida: se encontró {self.describe(self.current)}')

    def function_declaration(self) -> ASTNode:
        t = self.advance()
        name = self.expect_id('de función')
        self.expect('(')
        parameters = []
        if not self.check(')'):
            parameters.append(self.parameter())
            while self.check(','):
                self.advance()
                parameters.append(self.parameter())
        self.expect(')')
        if not self.check('{'):
            raise self.error("Se esperaba '{' para el cuerpo de la función")
        body = self.block()
        return ASTNode('Funcion', f'{t.value} {name.value}',
                       [ASTNode('Parametros', children=parameters, line=name.line,
                                column=name.column), body], t.line, t.column)

    def parameter(self) -> ASTNode:
        if not self.check(*TYPES):
            raise self.error('Se esperaba un tipo para el parámetro')
        t = self.advance()
        name = self.expect_id('de parámetro')
        return ASTNode('Parametro', f'{t.value} {name.value}', line=name.line,
                       column=name.column)

    def declaration(self) -> ASTNode:
        t = self.advance()
        nodes = [self.declarator()]
        while self.check(','):
            self.advance()
            nodes.append(self.declarator())
        self.expect(';', 'al terminar la declaración')
        return ASTNode('Declaracion', t.value, nodes, t.line, t.column)

    def declarator(self) -> ASTNode:
        name = self.expect_id('de variable')
        children = []
        if self.check('='):
            self.advance()
            children.append(self.expression())
        return ASTNode('Variable', name.value, children, name.line, name.column)

    def block(self) -> ASTNode:
        t = self.expect('{')
        ast = ASTNode('Bloque', line=t.line, column=t.column)
        self._block_depth += 1
        try:
            while not self.at_end() and not self.check('}'):
                start = self.pos
                try:
                    ast.children.append(self.statement())
                except ParseError as exc:
                    self.errors.append(exc)
                    self.synchronize(start)
            self.expect('}', 'al cerrar el bloque')
        finally:
            self._block_depth -= 1
        return ast

    def if_statement(self) -> ASTNode:
        t = self.advance()
        self.expect('(')
        expr = self.expression()
        self.expect(')')
        children = [ASTNode('Condicion', children=[expr]),
                    ASTNode('Entonces', children=[self.statement()])]
        if self.check('else'):
            self.advance()
            children.append(ASTNode('SiNo', children=[self.statement()]))
        return ASTNode('If', children=children, line=t.line, column=t.column)

    def while_statement(self) -> ASTNode:
        t = self.advance()
        self.expect('(')
        cond = self.expression()
        self.expect(')')
        return ASTNode('While', children=[ASTNode('Condicion', children=[cond]),
                                          ASTNode('Cuerpo', children=[self.statement()])],
                       line=t.line, column=t.column)

    def for_statement(self) -> ASTNode:
        t = self.advance()
        self.expect('(')
        start = []
        if self.check(';'):
            self.advance()
        elif self.check(*TYPES):
            start.append(self.declaration())
        else:
            expr = self.expression()
            self.expect(';')
            start.append(expr)
        cond = []
        if not self.check(';'):
            cond.append(self.expression())
        self.expect(';')
        step = []
        if not self.check(')'):
            step.append(self.expression())
        self.expect(')')
        return ASTNode('For', children=[
            ASTNode('Inicio', children=start), ASTNode('Condicion', children=cond),
            ASTNode('Paso', children=step),
            ASTNode('Cuerpo', children=[self.statement()])],
            line=t.line, column=t.column)

    def return_statement(self) -> ASTNode:
        t = self.advance()
        expr = [] if self.check(';') else [self.expression()]
        self.expect(';')
        return ASTNode('Return', children=expr, line=t.line, column=t.column)

    # EXPRESIONES
    def argument_list(self) -> List[ASTNode]:
        args = []
        if not self.check(')'):
            args.append(self.expression())
            while self.check(','):
                self.advance()
                args.append(self.expression())
        return args

    def expression(self) -> ASTNode:
        return self.assignment_expression()

    def assignment_expression(self) -> ASTNode:
        left = self.logical_or()
        if self.check('='):
            eq = self.advance()
            if left.kind != 'Identificador':
                raise self.error('El destino de una asignación debe ser un identificador', eq)
            return ASTNode('Asignacion', left.value, [self.assignment_expression()],
                           left.line, left.column)
        return left

    def logical_or(self) -> ASTNode:
        node = self.logical_and()
        while self.check('||'):
            op = self.advance()
            node = ASTNode('OpBinaria', op.value, [node, self.logical_and()], op.line,
                           op.column)
        return node

    def logical_and(self) -> ASTNode:
        node = self.equality()
        while self.check('&&'):
            op = self.advance()
            node = ASTNode('OpBinaria', op.value, [node, self.equality()], op.line,
                           op.column)
        return node

    def equality(self) -> ASTNode:
        node = self.relational()
        while self.check('==', '!=', '<>'):
            op = self.advance()
            node = ASTNode('OpBinaria', '!=' if op.value == '<>' else op.value,
                           [node, self.relational()], op.line, op.column)
        return node

    def relational(self) -> ASTNode:
        node = self.additive()
        while self.check('<', '<=', '>', '>='):
            op = self.advance()
            node = ASTNode('OpBinaria', op.value, [node, self.additive()], op.line,
                           op.column)
        return node

    def additive(self) -> ASTNode:
        node = self.multiplicative()
        while self.check('+', '-'):
            op = self.advance()
            node = ASTNode('OpBinaria', op.value, [node, self.multiplicative()], op.line,
                           op.column)
        return node

    def multiplicative(self) -> ASTNode:
        node = self.unary()
        while self.check('*', '/', '%'):
            op = self.advance()
            node = ASTNode('OpBinaria', op.value, [node, self.unary()], op.line, op.column)
        return node

    def unary(self) -> ASTNode:
        if self.check('!', '+', '-'):
            op = self.advance()
            return ASTNode('OpUnaria', op.value, [self.unary()], op.line, op.column)
        return self.primary()

    def primary(self) -> ASTNode:
        t = self.current
        if t.type in LITERALS:
            self.advance()
            return ASTNode(LITERALS[t.type], t.value, line=t.line, column=t.column)
        if self.check('true', 'false'):
            self.advance()
            return ASTNode('Entero', '1' if t.value == 'true' else '0',
                           line=t.line, column=t.column)
        if t.type == 'ID':
            self.advance()
            if self.check('('):
                self.advance()
                args = self.argument_list()
                self.expect(')')
                return ASTNode('Llamada', t.value, args, t.line, t.column)
            return ASTNode('Identificador', t.value, line=t.line, column=t.column)
        if self.check('('):
            self.advance()
            expr = self.expression()
            self.expect(')')
            return expr
        raise self.error(f'Se esperaba una expresión pero se encontró {self.describe(t)}')
