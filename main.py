# CSL-327 Lab Project - custom 16-bit processor (Python version)
# assembler (pass 1 + pass 2), simulator with trace, counters and graphs
#
# run one program:   python main.py programs/p2.asm
# run everything:    python main.py all

import sys
import os
import matplotlib.pyplot as plt

# ---------- group values (Group 18) ----------
# a and b are the last three digits of the enrollment numbers
# (01-134242-016 -> 16, 01-134242-073 -> 73), S is the key given in the brief
A = 16
B = 73
S = 5
T = A + B + S               # T = 94
K = T % 16                  # opcode key = 14 (E in hex)
EXTRA_ROW = T % 7           # row 3 of the extra instruction table = XOR
PROGRAM2_OPTION = T % 5     # option 4 = sum of the first N even numbers
PROGRAM3_OPTION = (T + B) % 5   # option 2 = smallest element of the array
N = 5 + (A % 6)             # loop count = 9 (used in the programs)
M = 2 + (B % 3)             # memory cost = 3 cycles
MEM_SIZE = 256

# instruction names in order, opcode = (K + index) % 16
names = ["HLT", "LDI", "LD", "ST", "LDX", "STX", "MOV", "ADD",
         "SUB", "CMP", "JMP", "JZ", "JNZ", "JN", "XOR", "DEC"]


def opcode_of(index):
    return (K + index) % 16


def index_of_opcode(op):
    for i in range(16):
        if opcode_of(i) == op:
            return i
    return -1


# 0 = none, 1 = immediate (rd, value), 2 = register (rd, rs), 3 = jump, 4 = only rd
def format_of(name):
    if name == "HLT":
        return 0
    if name in ("LDI", "LD", "ST"):
        return 1
    if name in ("JMP", "JZ", "JNZ", "JN"):
        return 3
    if name == "DEC":
        return 4
    return 2


# ---------- assembler: pass 1 ----------
# finds labels, saves DATA values, collects the instruction lines
def pass1(filename):
    code = []        # instruction lines (no labels, no comments)
    source = []      # the same lines as written in the file (for the listing)
    labels = {}      # label -> address
    data = []        # (address, value) from DATA lines
    address = 0

    with open(filename) as f:
        lines = f.readlines()

    for line_no, line in enumerate(lines, 1):
        text = line.split(";")[0].strip()            # remove comment
        line = text.upper()
        if line == "":
            continue

        # DATA line, example: DATA 128: 16, 73
        if line.startswith("DATA "):
            if ":" not in line:
                raise ValueError(f"Line {line_no}: DATA needs a colon")
            first, rest = line[5:].split(":", 1)
            try:
                addr = int(first)
                values = [int(v) for v in rest.replace(",", " ").split()]
            except ValueError:
                raise ValueError(f"Line {line_no}: bad DATA line")
            if addr < 0 or addr + len(values) > MEM_SIZE:
                raise ValueError(f"Line {line_no}: DATA is outside memory")
            for v in values:
                data.append((addr, v))
                addr += 1
            continue

        # label, example: loop: ADD R1, R2
        if ":" in line:
            label, line = line.split(":", 1)
            label = label.strip()
            line = line.strip()
            if label in labels:
                raise ValueError(f"Line {line_no}: label {label} used twice")
            labels[label] = address
            if line == "":       # label alone on its line
                continue

        code.append(line)
        source.append(text)
        address += 1

    return code, labels, data, source


# ---------- assembler: pass 2 ----------
# register like R3 -> 3
def get_reg(s):
    if len(s) == 2 and s[0] == "R" and s[1] in "01234567":
        return int(s[1])
    raise ValueError("bad register " + s)


# number or label -> value 0..255
def get_value(s, labels):
    if s in labels:
        return labels[s]
    try:
        v = int(s)
    except ValueError:
        raise ValueError("bad value or unknown label " + s)
    if v < 0 or v > 255:
        raise ValueError("value out of range " + s)
    return v


