# Threat model

## Setting

A website embeds an rrweb-based session-replay recorder supplied by a replay
vendor. Text, inputs and identifiers are already masked. What still leaves the
browser is the cursor stream (position and time of every move, press and release)
plus scroll and DOM changes.

## Assets

The visitor's unlinkability: two recordings of the same person, on one site or on
different client sites, should not be linkable through how that person moves the
mouse.

## Adversary

**The replay vendor** (or anyone with access to its stored recordings). It sees
sessions from many client sites, can label some of them (for example, when a
visitor logs in on one site), and wants to link the rest.

* Knowledge: it knows the filter, its code and its parameters (Kerckhoffs). It
  does not know the per-session random seed.
* Capability: it can run the filter on its own labelled data and retrain
  (the *aware* attacker), denoise or smooth paths, and use any classifier.
* Out of scope: attackers that read content (typed text, DOM) or network
  identifiers (IP, cookies), and device fingerprinting through other APIs.
  These are real, but separate, problems.

## Attacks evaluated

| Attack | Trained on | Tested on | Milestone |
| --- | --- | --- | --- |
| Raw baseline | raw enrolment | raw probes | M1 (done) |
| Naive | raw enrolment | filtered probes | M2 (done) |
| Aware | filtered enrolment | filtered probes | M2 (done) |
| Denoising | filtered enrolment, smoothed | filtered probes, smoothed | after IPD |
| Sequence model | raw or filtered sequences | filtered probes | after IPD |

Metrics: top-1 and top-5 identification rate among N enrolled people, mean rank,
and equal error rate (EER), each at probe sizes of 5, 10, 20 movements and the
whole session. Chance top-1 is 1/N.

## Defender's constraints

The filter runs in the browser before upload, adds no network calls, and must
keep analytics working (heatmaps, rage and dead clicks, funnel timing) and keep
paths human enough for bot detection. It never infers stress, emotion or any
other personal attribute.
