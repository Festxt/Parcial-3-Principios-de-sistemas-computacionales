from __future__ import annotations

import argparse
import itertools
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple


@dataclass(frozen=True)
class Transition:
    next_state: str
    write_char: str
    move: str  # 'L' o 'R'


@dataclass
class TuringMachine:
    start: str
    accept: str
    reject: str
    transitions: Dict[Tuple[str, str], List[Transition]]


class TMParseError(Exception):
    def __init__(self, line_no: int, message: str) -> None:
        super().__init__(f"Line {line_no}: {message}")
        self.line_no = line_no
        self.message = message


def parse_tm_file(path: str | Path, allow_nondeterminism: bool = False) -> TuringMachine:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    headers: Dict[str, Tuple[int, str]] = {}
    transitions: Dict[Tuple[str, str], List[Transition]] = {}
    recorded_lines: List[Tuple[int, str, str]] = []

    for line_no, raw in enumerate(lines, start=1):
        code = raw.split("//", 1)[0].strip()
        if not code:
            continue

        if ":" in code and "->" not in code:
            key, val = code.split(":", 1)
            key = key.strip()
            val = val.strip()
            if key not in {"start", "accept", "reject"}:
                raise TMParseError(line_no, f"Unknown header '{key}'.")
            if not val or any(ch.isspace() for ch in val):
                raise TMParseError(line_no, f"Invalid state name '{val}'.")
            headers[key] = (line_no, val)
            continue

        if "->" in code:
            lhs, rhs = code.split("->", 1)
            lhs_parts = lhs.strip().split()
            rhs_parts = rhs.strip().split()
            if len(lhs_parts) != 2 or len(rhs_parts) != 3:
                raise TMParseError(line_no, f"Malformed transition: '{code}'.")

            q, a = lhs_parts
            p, b, d = rhs_parts

            if any(ch.isspace() for ch in q) or any(ch.isspace() for ch in p):
                raise TMParseError(line_no, "State names cannot contain spaces.")
            if len(a) != 1 or len(b) != 1:
                raise TMParseError(line_no, "Tape symbols must be single characters.")
            if d not in {"L", "R"}:
                raise TMParseError(line_no, f"Move must be 'L' or 'R', got '{d}'.")

            pair = (q, a)
            if not allow_nondeterminism and pair in transitions:
                raise TMParseError(line_no, f"Duplicate transition for ({q}, {a}).")

            transitions.setdefault(pair, []).append(Transition(p, b, d))
            recorded_lines.append((line_no, q, p))
            continue

        raise TMParseError(line_no, f"Line is neither a header nor a transition: '{code}'.")

    for req in ("start", "accept", "reject"):
        if req not in headers:
            err_line = len(lines) if lines else 1
            raise TMParseError(err_line, f"Missing required header '{req}'.")

    accept_s = headers["accept"][1]
    reject_s = headers["reject"][1]

    for line_no, q, p in recorded_lines:
        if q == accept_s or q == reject_s:
            raise TMParseError(line_no, f"Transition cannot leave halting state '{q}'.")

    return TuringMachine(
        start=headers["start"][1],
        accept=accept_s,
        reject=reject_s,
        transitions=transitions,
    )


def format_config(tape: Dict[int, str], head: int, state: str) -> str:
    left_non_blank = [i for i in tape if i < head and tape[i] != "_"]
    right_non_blank = [i for i in tape if i > head and tape[i] != "_"]

    start_idx = min(left_non_blank) if left_non_blank else head
    end_idx = max(right_non_blank) if right_non_blank else head

    u = "".join(tape.get(i, "_") for i in range(start_idx, head))
    v = "".join(tape.get(i, "_") for i in range(head, end_idx + 1))
    return f"{u}[{state}]{v}"



# Ejercicio 3: Simulador Determinista


def simulate_dtm(tm: TuringMachine, input_str: str, fuel: int = 10000) -> Tuple[str, int, List[str]]:
    tape: Dict[int, str] = {i: ch for i, ch in enumerate(input_str)}
    head = 0
    state = tm.start
    trace: List[str] = [f"0:{format_config(tape, head, state)}"]

    if state == tm.accept:
        return "ACCEPT", 0, trace
    if state == tm.reject:
        return "REJECT", 0, trace

    for step in range(1, fuel + 1):
        sym = tape.get(head, "_")
        tr_list = tm.transitions.get((state, sym))
        if not tr_list:
            state = tm.reject
            trace.append(f"{step}:{format_config(tape, head, state)}")
            return "REJECT", step, trace

        tr = tr_list[0]
        tape[head] = tr.write_char
        head += -1 if tr.move == "L" else 1
        state = tr.next_state
        trace.append(f"{step}:{format_config(tape, head, state)}")

        if state == tm.accept:
            return "ACCEPT", step, trace
        if state == tm.reject:
            return "REJECT", step, trace

    return "UNKNOWN", fuel, trace


