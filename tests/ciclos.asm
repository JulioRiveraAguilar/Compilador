.data
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"
__noret_main: .asciiz "[ERROR DE EJECUCION] La funcion 'main' termino sin retornar un valor"

.text
.globl main
main:
    li $t0, -8
    and $sp, $sp, $t0          # alinea la pila a 8 bytes (para los double)
    move $fp, $sp
    # call main, 0
    jal f_main
    # halt
    li $v0, 10
    syscall
    # func main():
f_main:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -88
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # suma = 0
    li $t0, 0
    sw $t0, -8($fp)
    # i = 0
    li $t0, 0
    sw $t0, -16($fp)
    # L1:
L1:
    # __t1 = i < 5
    lw $t0, -16($fp)
    li $t1, 5
    slt $t0, $t0, $t1
    sw $t0, -24($fp)
    # if_false __t1 goto L2
    lw $t0, -24($fp)
    beq $t0, $zero, L2
    # __t2 = suma + i
    lw $t0, -8($fp)
    lw $t1, -16($fp)
    add $t0, $t0, $t1
    sw $t0, -32($fp)
    # suma = __t2
    lw $t0, -32($fp)
    sw $t0, -8($fp)
    # __t3 = i + 1
    lw $t0, -16($fp)
    li $t1, 1
    add $t0, $t0, $t1
    sw $t0, -40($fp)
    # i = __t3
    lw $t0, -40($fp)
    sw $t0, -16($fp)
    # goto L1
    j L1
    # L2:
L2:
    # j = 2
    li $t0, 2
    sw $t0, -48($fp)
    # L3:
L3:
    # __t4 = j > 0
    lw $t0, -48($fp)
    li $t1, 0
    sgt $t0, $t0, $t1
    sw $t0, -56($fp)
    # if_false __t4 goto L4
    lw $t0, -56($fp)
    beq $t0, $zero, L4
    # __t5 = j - 1
    lw $t0, -48($fp)
    li $t1, 1
    sub $t0, $t0, $t1
    sw $t0, -64($fp)
    # j = __t5
    lw $t0, -64($fp)
    sw $t0, -48($fp)
    # goto L3
    j L3
    # L4:
L4:
    # __t7 = suma == 10
    lw $t0, -8($fp)
    li $t1, 10
    seq $t0, $t0, $t1
    sw $t0, -80($fp)
    # if_false __t7 goto L7
    lw $t0, -80($fp)
    beq $t0, $zero, L7
    # __t8 = j == 0
    lw $t0, -48($fp)
    li $t1, 0
    seq $t0, $t0, $t1
    sw $t0, -88($fp)
    # if_false __t8 goto L7
    lw $t0, -88($fp)
    beq $t0, $zero, L7
    # __t6 = 1
    li $t0, 1
    sw $t0, -72($fp)
    # goto L8
    j L8
    # L7:
L7:
    # __t6 = 0
    li $t0, 0
    sw $t0, -72($fp)
    # L8:
L8:
    # if_false __t6 goto L5
    lw $t0, -72($fp)
    beq $t0, $zero, L5
    # param suma
    addi $sp, $sp, -8
    lw $t0, -8($fp)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # goto L6
    j L6
    # L5:
L5:
    # param 0
    addi $sp, $sp, -8
    li $t0, 0
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # L6:
L6:
    # return 0
    li $v0, 0
    j f_main_ret
    # end_func
    la $a0, __noret_main
    j __error
f_main_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra

# ======================= RUNTIME =======================
# __concat: $a0 = s1, $a1 = s2  ->  $v0 = nueva cadena s1 + s2 (memoria con sbrk)
__concat:
    move $t4, $a0
    move $t5, $a1
    li $t6, 0
    move $t0, $t4
__cc_len1:
    lb $t1, 0($t0)
    beqz $t1, __cc_len2s
    addi $t6, $t6, 1
    addi $t0, $t0, 1
    j __cc_len1
__cc_len2s:
    move $t0, $t5
__cc_len2:
    lb $t1, 0($t0)
    beqz $t1, __cc_alloc
    addi $t6, $t6, 1
    addi $t0, $t0, 1
    j __cc_len2
__cc_alloc:
    addi $a0, $t6, 1
    li $v0, 9
    syscall
    move $t7, $v0
    move $t0, $v0
__cc_cp1:
    lb $t1, 0($t4)
    beqz $t1, __cc_cp2
    sb $t1, 0($t0)
    addi $t0, $t0, 1
    addi $t4, $t4, 1
    j __cc_cp1
__cc_cp2:
    lb $t1, 0($t5)
    sb $t1, 0($t0)
    beqz $t1, __cc_done
    addi $t0, $t0, 1
    addi $t5, $t5, 1
    j __cc_cp2
__cc_done:
    move $v0, $t7
    jr $ra

# __strequal: $a0, $a1  ->  $v0 = 1 si son iguales, 0 si no
__strequal:
    lb $t0, 0($a0)
    lb $t1, 0($a1)
    bne $t0, $t1, __se_no
    beqz $t0, __se_yes
    addi $a0, $a0, 1
    addi $a1, $a1, 1
    j __strequal
__se_yes:
    li $v0, 1
    jr $ra
__se_no:
    li $v0, 0
    jr $ra

# Errores de ejecución: imprimen el mensaje y terminan el programa.
__err_div:
    la $a0, __err_div_msg
    j __error
__err_stack:
    la $a0, __err_stack_msg
    j __error
__error:
    li $v0, 4
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    li $v0, 10
    syscall
