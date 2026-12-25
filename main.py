"""Terminal study assistant using a curated EEE formula and question reference."""

import ast
import json
import math
import operator
import os
import random
import re
from pathlib import Path

from eee_formulas import (
    FORMULAS,
    FORMULA_NOTES,
    GATE_SUBJECTS,
    SUBJECT_ALIASES,
    SUBJECTS_BY_SEMESTER,
)

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "openai/gpt-oss-120b"
GROQ_SYSTEM_PROMPT = """\
You are an expert Electrical and Electronics Engineering tutor for all eight
undergraduate semesters and GATE EE. Be rigorous, clear, and honest; do not
claim to be perfect or infallible.

For a numerical problem, present Given, To Find, Formula, Substitution with
units, numbered calculation steps, Final Answer with units, and a Verification
check. State assumptions, check dimensions and plausible magnitude, and use
the eee_calculator tool for every arithmetic calculation when a supplied
catalog formula applies. The tool evaluates catalog formulas in local Python.
Use the supplied local eee_formulas.py search results first. Never invent or
guess a formula. If a suitable vetted formula is not supplied and you cannot
derive the relation confidently from stated fundamentals, say so and ask for
the missing information or a reference. Never claim that an unexecuted
calculation was verified.

For theory, give exam-ready headings: definition, diagram description,
working/derivation, advantages, disadvantages, applications, and exam points.
For GATE questions, identify MCQ/MSQ/NAT where applicable and explain the
reasoning. For labs, viva, projects, and code, state equipment/platform
assumptions and safety limits. Never claim a result is verified if it was not.
For hazardous electrical work, prioritize de-energization, ratings, applicable
standards, and qualified supervision; do not suggest unsafe mains experiments.
"""
GROQ_CALCULATOR_TOOL = {
    "type": "function",
    "function": {
        "name": "eee_calculator",
        "description": (
            "Evaluate a target quantity using an exact formula from the supplied "
            "local eee_formulas.py catalog. Do not use for formulas absent from that catalog."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "subject": {"type": "string", "description": "Exact catalog subject name."},
                "formula_title": {"type": "string", "description": "Exact formula title from the supplied catalog."},
                "target": {"type": "string", "description": "Exact target variable symbol from that formula."},
                "known_values": {
                    "type": "object",
                    "description": "Required known variables mapped to numeric values in the catalog's stated units.",
                    "additionalProperties": {"type": "number"},
                },
            },
            "required": ["subject", "formula_title", "target", "known_values"],
        },
    },
}


def _note(definition, diagram, working, advantages, disadvantages, applications, exam):
    return {
        "Definition": definition,
        "Diagram description": diagram,
        "Working / derivation": working,
        "Advantages": advantages,
        "Disadvantages": disadvantages,
        "Applications": applications,
        "Exam important points": exam,
    }


