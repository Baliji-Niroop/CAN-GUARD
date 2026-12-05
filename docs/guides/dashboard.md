<!-- nav -->
[Docs index](../README.md)

# Dashboard guide

> SIMULATED DATA. A banner at the top of every page says so.

**Start it:** double-click `run.bat` (Windows), or `python tasks.py dashboard`, then open http://localhost:8501.
It needs trained models: `run.bat` builds the quick ones automatically on first use; `python tasks.py all` builds the
full ones (the reported results come from the full model).

## Layout
- **Left sidebar:** the six pages, grouped *Start / Explore / Understand*, and the **Model** selector.
- **Model** — *Full model (1800 drives)* is the one all reported results come from. *Quick demo model (61 drives)*
  is tiny and only meant to show the mechanics; its verdicts are much less reliable.
- Every control has a **?** tooltip explaining what it does and why you would change it.
- Every chart has an **ℹ️ How to read this** box under it.

## The four verdicts (used everywhere)
| Badge | Means | What to do |
|---|---|---|
| 🛑 Cyberattack suspected | Someone is sending fake data on the bus | Security incident: log, alert, stop trusting the signal |
| 🔧 Sensor fault | The sensor or wiring is broken; nobody is attacking | Workshop: check sensor, connector, wiring |
| 🛞 Benign driving effect | Physics really changed (ABS, wheel spin, bump, tyre change) | Nothing |
| ⚪ Noise / no real problem | A small blip, most likely noise | Nothing |
Colours always come with an icon and a label, so they never carry meaning alone.

## Pages

### 🏠 Start here
The problem in three cards, the four verdicts, the 4-step decision process, links to every page with a one-line
purpose, and the headline numbers (read from `docs/results/main_results.csv`).

### 🔎 Investigate a drive — the main page
1. **Choose a drive.**
   - *Which drives*: **Unseen (test) only** shows drives never used for training or tuning (honest behaviour);
     **All** adds training drives.
   - *What happened in the drive*: ground truth from the simulator (attack / fault / benign effect / normal).
   - *Type*: the specific family, each with a one-line description.
   - *Drive*: run id · driving cycle · length · targeted signal.
2. **What really happened vs what CAN-Guard said.** Left: the injected scenario(s). Right: every event CAN-Guard
   raised with its badge, confidence, suspect signal and ✅/❌ against the ground truth. Below: a two-row timeline
   (top = CAN-Guard events, bottom = ground truth in grey). Good = coloured bars on top of grey bars, right colour,
   nothing elsewhere.
3. **Why — full explanation of one event** (pick it in *Event to explain*):
   - **In one sentence** — suspect signal + what the verdict means.
   - **What CAN-Guard saw** — each finding with its measured value and, after the arrow, what it means
     (e.g. *"42 counter errors … → a second sender is putting frames on the bus"*).
   - **Which signal** — the culprit and how well its fingerprint matches; joint suspects when physics cannot
     separate them; "uncertain" when no fingerprint matches well.
   - **How sure** — confidence with a plain reading (high ≥ 80 %, medium ≥ 55 %, else low).
   - **What to do** — the action for this verdict.
   - **✅/❌ box** — whether the verdict matches the simulator's ground truth.
   - **Verdict probabilities** — the classifier's probability for each of the four verdicts.
   - **Most likely culprit** — fingerprint match per signal (blue = chosen culprit).
   - **The signals around this event** — the suspect and comparable signals (same unit), grey = ground truth window,
     coloured = CAN-Guard events (the selected event is outlined).
   - **Which physics checks disagreed, and when** — heatmap: rows are the seven checks, colour = deviation in
     multiples of normal noise (σ); blank = check switched off at that moment (car stopped, clutch pressed…).
4. **📈 Look at any signal over the whole drive** — plot up to three signals for the entire drive.

### 📡 Live CAN stream
1. **Set up the drive:** *Driving cycle*, *Seed* (same seed = same drive), *Drive length*, *Playback speed*
   (×10 = ten simulated seconds per real second); *Inject* an attack (A1 / A2 / A3) or a fault, its *Target signal*,
   *Starts at* (≥ 25 s, after the 20 s warm-up in which per-drive sensor offsets are learned) and *Lasts*.
   Controls that don't apply are greyed out (e.g. target when nothing is injected).
2. **Start stream:** frames are sent over `python-can`'s virtual bus and received by the detector. A progress bar
   shows simulated time and frames received; the chart and event list refresh about once per second.
3. **Result and explanation:** the final timeline vs ground truth and the full explanation of any event
   (same as on *Investigate*). The result stays on screen until the next stream.

### 🛞 Benign look-alikes
Pick an effect (tyre change, ABS braking, speed bump, wheel spin, clutch slip, lost frames, extra payload). The page
says what physically happens and why it is not an attack, simulates a 150 s drive, and reports **✅ no attack alarm**
or **❌ called a cyberattack**. Underneath: the test-set rate for that effect (from
`docs/results/benign_lookalikes.csv`) and the full explanation of any raised event.

### 📊 Results & limits
All numbers are read from `docs/results/*.csv` (written by `make eval`); sentences are generated from them.
1. **CAN-Guard vs simpler methods** — pick a *Metric*; blue bar = CAN-Guard. Full table in the expander.
2. **Per attack / fault type** — *Detected* vs *Detected AND correctly classified*; the weakest types are named.
3. **Attacker levels and stealth** — A1/A2/A3 detection and the A3 vs A3+ stealth test.
4. **Robustness** — false alarms vs sensor noise and vs wrong vehicle parameters; detection with a signal missing.
5. **What these numbers do NOT show.**

### ⚙️ How it works
Pipeline diagram, the seven physics checks (what each compares and why it must hold), how the pattern of checks
points to a culprit, signs of attack vs fault, attacker levels, signal list with units, glossary.

## Testing
- `pytest tests/test_dashboard.py` (headless, Streamlit AppTest) opens every page and drives every control option:
  all *What happened* filters and every event on *Investigate*, all seven benign effects, every metric/view on
  *Results*, and a full live stream with an injected attack on *Live*. It asserts that no exception is raised and that
  the key explanation text appears.
- Visual check (2026-12-06): every page opened in a browser at 1280×800, no exceptions, no horizontal overflow.
