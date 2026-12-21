# Interview and viva Q&A

[Project README](../README.md) · [Learning guide](GUIDE.md) · [Report](REPORT.md) · Interview Q&A · [Raw results](results/results_summary.md)

Practise these out loud. Every answer matches the project as built. Numbers are from `docs/results/` (simulated test
split). Learn the stages first in [GUIDE.md](GUIDE.md). Only claim what you can explain: if you are asked about a
part you did not build or cannot explain, say so and describe what you do understand.

---

## A. Pitches

**30 seconds**
"CAN-Guard watches signals on a simulated car's CAN bus and decides whether something suspicious is a sensor fault
or a cyberattack, and which signal is responsible. It checks seven physics relations, such as left and right wheel
speeds agreeing with the yaw rate, uses CUSUM to catch lasting violations, and a random forest to classify each
event. On simulated test drives it detects 89 % of injected problems with no false alarms in 1.19 hours of normal
driving, and separates attacks from faults with a macro-F1 of 0.92."

**2 minutes**
Problem (CAN has no authentication, sensors fail, both look the same) → idea (physics must agree, so check it) →
build (simulator, CAN layer with counter and CRC, injected attacks and faults, seven checks, CUSUM events,
random forest) → result (table: timing-only 0.31 recall, physics 0.89, forest 0.92 attack-vs-fault) → honesty
(simulated data, small test set, a smart attacker can defeat physics checks, not new research).

---

## B. Basics

**1. What is the CAN bus and why is it insecure?**
The shared network ECUs use to exchange signals. Any node can send any message ID and frames carry no sender
authentication, so a compromised unit can send a believable fake message.

**2. Why tell attack from fault?**
The response differs: security response versus repair. Most detectors only say "anomaly".

**3. Is the idea new?**
No. Physics-based CAN intrusion detection is published work. This is a small, reproducible implementation with an
honest evaluation, not a new invention.

**4. Why a simulator?**
A real car is costly and unsafe to attack, and real logs have no ground truth. The simulator gives exact labels.
The cost is that results may not carry over to a real car.

**5. What types of intrusion detection exist?**
Signature-based (known patterns), anomaly-based (statistics of normal traffic), specification-based (rules from the
protocol), and physics or semantic checks (do the values make sense together). CAN-Guard combines timing and
protocol rules (counter, CRC, rate, gap) with physics checks.

**6. What are counter and CRC for, and are they secure?**
They expose replayed, duplicated or injected frames. They are illustrative here: an attacker who knows the scheme can
compute valid values. Real systems use authenticated schemes such as AUTOSAR SecOC (a message authentication code
with a freshness value). That is exactly why the A2 attacker beats the timing-only system.

---

## C. Method

**7. What are the seven checks?**
Front left/right wheel speed, rear left/right wheel speed, front axle vs rear axle (with slip compensation), engine
RPM vs wheel speed and gear, speed vs measured acceleration, steering vs yaw rate, pedals vs acceleration.

**8. What is a residual and a z-score?**
Residual: measured minus physics-predicted. z-score: the residual after removing the tracked bias and centre, divided
by that check's normal noise (sigma).

**9. How is the noise level estimated?**
From validation drives with no scenario: per check and per speed band (under 20, 20 to 60, over 60 km/h) the median
is the centre and 1.4826 times the median absolute deviation is sigma. The median and MAD are robust to outliers.
A floor stops sigma from becoming tiny.

**10. Why per speed band?**
Noise and model error grow with speed and some checks behave differently at low speed. One sigma for all speeds would
make low-speed checks too loose or high-speed checks too tight.

**11. Explain CUSUM.**
`S = max(0, S + e - k)`, where e is the smoothed z-score and k = 1 is an allowance. Small random noise keeps S near
0; a lasting shift makes S climb until it passes the threshold. It is run for both signs, and S is capped at 1.2
times the threshold so the alarm ends soon after the cause does.

**12. Why EWMA before CUSUM?**
EWMA (lambda 0.1) smooths sample noise so single spikes matter less, while lasting shifts still come through.

**13. How are thresholds chosen?**
On validation normal drives, so that false alarms stay within a budget of 1 event per hour. A safety margin is
picked by 2-fold cross-validation inside the validation set. The test split is never used.

**14. What is the warm-up?**
In the first 20 s of a drive the detector only learns each drive's sensor offsets (bias) quickly and does not
detect. Afterwards it updates the bias slowly, and only while |z| < 2, so a real fault is not learned away.

**15. What is an event?**
A stretch where any check or message alarm is on; alarms within 1 s merge; events shorter than 0.1 s are dropped.
Each event gets features and one verdict.

**16. How does culprit localisation work?**
At the event's operating point the code computes, by finite differences, how much each of the seven residuals moves
per unit change of each signal (a Jacobian, scaled by noise). A fault on signal *i* produces a residual pattern
close to column *i*. The signals are ranked by cosine similarity with the observed pattern; near-ties form a
suspect set.

**17. What does the classifier use?**
49 features per event: shape (duration, onset sharpness, noise), which checks fired and how strongly, driving
context, protocol evidence (counter and CRC errors, rate, gaps), culprit confidence, and the suspect signal's own
behaviour (flatness, exact-zero share, replay similarity).

**18. Why a decision tree and a random forest?**
The tree is readable (depth 6); the forest (300 trees) is more accurate. On the test events the forest scores 0.92
attack-vs-fault macro-F1 against 0.76 for the tree. Averaging many trees usually lowers variance; I did not run an
experiment to prove that is the cause here.

**19. Why not deep learning?**
Small simulated dataset, the need for explanations, and the physics already supplies the key information.