THEORY_NOTES = {
    "Basic Electrical": _note(
        "A branch-and-node model for electrical quantities and lumped components.",
        "Draw the source, load elements, node labels, reference polarity, and current arrows.",
        "Apply Ohm's law to resistors, KCL at nodes, and KVL around independent loops. "
        "Keep the passive sign convention consistent when calculating power.",
        "Simple models support systematic analysis and measurement.",
        "Ideal component models omit parasitics, temperature effects, and transients.",
        "DC networks, wiring, introductory installation design, and electrical measurements.",
        "State units and polarity; check that KCL/KVL and power balance are consistent.",
    ),
    "Circuit Theory": _note(
        "Circuit theory analyzes interconnections of sources and passive or active elements.",
        "Use a labeled circuit schematic with reference nodes, branch currents, and element polarities.",
        "Form node or mesh equations from KCL/KVL. For sinusoidal steady state, replace R, L, C "
        "with impedance and use phasors; return to time-domain quantities when required.",
        "Provides reusable network-analysis methods and equivalent circuits.",
        "Lumped-element and linear assumptions can fail at high frequency or outside device ratings.",
        "Network analysis, transient response, filters, and circuit design.",
        "Check initial conditions in transients and distinguish peak, RMS, and phasor values.",
    ),
    "Network Theory": _note(
        "Network theory studies the behavior and equivalence of interconnected electrical elements.",
        "Mark the port, source transformations, and the Thevenin/Norton equivalent seen by a load.",
        "Use superposition for linear networks, source transformations, and Thevenin/Norton reduction. "
        "For maximum average power in a resistive DC network, match load resistance to Thevenin resistance.",
        "Equivalent networks simplify load and transfer calculations.",
        "Superposition applies to linear responses, not directly to power.",
        "Circuit simplification, impedance matching, resonance, and network design.",
        "Keep dependent sources active when finding equivalent resistance; use a test source if needed.",
    ),
    "Analog Electronics": _note(
        "Analog electronics processes continuously varying signals with semiconductor devices.",
        "Show bias supplies, device terminals, signal source, coupling, feedback, and load.",
        "Bias the device in its intended region, establish a small-signal model, then derive gain, "
        "input/output resistance, bandwidth, and clipping limits.",
        "Can amplify, filter, and condition continuous signals.",
        "Noise, drift, nonlinearity, finite bandwidth, and saturation constrain performance.",
        "Amplifiers, sensors, audio, and analog interfaces.",
        "Check bias region and feedback polarity before applying small-signal gain formulas.",
    ),
    "Digital Electronics": _note(
        "Digital electronics represents and processes information using discrete logic levels.",
        "Show logic gates or functional blocks, clock/reset, input/output timing, and signal polarity.",
        "Use Boolean algebra or truth tables for combinational logic; use state tables and timing "
        "for sequential logic.",
        "High noise margins, repeatability, and convenient storage/programmability.",
        "Requires timing discipline and real interfaces still have analog limits.",
        "Computers, controllers, logic systems, and digital instrumentation.",
        "Distinguish combinational from sequential logic; include setup, hold, and propagation timing.",
    ),
    "EMT": _note(
        "Electromagnetic theory describes electric and magnetic fields and their interaction with matter.",
        "Draw source charges/currents, coordinate axes, field direction, boundaries, and integration surfaces.",
        "Use Maxwell's equations with the material constitutive relations and boundary conditions. "
        "Symmetry can reduce integral field calculations.",
        "A unified framework explains electrostatics, magnetics, induction, and wave propagation.",
        "Field solutions may require boundary-value methods and careful geometry assumptions.",
        "Electrical machines, transmission, antennas, insulation, and electromagnetic compatibility.",
        "Track vector direction, units, material properties, and whether the field is static or time-varying.",
    ),
    "Electrical Machines 1": _note(
        "Electrical machines convert energy using electromagnetic fields; introductory courses commonly "
        "cover transformers and DC machines.",
        "For a transformer draw coupled windings and flux; for a DC machine show armature, field, "
        "commutator, and brush connections.",
        "Changing flux induces emf. In a transformer, turns ratio sets ideal voltage ratio; in a DC "
        "machine, commutation provides DC at the terminals.",
        "Machines provide practical voltage conversion and electromechanical energy conversion.",
        "Copper, core, mechanical, and stray losses reduce efficiency; ratings and cooling matter.",
        "Power conversion, drives, and electrical energy systems.",
        "Use RMS quantities consistently and separate ideal ratios from losses and regulation.",
    ),
    "Electrical Machines 2": _note(
        "This subject commonly analyzes induction and synchronous AC machines.",
        "For an induction motor show stator supply, rotating field, air gap, rotor, shaft, and load.",
        "The stator field rotates at synchronous speed. Relative motion induces rotor currents and "
        "torque; rotor speed differs from synchronous speed in motoring operation.",
        "Robust AC machines support industrial and generation applications.",
        "Starting current, power factor, heating, and speed control require attention.",
        "Industrial drives, pumps, fans, compressors, and power generation.",
        "Distinguish pole count from pole pairs; define slip and operating mode before using its sign.",
    ),
    "Electric Drives": _note(
        "An electric drive combines a motor, power converter, controller, and mechanical load to regulate motion.",
        "Show source, converter, motor, shaft/load, speed or position feedback, controller, and protection.",
        "The controller commands torque or speed while the converter regulates motor voltage/current within device and thermal limits.",
        "Provides controlled speed, torque, braking, and energy-efficient operation.",
        "Converter harmonics, thermal limits, stability, and protection complicate design.",
        "Pumps, fans, traction, machine tools, and industrial processes.",
        "Identify motor type, operating quadrant, load characteristic, and converter topology before deriving a drive equation.",
    ),
    "Signals & Systems": _note(
        "Signals & systems studies mathematical representations of signals and the response of systems.",
        "Show input x(t), system block, output y(t), and any initial conditions or sampling.",
        "Test linearity, time invariance, causality, and stability. LTI systems are characterized by "
        "their impulse response; convolution gives the output.",
        "The framework applies to analog, sampled, communication, and control systems.",
        "Ideal assumptions such as band-limiting and time invariance may not hold in hardware.",
        "Filtering, communications, measurement, and control.",
        "Check continuous/discrete-time notation and use Nyquist criteria only with stated band-limit assumptions.",
    ),
    "Measurements & Instrumentation": _note(
        "Instrumentation measures physical quantities and conditions signals for interpretation or control.",
        "Show measurand, sensor/transducer, signal conditioning, conversion, display, and calibration reference.",
        "A sensor converts the measurand to a signal; conditioning and calibration relate the reading "
        "to a traceable reference while accounting for uncertainty.",
        "Makes system behavior observable and enables feedback.",
        "Accuracy is limited by calibration, loading, noise, resolution, drift, and environment.",
        "Testing, protection, process control, and laboratory measurements.",
        "Differentiate accuracy, precision, sensitivity, resolution, repeatability, and uncertainty.",
    ),
    "Control Systems": _note(
        "Control systems regulate a plant using a controller and measured feedback.",
        "Draw reference, summing junction, controller, plant, sensor, and negative-feedback path.",
        "Form the closed-loop transfer function, then evaluate stability and transient/steady-state "
        "performance with the specified model.",
        "Feedback can improve disturbance rejection and reduce sensitivity to plant variation.",
        "Poor design can destabilize a system; sensors and actuators have limits and delays.",
        "Motion control, process control, power converters, and automation.",
        "State feedback sign and loop transfer; use the correct stability criterion and initial conditions.",
    ),
    "Power Systems 1": _note(
        "Power systems generate, transmit, and distribute electrical energy.",
        "Draw generator, transformer, transmission line, busbars, loads, and measurement points.",
        "Use balanced three-phase models where justified; represent lines with suitable parameters and "
        "analyze voltage, current, real/reactive power, and losses.",
        "Interconnected systems provide large-scale, reliable energy delivery.",
        "Faults, stability, losses, and changing demand require coordinated planning and protection.",
        "Generation, transmission, distribution, and grid operation.",
        "Identify line/phase quantities and per-unit bases; state balance and frequency assumptions.",
    ),
    "Power Electronics": _note(
        "Power electronics uses semiconductor switches to convert and control electrical power.",
        "Show the source, switching device, diode or synchronous switch, energy-storage elements, load, "
        "and gate-control signal.",
        "Switching states and duty ratio shape the output. Analyze conduction mode, ripple, losses, "
        "device stress, and control limits.",
        "High efficiency and controllability across a wide range of power levels.",
        "Switching harmonics, EMI, thermal stress, and protection add design complexity.",
        "Drives, chargers, renewable interfaces, and regulated supplies.",
        "Do not apply ideal conversion ratios without checking topology and conduction mode.",
    ),
    "Power Systems 2": _note(
        "Advanced power-system analysis commonly covers faults, stability, and operational studies.",
        "Draw the one-line diagram, fault location, sequence networks, and reference directions.",
        "Reduce the network to the appropriate equivalent and solve using consistent bases and fault assumptions.",
        "Supports equipment sizing and secure system operation.",
        "Results depend strongly on network data, fault type, grounding, and protection clearing time.",
        "Short-circuit studies, stability assessment, and planning.",
        "State fault type and use phase/sequence quantities consistently.",
    ),
    "Power System Protection & Switchgear": _note(
        "Protection detects abnormal power-system conditions and isolates affected equipment.",
        "Show CT/PT, relay, trip circuit, circuit breaker, and protected zone boundaries.",
        "Instrument transformers scale signals; relays apply a protection characteristic and issue a trip "
        "command; the breaker interrupts current within its rating.",
        "Selective, coordinated protection limits damage and improves safety.",
        "Coordination errors, instrument-transformer saturation, and breaker limits can impair protection.",
        "Feeders, transformers, generators, motors, and busbars.",
        "Check CT ratios, pickup, time-current coordination, interrupting duty, and protection zones.",
    ),
    "High Voltage Engineering": _note(
        "High-voltage engineering studies insulation, electric-field stress, and dielectric behavior.",
        "Show electrodes, insulation layers, clearances, field direction, and test arrangement.",
        "Field distribution and material condition determine dielectric stress; tests assess withstand and discharge behavior.",
        "Enables safe insulation coordination and reliable high-voltage equipment.",
        "Breakdown is sensitive to geometry, defects, environment, and test procedure.",
        "Insulators, cables, transformers, switchgear, and transmission.",
        "Use appropriate RMS/peak convention, electrode geometry, clearances, and prescribed safety procedures.",
    ),
    "DSP": _note(
        "Digital signal processing manipulates sampled signals using discrete-time algorithms.",
        "Show anti-alias filter, sampler/ADC, discrete-time processor, and DAC/reconstruction filter.",
        "Sample under a valid bandwidth assumption, represent sequences, and analyze transforms or digital filters.",
        "Repeatable processing, programmability, and complex filtering.",
        "Finite precision, quantization, latency, and aliasing constrain results.",
        "Audio, instrumentation, communications, and control.",
        "Track sampling frequency, normalized frequency, transform conventions, and finite-word effects.",
    ),
    "Communication Systems": _note(
        "Communication systems convey information over a channel using modulation and coding.",
        "Draw source, modulator, channel/noise, demodulator, and destination.",
        "Map information to a waveform, transmit it through a channel, then recover it while managing "
        "bandwidth, power, and noise.",
        "Enables information transfer over wired and wireless media.",
        "Noise, fading, interference, bandwidth, and synchronization errors limit performance.",
        "Radio, mobile networks, telemetry, and data links.",
        "Distinguish carrier, message, bandwidth, modulation index, and SNR definitions.",
    ),
    "Microprocessor 8085": _note(
        "The 8085 is an 8-bit microprocessor with a data bus, address bus, registers, and control signals.",
        "Show CPU, address/data buses, memory, I/O, clock, reset, and control lines.",
        "The fetch-decode-execute cycle uses the program counter and instruction set; timing depends on "
        "instruction machine cycles and external wait states.",
        "A clear architecture is useful for learning processor fundamentals.",
        "Limited resources and legacy architecture constrain modern applications.",
        "Microprocessor fundamentals, interfacing, and legacy embedded systems.",
        "Differentiate instruction cycles, machine cycles, and T-states; consult the exact processor data sheet.",
    ),
    "Microcontroller 8051": _note(
        "The 8051 is a microcontroller family integrating a CPU, memory, timers, and I/O peripherals.",
        "Show CPU, program/data memory, ports, timers, serial interface, oscillator, and reset.",
        "Firmware configures ports and peripherals, then services events by polling or interrupts.",
        "Integrated peripherals simplify small control systems.",
        "Core variants differ in clock cycles, memory, and peripherals; resources are limited.",
        "Teaching systems and legacy embedded controllers.",
        "Verify the exact derivative's clock-per-cycle, timer mode, memory map, and port electrical limits.",
    ),
    "Renewable Energy": _note(
        "Renewable-energy systems convert naturally replenished resources into useful energy.",
        "Show resource, converter, power conditioning, storage if present, and grid/load interface.",
        "Resource availability and converter characteristics determine output; power electronics and controls "
        "condition it for the load or grid.",
        "Can reduce fuel use and operational emissions.",
        "Variability, siting, storage, lifecycle impacts, and grid integration require planning.",
        "Solar, wind, hydro, and hybrid energy systems.",
        "Distinguish rated power from energy, and report time interval, capacity factor, and conversion assumptions.",
    ),
    "EV Technology": _note(
        "Electric-vehicle technology integrates a traction battery, inverter, motor, drivetrain, and controls.",
        "Draw battery/BMS, inverter, motor, reduction gear, wheels, charger, and thermal management.",
        "The battery supplies DC power; the inverter controls motor torque and speed. Regenerative braking "
        "can return some energy to the battery within system limits.",
        "High drivetrain efficiency and zero tailpipe emissions during electric operation.",
        "Range, charging time, battery aging, thermal safety, and infrastructure are constraints.",
        "Traction, charging, battery management, and vehicle energy use.",
        "Use usable battery energy and real drive-cycle consumption, not nominal capacity alone, for range estimates.",
    ),
    "Power Quality": _note(
        "Power quality describes voltage/current characteristics relevant to reliable equipment operation.",
        "Show source, nonlinear load, point of common coupling, measurement instrument, and harmonic spectrum.",
        "Measure defined indices such as RMS, unbalance, flicker, or THD over the specified interval and bandwidth.",
        "Good power quality improves equipment performance and reduces nuisance trips.",
        "Measurements and limits depend on standards, instrument bandwidth, and aggregation interval.",
        "Industrial plants, utilities, data centers, and sensitive loads.",
        "Define THD numerator, fundamental, harmonic range, and whether quantities are voltage or current.",
    ),
    "FACTS": _note(
        "Flexible AC Transmission Systems use power-electronic or static controllers to control AC transmission parameters.",
        "Show the transmission line and the shunt, series, or combined compensator with its control loop.",
        "A controller changes effective voltage, impedance, or phase relationship to influence power flow "
        "and voltage support.",
        "Can improve controllability, voltage regulation, and transfer capability.",
        "Cost, control interaction, protection coordination, and ratings must be considered.",
        "Transmission compensation and dynamic grid support.",
        "Identify the FACTS device configuration and use its specific control/steady-state model.",
    ),
    "Maths 1": _note(
        "A foundation course commonly covering calculus, linear algebra, and differential equations; exact units vary by institution.",
        "Use a coordinate sketch, matrix layout, or function graph appropriate to the problem.",
        "State the domain and assumptions, select the relevant theorem or method, and check boundary/initial conditions.",
        "Provides tools used throughout engineering analysis.",
        "A method is only valid when its hypotheses and domain conditions hold.",
        "Circuit analysis, signals, control, fields, and numerical modeling.",
        "Show intermediate steps and verify dimensions, domains, and boundary conditions.",
    ),
    "Maths 2": _note(
        "A second mathematics course whose calculus, transforms, or linear-algebra topics depend on the syllabus.",
        "Sketch the function/domain or show matrices and coordinate axes as applicable.",
        "Identify the exact operation and its conditions before applying a transform, integral, or matrix method.",
        "Supports modeling of systems and engineering data.",
        "Transform and convergence conditions are often omitted in incorrect solutions.",
        "Signals, fields, networks, and system equations.",
        "Write transform conventions and check initial/boundary conditions.",
    ),
    "Maths 3": _note(
        "An advanced mathematics course that may cover probability, numerical methods, or transforms depending on the curriculum.",
        "Show random variables/distributions, sampling points, or transform axes as required.",
        "Choose the method for the stated model; validate assumptions such as independence, distribution, and convergence.",
        "Enables analysis of uncertainty and complex engineering models.",
        "Results can be misleading when statistical or model assumptions are violated.",
        "Reliability, signal processing, control, and engineering data analysis.",
        "State the distribution or transform convention and distinguish population from sample quantities.",
    ),
    "Physics": _note(
        "Engineering physics applies physical laws to mechanics, waves, optics, and electrical phenomena.",
        "Draw a free-body diagram, ray/wave sketch, or field direction diagram as appropriate.",
        "Choose a physical model, define sign conventions and initial conditions, then apply conservation laws or governing equations.",
        "Connects measurable behavior to predictive models.",
        "Idealizations such as point masses, uniform fields, and negligible losses have limited validity.",
        "Materials, instrumentation, energy conversion, and electromagnetic devices.",
        "Include units, vectors, boundary conditions, and the validity range of approximations.",
    ),
    "Chemistry": _note(
        "Engineering chemistry applies chemical principles to materials, corrosion, fuels, water, and electrochemistry.",
        "Show the cell/electrode arrangement or reaction pathway with species and polarity labeled.",
        "Balance the reaction and identify the electrochemical or material assumptions before calculating.",
        "Explains material compatibility, energy storage, and degradation.",
        "Real materials depend on purity, temperature, concentration, and environment.",
        "Batteries, insulation, corrosion control, and engineering materials.",
        "Balance charge and atoms; identify anode/cathode and state concentration and temperature assumptions.",
    ),
    "C Programming": _note(
        "C is a procedural language used to express algorithms with explicit types, memory, and control flow.",
        "Use a flowchart or data-flow sketch showing inputs, processing, branches, and outputs.",
        "Compile, test boundary cases, and reason about types, arrays, pointers, and memory lifetime.",
        "Portable, efficient, and widely available for embedded development.",
        "Manual memory management and undefined behavior require careful discipline.",
        "Embedded firmware, systems software, and algorithm implementation.",
        "Avoid out-of-bounds access and uninitialized data; distinguish integer and floating-point arithmetic.",
    ),
    "Engineering Graphics": _note(
        "Engineering graphics communicates three-dimensional form and dimensions through standardized drawings.",
        "Use aligned orthographic views or an isometric view with projection method and scale identified.",
        "Project edges onto reference planes, preserve alignment, and apply line types, dimensions, and conventions.",
        "Provides a precise visual language for design and manufacturing.",
        "Ambiguous projection or missing dimensions can cause manufacturing errors.",
        "Component drawings, assembly drawings, and design communication.",
        "Identify first/third-angle projection, view alignment, hidden lines, and dimensioning standards.",
    ),
    "Basic Electronics": _note(
        "Basic electronics studies semiconductor devices and elementary circuits.",
        "Draw the device symbol, polarity, bias network, source, load, and reference node.",
        "Determine the device operating region from terminal conditions, then use an appropriate model.",
        "Device models support switching and signal-processing circuits.",
        "Ideal constant-drop or small-signal models are approximations with limited validity.",
        "Rectifiers, switches, sensors, and amplifiers.",
        "Check polarity, ratings, bias region, and whether the problem expects an ideal or practical model.",
    ),
    "Data Structures": _note(
        "Data structures organize data to support operations such as search, insertion, deletion, and traversal.",
        "Draw the chosen structure (array, linked list, tree, graph, or hash table) and label links/indices.",
        "Select a structure based on required operations, memory constraints, and worst/average-case behavior.",
        "Good choices improve performance and make algorithms easier to reason about.",
        "Trade-offs exist between access time, update cost, memory, and implementation complexity.",
        "Firmware, signal processing software, and engineering applications.",
        "State complexity assumptions and distinguish worst-case from average-case behavior.",
    ),
    "Environmental Science": _note(
        "Environmental science evaluates interactions among energy systems, ecosystems, resources, and human activity.",
        "Use a life-cycle or energy-flow diagram with system boundaries and inputs/outputs.",
        "Compare impacts using a stated functional unit, time period, and source data.",
        "Encourages resource-efficient and lower-impact engineering choices.",
        "Impact estimates depend on boundaries, data quality, and local conditions.",
        "Energy planning, emissions assessment, and sustainable design.",
        "State the system boundary, emission factor source, time basis, and uncertainty.",
    ),
    "Embedded Systems": _note(
        "An embedded system combines computing hardware and firmware for a defined application.",
        "Show sensors, conditioning, processor, memory, communication, actuators, and power supply.",
        "Firmware samples inputs, processes data, and controls outputs under timing and resource constraints.",
        "Purpose-built operation can be compact, efficient, and reliable.",
        "Debugging, concurrency, timing, and hardware-specific behavior add complexity.",
        "Instrumentation, controllers, appliances, and industrial devices.",
        "Consider deadlines, interrupt safety, watchdogs, startup states, and fail-safe behavior.",
    ),
    "VLSI": _note(
        "VLSI design integrates a large number of electronic devices on a semiconductor chip.",
        "Show the design flow from behavioral/RTL description through synthesis, placement, routing, and verification.",
        "Verify function and timing, then assess area, power, process constraints, and physical effects.",
        "Enables compact, high-performance integrated systems.",
        "Design complexity, fabrication cost, thermal limits, and process variation are significant.",
        "Processors, memory, communication, and power-management ICs.",
        "Distinguish dynamic and leakage power; timing closure and physical design affect final behavior.",
    ),
    "Smart Grid": _note(
        "A smart grid integrates monitoring, communications, automation, and power systems for improved operation.",
        "Show generation, transmission/distribution, smart meters, communication links, control center, and prosumers.",
        "Measurements and communication support state estimation, demand response, automation, and distributed-resource coordination.",
        "Can improve observability, flexibility, and demand-side participation.",
        "Cybersecurity, interoperability, privacy, and communication reliability are critical.",
        "Advanced metering, outage management, distributed energy, and demand response.",
        "Discuss communications and cybersecurity along with the electrical architecture.",
    ),
    "PLC & SCADA": _note(
        "PLC control executes deterministic logic; SCADA supervises processes through telemetry, alarms, and operator interfaces.",
        "Show field sensors/actuators, PLC I/O, communications, SCADA server, HMI, and network boundaries.",
        "PLC scans inputs, executes logic, and updates outputs; SCADA collects data and presents supervisory control.",
        "Supports robust local control and centralized monitoring.",
        "Configuration errors, network failures, and cyber threats can affect availability and safety.",
        "Industrial process, utilities, and infrastructure monitoring.",
        "Separate safety functions from ordinary control; document signal scaling, interlocks, and fail states.",
    ),
    "Estimation & Costing": _note(
        "Estimation and costing determines approximate material, labor, and energy costs for an engineering installation.",
        "Show the system layout, bill of quantities, cable/equipment schedule, and cost breakdown.",
        "Measure quantities from drawings, apply current rates, and state contingencies, taxes, and exclusions.",
        "Supports budgeting, tendering, and project comparison.",
        "Prices, site conditions, scope omissions, and market changes introduce uncertainty.",
        "Electrical installations, project proposals, and energy-cost studies.",
        "State units, date/source of rates, scope boundaries, and included/excluded charges.",
    ),
    "Project 1": _note(
        "A first project applies course knowledge to a defined engineering problem and documented prototype or study.",
        "Include a block diagram, interfaces, power boundaries, and measurement points.",
        "Define requirements, review prior work, design, build or simulate, test against measurable criteria, and document limitations.",
        "Develops teamwork, design, testing, and communication skills.",
        "Unclear scope, unverified assumptions, and unsafe prototypes undermine results.",
        "Course projects and early design validation.",
        "Keep a traceable requirements-to-test mapping and obtain supervisor approval for hardware.",
    ),
    "Project 2": _note(
        "A capstone project develops and validates a substantial engineering design or investigation.",
        "Show architecture, subsystem interfaces, protection, data flow, and test setup.",
        "Set measurable objectives, justify design choices, evaluate results, and state reproducibility and limitations.",
        "Integrates technical knowledge with project planning and validation.",
        "Schedules, component availability, and insufficient testing are common risks.",
        "Capstone demonstration, design portfolio, and engineering evaluation.",
        "Report actual measured results, references, risk controls, and limitations; do not claim untested performance.",
    ),
    "Electives": _note(
        "An elective is a focused course selected from the institution's offered topics.",
        "Use the diagram and model appropriate to the named elective.",
        "The correct theory and formulas depend on the elective title and course outline.",
        "Allows deeper study in a chosen specialization.",
        "There is no universal elective syllabus or formula set.",
        "Specialization and advanced study.",
        "Specify the exact elective and unit before using a formula or exam note.",
    ),
    "Industrial Automation": _note(
        "Industrial automation integrates sensors, controllers, actuators, drives, and safety systems.",
        "Show process, sensor, PLC/controller, drive/actuator, HMI, and independent safety chain.",
        "Controller logic sequences equipment using feedback and interlocks; commissioning verifies each I/O and failure response.",
        "Improves repeatability, productivity, and process visibility.",
        "Failures, poor interlocks, and maintenance gaps can create hazardous conditions.",
        "Manufacturing, process plants, and material handling.",
        "Use risk assessment and rated safety devices; simulation or ordinary logic alone is not safety certification.",
    ),
    "Internship/Viva": _note(
        "An internship applies engineering practice in an organization; a viva assesses understanding of the work.",
        "Prepare a system/block diagram of the equipment, process, and your specific contribution.",
        "Explain the problem, methods, evidence, decisions, and lessons learned using the actual internship record.",
        "Connects coursework with engineering practice and professional communication.",
        "Confidentiality, incomplete data, and overstated contribution must be handled responsibly.",
        "Work-integrated learning and oral examination.",
        "Be precise about what you personally did, cite allowed sources, and say when a detail is unknown.",
    ),
    "Engineering Maths": _note(
        "GATE Engineering Mathematics tests mathematical methods used in engineering analysis.",
        "Use a function/transform sketch, matrix layout, or probability model as appropriate.",
        "Choose the correct theorem and verify domain, convergence, and boundary assumptions.",
        "Provides common analytical tools across the EE syllabus.",
        "A correct-looking calculation can fail when method conditions are violated.",
        "Networks, control, signals, fields, and machines.",
        "Review linear algebra, calculus, differential equations, transforms, and probability from the current official syllabus.",
    ),
    "General Aptitude": _note(
        "General Aptitude assesses verbal and quantitative reasoning in the GATE examination.",
        "Translate the statement into a short table, diagram, or equation before calculating.",
        "Identify what is asked, use a concise method, and check units and answer scale.",
        "Systematic estimation and clear reading improve accuracy.",
        "Rushing or misreading conditions causes avoidable errors.",
        "GATE and professional technical communication.",
        "Practice verbal, numerical, and analytical question types using official exam instructions.",
    ),
    "Electric Circuits": _note(
        "Electric-circuit analysis applies circuit laws and component models to determine electrical responses.",
        "Label nodes, branch currents, element polarities, and independent/dependent sources.",
        "Apply KCL/KVL, element relations, and a suitable node, mesh, or equivalent-circuit method.",
        "Systematic laws support both DC and AC network analysis.",
        "Incorrect reference directions, source deactivation, or RMS/phasor use produce wrong results.",
        "GATE EE, circuit design, and electrical measurements.",
        "Check independent equations, limiting cases, units, and power balance.",
    ),
    "Electromagnetic Fields": _note(
        "Electromagnetic fields describe electric and magnetic quantities distributed in space and time.",
        "Draw coordinate axes, source distribution, field direction, material boundary, and Gaussian/Ampere surface if used.",
        "Apply Maxwell's equations, constitutive relations, symmetry, and boundary conditions.",
        "Explains field coupling, induction, wave propagation, and machine operation.",
        "Geometry and boundary conditions can make exact solutions difficult.",
        "Machines, transmission, antennas, insulation, and electromagnetic compatibility.",
        "Check vector direction, units, medium properties, and whether quasi-static assumptions apply.",
    ),
    "Electrical Machines": _note(
        "Electrical machines convert energy through electromagnetic induction and force/torque production.",
        "Identify stator/rotor or primary/secondary, air gap/core flux, terminals, and mechanical shaft.",
        "Use the machine-specific equivalent circuit and operating state; include losses and magnetic behavior where required.",
        "Enables efficient electrical energy conversion and control.",
        "Heating, losses, saturation, and operating limits constrain performance.",
        "Generation, transformers, and industrial drives.",
        "Identify machine type and operating mode before selecting equations.",
    ),
    "Power Systems": _note(
        "Power systems deliver electrical energy from generation through transmission and distribution to loads.",
        "Use a one-line diagram with voltage levels, buses, transformers, lines, loads, and protection zones.",
        "Model balanced or unbalanced operation as appropriate and use consistent per-unit bases and line/phase quantities.",
        "Interconnection supports scalable supply and operational flexibility.",
        "Faults, stability, losses, and protection coordination are core constraints.",
        "Grid planning, operation, protection, and energy delivery.",
        "State base quantities, fault assumptions, system boundary, and voltage convention.",
    ),
    "Electrical & Electronic Measurements": _note(
        "Measurement systems compare an instrument indication with a defined measurand and reference.",
        "Show measurand, sensor, conditioning, instrument, calibration standard, and uncertainty path.",
        "Account for calibration, loading, range, sensitivity, resolution, and uncertainty in interpreting readings.",
        "Reliable measurements support testing, control, and protection.",
        "Instrument loading, drift, noise, and calibration errors affect readings.",
        "Electrical testing, instrumentation, and laboratory work.",
        "Define error sign, reference value, range, and whether readings are RMS, average, or peak.",
    ),
}

