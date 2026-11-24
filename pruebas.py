import unittest

from lexer import Lexer
from sintactico import Parser
from semantico import SemanticAnalyzer
from intermedio import IntermediateCodeGenerator
from mips import MipsGenerator
from main import compile_source


def analyze(code):
    tokens, errs = Lexer(code).tokenize()
    if errs:
        return None, None, errs
    ast, errs = Parser(tokens).parse()
    if errs:
        return ast, None, errs
    analyzer = SemanticAnalyzer()
    table, errs = analyzer.analyze(ast)
    return ast, table, errs


def compile_ok(code):
    r = compile_source(code)
    assert 'assembly' in r, {k: v for k, v in r.items() if k.endswith('errors')}
    return r


class TestLexer(unittest.TestCase):
    def test_reservadas(self):
        tokens, errors = Lexer('int entero; float decimal; void f() {}').tokenize()
        self.assertFalse(errors)
        self.assertIn('PR_INT', [t.type for t in tokens])
        self.assertIn('PR_FLOAT', [t.type for t in tokens])
        self.assertIn('PR_VOID', [t.type for t in tokens])

    def test_posiciones(self):
        tokens, _ = Lexer('int a;\nfloat b;').tokenize()
        self.assertEqual((tokens[3].line, tokens[3].column), (2, 1))

    def test_operador_largo(self):
        tokens, _ = Lexer('a >= b;').tokenize()
        self.assertEqual(tokens[1].value, '>=')

    def test_errores(self):
        _, errors = Lexer('int a = 1 @ 2;').tokenize()
        self.assertEqual((len(errors), errors[0].char), (1, '@'))

    def test_comentarios(self):
        tokens, errors = Lexer('/*hola\nmundo*/ int a; //linea').tokenize()
        self.assertFalse(errors)
        self.assertEqual(tokens[0].line, 2)

    def test_cadena_sin_cerrar(self):
        _, errs = Lexer('print("falta);').tokenize()
        self.assertTrue(any('sin cerrar' in e.message for e in errs))


class TestParser(unittest.TestCase):
    def test_if(self):
        ast, _, err = analyze('int a = 1; if (a) { a = 2; } else a = 3;')
        self.assertFalse(err)
        self.assertEqual(ast.children[1].kind, 'If')

    def test_funcion(self):
        ast, _, err = analyze('int sumar(int a, int b) { return a + b; }')
        self.assertFalse(err)
        self.assertEqual(ast.children[0].kind, 'Funcion')
        self.assertEqual(len(ast.children[0].children[0].children), 2)

    def test_for(self):
        ast, _, err = analyze('for (int i = 0; i < 3; i = i + 1) {}')
        self.assertFalse(err)
        self.assertEqual(ast.children[0].kind, 'For')

    def test_varios_errores(self):
        tok, _ = Lexer('int x = ;\nint y = ;\nint z = 1;').tokenize()
        ast, errors = Parser(tok).parse()
        self.assertEqual(len(errors), 2)
        self.assertEqual(len(ast.children), 1)

    def test_error_operador(self):
        _, _, errors = analyze('int x = 2 + ;')
        self.assertTrue(errors)

    def test_alias_print(self):
        ast, _, err = analyze('print(5);')
        self.assertFalse(err)
        self.assertEqual(ast.children[0].children[0].value, 'imprimir')


class TestSemantico(unittest.TestCase):
    def test_sombreado(self):
        _, table, errs = analyze('int a; { float a; } a = 2;')
        self.assertFalse(errs)
        self.assertEqual(len([s for s in table.all_symbols if s.name == 'a']), 2)

    def test_redeclaracion(self):
        _, _, errs = analyze('int a; int a;')
        self.assertTrue(any('ya fue declarada' in e.message for e in errs))

    def test_fuera_ambito(self):
        _, _, errs = analyze('{ int a; } a = 2;')
        self.assertTrue(any('no está declarada' in e.message for e in errs))

    def test_tipo_incompatible(self):
        _, _, errs = analyze('int a = 3.5;')
        self.assertTrue(any('No se puede asignar' in e.message for e in errs))

    def test_promocion(self):
        _, _, errs = analyze('float f = 3;')
        self.assertFalse(errs)

    def test_errores_no_cascada(self):
        _, _, errs = analyze('int a; a = (z + 1) * 2;')
        self.assertEqual(len(errs), 1)

    def test_argumentos(self):
        _, _, errs = analyze('int f(int x) { return x; } f(1, 2);')
        self.assertTrue(any('espera 1 argumentos' in e.message for e in errs))

    def test_funcion_no_existe(self):
        _, _, errs = analyze('desconocida(3);')
        self.assertTrue(errs)

    def test_return_fuera(self):
        _, _, errs = analyze('return 5;')
        self.assertTrue(any('fuera' in e.message for e in errs))

    def test_return_tipo(self):
        _, _, errs = analyze('int f() { return "hola"; }')
        self.assertTrue(any('debe retornar' in e.message for e in errs))

    def test_for_ambito(self):
        _, _, errs = analyze('for (int i=0; i<1; i=i+1) {} i = 2;')
        self.assertTrue(errs)

    def test_condicion(self):
        _, _, errs = analyze('if ("hola") {}')
        self.assertTrue(any('debe ser numérica' in e.message for e in errs))

    def test_void(self):
        _, _, errs = analyze('void f() { return; } int main() { f(); return 0; }')
        self.assertFalse(errs)

    def test_recursion(self):
        _, _, errs = analyze('int f(int n) { if (n) return f(n-1); return 1; }')
        self.assertFalse(errs)

    def test_funcion_adelantada(self):
        _, _, errs = analyze('int main() { return f(); } int f() { return 4; }')
        self.assertFalse(errs)

    def test_funcion_anidada(self):
        _, _, errs = analyze('int main() { int f() { return 1; } return 0; }')
        self.assertTrue(any('ámbito global' in e.message for e in errs))

    def test_sombreado_parametro_error(self):
        _, _, errs = analyze('int f(int x) { int x; return 0; }')
        self.assertTrue(any('declarada' in e.message for e in errs))


