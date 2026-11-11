from typing import List, Optional, Tuple

from lexer import Token

# ESTRUCTURAS DE DATOS
class ASTNode:

    def __init__(self, kind: str, value: Optional[str] = None,
                 children: Optional[List['ASTNode']] = None,
                 line: int = 0, column: int = 0):
        self.kind = kind
        self.value = value
        self.children = children or []
        self.line = line
        self.column = column

    def pretty(self, prefix: str = "", is_last: bool = True,
               is_root: bool = True) -> str:

        label = self.kind if self.value is None else f"{self.kind}: {self.value}"
        if is_root:
            lines, child_prefix = [label], ""
        else:
            lines = [prefix + ("└── " if is_last else "├── ") + label]
            child_prefix = prefix + ("    " if is_last else "│   ")
        for i, child in enumerate(self.children):
            lines.append(child.pretty(child_prefix, i == len(self.children) - 1, False))
        return "\n".join(lines)

class ParseError(Exception):

    def __init__(self, message: str, line: int, column: int):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

# CONSTANTES DE LA GRAMÁTICA
LITERALS = {
    'INT_LITERAL': 'Entero',
    'FLOAT_LITERAL': 'Flotante',
    'STRING_LITERAL': 'Cadena',
}
TYPES = {'int', 'float', 'double', 'char', 'boolean', 'str'}
STATEMENT_START = TYPES | {'if', 'while', 'for', 'return', 'print', '{'}

