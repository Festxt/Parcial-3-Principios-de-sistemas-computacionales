start: q_start
accept: t
reject: r

// 1. Validación de formato: {0,1}+ # {0,1}+
q_start 0-> q_x 0 R
q_start 1-> q_x 1 R
q_start #-> r # R
q_start _-> r _ R

q_x 0-> q_x 0 R
q_x 1-> q_x 1 R
q_x #-> q_hash # R
q_x _-> r _ R

q_hash 0-> q_y 0 R
q_hash 1-> q_y 1 R
q_hash #-> r # R
q_hash _-> r _ R

q_y 0-> q_y 0 R
q_y 1-> q_y 1 R
q_y #-> r # R
q_y _-> q_seek_y1 _ L

// 2. Buscar bit más a la derecha de y sin marcar (acarreo = 1)
q_seek_y1 X-> q_seek_y1 X L
q_seek_y1 0-> q_to_x_y0_c1 X L
q_seek_y1 1-> q_to_x_y1_c1 X L
q_seek_y1 #-> r # L

// Buscar bit más a la derecha de y sin marcar (acarreo = 0)
q_seek_y0 X-> q_seek_y0 X L
q_seek_y0 0-> q_to_x_y0_c0 X L
q_seek_y0 1-> q_to_x_y1_c0 X L
q_seek_y0 #-> r # L

// 3. Cruzar '#' hacia x
q_to_x_y0_c1 0-> q_to_x_y0_c1 0 L
q_to_x_y0_c1 1-> q_to_x_y0_c1 1 L
q_to_x_y0_c1 X-> q_to_x_y0_c1 X L
q_to_x_y0_c1 #-> q_match_y0_c1 # L

q_to_x_y1_c1 0-> q_to_x_y1_c1 0 L
q_to_x_y1_c1 1-> q_to_x_y1_c1 1 L
q_to_x_y1_c1 X-> q_to_x_y1_c1 X L
q_to_x_y1_c1 #-> q_match_y1_c1 # L

q_to_x_y0_c0 0-> q_to_x_y0_c0 0 L
q_to_x_y0_c0 1-> q_to_x_y0_c0 1 L
q_to_x_y0_c0 X-> q_to_x_y0_c0 X L
q_to_x_y0_c0 #-> q_match_y0_c0 # L

q_to_x_y1_c0 0-> q_to_x_y1_c0 0 L
q_to_x_y1_c0 1-> q_to_x_y1_c0 1 L
q_to_x_y1_c0 X-> q_to_x_y1_c0 X L
q_to_x_y1_c0 #-> q_match_y1_c0 # L

// 4. Emparejar bit de x con bit de y y acarreo
q_match_y0_c1 X-> q_match_y0_c1 X L
q_match_y0_c1 0-> q_ret_c0 X R
q_match_y0_c1 1-> r 1 L
q_match_y0_c1 _-> r _ R

q_match_y1_c1 X-> q_match_y1_c1 X L
q_match_y1_c1 1-> q_ret_c1 X R
q_match_y1_c1 0-> r 0 L
q_match_y1_c1 _-> r _ R

q_match_y0_c0 X-> q_match_y0_c0 X L
q_match_y0_c0 0-> q_ret_c0 X R
q_match_y0_c0 1-> r 1 L
q_match_y0_c0 _-> q_verify_end_c0 _ R

q_match_y1_c0 X-> q_match_y1_c0 X L
q_match_y1_c0 1-> q_ret_c0 X R
q_match_y1_c0 0-> r 0 L
q_match_y1_c0 _-> q_verify_end_c0 _ R

// 5. Regresar al final de y
q_ret_c1 0-> q_ret_c1 0 R
q_ret_c1 1-> q_ret_c1 1 R
q_ret_c1 X-> q_ret_c1 X R
q_ret_c1 #-> q_ret_c1 # R
q_ret_c1 _-> q_seek_y1 _ L

q_ret_c0 0-> q_ret_c0 0 R
q_ret_c0 1-> q_ret_c0 1 R
q_ret_c0 X-> q_ret_c0 X R
q_ret_c0 #-> q_ret_c0 # R
q_ret_c0 _-> q_seek_y0 _ L

// 6. Verificar que no queden bits sin marcar en y
q_verify_end_c0 _-> q_verify_end_c0 _ R
q_verify_end_c0 X-> q_verify_end_c0 X R
q_verify_end_c0 #-> q_verify_end_c0 # R
q_verify_end_c0 0-> r 0 R
q_verify_end_c0 1-> r 1 R
q_verify_end_c0 _-> t _ R