# builds the machine code word for every instruction
def pass2(code, labels):
    machine = []
    for addr, line in enumerate(code):
        parts = line.replace(",", " ").split()
        name = parts[0]
        ops = parts[1:]

        if name not in names:
            raise ValueError(f"Address {addr}: unknown instruction {name}")
        op = opcode_of(names.index(name))
        fmt = format_of(name)

        needed = [0, 2, 2, 1, 1][fmt]         # number of operands for each format
        if len(ops) != needed:
            raise ValueError(f"Address {addr}: {name} needs {needed} operand(s)")

        try:
            if fmt == 0:                                   # HLT
                word = op << 12
            elif fmt == 1:                                 # LDI, LD, ST
                word = (op << 12) | (get_reg(ops[0]) << 8) | get_value(ops[1], labels)
            elif fmt == 2:                                 # register format
                word = (op << 12) | (get_reg(ops[0]) << 8) | (get_reg(ops[1]) << 4)
            elif fmt == 3:                                 # jumps
                word = (op << 12) | get_value(ops[0], labels)
            else:                                          # DEC
                word = (op << 12) | (get_reg(ops[0]) << 8)
        except ValueError as e:
            raise ValueError(f"Address {addr}: {e}")

        machine.append(word)
    return machine


# ---------- save the machine code listing of a program to files ----------
# listings/<name>.lst = address, machine code, source line
# listings/<name>.hex = only the machine code words, one per line
def save_listing(filename, machine, data, source):
    os.makedirs("listings", exist_ok=True)
    name = os.path.splitext(os.path.basename(filename))[0]

    with open(f"listings/{name}.lst", "w") as f:
        f.write(f"; Listing of {filename} (Group 18, K = {K:X})\n")
        f.write("; Address  Machine code  Source\n")
        for i in range(len(machine)):
            f.write(f"  {i:02d}        {machine[i]:04X}         {source[i]}\n")
        if data:
            f.write("; DATA placed in memory before the program runs\n")
            for addr, value in data:
                f.write(f";   memory[{addr}] = {value}\n")

    with open(f"listings/{name}.hex", "w") as f:
        for word in machine:
            f.write(f"{word:04X}\n")


# runs pass 1 and pass 2 on one file
def assemble(filename):
    code, labels, data, source = pass1(filename)
    machine = pass2(code, labels)
    save_listing(filename, machine, data, source)
    return code, labels, data, machine, source


# ---------- simulator ----------
# machine code word -> text, used in the trace (the simulator only has the hex)
def disassemble(ir):
    name = names[index_of_opcode((ir >> 12) & 0xF)]
    rd = (ir >> 8) & 0xF
    rs = (ir >> 4) & 0xF
    value = ir & 0xFF
    fmt = format_of(name)

    if fmt == 0:
        return name
    if fmt == 1:
        return f"{name} R{rd}, {value}"
    if fmt == 2:
        return f"{name} R{rd}, R{rs}"
    if fmt == 3:
        return f"{name} {value}"
    return f"{name} R{rd}"