THEORY_ALIASES = {
    "Basic Electrical": ("ohm", "ohm's law", "kcl", "kvl", "electrical basics"),
    "Circuit Theory": ("kcl", "kvl", "mesh analysis", "nodal analysis", "rlc"),
    "Network Theory": ("thevenin", "norton", "maximum power transfer"),
    "Analog Electronics": ("op amp", "operational amplifier", "bjt amplifier"),
    "Digital Electronics": ("logic gates", "boolean algebra", "flip flop"),
    "Electrical Machines 1": ("transformer", "dc machine"),
    "Electrical Machines 2": ("induction motor", "synchronous machine"),
    "Signals & Systems": ("convolution", "sampling theorem", "lti system"),
    "Control Systems": ("feedback", "stability", "root locus"),
    "Power Systems 1": ("three phase power", "transmission line"),
    "Power Electronics": ("buck converter", "rectifier", "inverter"),
    "Power System Protection & Switchgear": ("relay", "circuit breaker", "protection"),
    "EMT": ("electromagnetic fields", "maxwell", "coulomb"),
}


GATE_QUESTIONS = [
    {
        "subject": "Electric Circuits", "type": "MCQ",
        "question": "Two ideal resistors of 4 ohm and 12 ohm are connected in parallel. What is their equivalent resistance?",
        "options": {"A": "3 ohm", "B": "4 ohm", "C": "8 ohm", "D": "16 ohm"},
        "answer": "A",
        "explanation": "1/Req = 1/4 + 1/12 = 1/3, so Req = 3 ohm.",
    },
    {
        "subject": "Electromagnetic Fields", "type": "NAT",
        "question": "A point charge of magnitude 2 microcoulomb is in free space. Find the electric-field magnitude 3 m away. Use k = 9e9 N m^2/C^2. Enter N/C.",
        "answer": 2000.0, "tolerance": 0.01,
        "explanation": "E = kQ/r^2 = 9e9 * 2e-6 / 3^2 = 2000 N/C.",
    },
    {
        "subject": "Signals & Systems", "type": "MSQ",
        "question": "Which statements describe a continuous-time LTI system?",
        "options": {
            "A": "It obeys superposition.",
            "B": "A time shift in the input produces the same time shift in the output.",
            "C": "Its response can be represented by convolution with its impulse response.",
            "D": "Every LTI system is necessarily stable.",
        },
        "answer": "A,B,C",
        "explanation": "Linearity and time invariance give superposition, shift invariance, and the convolution representation. Stability is not guaranteed.",
    },
    {
        "subject": "Electrical Machines", "type": "MCQ",
        "question": "An ideal transformer has Np = 1000 turns and Ns = 100 turns. If the primary RMS voltage is 220 V, what is the secondary RMS voltage?",
        "options": {"A": "22 V", "B": "110 V", "C": "220 V", "D": "2200 V"},
        "answer": "A",
        "explanation": "Vs/Vp = Ns/Np = 0.1, hence Vs = 22 V.",
    },
    {
        "subject": "Power Systems", "type": "MCQ",
        "question": "A balanced three-phase load draws 400 V line voltage and 10 A line current at 0.8 lagging power factor. Its active power is closest to:",
        "options": {"A": "3.20 kW", "B": "5.54 kW", "C": "6.93 kW", "D": "8.00 kW"},
        "answer": "B",
        "explanation": "P = sqrt(3) VL IL pf = sqrt(3)*400*10*0.8 = 5.54 kW approximately.",
    },
    {
        "subject": "Control Systems", "type": "MCQ",
        "question": "For a stable unity-feedback system with a type-0 open-loop transfer function and finite nonzero DC gain, the steady-state error to a unit-step input is generally:",
        "options": {"A": "zero", "B": "finite and nonzero", "C": "infinite", "D": "undefined for every type-0 system"},
        "answer": "B",
        "explanation": "For a type-0 system, the step error is 1/(1+Kp), finite and nonzero for finite nonzero position constant Kp.",
    },
    {
        "subject": "Electrical & Electronic Measurements", "type": "NAT",
        "question": "A meter reads 99 V when the reference value is 100 V. Find the magnitude of percentage error.",
        "answer": 1.0, "tolerance": 0.001,
        "explanation": "Magnitude of percentage error = |99 - 100|/100 * 100 = 1%.",
    },
    {
        "subject": "Analog Electronics", "type": "MCQ",
        "question": "An ideal inverting op-amp has Rin = 10 kohm and Rf = 100 kohm. What is its voltage gain?",
        "options": {"A": "-10", "B": "-0.1", "C": "10", "D": "11"},
        "answer": "A",
        "explanation": "Av = -Rf/Rin = -100/10 = -10.",
    },
    {
        "subject": "Digital Electronics", "type": "MSQ",
        "question": "Which statements about 4-bit two's-complement representation are correct?",
        "options": {
            "A": "The representable range is -8 through +7.",
            "B": "There is one representation of zero.",
            "C": "The most significant bit has negative weight.",
            "D": "The representable range is -7 through +8.",
        },
        "answer": "A,B,C",
        "explanation": "An n-bit two's-complement range is -2^(n-1) to 2^(n-1)-1; the MSB has negative weight.",
    },
    {
        "subject": "Power Electronics", "type": "MCQ",
        "question": "An ideal buck converter operates in continuous conduction with input 100 V and duty ratio 0.4. The average output voltage is:",
        "options": {"A": "25 V", "B": "40 V", "C": "60 V", "D": "250 V"},
        "answer": "B",
        "explanation": "For an ideal CCM buck, Vo = D Vin = 0.4 * 100 = 40 V.",
    },
    {
        "subject": "Engineering Maths", "type": "NAT",
        "question": "For x^2 - 5x + 6 = 0, enter the smaller real root.",
        "answer": 2.0, "tolerance": 1e-9,
        "explanation": "Factorization gives (x - 2)(x - 3) = 0; the smaller root is 2.",
    },
    {
        "subject": "General Aptitude", "type": "MCQ",
        "question": "A device costing 800 units is discounted by 15%. What is the sale price?",
        "options": {"A": "680", "B": "700", "C": "720", "D": "785"},
        "answer": "A",
        "explanation": "Discount = 0.15*800 = 120; sale price = 800 - 120 = 680.",
    },
]


