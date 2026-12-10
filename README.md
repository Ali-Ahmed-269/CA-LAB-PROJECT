# CA Lab Project — Custom 16-bit Processor

Python two-pass assembler and cycle-accurate simulator for a custom 16-bit processor (CSL-327 Lab Project, Group 18).

## Features

- **Two-pass assembler** (`pass1` / `pass2`) supporting labels, `DATA` directives, and 16 instructions (`HLT`, `LDI`, `LD`, `ST`, `LDX`, `STX`, `MOV`, `ADD`, `SUB`, `CMP`, `JMP`, `JZ`, `JNZ`, `JN`, `XOR`, `DEC`)
- **Simulator** with execution trace, cycle/memory/instruction counters, and `.hex` / `.lst` listing generation
- **Performance graphs** generated with `matplotlib` in `graphs/`

## Project Structure

- `main.py` — Assembler, simulator, and graph generator
- `programs/` — Assembly source files (`p1.asm`, `p2.asm`, `p2_opt.asm`, `p3.asm`, `xor_demo.asm`)
- `listings/` — Generated `.hex` machine code and `.lst` assembly listings
- `graphs/` — Generated performance comparison charts

## Usage

Requires Python 3 and `matplotlib`:

```bash
# Run a single assembly program
python main.py programs/p2.asm

# Run all programs and generate listings and graphs
python main.py all
```