# runs the machine code until HLT, returns the counters and the memory
def run(machine, data, mem_cost, trace):
    mem = [0] * MEM_SIZE
    for i in range(len(machine)):
        mem[i] = machine[i]
    for addr, value in data:
        if addr < len(machine):
            raise ValueError(f"DATA at address {addr} is on top of the program")
        mem[addr] = value & 0xFFFF

    reg = [0] * 8
    pc = 0
    zero = 0                  # Z flag
    neg = 0                   # N flag

    instructions = 0
    cycles = 0
    mem_accesses = 0
    mix = {}                  # instruction name -> how many times it ran
    written = []              # memory addresses written by ST / STX

    steps = 0
    halted = False
    while not halted and steps < 10000:
        steps += 1

        # fetch
        if pc < 0 or pc >= MEM_SIZE:
            raise ValueError("PC went outside memory")
        start_pc = pc
        ir = mem[pc]
        pc += 1

        # decode
        op = (ir >> 12) & 0xF
        rd = (ir >> 8) & 0xF
        rs = (ir >> 4) & 0xF
        value = ir & 0xFF
        name = names[index_of_opcode(op)]
        fmt = format_of(name)
        if rd > 7 or (fmt == 2 and rs > 7):
            raise ValueError(f"Bad register in instruction {ir:04X} at PC {start_pc}")

        # execute
        cost = 1
        sets_flags = False
        result = 0

        if name == "HLT":
            halted = True
        elif name == "LDI":
            reg[rd] = value
        elif name == "LD":
            reg[rd] = mem[value]
            mem_accesses += 1
            cost = mem_cost
        elif name == "ST":
            mem[value] = reg[rd]
            written.append(value)
            mem_accesses += 1
            cost = mem_cost
        elif name == "LDX":
            reg[rd] = mem[reg[rs] & 0xFF]
            mem_accesses += 1
            cost = mem_cost
        elif name == "STX":
            mem[reg[rs] & 0xFF] = reg[rd]
            written.append(reg[rs] & 0xFF)
            mem_accesses += 1
            cost = mem_cost
        elif name == "MOV":
            reg[rd] = reg[rs]
        elif name == "ADD":
            result = (reg[rd] + reg[rs]) & 0xFFFF
            reg[rd] = result
            sets_flags = True
        elif name == "SUB":
            result = (reg[rd] - reg[rs]) & 0xFFFF
            reg[rd] = result
            sets_flags = True
        elif name == "CMP":
            result = (reg[rd] - reg[rs]) & 0xFFFF     # only the flags change
            sets_flags = True
        elif name == "XOR":
            result = (reg[rd] ^ reg[rs]) & 0xFFFF
            reg[rd] = result
            sets_flags = True
        elif name == "DEC":
            result = (reg[rd] - 1) & 0xFFFF
            reg[rd] = result
            sets_flags = True
        elif name == "JMP":
            pc = value
            cost = 2
        elif name == "JZ":
            if zero == 1:
                pc = value
                cost = 2
        elif name == "JNZ":
            if zero == 0:
                pc = value
                cost = 2
        elif name == "JN":
            if neg == 1:
                pc = value
                cost = 2

        if sets_flags:
            zero = 1 if result == 0 else 0
            neg = (result >> 15) & 1

        # counters
        instructions += 1
        cycles += cost
        mix[name] = mix.get(name, 0) + 1

        # trace line
        if trace:
            regs = " ".join(f"{r:04X}" for r in reg)
            print(f"Step {steps:02d}  PC {start_pc:02d}  IR {ir:04X}  {disassemble(ir):<12} "
                  f"R: {regs}  Z{zero} N{neg}  cycles {cycles}")

    if not halted:
        raise ValueError("Stopped: no HLT after 10000 steps")

    return {"instructions": instructions, "cycles": cycles, "mem_accesses": mem_accesses,
            "mix": mix, "memory": mem, "written": sorted(set(written))}


def print_results(r):
    print("\nMemory written by the program:")
    for addr in r["written"]:
        v = r["memory"][addr]
        signed = v - 65536 if v >= 32768 else v
        print(f"  mem[{addr}] = {v:04X} ({signed})")

    print("\nPerformance:")
    print(f"  Instructions executed: {r['instructions']}")
    print(f"  Total cycles:          {r['cycles']}")
    print(f"  CPI:                   {r['cycles'] / r['instructions']:.2f}")
    print(f"  Memory accesses:       {r['mem_accesses']}")
    print("  Instruction mix:")
    for name in sorted(r["mix"]):
        print(f"    {name:<5}{r['mix'][name]}")


# ---------- run one program with trace ----------
def run_one(filename):
    code, labels, data, machine, source = assemble(filename)

    print(f"Assembled {filename}")
    print("Labels:")
    for label in sorted(labels):
        print(f"  {label} = {labels[label]}")
    print("DATA:")
    for addr, value in data:
        print(f"  memory[{addr}] = {value}")
    print(f"Listing ({len(machine)} instructions):")
    for i in range(len(machine)):
        print(f"  {i:02d}  {machine[i]:04X}  {source[i]}")

    print("\nRunning (trace):")
    r = run(machine, data, M, True)
    print_results(r)


# ---------- run all programs and draw the graphs ----------
programs = [("Program 1", "programs/p1.asm"),
            ("Program 2", "programs/p2.asm"),
            ("Program 2 optimized", "programs/p2_opt.asm"),
            ("Program 3", "programs/p3.asm"),
            ("XOR demo", "programs/xor_demo.asm")]