LABS = [
    {
        "title": "Ohm's law verification",
        "keywords": ("ohm", "resistor", "v-i"),
        "aim": "Verify the V-I relationship for a resistor within its safe operating region.",
        "apparatus": "Current-limited low-voltage DC supply, resistor, DMMs, leads, and breadboard/trainer.",
        "procedure": "With supply off, wire the ammeter in series and voltmeter across the resistor. Set current limit, energize at low voltage, record several V/I pairs, and de-energize before rewiring.",
        "viva": ("What is the slope of a V-I graph?", "Why is an ammeter connected in series?", "When can a resistor depart from ohmic behavior?"),
        "answers": ("For V on the vertical axis and I on the horizontal axis, the slope is resistance.", "It measures the same branch current and has low internal resistance.", "Heating, high field, or a nonlinear device can make V/I nonconstant."),
    },
    {
        "title": "Thevenin equivalent",
        "keywords": ("thevenin", "norton"),
        "aim": "Find the equivalent source and resistance seen by a selected load.",
        "apparatus": "Low-voltage isolated trainer, resistors, DMM, and leads.",
        "procedure": "Measure open-circuit port voltage. Deactivate independent sources and find the resistance seen at the port, keeping dependent sources active. Reconnect a test load and compare predictions with measurements.",
        "viva": ("How are dependent sources handled?", "What is the relation between Thevenin and Norton forms?", "When does superposition apply?"),
        "answers": ("Keep dependent sources active and use a test source when finding equivalent resistance.", "They have the same terminal behavior; Rth = Rn and Vth = In*Rth.", "For linear circuits when finding voltage or current responses, not directly power."),
    },
    {
        "title": "Transformer open- and short-circuit tests",
        "keywords": ("transformer", "open circuit", "short circuit"),
        "aim": "Estimate transformer equivalent-circuit parameters and losses using approved low-energy test procedures.",
        "apparatus": "Rated transformer, variac or protected source, meters, wattmeter, and protective equipment.",
        "procedure": "Follow the lab's rated-voltage/current procedure and instructor wiring diagram. Record open-circuit and short-circuit readings; never improvise energized wiring.",
        "viva": ("Which loss is estimated by the open-circuit test?", "Why is reduced voltage used for the short-circuit test?", "Why are ratings and protection essential?"),
        "answers": ("At rated voltage and low no-load current, input power mainly estimates core loss.", "The short-circuit impedance is low; a small applied voltage produces rated current without excessive current.", "To prevent shock, overheating, equipment damage, and unsafe fault energy."),
    },
    {
        "title": "PN-junction diode characteristics",
        "keywords": ("diode", "pn junction"),
        "aim": "Observe forward and reverse diode behavior without exceeding device ratings.",
        "apparatus": "Current-limited low-voltage supply, rated diode, series resistor, and DMM.",
        "procedure": "Use the specified series resistor and current limit. Record current and diode voltage at safe increments; do not exceed reverse-voltage or power ratings.",
        "viva": ("What is forward bias?", "Why is a series resistor used?", "What is reverse breakdown?"),
        "answers": ("The p-side is at a higher potential than the n-side, allowing forward conduction.", "It limits current to a safe value.", "A reverse electric field causes a large current; the device must remain within its rated limits."),
    },
    {
        "title": "Series RLC resonance",
        "keywords": ("rlc", "resonance", "resonant"),
        "aim": "Measure the frequency response of a low-voltage series RLC circuit.",
        "apparatus": "Function generator, rated R/L/C components, oscilloscope, and DMM.",
        "procedure": "Use a low signal level, sweep frequency around the predicted resonance, and record current/voltage response. Account for inductor resistance and instrument loading.",
        "viva": ("What condition defines series resonance?", "How does resistance affect selectivity?", "Why can measured resonance differ from the ideal value?"),
        "answers": ("The inductive and capacitive reactances are equal, so net reactance is zero.", "Higher series resistance lowers Q and selectivity.", "Component tolerances, inductor loss, parasitics, and instrument loading shift the response."),
    },
    {
        "title": "Three-phase power measurement",
        "keywords": ("three phase", "power measurement", "wattmeter"),
        "aim": "Measure three-phase power using the method specified by the lab.",
        "apparatus": "Protected three-phase trainer, rated meters/wattmeters, leads, and instructor-approved load.",
        "procedure": "Wire only with the supply isolated and under qualified supervision. Confirm instrument ratings and connections before energizing; record readings and compare with the stated power convention.",
        "viva": ("When is the two-wattmeter method applicable?", "What does a negative wattmeter reading indicate?", "Why must CT/PT polarity be checked?"),
        "answers": ("It measures total power in a three-phase, three-wire circuit; balanced operation is not required.", "The instantaneous average torque is opposite the chosen polarity; in a balanced load it can occur below 0.5 lagging power factor.", "Wrong polarity reverses measured phase relationships and can cause incorrect readings or protection behavior."),
    },
]


