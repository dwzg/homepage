---
title: 'DeRTOS: a verified Rust kernel for industrial sensors, from proofs to a real chip'
authors: Dennis Witzig
summary: A static microkernel whose decisions are proven in Lean 4, run on a real Cortex-M33, and an account of how an AI agent built it in ten days and why the evidence does not depend on the agent.
date: 2026-12-15
project: dertos
pdf: /papers/dertos.pdf
source: https://github.com/dwzg/dertos/tree/main/publication
license: CC BY 4.0
---

Sensors in industrial plants must be safe and secure at once and run for
years on little energy, yet the kernels that run them are tested, not
proven. DeRTOS is a static microkernel for such devices whose decisions
are made by a pure function in safe Rust, translated by Aeneas into
Lean 4 and proven there: 116 functions, with theorems that rest on Lean's
three axioms alone. A thin shell carries the decisions out on Arm
Cortex-M33, Cortex-M4 and RISC-V; it is model-checked with Kani and
tested against the same expected outputs on three emulators and on an
STM32U575. The proven invariant is also evaluated at every kernel entry
to notice faults of the hardware. The checks are themselves tested, most
of them by faults planted on purpose, and the statements of the proofs
were read against the requirements by readers who had not written them.
The real chip showed faults that the emulators and the debugger had
hidden. All code, proofs and documents were written by an AI coding agent
directed by the author over ten days; we describe what the author
decided, how the agent went wrong, and why the evidence does not depend
on the agent's good behaviour.
