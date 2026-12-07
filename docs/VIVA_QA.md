# Viva questions and answers

All answers describe this project as built. Numbers are from `docs/results/main_results.csv` (test split, simulated).

## A. The problem
**1. What does your project do?**
It watches signals on a simulated car's CAN bus and, when something looks wrong, decides whether it is a sensor
fault or a cyberattack, and names the suspect signal.

**2. Why does it matter to tell attack from fault?**
The response differs. An attack needs a security response (isolate the unit, log, alert). A fault needs a repair.
Most detectors only say "anomaly".

**3. What is the CAN bus and why is it insecure?**
CAN is the shared network ECUs use to exchange signals. Any node can send any message ID, and frames carry no sender
authentication. So a compromised unit can send a believable fake message.

**4. Is this idea new?**
No. Physics-based CAN intrusion detection exists in published work. This project is a small, reproducible
implementation with an honest evaluation. We do not claim to invent it.

**5. Why simulation instead of a real car?**
A real car is expensive, risky, and attacks on it are unsafe and legally sensitive. A simulator gives exact ground
truth (what was injected and when), which real logs cannot. The price is that results may not carry over to a real car.

## B. Method
**6. What physics checks do you use?**
Seven: front left/right wheel speed, rear left/right wheel speed, wheel axles, engine RPM vs wheel speed and gear,
speed vs measured acceleration, steering vs yaw rate, and pedals vs acceleration. Each gives a residual: measured
minus predicted.

**7. What is a residual and a z-score?**
A residual is how far a signal is from what the physics predicts from the other signals. Dividing by the normal noise
level of that check gives a z-score, so different checks are on the same scale.

**8. What are EWMA and CUSUM, and why use them?**
EWMA smooths the residual (it weights recent samples more). CUSUM adds up deviations above a small allowance, so a
small but lasting problem is caught while one noisy sample is ignored. A check alarms when its CUSUM passes a threshold.

**9. How do you set the threshold?**
On validation drives with no scenario ("normal"), chosen so the false alarms stay within a budget of 1 per hour.
Test data is never used for this.

**10. What is an event?**
A continuous stretch of alarm. Close alarms are merged. Each event gets features and then a verdict.

**11. What features does the classifier use?**
Event shape and context: duration, how sharp the onset is, noise ratio of the residual, flatness (frozen value),
which checks fired, number of bad counters or CRCs, whether the pattern matches an earlier recording (replay), and
a few driving-context values such as speed and brake pressure.

**12. Why a random forest and a decision tree?**
The features form a small table, the data is small, and trees are easy to explain. We compare a single tree
(readable) with a forest of 300 trees (more accurate). Probabilities are calibrated (sigmoid) so confidence means
something.

**13. Why not deep learning?**
Small simulated dataset, need for explanations, and the physics model already supplies the key information. A deep
model would add complexity without a demonstrated benefit here.

**14. How do you find the culprit signal?**
A signature matrix records which checks each signal would break (it depends on driving context). We compare the
observed pattern of failing checks with each signal's signature and rank the signals. Top-1 is correct in 77 % of
detected single-signal scenarios.

## C. CAN layer
**15. What did you implement on the CAN side?**
Five messages with 11-bit IDs and 8-byte frames, generated into a DBC file. Every message has a 4-bit rolling
counter and an 8-bit CRC (CRC-8 J1850 style), plus timing jitter and rare frame loss. A virtual bus (python-can)
can stream the frames.

**16. What are the counter and CRC for, and are they secure?**
They let a receiver spot replayed, duplicated or injected frames. They are illustrative only: a smart attacker who
knows the scheme can compute valid values. Real systems use authenticated schemes such as AUTOSAR SecOC.

## D. Attacks, faults, benign
**17. Which attacks did you test?**
Fixed value, constant offset, step, and replay. Attacker A1 injects extra frames (bad counter or CRC, doubled rate).
Attacker A2 knows the protocol and overwrites values in real frames with valid counter and CRC.

**18. Which faults did you test?**
Stuck-at (frozen sensor), dropout (reads zero or frames lost), noise increase, and drift.

**19. What are benign look-alikes and why include them?**
Normal driving events that disturb the physics: ABS braking, tyre size change, payload change, clutch slip, speed
bump, wheel spin, lost frames. The system must not call them attacks. None of the 199 benign test events was called
an attack.

**20. Why is A2 harder than A1?**
A1 breaks counters and CRC, which a timing-only IDS sees. A2 has correct protocol fields, so only physics
disagreement reveals it. That is why timing-only finds only 31 %.

## E. Evaluation
**21. How did you split the data?**
60 / 20 / 20 train / validation / test, stratified by scenario type, with separate random-seed ranges. Tuning used
validation only; test was used to report.

**22. What metrics did you use?**
Recall (share of scenarios detected), event precision, false alarms per hour on normal drives, median time to
detect, macro-F1 for attack-vs-fault and for all four classes, and culprit top-1 accuracy.

**23. Why macro-F1?**
It averages the F1 of each class equally, so a rare class like attack is not hidden by a common one.

**24. What are the headline results?**
Recall 0.89, 0 false alarms in 1.19 h of normal driving, attack-vs-fault macro-F1 0.92 with the forest (0.76 tree,
0.53 rules). Timing-only: recall 0.31.

**25. Which cases are weakest?**
Stuck-at faults (60 % detected), noise increase (80 %), and slow detection of drift and noise (5 to 7 s). Dropout has
the weakest culprit accuracy (43 %).

**26. Why are all attacks detected but not all faults?**
Our attacks make large, sudden changes. Some faults start small: a frozen sensor on a steady signal changes nothing
observable until the driver changes speed. The result also reflects the parameters we chose.

## F. Honesty and limits
**27. What are the limitations?**
Simulated data and a detector that shares the simulator's physics; a small test set (about 34 attacks, 37 faults)
with no confidence intervals; only 4 attacks, 4 faults, 2 cycles and one vehicle; attacker A3 (forging all related
signals) not tested; model mismatch and noise robustness not measured in this version.

**28. Could an attacker evade the system?**
Yes. If an attacker forges every related signal so that all physics checks stay consistent, physics-based detection
fails. That is a known limit of the approach.

**29. Would it work on a real car?**
Unknown. It would need real CAN logs, per-vehicle calibration, and re-evaluation. We make no real-car claim.

**30. Is the zero false-alarm result proof of a low false-alarm rate?**
No. 1.19 h without an alarm is consistent with a rate below 1 per hour but too short to prove it.

**31. What would you do next?**
Test on real logs, add more attack types, measure robustness to wrong parameters and noise, compute confidence
intervals over repeated seeds, and port the detector to embedded C.

## G. Ethics
**32. Is your attack code dangerous?**
It only edits frames of our own simulator, in memory or on python-can's virtual bus. It has no real vehicle IDs and
no code to transmit on a physical interface. It should never be connected to a real vehicle.