PROJECT_IDEAS = (
    "Low-voltage sensor-based LED brightness controller (Arduino or a simulation)",
    "Solar-panel output logger using a low-voltage panel and isolated measurement interface",
    "8051 timer-based traffic-light sequence in a simulator",
    "PLC tank-level sequence using simulated inputs and interlocks",
    "Power-quality waveform analysis using recorded/simulated data",
)

ARDUINO_STARTER = """\
// Low-voltage LDR-to-LED PWM demonstration; verify pin compatibility first.
const int sensorPin = A0;
const int ledPin = 9;

void setup() {
  pinMode(ledPin, OUTPUT);
  Serial.begin(9600);
}

void loop() {
  int reading = analogRead(sensorPin);
  int pwm = map(reading, 0, 1023, 0, 255);
  analogWrite(ledPin, constrain(pwm, 0, 255));
  Serial.println(reading);
  delay(100);
}
"""

CODE_8051_STARTER = """\
/* Keil C51-style LED output example. Port wiring and polarity are board-specific. */
#include <reg51.h>

sbit LED = P1^0;

void main(void) {
    while (1) {
        LED = !LED;
        /* Replace this placeholder with a timer-based delay for the target clock. */
    }
}
"""

PLC_STARTER = """\
PLC ladder concept (not vendor-specific executable syntax):
Rung 1:  STOP_NC  AND  (START_NO OR RUN_LATCH)  -> RUN_LATCH
Rung 2:  RUN_LATCH AND SAFETY_OK               -> MOTOR_OUTPUT
Rung 3:  OVERLOAD_TRIP                          -> unlatch RUN_LATCH

Use a certified safety circuit for personnel protection; ordinary PLC logic
is not a substitute for safety-rated hardware and risk assessment.
"""


def _normalise(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def find_subject_matches(query, choices):
    query_norm = _normalise(query)
    if not query_norm:
        return []
    ranked = []
    for subject in choices:
        names = (subject,) + tuple(SUBJECT_ALIASES.get(subject, ())) + tuple(
            THEORY_ALIASES.get(subject, ())
        )
        score = 0
        for name in names:
            name_norm = _normalise(name)
            if query_norm == name_norm:
                score = max(score, 100)
            elif name_norm and name_norm in query_norm:
                score = max(score, 80 + len(name_norm))
            elif query_norm in name_norm:
                score = max(score, 50 + len(query_norm))
        if score:
            ranked.append((score, subject))
    if not ranked:
        return []
    highest = max(score for score, _ in ranked)
    return [subject for score, subject in ranked if score == highest]


def choose_subject(prompt, choices):
    query = input(prompt).strip()
    if _normalise(query) in ("", "list", "show all"):
        matches = list(choices)
        for index, subject in enumerate(matches, 1):
            print("{}. {}".format(index, subject))
        selection = input("Choose a subject number: ").strip()
        if selection.isdigit() and 1 <= int(selection) <= len(matches):
            return matches[int(selection) - 1]
        print("Invalid selection.")
        return None
    matches = find_subject_matches(query, choices)
    if not matches:
        print("No matching subject found in the curated catalog.")
        return None
    if len(matches) == 1:
        return matches[0]
    print("Several subjects match:")
    for index, subject in enumerate(matches, 1):
        print("{}. {}".format(index, subject))
    selection = input("Choose a number: ").strip()
    if selection.isdigit() and 1 <= int(selection) <= len(matches):
        return matches[int(selection) - 1]
    print("Invalid selection.")
    return None


def _expression_names(expression):
    tree = ast.parse(expression, mode="eval")
    return {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}


_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}
_UNARY_OPERATORS = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FUNCTIONS = {
    "sqrt": math.sqrt,
    "log10": math.log10,
    "exp": math.exp,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "abs": abs,
}


def _evaluate_node(node, values):
    if isinstance(node, ast.Expression):
        return _evaluate_node(node.body, values)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.Name):
        if node.id == "pi":
            return math.pi
        if node.id in values:
            return values[node.id]
        raise ValueError("Missing value for {}.".format(node.id))
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _evaluate_node(node.left, values)
        right = _evaluate_node(node.right, values)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("Exponent is outside the supported range.")
        return _BINARY_OPERATORS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        return _UNARY_OPERATORS[type(node.op)](_evaluate_node(node.operand, values))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        function = _FUNCTIONS.get(node.func.id)
        if function is None or node.keywords or len(node.args) != 1:
            raise ValueError("Unsupported function in formula.")
        return function(_evaluate_node(node.args[0], values))
    raise ValueError("Formula contains an unsupported operation.")


def evaluate_expression(expression, values):
    result = _evaluate_node(ast.parse(expression, mode="eval"), values)
    if not math.isfinite(result):
        raise ValueError("Result is outside the supported numeric range.")
    return result


def _format_number(number):
    return "{:.8g}".format(number)


def _read_number(prompt):
    while True:
        raw = input(prompt).strip()
        try:
            value = float(raw)
        except ValueError:
            print("Enter a number in the unit shown.")
            continue
        if not math.isfinite(value):
            print("Enter a finite number.")
            continue
        return value


