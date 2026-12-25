"""Curated syllabus and formula reference used by EEEAgent.

Expressions in FORMULAS use a small arithmetic syntax evaluated by main.py;
they are not arbitrary Python code.
"""


def _v(label, unit):
    return {"label": label, "unit": unit}


def _f(title, equation, variables, solve, assumptions):
    return {
        "title": title,
        "equation": equation,
        "variables": variables,
        "solve": solve,
        "assumptions": assumptions,
    }


SUBJECTS_BY_SEMESTER = {
    "Semester 1": (
        "Maths 1", "Physics", "Chemistry", "Basic Electrical",
        "C Programming", "Engineering Graphics",
    ),
    "Semester 2": (
        "Maths 2", "Basic Electronics", "Data Structures",
        "Environmental Science",
    ),
    "Semester 3": (
        "Maths 3", "Circuit Theory", "Analog Electronics",
        "Digital Electronics", "EMT", "Electrical Machines 1",
    ),
    "Semester 4": (
        "Network Theory", "Signals & Systems", "Electrical Machines 2",
        "Measurements & Instrumentation", "Microprocessor 8085",
        "Control Systems",
    ),
    "Semester 5": (
        "Power Systems 1", "Power Electronics", "Microcontroller 8051",
        "DSP", "Communication Systems", "Electric Drives",
    ),
    "Semester 6": (
        "Power Systems 2", "Power System Protection & Switchgear",
        "High Voltage Engineering", "Embedded Systems", "VLSI",
        "Renewable Energy",
    ),
    "Semester 7": (
        "Smart Grid", "EV Technology", "PLC & SCADA",
        "Estimation & Costing", "Project 1", "Electives",
    ),
    "Semester 8": (
        "Project 2", "Industrial Automation", "Power Quality", "FACTS",
        "Electives", "Internship/Viva",
    ),
}

GATE_SUBJECTS = (
    "Engineering Maths", "General Aptitude", "Electric Circuits",
    "Electromagnetic Fields", "Signals & Systems", "Electrical Machines",
    "Power Systems", "Control Systems",
    "Electrical & Electronic Measurements", "Analog Electronics",
    "Digital Electronics", "Power Electronics",
)

SUBJECT_ALIASES = {
    "Maths 1": ("engineering mathematics 1", "calculus 1"),
    "Maths 2": ("engineering mathematics 2", "calculus 2"),
    "Maths 3": ("engineering mathematics 3", "probability"),
    "EMT": ("electromagnetic theory", "electromagnetic fields"),
    "DSP": ("digital signal processing",),
    "Electrical Machines 1": ("machines 1", "dc machines"),
    "Electrical Machines 2": ("machines 2", "induction machines"),
    "Electrical Machines": ("transformer", "dc machine", "induction machine"),
    "Measurements & Instrumentation": ("instrumentation", "measurements"),
    "Electrical & Electronic Measurements": ("electrical measurements",),
    "Microprocessor 8085": ("8085", "8085 microprocessor"),
    "Microcontroller 8051": ("8051", "8051 microcontroller"),
    "Electric Circuits": ("circuit analysis", "network theory"),
    "Power Systems 1": ("power system", "power systems"),
    "Power Systems 2": ("power system", "power systems"),
    "Environmental Science": ("environment", "environmental studies"),
    "EV Technology": ("electric vehicle", "electric vehicles"),
    "PLC & SCADA": ("plc", "scada"),
    "FACTS": ("flexible ac transmission",),
}