def run_all():
    os.makedirs("graphs", exist_ok=True)       # the graphs are saved here as images

    # run every program (memory cost = M) and save the counters
    results = []
    for title, filename in programs:
        code, labels, data, machine, source = assemble(filename)
        results.append(run(machine, data, M, False))

    # table
    print(f"{'Program':<22}{'Instr':>6}{'Cycles':>8}{'CPI':>7}{'MemAcc':>8}")
    for i in range(len(programs)):
        r = results[i]
        print(f"{programs[i][0]:<22}{r['instructions']:>6}{r['cycles']:>8}"
              f"{r['cycles'] / r['instructions']:>7.2f}{r['mem_accesses']:>8}")

    titles = [p[0].replace(" optimized", "\noptimized") for p in programs]

    # graph 1: total cycles of all programs (bar chart)
    plt.figure("Total cycles per program")
    cycles_list = [r["cycles"] for r in results]
    plt.bar(titles, cycles_list, color="#4472C4")
    for i in range(len(cycles_list)):
        plt.text(i, cycles_list[i] + 1, str(cycles_list[i]), ha="center")
    plt.title("Total Cycles per Program")
    plt.ylabel("Total cycles")
    plt.savefig("graphs/1_total_cycles.png", dpi=150, bbox_inches="tight")

    # graph 2: Program 2 original vs optimized (bar chart)
    plt.figure("Program 2: original vs optimized")
    instr = [results[1]["instructions"], results[2]["instructions"]]
    cyc = [results[1]["cycles"], results[2]["cycles"]]
    plt.bar([-0.2, 0.8], instr, 0.4, label="Instructions", color="#4472C4")
    plt.bar([0.2, 1.2], cyc, 0.4, label="Cycles", color="#ED7D31")
    for i in range(2):
        plt.text([-0.2, 0.8][i], instr[i] + 1, str(instr[i]), ha="center")
        plt.text([0.2, 1.2][i], cyc[i] + 1, str(cyc[i]), ha="center")
    plt.xticks([0, 1], ["Program 2", "Program 2\noptimized"])
    plt.title("Program 2: Original vs Optimized")
    plt.ylabel("Count")
    plt.legend()
    plt.savefig("graphs/2_original_vs_optimized.png", dpi=150, bbox_inches="tight")

    # graph 3: instruction mix (pie chart for each program)
    fig, axes = plt.subplots(2, 3, num="Instruction mix", figsize=(13, 8))
    axes = axes.flatten()
    for i in range(len(programs)):
        mix = results[i]["mix"]
        axes[i].pie(mix.values(), autopct=lambda p: f"{p:.0f}%" if p >= 5 else "", startangle=90)
        axes[i].set_title(programs[i][0])
        axes[i].legend([f"{k} {v}" for k, v in mix.items()], loc="upper center",
                       bbox_to_anchor=(0.5, 0.02), ncol=3, fontsize=8)
    axes[5].axis("off")
    fig.subplots_adjust(hspace=0.5)
    fig.suptitle("Instruction Mix")
    fig.savefig("graphs/3_instruction_mix.png", dpi=150, bbox_inches="tight")

    # graph 4: total cycles when the memory cost goes from 1 to 5 (line graph)
    plt.figure("Cycles vs memory cost M")
    m_values = [1, 2, 3, 4, 5]
    for title, filename in programs:
        code, labels, data, machine, source = assemble(filename)
        line = [run(machine, data, m, False)["cycles"] for m in m_values]
        plt.plot(m_values, line, marker="o", label=title)
    plt.title("Total Cycles vs Memory Cost M")
    plt.xlabel("Memory cost M (cycles)")
    plt.ylabel("Total cycles")
    plt.xticks(m_values)
    plt.legend(loc="upper left", bbox_to_anchor=(1.02, 1))
    plt.subplots_adjust(right=0.65)
    plt.savefig("graphs/4_cycles_vs_memory_cost.png", dpi=150, bbox_inches="tight")

    print("\nGraphs saved in the graphs folder")
    plt.show()


# ---------- main ----------
def main():
    print("Group 18")
    print("  Ali Ahmed Khan     01-134242-016")
    print("  M. Ammar Abdullah  01-134242-073")
    print(f"a = {A}, b = {B}, S = {S}, T = {T}")
    print(f"K = {K:X}, N = {N}, M = {M}\n")

    print("Opcode table:")
    for i in range(16):
        print(f"  {names[i]:<5}{opcode_of(i):X}")
    print()

    target = "programs/p2.asm"
    if len(sys.argv) > 1:
        target = sys.argv[1]

    try:
        if target == "all":
            run_all()
        else:
            run_one(target)
    except (ValueError, OSError) as e:
        print("Error:", e)


if __name__ == "__main__":
    main()