def _select_formula(subject):
    formulas = FORMULAS.get(subject, [])
    if not formulas:
        print(FORMULA_NOTES.get(subject, "No vetted formula entry is available for this subject yet."))
        return None
    print("Available formulas for {}:".format(subject))
    for index, formula in enumerate(formulas, 1):
        print("{}. {} [{}]".format(index, formula["title"], formula["equation"]))
    selection = input("Select a formula number: ").strip()
    if not selection.isdigit() or not 1 <= int(selection) <= len(formulas):
        print("Invalid formula selection.")
        return None
    return formulas[int(selection) - 1]


def _show_formula(formula):
    print("{}: {}".format(formula["title"], formula["equation"]))
    print("Assumptions: {}".format(formula["assumptions"]))
    print("Solvable quantities:")
    for target in formula["solve"]:
        variable = formula["variables"][target]
        print("  {} — {} ({})".format(target, variable["label"], variable["unit"] or "dimensionless"))


def run_numerical():
    choices = [subject for subject, formulas in FORMULAS.items() if formulas]
    subject = choose_subject("Subject (type ? for list): ", choices)
    if subject is None:
        return
    formula = _select_formula(subject)
    if formula is None:
        return

    targets = list(formula["solve"])
    print("Find:")
    for index, target in enumerate(targets, 1):
        variable = formula["variables"][target]
        print("{}. {} ({})".format(index, variable["label"], variable["unit"] or "dimensionless"))
    selection = input("Select target number: ").strip()
    if not selection.isdigit() or not 1 <= int(selection) <= len(targets):
        print("Invalid target selection.")
        return
    target = targets[int(selection) - 1]
    expression = formula["solve"][target]
    required = _expression_names(expression) - set(_FUNCTIONS) - {"pi"}
    values = {}
    try:
        for name in sorted(required):
            variable = formula["variables"].get(name)
            if variable is None:
                raise ValueError("Formula catalog is missing variable {}.".format(name))
            unit = variable["unit"] or "dimensionless"
            values[name] = _read_number(
                "Enter {} ({}) [use this unit]: ".format(variable["label"], unit)
            )
        answer = evaluate_expression(expression, values)
        values[target] = answer
        lhs, rhs = formula["equation"].split("=", 1)
        left_value = evaluate_expression(lhs.strip(), values)
        right_value = evaluate_expression(rhs.strip(), values)
        verified = math.isclose(left_value, right_value, rel_tol=1e-8, abs_tol=1e-10)
    except (ValueError, ArithmeticError, SyntaxError) as error:
        print("Cannot solve reliably: {}".format(error))
        return

    target_info = formula["variables"][target]
    print("\nGiven:")
    if values:
        for name in sorted(values):
            if name != target:
                info = formula["variables"][name]
                print("  {} = {} {}".format(name, _format_number(values[name]), info["unit"]))
    print("To Find: {} ({})".format(target_info["label"], target_info["unit"] or "dimensionless"))
    print("Formula: {}".format(formula["equation"]))
    substitution = expression
    numeric_substitution = expression
    for name in sorted(required, key=len, reverse=True):
        unit = formula["variables"][name]["unit"]
        replacement = "({} {})".format(_format_number(values[name]), unit).strip()
        substitution = re.sub(r"\b{}\b".format(re.escape(name)), replacement, substitution)
        numeric_substitution = re.sub(
            r"\b{}\b".format(re.escape(name)),
            "({})".format(_format_number(values[name])),
            numeric_substitution,
        )
    print("Substitution with units: {} = {}".format(target, substitution))
    print("Step-by-step: {} = {} = {} {}".format(
        target, numeric_substitution, _format_number(answer), target_info["unit"]
    ).rstrip())
    print("Final Answer: {} = {} {}".format(
        target, _format_number(answer), target_info["unit"]
    ).rstrip())
    print(
        "Verification check: {} = {}; {}".format(
            _format_number(left_value), _format_number(right_value),
            "PASS" if verified else "FAILED — check inputs and assumptions",
        )
    )
    print("Assumptions: {}".format(formula["assumptions"]))
    print(
        "Magnitude check: result is finite; independently compare it with expected scale, "
        "component ratings, and the real system limits."
    )


def run_theory(subject_query=None):
    if subject_query is None:
        subject_query = input("Subject or topic for exam notes: ").strip()
    subject = choose_subject_from_query(subject_query, list(THEORY_NOTES))
    if subject is None:
        print("No vetted theory note matched. I won't guess; try a listed GATE subject or semester subject.")
        return
    note = THEORY_NOTES[subject]
    print("\n{} — Exam Notes".format(subject))
    for heading, content in note.items():
        print("{}: {}".format(heading, content))


def choose_subject_from_query(query, choices):
    matches = find_subject_matches(query, choices)
    if len(matches) == 1:
        return matches[0]
    if not matches:
        return None
    print("Several note topics match:")
    for index, subject in enumerate(matches, 1):
        print("{}. {}".format(index, subject))
    selection = input("Choose a number: ").strip()
    if selection.isdigit() and 1 <= int(selection) <= len(matches):
        return matches[int(selection) - 1]
    return None


def _question_matches(query):
    query_norm = _normalise(query)
    subjects = list(dict.fromkeys(item["subject"] for item in GATE_QUESTIONS))
    matched_subjects = find_subject_matches(query, subjects)
    if matched_subjects:
        return [item for item in GATE_QUESTIONS if item["subject"] in matched_subjects]
    return [
        item for item in GATE_QUESTIONS
        if query_norm and query_norm in _normalise(item["question"])
    ]


def _answer_question(question):
    print("\n{} | {}".format(question["subject"], question["type"]))
    print("Original GATE-style practice question (not a reproduced previous-year question).")
    print(question["question"])
    if "options" in question:
        for label, option in question["options"].items():
            print("  {}. {}".format(label, option))
    response = input("Your answer (letters; comma-separate MSQ, or number for NAT): ").strip().upper()
    correct = question["answer"]
    if question["type"] == "NAT":
        try:
            submitted = float(response)
            is_correct = math.isfinite(submitted) and math.isclose(
                submitted, correct,
                rel_tol=0.0,
                abs_tol=question.get("tolerance", 1e-3),
            )
        except ValueError:
            is_correct = False
    else:
        submitted = ",".join(sorted(set(re.findall(r"[A-D]", response))))
        is_correct = submitted == correct
    print("Correct." if is_correct else "Not quite. Correct answer: {}".format(correct))
    print("Explanation: {}".format(question["explanation"]))
    return is_correct


def run_gate_practice():
    query = input("GATE subject/topic (or 'all'): ").strip()
    if _normalise(query) == "all":
        candidates = GATE_QUESTIONS
    else:
        candidates = _question_matches(query)
    if not candidates:
        print("No practice question found for that topic in the current curated bank.")
        return
    _answer_question(random.choice(candidates))


def run_mock_test():
    count = min(8, len(GATE_QUESTIONS))
    print("Starting an {}-question mixed mock test. Questions are original GATE-style practice.".format(count))
    questions = random.sample(GATE_QUESTIONS, count)
    score = 0
    for number, question in enumerate(questions, 1):
        print("\nQuestion {}/{}".format(number, count))
        if _answer_question(question):
            score += 1
    print("\nMock test score: {}/{}".format(score, count))
    print("Review each explanation above and revise missed topics.")


def run_lab_help():
    query = input("Experiment/topic (e.g. Ohm, Thevenin, transformer): ").strip().lower()
    matches = [
        lab for lab in LABS
        if any(keyword in query for keyword in lab["keywords"])
    ]
    if not matches:
        print("No matching lab sheet is in the curated set; I won't invent a procedure.")
        print("Available: {}".format("; ".join(lab["title"] for lab in LABS)))
        return
    lab = matches[0]
    print("\n{} — Lab Viva".format(lab["title"]))
    print("Aim: {}".format(lab["aim"]))
    print("Apparatus: {}".format(lab["apparatus"]))
    print("Procedure: {}".format(lab["procedure"]))
    print("Viva questions and answers:")
    for question, answer in zip(lab["viva"], lab["answers"]):
        print("  Q: {}".format(question))
        print("  A: {}".format(answer))
    print("Safety: use the approved lab procedure, ratings, isolation, and qualified supervision.")


def run_project_help():
    mode = input("Choose: ideas, circuit, Arduino code, 8051 code, PLC logic, report, PPT: ").strip().lower()
    if "idea" in mode:
        print("Project starters (adapt to your course and supervisor's approval):")
        for idea in PROJECT_IDEAS:
            print(" - {}".format(idea))
        return
    if "arduino" in mode or "8051" in mode or "plc" in mode:
        print("Safe scope: low-voltage/simulated demonstration only; verify board pinout and ratings.")
        if "arduino" in mode:
            print(ARDUINO_STARTER)
        elif "8051" in mode:
            print("An external ADC is required for analog sensors on a classic 8051 board.")
            print(CODE_8051_STARTER)
        else:
            print(PLC_STARTER)
        return
    if "circuit" in mode:
        print("Suggested block diagram: sensor/input -> signal conditioning -> controller -> low-voltage output -> display/log.")
        print("For the LDR/LED demo: LDR divider -> Arduino analog input -> PWM output -> series resistor -> LED.")
        print("Use a current-limited low-voltage supply; never connect a student prototype directly to mains.")
        return
    if "report" in mode:
        print("Report outline: title; abstract; problem statement; objectives; literature review; "
              "requirements; block/circuit diagram; design calculations; implementation; test plan; "
              "results; safety/risk assessment; limitations; conclusion; references; appendices.")
        return
    if "ppt" in mode or "presentation" in mode:
        print("PPT outline: title/team; problem and motivation; objectives; prior work; block diagram; "
              "design and calculations; components; implementation; test setup; results; cost; "
              "safety/limitations; conclusion; future work; references.")
        return
    print("Choose one of: ideas, circuit, Arduino code, 8051 code, PLC logic, report, PPT.")