FORMULAS = {
    "Maths 1": [
        _f(
            "Quadratic roots",
            "x1 = (-b + sqrt(b*b - 4*a*c)) / (2*a)",
            {"x1": _v("root", ""), "a": _v("quadratic coefficient", ""),
             "b": _v("linear coefficient", ""), "c": _v("constant", "")},
            {"x1": "(-b + sqrt(b*b - 4*a*c)) / (2*a)"},
            "For a*x^2 + b*x + c = 0, a must be nonzero and the discriminant must be nonnegative for real roots.",
        ),
    ],
    "Physics": [
        _f(
            "Constant-acceleration velocity",
            "v = u + a*t",
            {"v": _v("final velocity", "m/s"), "u": _v("initial velocity", "m/s"),
             "a": _v("constant acceleration", "m/s^2"), "t": _v("time", "s")},
            {"v": "u + a*t", "u": "v - a*t", "a": "(v-u)/t", "t": "(v-u)/a"},
            "One-dimensional motion with constant acceleration; division targets require nonzero denominators.",
        ),
    ],
    "Chemistry": [
        _f(
            "pH from hydrogen-ion concentration",
            "pH = -log10(H)",
            {"pH": _v("pH", ""), "H": _v("hydrogen-ion concentration", "mol/L")},
            {"pH": "-log10(H)"},
            "Uses the dilute-solution concentration approximation; H must be positive and expressed in mol/L.",
        ),
    ],
    "Basic Electrical": [
        _f(
            "Ohm's law",
            "V = I*R",
            {"V": _v("voltage", "V"), "I": _v("current", "A"), "R": _v("resistance", "ohm")},
            {"V": "I*R", "I": "V/R", "R": "V/I"},
            "Ideal lumped resistor under the stated operating conditions.",
        ),
        _f(
            "DC electrical power",
            "P = V*I",
            {"P": _v("power", "W"), "V": _v("voltage", "V"), "I": _v("current", "A")},
            {"P": "V*I", "V": "P/I", "I": "P/V"},
            "Passive DC load using consistent voltage and current values.",
        ),
        _f(
            "Two resistors in parallel",
            "Req = 1/(1/R1 + 1/R2)",
            {"Req": _v("equivalent resistance", "ohm"), "R1": _v("resistor 1", "ohm"),
             "R2": _v("resistor 2", "ohm")},
            {"Req": "1/(1/R1 + 1/R2)"},
            "Two positive resistors connected across the same two nodes.",
        ),
        _f(
            "Resistors in series",
            "Req = R1 + R2",
            {"Req": _v("equivalent resistance", "ohm"), "R1": _v("resistor 1", "ohm"),
             "R2": _v("resistor 2", "ohm")},
            {"Req": "R1 + R2"},
            "Two resistors connected end-to-end with no other branch at their shared node.",
        ),
        _f(
            "Single-phase AC active power",
            "P = Vrms*Irms*pf",
            {"P": _v("active power", "W"), "Vrms": _v("RMS voltage", "V"),
             "Irms": _v("RMS current", "A"), "pf": _v("true power factor", "")},
            {"P": "Vrms*Irms*pf"},
            "Sinusoidal single-phase operation; for distorted waveforms use true power factor and appropriate measurements.",
        ),
    ],
    "C Programming": [],
    "Engineering Graphics": [
        _f(
            "Drawing length from scale",
            "drawing_length = actual_length/scale",
            {"drawing_length": _v("drawing length", "mm"), "actual_length": _v("actual length", "mm"),
             "scale": _v("scale (actual/drawing)", "")},
            {"drawing_length": "actual_length/scale"},
            "Scale is the actual-to-drawing length ratio; both lengths must use the same unit.",
        ),
    ],
    "Maths 2": [
        _f(
            "Euclidean norm in two dimensions",
            "length = sqrt(x*x + y*y)",
            {"length": _v("vector magnitude", ""), "x": _v("x component", ""),
             "y": _v("y component", "")},
            {"length": "sqrt(x*x + y*y)"},
            "Magnitude of a two-component vector in orthogonal Cartesian coordinates.",
        ),
    ],
    "Basic Electronics": [
        _f(
            "BJT common-emitter current gain",
            "beta = Ic/Ib",
            {"beta": _v("DC current gain", ""), "Ic": _v("collector current", "A"),
             "Ib": _v("base current", "A")},
            {"beta": "Ic/Ib", "Ic": "beta*Ib", "Ib": "Ic/beta"},
            "Approximate forward-active-region relation; real transistor gain varies with operating point and device.",
        ),
        _f(
            "Ideal Shockley diode equation",
            "Id = Is*(exp(Vd/(n*Vt)) - 1)",
            {"Id": _v("diode current", "A"), "Is": _v("reverse saturation current", "A"),
             "Vd": _v("junction voltage", "V"), "n": _v("ideality factor", ""),
             "Vt": _v("thermal voltage", "V")},
            {"Id": "Is*(exp(Vd/(n*Vt)) - 1)"},
            "Ideal diode equation; temperature, series resistance, breakdown, and high-level injection effects are ignored.",
        ),
    ],
    "Data Structures": [],
    "Environmental Science": [
        _f(
            "Operational emissions estimate",
            "CO2 = energy*factor",
            {"CO2": _v("estimated emissions", "kg CO2e"), "energy": _v("energy use", "kWh"),
             "factor": _v("emission factor", "kg CO2e/kWh")},
            {"CO2": "energy*factor", "energy": "CO2/factor", "factor": "CO2/energy"},
            "A simplified estimate; use the location- and period-specific published emission factor.",
        ),
    ],
    "Maths 3": [
        _f(
            "Angular frequency",
            "omega = 2*pi*f",
            {"omega": _v("angular frequency", "rad/s"), "f": _v("frequency", "Hz")},
            {"omega": "2*pi*f", "f": "omega/(2*pi)"},
            "For a periodic sinusoidal quantity; pi is the mathematical constant.",
        ),
    ],
    "Circuit Theory": [
        _f(
            "Capacitive reactance magnitude",
            "Xc = 1/(2*pi*f*C)",
            {"Xc": _v("capacitive reactance magnitude", "ohm"), "f": _v("frequency", "Hz"),
             "C": _v("capacitance", "F")},
            {"Xc": "1/(2*pi*f*C)", "f": "1/(2*pi*Xc*C)", "C": "1/(2*pi*f*Xc)"},
            "Ideal capacitor in sinusoidal steady state; f and C must be positive.",
        ),
        _f(
            "Inductive reactance magnitude",
            "Xl = 2*pi*f*L",
            {"Xl": _v("inductive reactance magnitude", "ohm"), "f": _v("frequency", "Hz"),
             "L": _v("inductance", "H")},
            {"Xl": "2*pi*f*L", "f": "Xl/(2*pi*L)", "L": "Xl/(2*pi*f)"},
            "Ideal inductor in sinusoidal steady state.",
        ),
        _f(
            "Series RLC impedance magnitude",
            "Z = sqrt(R*R + (Xl-Xc)*(Xl-Xc))",
            {"Z": _v("impedance magnitude", "ohm"), "R": _v("series resistance", "ohm"),
             "Xl": _v("inductive reactance magnitude", "ohm"),
             "Xc": _v("capacitive reactance magnitude", "ohm")},
            {"Z": "sqrt(R*R + (Xl-Xc)*(Xl-Xc))"},
            "Series RLC circuit in sinusoidal steady state; reactances are magnitudes at the same frequency.",
        ),
    ],
    "Analog Electronics": [
        _f(
            "Inverting op-amp gain",
            "Av = -Rf/Rin",
            {"Av": _v("voltage gain", ""), "Rf": _v("feedback resistance", "ohm"),
             "Rin": _v("input resistance", "ohm")},
            {"Av": "-Rf/Rin", "Rf": "-Av*Rin", "Rin": "-Rf/Av"},
            "Ideal op-amp, negative feedback, linear operation, and nonzero input resistance.",
        ),
    ],
    "Digital Electronics": [
        _f(
            "Number of states represented by n bits",
            "states = 2**n",
            {"states": _v("number of distinct bit patterns", ""), "n": _v("number of bits", "bit")},
            {"states": "2**n"},
            "Counts unsigned bit patterns; signed representation changes the represented value range.",
        ),
    ],
    "EMT": [
        _f(
            "Electric field from point charge",
            "E = k*Q/r**2",
            {"E": _v("electric field magnitude", "N/C"), "k": _v("Coulomb constant", "N*m^2/C^2"),
             "Q": _v("point charge magnitude", "C"), "r": _v("distance", "m")},
            {"E": "k*Q/r**2"},
            "Magnitude in a homogeneous medium for a point charge; vector direction and superposition must also be considered.",
        ),
    ],
    "Electrical Machines 1": [
        _f(
            "Transformer induced RMS emf",
            "E = 4.44*f*N*Phi",
            {"E": _v("induced RMS emf", "V"), "f": _v("frequency", "Hz"),
             "N": _v("number of turns", "turn"), "Phi": _v("maximum core flux", "Wb")},
            {"E": "4.44*f*N*Phi"},
            "Sinusoidal core flux; ideal transformer emf equation.",
        ),
    ],
    "Network Theory": [
        _f(
            "Series RLC resonant frequency",
            "f0 = 1/(2*pi*sqrt(L*C))",
            {"f0": _v("resonant frequency", "Hz"), "L": _v("inductance", "H"),
             "C": _v("capacitance", "F")},
            {"f0": "1/(2*pi*sqrt(L*C))"},
            "Ideal lumped series RLC resonance; positive L and C.",
        ),
        _f(
            "Maximum power to a resistive load",
            "Pmax = Vth*Vth/(4*Rth)",
            {"Pmax": _v("maximum load power", "W"), "Vth": _v("Thevenin open-circuit voltage", "V"),
             "Rth": _v("Thevenin resistance", "ohm")},
            {"Pmax": "Vth*Vth/(4*Rth)"},
            "Linear DC network with a resistive Thevenin equivalent and a matched load RL = Rth.",
        ),
    ],
    "Signals & Systems": [
        _f(
            "Nyquist minimum sampling rate",
            "fs_min = 2*fmax",
            {"fs_min": _v("minimum sampling frequency", "Hz"),
             "fmax": _v("highest signal frequency", "Hz")},
            {"fs_min": "2*fmax"},
            "For a band-limited baseband signal; practical anti-alias filtering and margin are required.",
        ),
    ],
    "Electrical Machines 2": [
        _f(
            "Synchronous speed",
            "Ns = 120*f/P",
            {"Ns": _v("synchronous speed", "rpm"), "f": _v("supply frequency", "Hz"),
             "P": _v("number of poles", "pole")},
            {"Ns": "120*f/P", "f": "Ns*P/120", "P": "120*f/Ns"},
            "Balanced AC machine; P is the total number of poles.",
        ),
        _f(
            "Induction-motor slip",
            "s = (Ns-Nr)/Ns",
            {"s": _v("per-unit slip", ""), "Ns": _v("synchronous speed", "rpm"),
             "Nr": _v("rotor speed", "rpm")},
            {"s": "(Ns-Nr)/Ns", "Ns": "Nr/(1-s)", "Nr": "Ns*(1-s)"},
            "Motor motoring operation uses 0 <= s <= 1; generating and plugging modes can have other slip ranges.",
        ),
    ],
    "Measurements & Instrumentation": [
        _f(
            "Percentage error",
            "error_percent = 100*(measured-true)/true",
            {"error_percent": _v("signed percentage error", "%"),
             "measured": _v("measured value", "unit"), "true": _v("reference value", "unit")},
            {"error_percent": "100*(measured-true)/true"},
            "Reference value must be nonzero; measured and true quantities use the same unit.",
        ),
    ],
    "Microprocessor 8085": [
        _f(
            "8085 addressable memory capacity",
            "bytes = 2**address_bits",
            {"bytes": _v("addressable byte locations", "byte"),
             "address_bits": _v("address width", "bit")},
            {"bytes": "2**address_bits"},
            "Byte-addressable memory with a full, unbanked address space.",
        ),
    ],
    "Control Systems": [
        _f(
            "Negative-feedback closed-loop transfer function",
            "T = G/(1 + G*H)",
            {"T": _v("closed-loop transfer function", ""),
             "G": _v("forward-path transfer function", ""),
             "H": _v("feedback-path transfer function", "")},
            {"T": "G/(1 + G*H)"},
            "Linear time-invariant single-loop negative feedback; expressions are evaluated at the same s or frequency.",
        ),
    ],
    "Power Systems 1": [
        _f(
            "Balanced three-phase active power",
            "P = sqrt(3)*VL*IL*pf",
            {"P": _v("total active power", "W"), "VL": _v("line-to-line RMS voltage", "V"),
             "IL": _v("line RMS current", "A"), "pf": _v("power factor", "")},
            {"P": "sqrt(3)*VL*IL*pf", "VL": "P/(sqrt(3)*IL*pf)",
             "IL": "P/(sqrt(3)*VL*pf)", "pf": "P/(sqrt(3)*VL*IL)"},
            "Balanced sinusoidal three-phase system; pf is the displacement power factor.",
        ),
    ],
    "Power Electronics": [
        _f(
            "Ideal buck-converter output voltage",
            "Vo = D*Vin",
            {"Vo": _v("average output voltage", "V"), "D": _v("duty ratio", ""),
             "Vin": _v("input voltage", "V")},
            {"Vo": "D*Vin", "D": "Vo/Vin", "Vin": "Vo/D"},
            "Ideal continuous-conduction buck converter in continuous-conduction mode.",
        ),
    ],
    "Microcontroller 8051": [
        _f(
            "Classic 12-clock 8051 timer interval",
            "t = counts*12/fosc",
            {"t": _v("timer interval", "s"), "counts": _v("timer counts", "count"),
             "fosc": _v("oscillator frequency", "Hz")},
            {"t": "counts*12/fosc", "counts": "t*fosc/12", "fosc": "counts*12/t"},
            "Classic 12 oscillator clocks per machine cycle and timer increment; derivatives vary by 8051-compatible core.",
        ),
    ],
    "DSP": [
        _f(
            "Ideal N-bit ADC signal-to-quantization-noise ratio",
            "SNRdB = 6.02*N + 1.76",
            {"SNRdB": _v("ideal full-scale sine SQNR", "dB"), "N": _v("ADC resolution", "bit")},
            {"SNRdB": "6.02*N + 1.76", "N": "(SNRdB - 1.76)/6.02"},
            "Ideal uniform quantizer, full-scale sinusoidal input, and quantization-noise assumptions.",
        ),
    ],
    "Communication Systems": [
        _f(
            "AM modulation index from envelope",
            "m = (Vmax-Vmin)/(Vmax+Vmin)",
            {"m": _v("AM modulation index", ""), "Vmax": _v("maximum envelope", "V"),
             "Vmin": _v("minimum envelope", "V")},
            {"m": "(Vmax-Vmin)/(Vmax+Vmin)"},
            "Conventional single-tone AM with a measurable, nonzero envelope sum.",
        ),
    ],
    "Electric Drives": [
        _f(
            "Rotational mechanical power",
            "P = T*omega",
            {"P": _v("mechanical power", "W"), "T": _v("torque", "N*m"),
             "omega": _v("angular speed", "rad/s")},
            {"P": "T*omega", "T": "P/omega", "omega": "P/T"},
            "Instantaneous or steady rotational power with torque and angular speed at the same shaft.",
        ),
    ],
    "Power Systems 2": [
        _f(
            "Thevenin fault-current magnitude",
            "If = Vph/Zth",
            {"If": _v("fault current magnitude", "A"), "Vph": _v("prefault phase voltage", "V"),
             "Zth": _v("Thevenin impedance magnitude", "ohm")},
            {"If": "Vph/Zth"},
            "Single-phase equivalent magnitude using the Thevenin impedance seen from the fault; fault impedance is neglected.",
        ),
    ],
    "Power System Protection & Switchgear": [
        _f(
            "Plug setting multiplier",
            "PSM = Ifault/Ipickup",
            {"PSM": _v("plug setting multiplier", ""), "Ifault": _v("relay fault current", "A"),
             "Ipickup": _v("relay pickup current", "A")},
            {"PSM": "Ifault/Ipickup"},
            "Relay current quantities must be referred to the same side of any instrument transformer.",
        ),
    ],
    "High Voltage Engineering": [
        _f(
            "Average electric field across a uniform gap",
            "E = V/d",
            {"E": _v("average field magnitude", "V/m"), "V": _v("voltage across gap", "V"),
             "d": _v("gap spacing", "m")},
            {"E": "V/d"},
            "Uniform-field approximation; edge effects and nonuniform electrode geometry are ignored.",
        ),
    ],
    "Embedded Systems": [
        _f(
            "Ideal processor execution time",
            "time = cycles/fclk",
            {"time": _v("execution time", "s"), "cycles": _v("required clock cycles", "cycle"),
             "fclk": _v("clock frequency", "Hz")},
            {"time": "cycles/fclk"},
            "Single clock domain with the stated cycle count; wait states and peripheral delays are excluded.",
        ),
    ],
    "VLSI": [
        _f(
            "CMOS dynamic switching power",
            "Pdyn = alpha*C*V**2*f",
            {"Pdyn": _v("dynamic power", "W"), "alpha": _v("activity factor", ""),
             "C": _v("effective switched capacitance", "F"), "V": _v("supply voltage", "V"),
             "f": _v("clock frequency", "Hz")},
            {"Pdyn": "alpha*C*V**2*f"},
            "Approximate dynamic power; leakage, short-circuit, clock-tree and other power are excluded.",
        ),
    ],
    "Renewable Energy": [
        _f(
            "Capacity factor",
            "CF = Eactual/(Prated*hours)",
            {"CF": _v("capacity factor", ""), "Eactual": _v("energy generated", "kWh"),
             "Prated": _v("rated power", "kW"), "hours": _v("period duration", "h")},
            {"CF": "Eactual/(Prated*hours)"},
            "Energy and rated power must cover the same period; CF is normally between 0 and 1.",
        ),
    ],
    "Smart Grid": [
        _f(
            "Load factor",
            "LF = Pavg/Ppeak",
            {"LF": _v("load factor", ""), "Pavg": _v("average demand", "W"),
             "Ppeak": _v("peak demand", "W")},
            {"LF": "Pavg/Ppeak"},
            "Average and peak demand must refer to the same interval and measurement boundary.",
        ),
    ],
    "EV Technology": [
        _f(
            "Nominal battery energy",
            "E = V*Ah",
            {"E": _v("nominal energy", "Wh"), "V": _v("nominal pack voltage", "V"),
             "Ah": _v("capacity", "Ah")},
            {"E": "V*Ah"},
            "Approximate nominal energy; usable energy depends on chemistry, temperature, age, and operating limits.",
        ),
    ],
    "PLC & SCADA": [
        _f(
            "Linear analog input scaling",
            "eng = engmin + (raw-rawmin)*(engmax-engmin)/(rawmax-rawmin)",
            {"eng": _v("engineering-unit value", "unit"), "engmin": _v("engineering lower limit", "unit"),
             "engmax": _v("engineering upper limit", "unit"), "raw": _v("raw input", "count"),
             "rawmin": _v("raw lower limit", "count"), "rawmax": _v("raw upper limit", "count")},
            {"eng": "engmin + (raw-rawmin)*(engmax-engmin)/(rawmax-rawmin)"},
            "Linear scaling with rawmax different from rawmin; clamp and diagnose out-of-range signals separately.",
        ),
    ],
    "Estimation & Costing": [
        _f(
            "Energy charge",
            "cost = energy*tariff",
            {"cost": _v("energy charge", "currency"), "energy": _v("energy consumed", "kWh"),
             "tariff": _v("energy tariff", "currency/kWh")},
            {"cost": "energy*tariff"},
            "Excludes fixed charges, taxes, demand charges, time-of-use rates, and other bill adjustments.",
        ),
    ],
    "Project 1": [],
    "Project 2": [],
    "Electives": [],
    "Industrial Automation": [
        _f(
            "Rotational speed conversion",
            "omega = 2*pi*rpm/60",
            {"omega": _v("angular speed", "rad/s"), "rpm": _v("rotational speed", "rpm")},
            {"omega": "2*pi*rpm/60", "rpm": "omega*60/(2*pi)"},
            "Converts revolutions per minute to radians per second.",
        ),
    ],
    "Power Quality": [
        _f(
            "Voltage total harmonic distortion",
            "THDpercent = 100*Vharm/Vfund",
            {"THDpercent": _v("voltage THD", "%"),
             "Vharm": _v("root-sum-square harmonic RMS voltage", "V"),
             "Vfund": _v("fundamental RMS voltage", "V")},
            {"THDpercent": "100*Vharm/Vfund"},
            "Vharm is the root-sum-square of included harmonic RMS components; fundamental RMS must be nonzero.",
        ),
    ],
    "FACTS": [
        _f(
            "Lossless two-bus real power transfer",
            "P = Vs*Vr/X*sin(delta)",
            {"P": _v("real power transfer", "W"), "Vs": _v("sending-end voltage magnitude", "V"),
             "Vr": _v("receiving-end voltage magnitude", "V"), "X": _v("series reactance", "ohm"),
             "delta": _v("voltage angle difference", "rad")},
            {"P": "Vs*Vr/X*sin(delta)"},
            "Lossless per-phase equivalent using per-phase voltage magnitudes and reactance; total balanced three-phase power is three times this result. Convert degrees to radians before entry.",
        ),
    ],
    "Internship/Viva": [],
    "Engineering Maths": [
        _f(
            "Quadratic roots",
            "x1 = (-b + sqrt(b*b - 4*a*c)) / (2*a)",
            {"x1": _v("root", ""), "a": _v("quadratic coefficient", ""),
             "b": _v("linear coefficient", ""), "c": _v("constant", "")},
            {"x1": "(-b + sqrt(b*b - 4*a*c)) / (2*a)"},
            "For real roots of a*x^2 + b*x + c = 0; a must be nonzero and the discriminant nonnegative.",
        ),
    ],
    "General Aptitude": [
        _f(
            "Percentage of a quantity",
            "part = whole*percent/100",
            {"part": _v("part", "unit"), "whole": _v("whole quantity", "unit"),
             "percent": _v("percentage", "%")},
            {"part": "whole*percent/100"},
            "Percent is entered as a number from 0 to 100 for the usual interpretation.",
        ),
    ],
    "Electric Circuits": [
        _f(
            "Ohm's law",
            "V = I*R",
            {"V": _v("voltage", "V"), "I": _v("current", "A"), "R": _v("resistance", "ohm")},
            {"V": "I*R", "I": "V/R", "R": "V/I"},
            "Ideal lumped resistor under the stated operating conditions.",
        ),
    ],
    "Electromagnetic Fields": [
        _f(
            "Electric field from point charge",
            "E = k*Q/r**2",
            {"E": _v("electric field magnitude", "N/C"), "k": _v("Coulomb constant", "N*m^2/C^2"),
             "Q": _v("point charge magnitude", "C"), "r": _v("distance", "m")},
            {"E": "k*Q/r**2"},
            "Point charge in a homogeneous medium; vector direction and superposition are not calculated.",
        ),
    ],
    "Electrical Machines": [
        _f(
            "Transformer induced RMS emf",
            "E = 4.44*f*N*Phi",
            {"E": _v("induced RMS emf", "V"), "f": _v("frequency", "Hz"),
             "N": _v("number of turns", "turn"), "Phi": _v("maximum flux", "Wb")},
            {"E": "4.44*f*N*Phi"},
            "Sinusoidal core flux; ideal transformer emf equation.",
        ),
    ],
    "Power Systems": [
        _f(
            "Balanced three-phase active power",
            "P = sqrt(3)*VL*IL*pf",
            {"P": _v("total active power", "W"), "VL": _v("line-to-line RMS voltage", "V"),
             "IL": _v("line RMS current", "A"), "pf": _v("power factor", "")},
            {"P": "sqrt(3)*VL*IL*pf"},
            "Balanced sinusoidal three-phase system and displacement power factor.",
        ),
    ],
    "Electrical & Electronic Measurements": [
        _f(
            "Percentage error",
            "error_percent = 100*(measured-true)/true",
            {"error_percent": _v("signed percentage error", "%"),
             "measured": _v("measured value", "unit"), "true": _v("reference value", "unit")},
            {"error_percent": "100*(measured-true)/true"},
            "Reference value must be nonzero; both quantities use the same unit.",
        ),
    ],
}

FORMULA_NOTES = {
    "C Programming": "No single engineering formula applies. Use algorithm-specific complexity and language semantics; complexity is not a numeric circuit formula.",
    "Data Structures": "No single formula applies. Select the data structure and operation; time and space complexity depend on implementation and input.",
    "Project 1": "Project calculations depend on the selected design. Verify component ratings, assumptions, and measurements against the actual circuit.",
    "Project 2": "Project calculations depend on the selected design. Verify component ratings, assumptions, and measurements against the actual circuit.",
    "Electives": "Elective formulas depend on the chosen course. Specify the elective and topic before selecting a formula.",
    "Internship/Viva": "There is no single formula for internship or viva work; use the verified method and specifications for the equipment studied.",
}