def decides_l_plus_1_ref(s: str) -> bool:
    if s.count("#") != 1:
        return False
    x, y = s.split("#", 1)
    if not x or not y or len(x) != len(y):
        return False
    if not set(x).issubset({"0", "1"}) or not set(y).issubset({"0", "1"}):
        return False
    return int(y, 2) == int(x, 2) + 1


def test_increment(tm_path: str = "increment.tm", max_len: int = 9) -> None:
    tm = parse_tm_file(tm_path, allow_nondeterminism=False)
    total = 0
    in_lang = 0
    disagreements = 0
    max_steps = 0

    for length in range(max_len + 1):
        for tup in itertools.product(("0", "1", "#"), repeat=length):
            s = "".join(tup)
            total += 1
            expected = decides_l_plus_1_ref(s)
            if expected:
                in_lang += 1
            verdict, steps, _ = simulate_dtm(tm, s, fuel=10000)
            max_steps = max(max_steps, steps)
            if (verdict == "ACCEPT") != expected:
                disagreements += 1

    print(f"Tested: {total} | In L+1: {in_lang} | Disagreements: {disagreements} | Max steps: {max_steps}")



# Ejercicio 4: Simulador No Determinista (BFS)


@dataclass(frozen=True)
class NTMNode:
    state: str
    head: int
    tape_items: Tuple[Tuple[int, str], ...]
    parent: Optional["NTMNode"]

    def tape_dict(self) -> Dict[int, str]:
        return dict(self.tape_items)

    def key(self) -> Tuple[str, int, Tuple[Tuple[int, str], ...]]:
        cleaned = tuple(sorted((k, v) for k, v in self.tape_items if v != "_"))
        return (self.state, self.head, cleaned)


def simulate_ntm_bfs(tm: TuringMachine, input_str: str, fuel: int = 10000) -> Tuple[str, int, List[str]]:
    init_tape = tuple(sorted((i, ch) for i, ch in enumerate(input_str) if ch != "_"))
    root = NTMNode(tm.start, 0, init_tape, None)

    queue: deque[NTMNode] = deque([root])
    seen: Set[Tuple[str, int, Tuple[Tuple[int, str], ...]]] = {root.key()}
    explored = 0

    while queue:
        if explored >= fuel:
            return "UNKNOWN", explored, []

        node = queue.popleft()
        explored += 1

        if node.state == tm.accept:
            path: List[NTMNode] = []
            cur: Optional[NTMNode] = node
            while cur is not None:
                path.append(cur)
                cur = cur.parent
            path.reverse()
            trace = [
                f"{idx}: {format_config(n.tape_dict(), n.head, n.state)}"
                for idx, n in enumerate(path)
            ]
            return "ACCEPT", explored, trace

        if node.state == tm.reject:
            continue

        tape_map = node.tape_dict()
        sym = tape_map.get(node.head, "_")
        trs = tm.transitions.get((node.state, sym), [])

        if not trs:
            # Rama rechaza implícitamente al no tener transición
            continue

        for tr in trs:
            new_map = dict(tape_map)
            new_map[node.head] = tr.write_char
            new_head = node.head + (-1 if tr.move == "L" else 1)
            new_items = tuple(sorted((k, v) for k, v in new_map.items() if v != "_"))
            child = NTMNode(tr.next_state, new_head, new_items, node)
            k = child.key()
            if k not in seen:
                seen.add(k)
                queue.append(child)

    return "REJECT", explored, []


def test_third_last(tm_path: str = "third_last.ntm", max_len: int = 10) -> None:
    tm = parse_tm_file(tm_path, allow_nondeterminism=True)
    total = 0
    in_t = 0
    disagreements = 0

    for length in range(max_len + 1):
        for tup in itertools.product(("0", "1"), repeat=length):
            w = "".join(tup)
            total += 1
            expected = len(w) >= 3 and w[-3] == "1"
            if expected:
                in_t += 1
            verdict, _, _ = simulate_ntm_bfs(tm, w, fuel=50000)
            if (verdict == "ACCEPT") != expected:
                disagreements += 1

    print(f"Tested: {total} | In T: {in_t} | Disagreements: {disagreements}")


# Ejercicio 5: Busy Beaver de 2 Estados


@dataclass(frozen=True)
class BBEntry:
    write: int
    move: int  # -1 (L), +1 (R)
    next_state: str


def generate_bb2() -> Iterable[Tuple[str, Dict[Tuple[str, int], BBEntry]]]:
    choices = [
        (w, m_str, m_delta, ns)
        for w in (0, 1)
        for (m_str, m_delta) in (("L", -1), ("R", 1))
        for ns in ("A", "B", "H")
    ]
    for combo in itertools.product(choices, repeat=4):
        code = "".join(f"{w}{m_str}{ns}" for (w, m_str, _, ns) in combo)
        table = {
            ("A", 0): BBEntry(combo[0][0], combo[0][2], combo[0][3]),
            ("A", 1): BBEntry(combo[1][0], combo[1][2], combo[1][3]),
            ("B", 0): BBEntry(combo[2][0], combo[2][2], combo[2][3]),
            ("B", 1): BBEntry(combo[3][0], combo[3][2], combo[3][3]),
        }
        yield code, table


