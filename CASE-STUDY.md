# When the inner task outlasted the application

*Andre Elan · ReasonVoyager · Investigation and validation, 27–28 December 2026*

[Diagnostic and measurements](README.md) · [Authorship and reuse](README.md#authorship-and-reuse)

## Which number would you have questioned?

A Windows application processed a 29-minute English recording in just under 22 minutes. The operator saw a success message. Two transcript files appeared, one preserving the original output and the other adding punctuation. All 287 segments had been assigned to speakers. Both files passed their integrity checks.

Suppose the application had reported only the following figures.

| What the operator could see | Seconds |
|---|---:|
| Recording length | 1,778.965 |
| Total time in the Windows application | 1,300.900 |
| Lifetime of the child process launched by Windows | 1,296.900 |

Four seconds of overhead. Nothing here demands an investigation.

Now open the record kept inside the child process. The Python core reported **1,414.419 seconds**. Its own UTC timestamps spanned **1,277.080 seconds**.

We had no reliable prediction of how long this particular transcription ought to take. We did know something about the order of events. Windows launched the child before the core began work, and the child could only finish after the core returned. For the same run, with correctly measured durations on a common scale, the inner interval must fit inside the outer one.

The reported inner duration exceeded the outer one by **117.519 seconds**.

That gave us a test we could use without knowing how fast the GPU should be. An unexpectedly difficult recording could explain a long wait. It could never make the enclosing process finish before its own work was done.

## Why we built the architecture this way

Imagine that the speaker identification stage succeeds, speech recognition fails and a second attempt produces a transcript. Which speakers belong to which recording? Which attempt produced the file on the desktop? What would justify reusing the first result?

Those were the kinds of questions we had in mind when we designed the platform. Our first application, Transcribe & Translate, had to coordinate models with different dependencies across Windows and Ubuntu. We wanted to change a worker without rebuilding the entire application, and to preserve useful work when a later stage failed.

Each request specified the work to be done. Workers reported what actually ran. The application kept evidence linking each result to a particular invocation. That distinction between a request and its execution mattered even on a successful run. Asking for an AMD device, for instance, would be weak evidence that the computation had taken place on one.

### Why the evidence existed

| Engineering problem | Design decision | What we could investigate |
|---|---|---|
| Different models require different dependencies | Isolate model runtimes and give each worker an explicit task | Can we reproduce the anomaly with that worker removed? |
| Available hardware varies | Record the actual device and outcome for each stage | Which comparisons involve the same hardware? |
| A slow response could originate anywhere in the pipeline | Measure the enclosing process in Windows and the core in Linux | Does the reported inner duration fit inside the outer one? |
| A retry can mix evidence from different attempts | Bind outputs and receipts to run and dispatch identifiers | Do the two measurements describe the same invocation? |
| Repeating expensive work can obscure the original failure | Allow a bounded recognition retry using validated speaker results | Which stages succeeded and which need another attempt? |
| Improving readability can change the evidence under review | Retain separate original and punctuated files with integrity records | Can we examine what recognition produced before further processing? |
| An investigation can outlast the session in which it began | Preserve unresolved observations in an engineering log and handover | Was there an earlier discrepancy we could revisit? |

The full run used AMD for speaker diarisation and speech recognition, with retry off. CPU and NVIDIA paths had been exercised in separate tests. The platform supported bounded recovery, but no retry was needed to explain these numbers.

There is a small design choice here worth making explicit. Windows could have displayed the elapsed time supplied by Python. The two screens would then have agreed perfectly, even with the fault present. Separate environments made another observation possible. Measuring at both boundaries and keeping both readings made the disagreement visible.

The investigation was human-led. The application recorded the evidence. It did not automatically diagnose the contradiction. File checks established that the outputs were the ones produced by this run. They could establish neither the quality of the transcription nor the accuracy of the stopwatch.

### The cost of discovering that we are wrong

Suppose we had retained only the final transcript and one duration. We could still have timed another run. But a different duration on the second attempt would have left us asking whether the workload, the machine or the timing mechanism had changed. We could never have gone back and measured the original process from outside.

Keeping both observations let us ask a more discriminating question. If a slow recognition model were the whole explanation, the discrepancy should disappear when we removed the model. If the guest timer were advancing too fast, the discrepancy should persist even on an otherwise idle machine. Those explanations made different predictions about a cheap experiment.

There is a cost to collecting and interpreting evidence. A useful design question for the next application is **which observation, if omitted now, would be impossible to reconstruct once the process exits?**

## An earlier clue we left open

On 18 December a shorter run had already left us with two different durations. Python reported 69.973 seconds while its UTC timestamps spanned 66.662 seconds. The Windows application took 77.1 seconds overall. The inner interval still fitted inside the outer one. We retained the discrepancy for later review and accepted the narrower evidence about the files.

Nine days later, the longer run violated the ordering constraint. We could go back to earlier records and ask whether timing differences predated this workload. We could not recover the precise clock behaviour of those earlier runs. Nor can we establish that both discrepancies had the same cause.

The distinction matters for anyone turning this investigation into a check. A duration that exceeds its enclosing interval is a useful alarm. A duration that fits inside it can still be wrong. A single clock that never goes backwards will preserve the relationship even if it runs twice as fast as it should. With two clocks, a slow inner clock could make the calculation appear to fit even more comfortably. This is why the diagnostic compares rates directly, in both directions.

## Remove the models

On Ubuntu 24.04, WSL 3.0.5.0, kernel 6.18.58.1-microsoft-standard-WSL2 and Python 3.12.3, six short intervals without inference gave the following totals.

| Clock | Seconds |
|---|---:|
| Windows Stopwatch | 27.648409 |
| Windows UTC | 27.641228 |
| Linux CLOCK_MONOTONIC_RAW | 27.648441 |
| Linux UTC | 27.405678 |
| Python perf_counter | 30.413286 |
| Python monotonic | 30.413286 |
| Linux CLOCK_BOOTTIME | 30.413286 |

[Download the seven readings](initial-clock-comparison.csv) from 27 December 2026. Each row is a total over the same six intervals. To check the rate discrepancy, divide the Python performance counter total by the Windows Stopwatch total, subtract one and express the result as a percentage.

The adjusted elapsed rate exceeded the Windows reference by 10.0001%. Both Python calls used CLOCK_MONOTONIC here. Boot time shared the adjustment during this awake interval. Those three readings supplied little independent corroboration.

In a separate observation the kernel tick was 11,000 microseconds against a nominal 10,000. The ratio predicted the measured 10% gain. Over 36.072 raw seconds, monotonic gained 3.607187 seconds. Eleven changes in UTC relative to monotonic exceeded 20 ms, the largest being −8.32338 seconds. These were relative changes. The observation does not show the monotonic clock jumping backwards.

The application uses monotonic deadlines. At a sustained rate of 1.10, a 7,200-second budget would expire in about 6,545 host seconds. No such timeout occurred. Applying a constant correction to the historical transcription would assume a rate we did not observe throughout that run.

## Why an immediate retest could mislead

Hyper-V implicit synchronisation and Ubuntu's systemd-timesyncd were both active. The first attempted intervention stopped at authentication and made no change. A subsequent controlled test paused the Ubuntu service with a restoration timer. The clock initially stayed fast, then went slow. The kernel tick reached 9,167 microseconds. Restoring the service was followed by another rise in the tick.

In a longer temporary comparison the tick moved from 11,000 through 9,167 to 10,000 microseconds. We allowed 12 intervals to settle and scored the next 12. The service was restored after that trial. The operator subsequently disabled the additional Ubuntu client, kept Hyper-V synchronisation and confirmed shutting down WSL from PowerShell and reopening Ubuntu.

| Scored window | Windows seconds | Python seconds | Python minus Windows | Worst interval error |
|---|---:|---:|---:|---:|
| Temporary pause | 120.508118 | 120.508159 | +41 µs | 0.000988% |
| After restart | 120.509965 | 120.509932 | −33 µs | 0.000236% |
| After reported two-minute sleep | 120.474355 | 120.474352 | −3 µs | 0.000324% |

All three scored windows met the four screening limits in the [README](README.md). The last comparison began after waking. It did not measure the sleep interval. Final kernel synchronisation flags were unavailable. The differences in microseconds are arithmetic differences between sampled totals. They are smaller than the selected round trips and should not be read as calibration accuracy.

The intervention supports competing adjustments as an explanation on this machine. We did not independently trace every clock write to a process. The original probes also inspected kernel tick and boot time. The small public check deliberately omits those specialised probes and all service controls.

## Checking the standalone diagnostic

On 28 December 2026, the operator verified the archive and script hashes, ran all six synthetic tests successfully and completed all 25 samples on the corrected workstation. Hyper-V implicit synchronisation was enabled and systemd-timesyncd was inactive and disabled. Both Python timers reported CLOCK_MONOTONIC. This was a live check of Windows interoperability and the comparison method under stable conditions.

| Final 12 intervals | Observed | Screening limit |
|---|---:|---:|
| Worst individual interval rate error | 0.000582% | ≤ 0.1% |
| Maximum absolute UTC offset | 15.119 ms | ≤ 100 ms |
| Maximum selected round trip | 0.439 ms | ≤ 10 ms |
| Changes in UTC relative to monotonic over 20 ms | 0 | 0 |

Windows Stopwatch measured 120.035630 s. Python performance and monotonic timers both measured 120.035652 s, and Linux raw time measured 120.035668 s. The +22 µs difference between Python performance time and Windows is smaller than the maximum selected round trip. It gives no basis for claiming absolute accuracy to 22 µs.

The final row of [observations.csv](observations.csv) records this separate test. Empty cells in earlier rows indicate unreported values. The SHA-256 digest of the tested script included here is `725b71491d4130d701f42a2447722e04f8f98d02a9e8d7c3835a977db47ad992`.

## When a measurement acquires operational authority

**Thought experiment.** Our transcription completed without a timeout. Now imagine a supervisor that stops any worker whose timer reaches 120 minutes. Suppose the timer advances at 1.10 times the reference rate throughout. It will intervene after 120 / 1.10 ≈ 109.09 minutes of reference time.

| Question | Worker A | Worker B |
|---|---:|---:|
| How long would the job take if allowed to finish? | 115 min | 125 min |
| How much time was intended? | 120 min | 120 min |
| How much time did the worker get? | 109.09 min | 109.09 min |
| What did the supervisor record? | Timeout | Timeout |
| Would the worker meet the intended deadline? | Yes | No |

We know the first row because we invented the example. The supervisor never gets to see it. Repeating the trial under identical conditions produces two more timeouts. Neither record tells us whether the worker would have finished in the missing eleven minutes.

Where it is safe to do so, keep the same two-hour limit and enforce it with an independently checked timer. Let the supervisor record when it **would** have stopped each worker. In this example it recommends stopping both at 109.09 minutes. A finishes at 115 minutes. B is still running at 120 minutes and is stopped. We can now distinguish the workers without ever learning that B would have taken exactly 125 minutes.

The design question is whether we can test a supervisor’s judgement before granting it the authority to remove the evidence that could contradict it. This trial is a proposal for a future supervisor. The clock diagnostic neither launches nor terminates application workers.

## Which conclusions need reconsideration?

Correcting the rate today leaves the earlier records exactly as they were. To decide what to reopen, ask which conclusion could change if the elapsed times were wrong.

| Claim or decision | What the clock finding changes |
|---|---|
| The run produced two transcript files. | The files and their recorded identities still support this. |
| The delivered copies matched their recorded hashes. | The comparison uses file contents. A rate error does not invalidate it. |
| Diarisation and speech recognition used AMD hardware. | The worker device records still stand. The punctuation model ran separately on the CPU. |
| All 287 recognition segments were assigned to speakers. | The count stands. Whether each assignment was correct remains a separate question. |
| The core took exactly 1,414.419 real seconds. | Retain the figure as a timer reading. The true duration cannot be reconstructed from the later rate sample. |
| One model beat another in a benchmark. | For any such comparison, establish which timer measured each run and whether its rate changed. |
| A 7,200-second budget gave the worker two real hours. | This depends on the timer rate over the run. The thought experiment illustrates the potential consequence. |
| The discrepancy on 18 December had the same cause. | Reopen the question. The earlier records do not establish the cause. |

Consider a hypothetical choice between two models timed at 95 and 100 seconds. A common constant multiplier preserves their ranking. If only the second run was timed with a clock running 10% fast, its 100 indicated seconds correspond to about 90.91 reference seconds. The choice reverses. Without evidence about the rates during those runs, we cannot tell which ranking to trust.

A useful future supervisor would trace a disputed measurement to the comparisons that used it and then to the decisions those comparisons influenced. It could flag a hardware purchase for review while leaving a file integrity check alone. We have not automated that investigation.

## What could the next application inherit?

Repeating the original application run involved a recording, GPU-based speaker diarisation and speech recognition, a separate CPU punctuation model, a Windows interface and more than twenty minutes of waiting. Once the question became “Does the guest timer advance at the same rate as the host timer?”, the recording and all three models could be removed. The first comparison took about 28 seconds of host time. The longer recovery check answered a different question about stability.

That reduction is where an explanation earns its keep. A colleague investigating a scheduler can now challenge the same assumption without our models, recordings or hardware. A colleague using another operating system can borrow the interval test even if this particular utility will not run there.

The retained evidence also changed the test itself. An immediate observation after intervention would have suggested that the change had failed. Another a little later could have suggested that we had made the opposite error. The small diagnostic therefore separates settling from scoring. The proposed remedy acquired a test of its own.

For a future system supervising several agents, consider a worker that times out. Did the worker fail to make progress, did its supervisor exhaust a distorted budget, or were the two records paired incorrectly? Keeping the run identity, the source of each duration and the result of the work gives the next investigator a way to distinguish those explanations. Adding more agents that all consult the same clock would add very little evidence about its rate.

### Would this approach make error discovery cheaper at scale?

We have shown one way to turn an awkward observation into a reusable experiment. We have no controlled estimate of how much engineering time this architecture saves.

1. **Discovery.** Give comparable teams a mixture of slow workers, mismatched records, distorted clocks and healthy runs. Compare ordinary summaries with paired measurements and run identities. Ask each team to predict the result of a follow-up test before seeing it.
2. **Reuse.** Give new investigators a different application with intermittent timeouts. Does this diagnostic help more than a short note pointing to earlier reports? Include the time spent pursuing false leads.
3. **Reach.** Give the next team healthy clocks and a retry that silently uses output from the wrong attempt. Do the retained records help them identify the mix-up? The clock check alone should pass. The test here is of the wider architecture.

Keep time budgets comparable. Count missed faults, false alarms and unnecessary reruns alongside time to a correct explanation. Include the cost of providing and reviewing the evidence. If the extra records merely produce more investigations while the same mistakes recur, the design has failed an important test.

### Related writing

In [When Three Clocks Agree and All Three Are Wrong](https://reasonvoyager.substack.com/p/when-three-clocks-agree-and-all-three) (ReasonVoyager, 28 December 2026), I ask what this investigation taught us about making the next error easier for someone else to find.

[The Falsification Engine](https://reasonvoyager.substack.com/p/the-falsification-engine-engineering) explores how to find useful tests when the right answer is unknown. [AI Enterprise as Knowledge Creation](https://reasonvoyager.substack.com/p/ai-enterprise-as-knowledge-creation) asks which problems become worth attempting when experimentation becomes cheaper.

## Prior work and configuration guidance

- [Microsoft WSL #12583](https://github.com/microsoft/WSL/issues/12583) documents inaccurate monotonic rates and application timer effects.
- [Microsoft WSL #42426](https://github.com/microsoft/WSL/issues/42426) reports the competing services, a transient reversal to 9,167 microseconds and recovery. Our observation independently corroborates that sequence.
- [Microsoft WSL #42429](https://github.com/microsoft/WSL/issues/42429) describes another host–guest rate comparison.
- [Microsoft WSL pull request #42427](https://github.com/microsoft/WSL/pull/42427) records the upstream change. Check the installed version before assuming a particular behaviour.
- [Canonical's Ubuntu on WSL guidance](https://ubuntu.com/wsl/docs/stable/explanation/time-sync/) distinguishes Ubuntu releases and synchronisation options.

For our Ubuntu 24.04 setup, the additional client was originally active and enabled. Disabling and stopping it left Hyper-V implicit synchronisation in place. Restoring the previous configuration would mean enabling and starting the same service again. Check the host clock, distribution, active time source and local administrative policy before considering any change. An unknown time source, a custom kernel or a different Ubuntu release warrants separate investigation. A diagnostic warning alone is insufficient grounds to disable a service.
