import unittest

from lexer import Lexer
from sintactico import Parser, ASTNode

# PRUEBAS LÉXICAS
class PruebasLexer(unittest.TestCase):
    def test_reconoce_palabras_reservadas_e_identificadores(self):
        tokens, errors = Lexer("int edad = 20;").tokenize()
        self.assertFalse(errors)
        self.assertEqual(
            [(t.type, t.value) for t in tokens],
            [
                ("PR_INT", "int"),
                ("ID", "edad"),
                ("OP_ASSIGN", "="),
                ("INT_LITERAL", "20"),
                ("DELIM_SEMICOLON", ";"),
            ],
        )

    def test_operador_compuesto_es_un_token(self):
        tokens, errors = Lexer("a >= 10").tokenize()
        self.assertFalse(errors)
        self.assertEqual(tokens[1].value, ">=")
        self.assertEqual(tokens[1].type, "OP_REL")

    def test_ignora_comentarios(self):
        tokens, errors = Lexer("int a; // comentario\n/* otro */ a = 2;").tokenize()
        self.assertFalse(errors)
        self.assertEqual([t.value for t in tokens], ["int", "a", ";", "a", "=", "2", ";"])

    def test_detecta_caracter_desconocido(self):
        tokens, errors = Lexer("int a = 2 @ 3;").tokenize()
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].char, "@")
        self.assertEqual(errors[0].line, 1)

    def test_detecta_cadena_sin_cerrar(self):
        _, errors = Lexer('print("hola);').tokenize()
        self.assertTrue(any("sin cerrar" in e.message for e in errors))

# PRUEBAS SINTÁCTICAS
class PruebasParser(unittest.TestCase):
    def parsear(self, codigo):
        tokens, lex_errors = Lexer(codigo).tokenize()
        self.assertFalse(lex_errors)
        return Parser(tokens).parse()

    def test_declaracion_y_asignacion(self):
        ast, errors = self.parsear("int edad = 20; edad = edad + 1;")
        self.assertFalse(errors)
        self.assertEqual(ast.kind, "Programa")
        self.assertEqual(len(ast.children), 2)
        self.assertIsInstance(ast.children[0], ASTNode)
        self.assertEqual(ast.children[0].kind, "Declaracion")
        self.assertEqual(ast.children[1].kind, "Asignacion")

    def test_precedencia_multiplicacion_antes_de_suma(self):
        ast, errors = self.parsear("int x = 2 + 3 * 4;")
        self.assertFalse(errors)
        expr = ast.children[0].children[0].children[0]
        self.assertEqual(expr.kind, "OpBinaria")
        self.assertEqual(expr.value, "+")
        self.assertEqual(expr.children[1].value, "*")

    def test_if_else(self):
        ast, errors = self.parsear('if (x >= 1) print("si"); else print("no");')
        self.assertFalse(errors)
        self.assertEqual(ast.children[0].kind, "If")

    def test_while_y_bloque(self):
        ast, errors = self.parsear("while (x < 3) { x = x + 1; }")
        self.assertFalse(errors)
        self.assertEqual(ast.children[0].kind, "While")
        self.assertEqual(ast.children[0].children[1].children[0].kind, "Bloque")

    def test_reporte_error_sintactico(self):
        ast, errors = self.parsear("int edad = ;")
        self.assertTrue(errors)
        self.assertEqual(ast.kind, "Programa")

    def test_recupera_y_reporta_mas_de_un_error(self):
        codigo = "int edad = ;\nfloat precio = 3.5;\nint cantidad = ;\nprint(precio);"
        ast, errors = self.parsear(codigo)
        self.assertGreaterEqual(len(errors), 2)
        self.assertGreaterEqual(len(ast.children), 2)

    def test_funcion_con_parametros_y_return(self):
        ast, errors = self.parsear("int suma(int a, int b) { return a + b; }")
        self.assertFalse(errors)
        f = ast.children[0]
        self.assertEqual(f.kind, 'Funcion')
        self.assertEqual(f.value, 'suma')
        self.assertEqual(len(f.children[1].children), 2)
        self.assertEqual(f.children[2].children[0].kind, 'Return')

    def test_llamada_como_expresion_y_sentencia(self):
        ast, errors = self.parsear('int x = suma(2, 3); suma(x, 1);')
        self.assertFalse(errors)
        self.assertEqual(ast.children[0].children[0].children[0].kind, 'Llamada')
        self.assertEqual(ast.children[1].kind, 'LlamadaSentencia')

    def test_for_con_declaracion_y_actualizacion(self):
        ast, errors = self.parsear('for (int i = 0; i < 3; i = i + 1) print(i);')
        self.assertFalse(errors)
        self.assertEqual(ast.children[0].kind, 'For')
        self.assertEqual(ast.children[0].children[0].children[0].kind, 'Declaracion')
        self.assertEqual(ast.children[0].children[2].children[0].kind, 'AsignacionExpr')

    def test_for_con_partes_vacias(self):
        ast, errors = self.parsear('for (;;) { return; }')
        self.assertFalse(errors)
        self.assertEqual(ast.children[0].kind, 'For')
        self.assertEqual(ast.children[0].children[-1].children[0].kind, 'Bloque')

    def test_asignacion_asociativa_por_derecha(self):
        ast, errors = self.parsear('int a = 0; int b = 0; a = b = 5;')
        self.assertFalse(errors)
        self.assertEqual(ast.children[2].children[0].kind, 'AsignacionExpr')
        self.assertEqual(ast.children[2].children[0].value, 'b')

    def test_asignacion_invalida_en_expresion(self):
        _, errors = self.parsear('int a = (1 + 2) = 3;')
        self.assertTrue(errors)

    def test_error_en_parametro_y_recuperacion(self):
        _, errors = self.parsear('int f(int) { return 1; } int correcto = 2;')
        self.assertTrue(errors)

    def test_if_else_mas_cercano(self):
        ast, errors = self.parsear('if (true) if (false) print(1); else print(2);')
        self.assertFalse(errors)
        exterior = ast.children[0]
        self.assertEqual(len(exterior.children), 2)
        interior = exterior.children[1].children[0]
        self.assertEqual(len(interior.children), 3)

    def test_retorno_vacio(self):
        ast, errors = self.parsear('int f() { return; }')
        self.assertFalse(errors)
        self.assertEqual(ast.children[0].children[2].children[0].kind, 'Return')

    def test_posicion_de_origen_en_ast(self):
        ast, errors = self.parsear("int edad = 20;")
        self.assertFalse(errors)
        self.assertEqual(ast.children[0].line, 1)
        self.assertGreater(ast.children[0].column, 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