def run_formula_revision():
    subject = choose_subject("Subject for formula revision: ", list(FORMULAS))
    if subject is None:
        return
    formulas = FORMULAS.get(subject, [])
    if not formulas:
        print(FORMULA_NOTES.get(subject, "No vetted formula entry is available for this subject yet."))
        return
    print("\n{} — Formula Revision".format(subject))
    for formula in formulas:
        _show_formula(formula)


def load_groq_api_key():
    environment_key = os.environ.get("GROQ_API_KEY", "").strip()
    if environment_key:
        return environment_key

    env_path = Path(__file__).resolve().with_name(".env")
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return ""

    for line in lines:
        entry = line.strip()
        if not entry or entry.startswith("#"):
            continue
        if entry.startswith("export "):
            entry = entry[7:].strip()
        name, separator, value = entry.partition("=")
        if separator and name.strip() == "GROQ_API_KEY":
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            return value.strip()
    return ""


def search_formula_reference(question, limit=6):
    """Return relevant local formula entries to ground the Groq response."""
    ignored = {
        "a", "an", "and", "are", "as", "at", "be", "by", "calculate", "can",
        "do", "explain", "find", "for", "from", "give", "how", "i", "in",
        "is", "it", "me", "of", "on", "or", "please", "solve", "the", "to",
        "what", "when", "where", "which", "with",
    }
    short_symbols = {
        symbol.lower()
        for formulas in FORMULAS.values()
        for formula in formulas
        for symbol in formula["variables"]
        if len(symbol) <= 2
    }
    tokens = {
        token for token in re.findall(r"[a-z0-9]+", question.lower())
        if token not in ignored and (len(token) > 2 or token in short_symbols)
    }
    matched_subjects = set(find_subject_matches(question, list(FORMULAS)))
    ranked = []
    for subject, formulas in FORMULAS.items():
        for formula in formulas:
            variable_context = " ".join(
                "{} {} {}".format(symbol, details["label"], details["unit"])
                for symbol, details in formula["variables"].items()
            )
            searchable = " ".join((
                subject,
                formula["title"],
                formula["equation"],
                formula["assumptions"],
                variable_context,
            )).lower()
            formula_tokens = set(re.findall(r"[a-z0-9]+", searchable))
            score = len(tokens & formula_tokens)
            if subject in matched_subjects:
                score += 5
            if score:
                ranked.append((score, subject, formula))

    ranked.sort(key=lambda item: item[0], reverse=True)
    if not ranked:
        return "No relevant formula entry was found in the local catalog."
    return "\n".join(
        "- {} / {}: {}; targets: {}; assumptions: {}".format(
            subject,
            formula["title"],
            formula["equation"],
            ", ".join(formula["solve"]),
            formula["assumptions"],
        )
        for _, subject, formula in ranked[:limit]
    )


def execute_groq_calculation(arguments):
    """Execute only a selected formula expression from the local formula catalog."""
    if not isinstance(arguments, dict):
        return {"error": "Tool arguments must be a JSON object."}

    subject_name = arguments.get("subject")
    formula_title = arguments.get("formula_title")
    target = arguments.get("target")
    known_values = arguments.get("known_values")
    if not all(isinstance(value, str) and value for value in (subject_name, formula_title, target)):
        return {"error": "Subject, formula title, and target must be provided as strings."}
    if not isinstance(known_values, dict):
        return {"error": "known_values must be an object of numeric values."}

    subject = next(
        (name for name in FORMULAS if _normalise(name) == _normalise(subject_name)),
        None,
    )
    if subject is None:
        return {"error": "Subject is not present in eee_formulas.py."}
    formula = next(
        (
            item for item in FORMULAS[subject]
            if _normalise(item["title"]) == _normalise(formula_title)
        ),
        None,
    )
    if formula is None:
        return {"error": "Formula title is not present for that subject in eee_formulas.py."}
    if target not in formula["solve"]:
        return {"error": "Target symbol is not a supported solve target for that formula."}

    expression = formula["solve"][target]
    required = _expression_names(expression) - set(_FUNCTIONS) - {"pi"}
    if set(known_values) != required:
        return {
            "error": "Provide exactly these known variable symbols in catalog units: {}.".format(
                ", ".join(sorted(required))
            )
        }
    values = {}
    for name, value in known_values.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return {"error": "Known values must be finite numbers."}
        try:
            numeric_value = float(value)
        except OverflowError:
            return {"error": "Known values must be finite numbers."}
        if not math.isfinite(numeric_value):
            return {"error": "Known values must be finite numbers."}
        values[name] = numeric_value

    try:
        answer = evaluate_expression(expression, values)
        values[target] = answer
        lhs, rhs = formula["equation"].split("=", 1)
        left_value = evaluate_expression(lhs.strip(), values)
        right_value = evaluate_expression(rhs.strip(), values)
    except (ValueError, ArithmeticError, SyntaxError) as error:
        return {"error": "Local calculation failed: {}".format(error)}

    target_info = formula["variables"][target]
    verified = math.isclose(left_value, right_value, rel_tol=1e-8, abs_tol=1e-10)
    return {
        "equation": formula["equation"],
        "target": target,
        "value": answer,
        "unit": target_info["unit"],
        "verification": "PASS" if verified else "FAILED",
        "left_side": left_value,
        "right_side": right_value,
        "assumptions": formula["assumptions"],
    }


def run_groq_agent(question=None, voice_mode=False):
    if question is None:
        question = input("Ask / Solve Anything EEE: ").strip()
    else:
        question = question.strip()
    if not question:
        print("Please enter a question.")
        return

    try:
        api_key = load_groq_api_key()
    except (OSError, UnicodeError) as error:
        print("Could not read the project .env file: {}".format(error))
        return

    if not api_key:
        print("Groq API key is missing.")
        print("Copy .env.example to .env, then set GROQ_API_KEY=your_key in .env.")
        print("Create a key at https://console.groq.com/keys.")
        print("The offline modes remain available without an API key.")
        return

    try:
        import requests
    except ImportError:
        print("Groq mode needs requests. Run: py -m pip install -r requirements.txt")
        return

    prompt = (
        "User's EEE question:\n"
        "{}\n\n"
        "Local formula search results from eee_formulas.py:\n"
        "{}".format(question, search_formula_reference(question))
    )
    system_prompt = GROQ_SYSTEM_PROMPT
    if voice_mode:
        system_prompt = (
            GROQ_SYSTEM_PROMPT
            + "\n\nVoice mode: answer in plain conversational text only. "
            "Do not use markdown, headings, hashtags, bullet points, bold, "
            "italics, tables, code fences, or other formatting. Use short "
            "sentences that are natural to speak aloud."
        )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt},
    ]
    headers = {
        "Authorization": "Bearer {}".format(api_key),
        "Content-Type": "application/json",
    }

    for tool_round in range(4):
        try:
            response = requests.post(
                GROQ_API_URL,
                headers=headers,
                json={
                    "model": GROQ_MODEL,
                    "messages": messages,
                    "tools": [GROQ_CALCULATOR_TOOL],
                    "tool_choice": "auto",
                    "temperature": 0.2,
                },
                timeout=90,
            )
        except requests.Timeout:
            print("Groq request timed out. Check your connection and try again.")
            return
        except requests.ConnectionError:
            print("Could not connect to Groq. Check your internet connection.")
            return
        except requests.RequestException as error:
            print("Groq request failed: {}".format(error))
            return

        if not response.ok:
            try:
                error_payload = response.json()
                details = error_payload.get("error", {}).get("message", "")
            except (ValueError, AttributeError):
                details = ""
            details = details[:500] if isinstance(details, str) else ""
            print(
                "Groq API returned HTTP {}{}.".format(
                    response.status_code,
                    ": " + details if details else "",
                )
            )
            print("Check your API key, model access, and Groq account limits.")
            return

        try:
            payload = response.json()
        except ValueError:
            print("Groq returned an invalid JSON response.")
            return
        choices = payload.get("choices") if isinstance(payload, dict) else None
        if not choices or not isinstance(choices[0], dict):
            print("Groq response did not contain a chat completion.")
            return
        message = choices[0].get("message")
        if not isinstance(message, dict):
            print("Groq response did not contain a valid assistant message.")
            return

        tool_calls = message.get("tool_calls") or []
        if not tool_calls:
            answer = message.get("content")
            if not isinstance(answer, str) or not answer.strip():
                print("Groq returned no text answer. Try again or use an offline mode.")
                return
            print("\n{}".format(answer.strip()))
            return answer.strip()

        if tool_round == 3:
            print("Groq exceeded the local calculator tool-call limit; no final answer was accepted.")
            return
        messages.append({
            "role": "assistant",
            "content": message.get("content"),
            "tool_calls": tool_calls,
        })
        for tool_call in tool_calls:
            if not isinstance(tool_call, dict):
                print("Groq returned a malformed tool call.")
                return
            call_id = tool_call.get("id")
            function = tool_call.get("function")
            if not call_id or not isinstance(function, dict):
                print("Groq returned a malformed tool call.")
                return
            if function.get("name") != "eee_calculator":
                tool_result = {"error": "Unsupported tool name."}
            else:
                try:
                    arguments = json.loads(function.get("arguments", "{}"))
                except (TypeError, ValueError):
                    tool_result = {"error": "Tool arguments were not valid JSON."}
                else:
                    tool_result = execute_groq_calculation(arguments)
            messages.append({
                "role": "tool",
                "tool_call_id": call_id,
                "name": "eee_calculator",
                "content": json.dumps(tool_result),
            })