# ANALIZADOR SINTÁCTICO
class Parser:

    def __init__(self, tokens: List[Token]):
        last = tokens[-1] if tokens else Token('EOF', '', 1, 0)
        eof = Token('EOF', '', last.line, last.column + len(last.value))
        self.tokens = list(tokens) + [eof]
        self.pos = 0
        self.errors: List[ParseError] = []
        self._block_depth = 0

    # UTILIDADES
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
        return 'fin de archivo' if tok.type == 'EOF' else f"'{tok.value}'"

    def error(self, message: str, tok: Optional[Token] = None) -> ParseError:
        tok = tok or self.current
        return ParseError(message, tok.line, tok.column)

    def expect(self, value: str, context: str = '') -> Token:
        if self.check(value):
            return self.advance()
        msg = (f"Se esperaba '{value}'{' ' + context if context else ''} "
               f"pero se encontró {self.describe(self.current)}")
        if value in (';', ')') and self.pos > 0:
            prev = self.tokens[self.pos - 1]
            raise ParseError(msg, prev.line, prev.column + len(prev.value))
        raise self.error(msg)

    def expect_id(self, context: str = '') -> Token:
        if self.current.type == 'ID':
            return self.advance()
        raise self.error(
            f"Se esperaba un identificador{' ' + context if context else ''} "
            f"pero se encontró {self.describe(self.current)}"
        )

    def _starts_statement(self) -> bool:
        return self.current.type == 'ID' or self.check(*STATEMENT_START)

    # RECUPERACIÓN DE ERRORES
    def synchronize(self, start_pos: Optional[int] = None):

        if self.at_end():
            return
        if start_pos is None:
            start_pos = self.pos

        if self.check('}'):
            if self._block_depth == 0:
                self.advance()
            return

        if self.check(';'):
            self.advance()
            return

        if self.pos > start_pos and self._starts_statement():
            return

        if self.pos == start_pos:
            self.advance()

        while not self.at_end():
            if self.check(';'):
                self.advance()
                return
            if self.check('}'):
                if self._block_depth == 0:
                    self.advance()
                return
            if self._starts_statement():
                return
            self.advance()

    # ANÁLISIS DEL PROGRAMA
    def parse(self) -> Tuple[ASTNode, List[ParseError]]:
        program = ASTNode('Programa')
        while not self.at_end():
            start = self.pos
            try:
                program.children.append(self.statement())
            except ParseError as exc:
                self.errors.append(exc)
                self.synchronize(start)
        return program, self.errors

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
        if self.check('print'):
            return self.print_statement()
        if self.check('{'):
            return self.block()
        if self.check(*TYPES):
            if self.peek().type == 'ID' and self.peek(2).value == '(':
                return self.function_declaration()
            return self.declaration()
        if self.current.type == 'ID':
            if self.peek().value == '(':
                call = self.call()
                self.expect(';', 'al finalizar la llamada')
                return ASTNode('LlamadaSentencia', children=[call],
                               line=call.line, column=call.column)
            return self.assignment()
        raise self.error(f"Sentencia no válida: se encontró {self.describe(self.current)}")

    def function_declaration(self) -> ASTNode:
        tipo = self.advance()
        ident = self.expect_id('en la función')
        self.expect('(', 'después del nombre de la función')
        params = []
        if not self.check(')'):
            params.append(self.parameter())
            while self.check(','):
                self.advance()
                params.append(self.parameter())
        self.expect(')', 'al cerrar los parámetros')
        if not self.check('{'):
            raise self.error("Se esperaba '{' al iniciar el cuerpo de la función")
        body = self.block()
        return ASTNode('Funcion', ident.value, [
            ASTNode('Tipo', tipo.value, line=tipo.line, column=tipo.column),
            ASTNode('Parametros', children=params, line=ident.line, column=ident.column),
            body,
        ], tipo.line, tipo.column)

    def parameter(self) -> ASTNode:
        if not self.check(*TYPES):
            raise self.error(f"Se esperaba un tipo de parámetro pero se encontró "
                             f"{self.describe(self.current)}")
        tipo = self.advance()
        ident = self.expect_id('en los parámetros')
        return ASTNode('Parametro', ident.value, [
            ASTNode('Tipo', tipo.value, line=tipo.line, column=tipo.column)
        ], ident.line, ident.column)

    def declaration(self) -> ASTNode:
        tipo = self.advance()
        items = [self.declarator()]
        while self.check(','):
            self.advance()
            items.append(self.declarator())
        self.expect(';', 'al finalizar la declaración')
        return ASTNode('Declaracion', tipo.value, items, tipo.line, tipo.column)

    def declarator(self) -> ASTNode:
        ident = self.expect_id('en la declaración')
        initial = []
        if self.check('='):
            self.advance()
            initial.append(self.expression())
        return ASTNode('Declarador', ident.value, initial, ident.line, ident.column)

    def assignment(self) -> ASTNode:
        ident = self.expect_id()
        self.expect('=', 'en la asignación')
        value = self.expression()
        self.expect(';', 'al finalizar la asignación')
        return ASTNode('Asignacion', ident.value, [value], ident.line, ident.column)

    def print_statement(self) -> ASTNode:
        tok = self.advance()
        self.expect('(', "después de 'print'")
        expr = self.expression()
        self.expect(')', "al cerrar 'print'")
        self.expect(';', "después de 'print'")
        return ASTNode('Imprimir', children=[expr], line=tok.line, column=tok.column)

    def block(self) -> ASTNode:
        tok = self.expect('{')
        node = ASTNode('Bloque', line=tok.line, column=tok.column)
        self._block_depth += 1
        try:
            while not self.at_end() and not self.check('}'):
                start = self.pos
                try:
                    node.children.append(self.statement())
                except ParseError as exc:
                    self.errors.append(exc)
                    self.synchronize(start)
            self.expect('}', 'al cerrar el bloque')
            return node
        finally:
            self._block_depth -= 1

    def if_statement(self) -> ASTNode:
        tok = self.advance()
        self.expect('(', "después de 'if'")
        cond = self.expression()
        self.expect(')', "al cerrar la condición del 'if'")
        children = [ASTNode('Condicion', children=[cond]),
                    ASTNode('Entonces', children=[self.statement()])]
        if self.check('else'):
            self.advance()
            children.append(ASTNode('SiNo', children=[self.statement()]))
        return ASTNode('If', children=children, line=tok.line, column=tok.column)

    def while_statement(self) -> ASTNode:
        tok = self.advance()
        self.expect('(', "después de 'while'")
        cond = self.expression()
        self.expect(')', "al cerrar la condición del 'while'")
        body = self.statement()
        return ASTNode('While', children=[ASTNode('Condicion', children=[cond]),
                                          ASTNode('Cuerpo', children=[body])],
                       line=tok.line, column=tok.column)

    def for_statement(self) -> ASTNode:
        tok = self.advance()
        self.expect('(', "después de 'for'")
        if self.check(';'):
            self.advance()
            init = ASTNode('Inicializacion')
        elif self.check(*TYPES):
            init = ASTNode('Inicializacion', children=[self.declaration()])
        else:
            inicial = self.expression()
            self.expect(';', 'en la inicialización del for')
            init = ASTNode('Inicializacion', children=[inicial])

        condition = []
        if not self.check(';'):
            condition.append(self.expression())
        self.expect(';', 'en la condición del for')

        update = []
        if not self.check(')'):
            update.append(self.expression())
        self.expect(')', 'al cerrar el for')
        body = self.statement()
        return ASTNode('For', children=[
            init,
            ASTNode('Condicion', children=condition),
            ASTNode('Actualizacion', children=update),
            ASTNode('Cuerpo', children=[body]),
        ], line=tok.line, column=tok.column)

    def return_statement(self) -> ASTNode:
        tok = self.advance()
        value = []
        if not self.check(';'):
            value.append(self.expression())
        self.expect(';', "al finalizar 'return'")
        return ASTNode('Return', children=value, line=tok.line, column=tok.column)

    def call(self) -> ASTNode:
        ident = self.expect_id('en la llamada')
        self.expect('(', 'después del nombre de la función')
        args = []
        if not self.check(')'):
            args.append(self.expression())
            while self.check(','):
                self.advance()
                args.append(self.expression())
        self.expect(')', 'al cerrar los argumentos')
        return ASTNode('Llamada', ident.value, args, ident.line, ident.column)

    # EXPRESIONES
    def expression(self) -> ASTNode:
        return self.assignment_expression()

    def assignment_expression(self) -> ASTNode:
        left = self.logical_or()
        if self.check('='):
            op = self.advance()
            if left.kind != 'Identificador':
                raise self.error('El destino de una asignación debe ser un identificador', op)
            right = self.assignment_expression()
            return ASTNode('AsignacionExpr', left.value, [right], left.line, left.column)
        return left

    def logical_or(self) -> ASTNode:
        node = self.logical_and()
        while self.check('||'):
            op = self.advance()
            node = ASTNode('OpBinaria', op.value, [node, self.logical_and()], op.line, op.column)
        return node

    def logical_and(self) -> ASTNode:
        node = self.equality()
        while self.check('&&'):
            op = self.advance()
            node = ASTNode('OpBinaria', op.value, [node, self.equality()], op.line, op.column)
        return node

    def equality(self) -> ASTNode:
        node = self.relational()
        while self.check('==', '!=', '<>'):
            op = self.advance()
            node = ASTNode('OpBinaria', op.value, [node, self.relational()], op.line, op.column)
        return node

    def relational(self) -> ASTNode:
        node = self.additive()
        while self.check('<', '<=', '>', '>='):
            op = self.advance()
            node = ASTNode('OpBinaria', op.value, [node, self.additive()], op.line, op.column)
        return node

    def additive(self) -> ASTNode:
        node = self.multiplicative()
        while self.check('+', '-'):
            op = self.advance()
            node = ASTNode('OpBinaria', op.value, [node, self.multiplicative()], op.line, op.column)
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
        tok = self.current
        if tok.type in LITERALS:
            self.advance()
            return ASTNode(LITERALS[tok.type], tok.value, line=tok.line, column=tok.column)
        if self.check('true', 'false'):
            self.advance()
            return ASTNode('Booleano', tok.value, line=tok.line, column=tok.column)
        if tok.type == 'ID':
            if self.peek().value == '(':
                return self.call()
            self.advance()
            return ASTNode('Identificador', tok.value, line=tok.line, column=tok.column)
        if self.check('('):
            self.advance()
            expr = self.expression()
            self.expect(')', 'al cerrar la expresión')
            return expr
        raise self.error(f"Se esperaba una expresión pero se encontró {self.describe(tok)}")