**20. What does calibration do?**
It adjusts classifier scores (sigmoid) on validation events so a confidence of 0.8 behaves like 80 % correct.

**21. How is an attack separated from a fault?**
By behaviour: attacks are clean and abrupt, or carry bad CRC or counters, or replay earlier data; faults are noisy,
drifting, frozen or protocol-clean. The classifier learns these patterns from the features.

---

## D. Data and evaluation

**22. What attacks, faults and look-alikes are covered?**
Attacks: fixed value, constant offset, step, replay (A1 injects extra frames, A2 overwrites real frames with valid
counter and CRC). Faults: stuck-at, dropout, noise increase, drift. Look-alikes: tyre change, payload change, ABS
braking, clutch slip, speed bump, lost frames, wheel spin.

**23. Why include benign look-alikes?**
Normal driving effects disturb physics too. Without them a system that flags every disturbance would look good
while being useless. None of the 199 benign test events was called an attack.

**24. How was data split, and how is leakage avoided?**
60 / 20 / 20 train / validation / test, dealt per scenario class, from separate random-seed ranges. The noise model,
thresholds and calibration use validation only. A test checks that test labels cannot influence training.

**25. Metrics?**
Recall per scenario, false alarms per hour on normal drives, event precision, time to detect, macro-F1 (four
classes, and attack vs fault), culprit top-1 accuracy.

**26. Why macro-F1?**
It averages classes equally, so a rare class such as attack is not hidden by a common one.

**27. What are the headline results?**
Recall 0.89 (attacks 1.00, faults 0.78); 0 false alarms in 1.19 h; attack-vs-fault macro-F1 0.92 (rules 0.53, tree
0.76); median time to detect 0.16 s; culprit top-1 0.77. Timing-only: recall 0.31.

**28. Why does timing-only fail?**
The A2 attacker sends correct counters and CRC and normal timing, so protocol checks see nothing. Only the physics
disagreement reveals it.

**29. What is weakest?**
Stuck-at faults (60 % detected, a frozen sensor on a steady signal disagrees with nothing until the driver changes
speed), noise increase (80 %), slow detection of drift and noise (5 to 7 s), and the culprit for dropout (43 %).

**30. Is zero false alarms proof that the false-alarm rate is low?**
No. With zero events in 1.19 h, the standard "rule of three" gives an upper 95 % bound of about 3 / 1.19 = 2.5
events per hour. That is my own calculation, not a pipeline output. The result is consistent with the 1-per-hour
budget but too short to prove it.

**31. Is the test set big enough?**
No. About 34 attack and 37 fault scenarios and 1.19 h of normal driving, with no confidence intervals. Differences
of a few percent are noise. Repeating over many seeds would give intervals.

---

## E. Honesty and limits

**32. What are the limitations?**
Simulated data and a detector that shares the simulator's physics family; small test set; 4 attacks, 4 faults, 2
cycles, one vehicle; an attacker who forges every related signal consistently is not tested; model mismatch and
noise robustness were not measured in this version.

**33. Could an attacker evade it?**
Yes. If every related signal is forged consistently, all physics checks stay satisfied. This is a known limit of
the approach.

**34. Would it work on a real car?**
Unknown. It needs real CAN logs, a DBC mapping, per-vehicle calibration (tyre size, final drive) and
re-evaluation. No real-car claim is made.

**35. Is it real time?**
The detector is causal (only past samples, alarms painted on the next timing bin), so it can run online. Processing
speed was not measured in this version.

**36. What if two problems happen together?**
15 % of scenario drives contain a second scenario. Alarms within 1 s merge into one event and get one verdict, so
overlapping problems can be merged. That is a limitation.

**37. What would you improve next?**
Real logs through a listen-only adapter, more attack types (flooding, suspension, multi-signal), robustness tests
(noise, wrong vehicle parameters), confidence intervals, and an embedded port of the residuals plus a small tree.

---

## F. Engineering

**38. How do you know the CAN layer is right?**
Encoding and decoding are tested bit-exact against `cantools` for the generated DBC, and a `python-can` virtual-bus
round trip is tested against the batch decoder.

**39. How is the dataset reproducible?**
Every drive is rebuilt from its spec and seed; a test asserts identical frames on rebuild. Pinned dependencies are in
`requirements-lock.txt`.

**40. How is the code tested and checked?**
85 pytest tests (physics equations, codec, injectors, metrics, inference, dashboard) and ruff for linting. CI runs
lint, the quick pipeline and the tests on Linux, Windows and macOS.

**41. Is the attack code dangerous?**
It only edits frames of this simulator, in memory or on python-can's virtual bus. It has no real vehicle IDs and no
code to transmit on a physical interface. It should never be connected to a real vehicle.

**42. What standards relate to this?**
UN R155 (vehicle cybersecurity management for type approval) and ISO/SAE 21434 (automotive cybersecurity
engineering). For context only: this project is a research prototype, not a certified product.

---

## G. Behavioural prompts (answer from your own experience)

- *What was the hardest part?* Pick something you actually dealt with, for example balancing false alarms against
  detection, or keeping the evaluation free of leakage.
- *What did you learn?* Physics-based detection, evaluation discipline, CAN encoding.
- *What would you do differently?* See question 37.
- *How did you handle being wrong?* The results show weak spots (stuck-at faults); they are reported, not hidden.

## H. Questions you can ask them
How does the team validate detectors without real attack data? Which CAN signals does the team trust most? How is
false-alarm cost weighed against missed detections in production?

---
Back to the [README](../README.md), the [GUIDE](GUIDE.md) or the [REPORT](REPORT.md).