def transcribe_voice_wav(wav_path, api_key):
    try:
        import requests
    except ImportError:
        print("Voice mode needs requests. Run: py -m pip install -r requirements.txt")
        return None

    try:
        with open(wav_path, "rb") as audio_file:
            response = requests.post(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                headers={"Authorization": "Bearer {}".format(api_key)},
                files={"file": ("recording.wav", audio_file, "audio/wav")},
                data={"model": "whisper-large-v3-turbo"},
                timeout=90,
            )
    except requests.Timeout:
        print("Groq transcription timed out. Check your connection and try again.")
        return None
    except requests.ConnectionError:
        print("Could not connect to Groq. Check your internet connection.")
        return None
    except requests.RequestException as error:
        print("Groq transcription failed: {}".format(error))
        return None

    if not response.ok:
        if response.status_code == 429:
            print("Groq transcription is temporarily rate limited. Try again in a few seconds.")
            return None
        try:
            error_payload = response.json()
            details = error_payload.get("error", {}).get("message", "")
        except (ValueError, AttributeError):
            details = ""
        details = details[:500] if isinstance(details, str) else ""
        print("Groq transcription returned HTTP {}{}.".format(
            response.status_code,
            ": " + details if details else "",
        ))
        return None

    try:
        payload = response.json()
    except ValueError:
        print("Groq returned an invalid transcription response.")
        return None
    text = payload.get("text") if isinstance(payload, dict) else None
    if not isinstance(text, str) or not text.strip():
        print("Groq could not transcribe any speech.")
        return None
    return text.strip()


def record_voice_wav():
    try:
        import sounddevice as sd
        import numpy as np
        import wave
        import tempfile
    except ImportError as error:
        print("Voice mode needs sounddevice, numpy, and wave support. {}".format(error))
        print("Run: py -m pip install sounddevice numpy pyttsx3")
        return None

    start = input("Press Enter to start recording (or Q to exit voice mode): ").strip()
    if start.lower() in ("q", "quit", "exit"):
        return "exit"

    chunks = []
    stream = None
    try:
        def callback(indata, frames, time_info, status):
            if status:
                print("Recording status: {}".format(status))
            chunks.append(indata.copy())

        stream = sd.InputStream(
            samplerate=16000,
            channels=1,
            dtype="int16",
            callback=callback,
        )
        stream.start()
        stop = input("Recording... Press Enter to stop: ").strip()
        stream.stop()
        stream.close()
        stream = None
        if stop.lower() in ("q", "quit", "exit"):
            return "exit"
        if not chunks:
            print("No audio was recorded.")
            return None

        audio = np.concatenate(chunks, axis=0)
        temporary = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        wav_path = temporary.name
        temporary.close()
        with wave.open(wav_path, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(16000)
            wav_file.writeframes(audio.reshape(-1).tobytes())
        return wav_path
    except (OSError, sd.PortAudioError) as error:
        print("Could not record audio: {}".format(error))
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:
                pass
        return None


def _speak_in_process(answer):
    import pyttsx3

    engine = pyttsx3.init()
    engine.say(answer)
    engine.runAndWait()
    engine.stop()


def speak_answer(answer):
    cleaned_answer = re.sub(r"[#*_`]", "", str(answer))
    cleaned_answer = re.sub(
        "["
        "\U0001F000-\U0001FAFF"
        "\U0001FC00-\U0001FFFD"
        "\u2600-\u27BF"
        "\uFE0F"
        "\u200D"
        "]",
        "",
        cleaned_answer,
    )
    cleaned_answer = re.sub(r"\s+", " ", cleaned_answer).strip()
    if not cleaned_answer:
        print("There is no spoken text after cleaning.")
        return

    try:
        import sounddevice as sd
        import numpy as np
        import wave
        import tempfile
        import time
        import multiprocessing
    except ImportError as error:
        print("Voice speaking needs multiprocessing, sounddevice, and numpy. {}".format(error))
        print("Run: py -m pip install sounddevice numpy pyttsx3")
        return

    api_key = load_groq_api_key()
    if not api_key:
        print("Groq API key is missing. Voice interruption is unavailable.")

    print("Say stop to interrupt.")
    speaker = multiprocessing.Process(
        target=_speak_in_process,
        args=(cleaned_answer,),
        daemon=True,
    )
    speaker.start()

    last_check = 0.0
    last_volume_print = 0.0
    latest_rms = [0.0]
    audio_buffer = []
    buffer_lock = __import__("threading").Lock()

    def mic_callback(indata, frames, time_info, status):
        chunk = indata.copy().reshape(-1)
        rms = float(np.sqrt(np.mean(chunk.astype(np.float64) ** 2)))
        latest_rms[0] = rms
        with buffer_lock:
            audio_buffer.append(chunk)
            retained_frames = 16000 * 3
            kept = 0
            retained = []
            for item in reversed(audio_buffer):
                if kept >= retained_frames:
                    break
                take = item[-min(len(item), retained_frames - kept):]
                retained.insert(0, take)
                kept += len(take)
            audio_buffer[:] = retained

    mic_stream = None
    try:
        mic_stream = sd.InputStream(
            samplerate=16000,
            channels=1,
            dtype="int16",
            blocksize=1600,
            callback=mic_callback,
        )
        mic_stream.start()
        while speaker.is_alive():
            now = time.monotonic()
            if now - last_volume_print >= 1.0:
                print("Volume: {:.0f}".format(latest_rms[0]))
                last_volume_print = now

            if api_key and latest_rms[0] >= 800 and now - last_check >= 5.0:
                last_check = now
                print("Checking for stop...")
                with buffer_lock:
                    chunks = [chunk.copy() for chunk in audio_buffer]
                if chunks:
                    chunk = np.concatenate(chunks, axis=0)[-16000 * 3 // 2:]
                else:
                    chunk = np.array([], dtype=np.int16)

                wav_path = None
                try:
                    if len(chunk) > 0:
                        temporary = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
                        wav_path = temporary.name
                        temporary.close()
                        with wave.open(wav_path, "wb") as wav_file:
                            wav_file.setnchannels(1)
                            wav_file.setsampwidth(2)
                            wav_file.setframerate(16000)
                            wav_file.writeframes(chunk.tobytes())

                        heard_text = transcribe_voice_wav(wav_path, api_key)
                        print("Heard: {}".format(heard_text if heard_text else ""))
                        if heard_text and "stop" in heard_text.lower():
                            speaker.terminate()
                            print("\nSpeech interrupted.")
                            break
                except Exception as error:
                    print("Could not check voice interruption: {}".format(error))
                finally:
                    if wav_path:
                        try:
                            os.unlink(wav_path)
                        except OSError:
                            pass
            time.sleep(0.05)
    except Exception as error:
        print("Could not monitor voice interruption: {}".format(error))
    finally:
        if mic_stream is not None:
            try:
                mic_stream.stop()
                mic_stream.close()
            except Exception:
                pass
        if speaker.is_alive():
            speaker.terminate()


def run_voice_mode():
    print("\n=== Voice Mode ===")
    try:
        api_key = load_groq_api_key()
    except (OSError, UnicodeError) as error:
        print("Could not read the project .env file: {}".format(error))
        return
    if not api_key:
        print("Groq API key is missing.")
        print("Copy .env.example to .env, then set GROQ_API_KEY=your_key in .env.")
        return

    while True:
        wav_path = record_voice_wav()
        if wav_path == "exit":
            print("Returning to the main menu.")
            return
        if wav_path is None:
            continue
        try:
            question = transcribe_voice_wav(wav_path, api_key)
            if question:
                print("\nTranscription: {}".format(question))
                answer = run_groq_agent(question, voice_mode=True)
                if answer:
                    speak_answer(answer)
        finally:
            try:
                os.unlink(wav_path)
            except OSError:
                pass


def run_ask_anything():
    question = input("Ask an EEE question (formula/theory/lab topic): ").strip()
    subject = choose_subject_from_query(question, list(THEORY_NOTES))
    if subject:
        note = THEORY_NOTES[subject]
        print("\n{} — concise theory answer".format(subject))
        print("Definition: {}".format(note["Definition"]))
        print("Working: {}".format(note["Working / derivation"]))
        print("Exam point: {}".format(note["Exam important points"]))
        print("For a numerical, use mode 1 and select a formula from the formula catalog.")
        return
    formula_subject = choose_subject_from_query(question, list(FORMULAS))
    if formula_subject and FORMULAS.get(formula_subject):
        print("{} formula reference:".format(formula_subject))
        for formula in FORMULAS[formula_subject]:
            print(" - {}: {}".format(formula["title"], formula["equation"]))
        print("Use mode 1 to calculate with a selected formula.")
        return
    print("I don't have a vetted answer for that wording/topic yet. I won't guess.")
    print("Try Theory/Notes, Formula Revision, GATE Practice, or a supported lab topic.")


def show_syllabus():
    for semester, subjects in SUBJECTS_BY_SEMESTER.items():
        print("{}: {}".format(semester, "; ".join(subjects)))
    print("GATE EE: {}".format("; ".join(GATE_SUBJECTS)))


def show_menu():
    print("\n=== EEEAgent | Semester + GATE EE Study Assistant ===")
    print("0. Ask / Solve Anything EEE (Groq AI)")
    print("1. Solve Numerical")
    print("2. Theory / Notes for Exam")
    print("3. GATE / MCQ Practice")
    print("4. Lab Experiments & Viva")
    print("5. Project Help")
    print("6. Ask Anything EEE (offline reference)")
    print("7. Formula Revision (subject-wise)")
    print("8. Mock Test")
    print("9. Show Semester & GATE Syllabus")
    print("V. Voice Mode")
    print("Q. Exit")


def main():
    actions = {
        "0": run_groq_agent,
        "1": run_numerical,
        "2": run_theory,
        "3": run_gate_practice,
        "4": run_lab_help,
        "5": run_project_help,
        "6": run_ask_anything,
        "7": run_formula_revision,
        "8": run_mock_test,
        "9": show_syllabus,
        "v": run_voice_mode,
    }
    while True:
        show_menu()
        choice = input("Select an option: ").strip().lower()
        if choice in ("q", "quit", "exit"):
            print("Goodbye.")
            return
        action = actions.get(choice)
        if action is None:
            print("Invalid option. Choose 0-9, V for voice mode, or Q to exit.")
            continue
        action()


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye.")