def classify_bb2(
    table: Dict[Tuple[str, int], BBEntry],
    max_steps: int = 1000,
    runaway_rule: bool = False,
) -> Tuple[str, int, int]:
    tape: Dict[int, int] = {}
    head = 0
    state = "A"
    min_visited = 0
    max_visited = 0
    seen: Set[Tuple[str, int, Tuple[Tuple[int, int], ...]]] = set()

    for step in range(1, max_steps + 1):
        cfg = (state, head, tuple(sorted((k, v) for k, v in tape.items() if v == 1)))
        if cfg in seen:
            return "cycle", step - 1, sum(1 for v in tape.values() if v == 1)
        seen.add(cfg)

        if runaway_rule:
            if head > max_visited and tape.get(head, 0) == 0:
                if _escapes_monotonically(table, state, direction=1):
                    return "cycle", step - 1, sum(1 for v in tape.values() if v == 1)
            if head < min_visited and tape.get(head, 0) == 0:
                if _escapes_monotonically(table, state, direction=-1):
                    return "cycle", step - 1, sum(1 for v in tape.values() if v == 1)

        entry = table[(state, tape.get(head, 0))]
        tape[head] = entry.write
        head += entry.move
        state = entry.next_state

        min_visited = min(min_visited, head)
        max_visited = max(max_visited, head)

        if state == "H":
            return "halt", step, sum(1 for v in tape.values() if v == 1)

    return "unknown", max_steps, sum(1 for v in tape.values() if v == 1)


def _escapes_monotonically(
    table: Dict[Tuple[str, int], BBEntry], start_state: str, direction: int
) -> bool:
    cur = start_state
    visited_states: Set[str] = set()
    while True:
        if cur == "H":
            return False
        if cur in visited_states:
            return True
        visited_states.add(cur)
        entry = table[(cur, 0)]
        if entry.move != direction or entry.next_state == "H":
            return False
        cur = entry.next_state


def run_busy_beaver() -> None:
    machines = list(generate_bb2())
    for mode_name, use_rule in [("5.1 Sin regla de huida", False), ("5.2 Con regla de huida", True)]:
        counts = {"halt": 0, "cycle": 0, "unknown": 0}
        best_steps = ("", 0, 0)
        best_ones = ("", 0, 0)
        sample_unknown = ""

        for code, table in machines:
            status, steps, ones = classify_bb2(table, max_steps=1000, runaway_rule=use_rule)
            counts[status] += 1
            if status == "halt":
                if steps > best_steps[1]:
                    best_steps = (code, steps, ones)
                if ones > best_ones[2]:
                    best_ones = (code, steps, ones)
            elif status == "unknown" and not sample_unknown:
                sample_unknown = code

        print(f"--- {mode_name} ---")
        print(f"Conteos: {counts}")
        print(f"Max pasos S(2): {best_steps[1]} (campeón: {best_steps[0]})")
        print(f"Max unos Sigma(2): {best_ones[2]} (campeón: {best_ones[0]})")
        print(f"Ejemplo unknown: {sample_unknown}\n")


# CLI


def main() -> None:
    parser = argparse.ArgumentParser(description="Toolkit de Máquinas de Turing (Parte B)")
    parser.add_argument("tm_file", nargs="?", help="Archivo .tm o .ntm")
    parser.add_argument("input_str", nargs="?", help="Cadena de entrada")
    parser.add_argument("--fuel", type=int, default=10000, help="Límite de pasos/configuraciones")
    parser.add_argument("--trace", action="store_true", help="Mostrar traza paso a paso")
    parser.add_argument("--ntm", action="store_true", help="Ejecutar en modo no determinista (BFS)")
    parser.add_argument("--test-increment", action="store_true", help="Ejecutar test exhaustivo de Ejercicio 3.2")
    parser.add_argument("--test-third-last", action="store_true", help="Ejecutar test exhaustivo de Ejercicio 4.2")
    parser.add_argument("--bb", action="store_true", help="Ejecutar clasificación Busy Beaver 2 estados (Ej. 5)")

    args = parser.parse_args()

    if args.test_increment:
        test_increment()
        return
    if args.test_third_last:
        test_third_last()
        return
    if args.bb:
        run_busy_beaver()
        return

    if args.tm_file is None or args.input_str is None:
        parser.error("Se requiere tm_file e input_str (o una bandera --test-* / --bb).")

    try:
        tm = parse_tm_file(args.tm_file, allow_nondeterminism=args.ntm)
    except TMParseError as err:
        print(f"Error: {err}", file=sys.stderr)
        sys.exit(1)

    if args.ntm:
        verdict, steps, trace = simulate_ntm_bfs(tm, args.input_str, fuel=args.fuel)
    else:
        verdict, steps, trace = simulate_dtm(tm, args.input_str, fuel=args.fuel)

    if args.trace and trace:
        for line in trace:
            print(line)
    print(f"{verdict} after {steps} steps")


    main()