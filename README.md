# Parcial-3-Principios-de-sistemas-computacionales
Parcial 3 Juan Felipe Sanchez Principios de sistemas computacionales Pontificia Universidad Javeriana

# Ejercicio 3.1: Simulador determinista
python3 tm_toolkit.py zeros_ones.tm 0011 --trace
python3 tm_toolkit.py zeros_ones.tm ""
python3 tm_toolkit.py zeros_ones.tm 0101
python3 tm_toolkit.py zeros_ones.tm 0001
python3 tm_toolkit.py zeros_ones.tm 10
python3 tm_toolkit.py loop3.tm 0101

# Ejercicio 3.2: Prueba exhaustiva de increment.tm
python3 tm_toolkit.py --test-increment

# Ejercicio 4.1: Simulador no determinista (BFS)
python3 tm_toolkit.py contains11.ntm 0110 --ntm --trace
python3 tm_toolkit.py contains11.ntm 0100 --ntm

# Ejercicio 4.2: Prueba exhaustiva de third_last.ntm
python3 tm_toolkit.py --test-third-last

# Ejercicio 5: Busy Beaver de 2 estados
python3 tm_toolkit.py --bb