class TestIntermedio(unittest.TestCase):
    def test_call(self):
        r = compile_ok('int f(int x) { return x; } int main(){ return f(2); }')
        self.assertTrue(any(q.op == 'func' and q.arg1 == 'f' for q in r['code']))
        self.assertTrue(any(q.op == 'call' and q.arg1 == 'f' for q in r['code']))

    def test_conversion(self):
        r = compile_ok('float a = 2;')
        self.assertIn('itof', [q.op for q in r['code']])

    def test_loop(self):
        r = compile_ok('int x=0; while (x<3) {x=x+1;}')
        self.assertTrue(any(q.op == 'if_false' for q in r['code']))
        self.assertTrue(any(q.op == 'goto' for q in r['code']))

    def test_for(self):
        r = compile_ok('int x=0; for (int i=0; i<3; i=i+1) x=x+i;')
        self.assertTrue(any(q.op == 'label' for q in r['code']))

    def test_neg(self):
        r = compile_ok('int x = -5;')
        self.assertTrue(any(q.op == 'neg' for q in r['code']))

    def test_shortcircuit(self):
        r = compile_ok('int x=0; if (x != 0 && (10/x > 2)) x=3;')
        operations = [q.op for q in r['code']]
        self.assertIn('if_false', operations)
        self.assertNotIn('&&', operations)

    def test_renombrado(self):
        r = compile_ok('int x=1; {int x=2; imprimir(x);} imprimir(x);')
        self.assertTrue(any(q.result == 'x.1' for q in r['code']))

    def test_imprimir(self):
        r = compile_ok('print(123);')
        self.assertTrue(any(q.op == 'call' and q.arg1 == 'imprimir' for q in r['code']))

    def test_cadena(self):
        r = compile_ok('string x = "a" + "b"; imprimir(x);')
        self.assertTrue(any(q.op == '+' for q in r['code']))


class TestMips(unittest.TestCase):
    def test_secciones(self):
        r = compile_ok('int x=3;')
        self.assertIn('.text', r['assembly'])
        self.assertIn('.data', r['assembly'])
        self.assertIn('g_x: .space 8', r['assembly'])

    def test_aritmetica(self):
        r = compile_ok('int x=2+3*4-5;')
        asm = r['assembly']
        self.assertIn('mul $t0, $t0, $t1', asm)
        self.assertIn('add $t0, $t0, $t1', asm)
        self.assertIn('sub $t0, $t0, $t1', asm)

    def test_division_guard(self):
        asm = compile_ok('int x=10/2;')['assembly']
        self.assertIn('beq $t1, $zero, __err_div', asm)
        self.assertIn('mflo $t0', asm)

    def test_modulo(self):
        asm = compile_ok('int x=10%3;')['assembly']
        self.assertIn('mfhi $t0', asm)

    def test_comparacion(self):
        asm = compile_ok('int x=2<3;')['assembly']
        self.assertIn('slt $t0, $t0, $t1', asm)

    def test_neg(self):
        asm = compile_ok('int x=-5;')['assembly']
        self.assertIn('sub $t0, $zero, $t0', asm)

    def test_branch(self):
        asm = compile_ok('int x=1; if (x) {x=2;}')['assembly']
        self.assertIn('beq $t0, $zero, L', asm)

    def test_entrada_recursion(self):
        r = compile_ok('int fact(int n) {if(n<=1) return 1; return n*fact(n-1);} '
                       'int main(){imprimir(fact(4));return 0;}')
        asm = r['assembly']
        self.assertIn('jal f_fact', asm)
        self.assertIn('f_fact_ret:', asm)

    def test_float(self):
        asm = compile_ok('float f=2.5+3.1; imprimir(f);')['assembly']
        self.assertIn('add.d $f0, $f0, $f2', asm)
        self.assertIn('li $v0, 3', asm)

    def test_string(self):
        asm = compile_ok('string s="a"+"b"; imprimir(s);')['assembly']
        self.assertIn('jal __concat', asm)
        self.assertIn('li $v0, 4', asm)

    def test_division_float(self):
        asm = compile_ok('float f=2.0/3.0;')['assembly']
        self.assertIn('div.d', asm)

    def test_float_condicion(self):
        asm = compile_ok('if (0.0) {}')['assembly']
        self.assertIn('bc1t L', asm)


if __name__ == '__main__':
    unittest.main()
