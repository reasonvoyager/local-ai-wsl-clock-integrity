# local-ai-wsl-clock-integrity

**Engineering AI infrastructure for error discovery and knowledge creation — a reproducible investigation of clock distortion across Windows and WSL2.**

[Andre Elan](https://github.com/reasonvoyager) · ReasonVoyager · [Authorship and reuse](#authorship-and-reuse)

A Windows application finished in **1,300.900 seconds**. Inside it, the Python core reported **1,414.419 seconds** of work. How could a part take longer than the whole?

[Read the case study](CASE-STUDY.md) · [Compare the seven readings](initial-clock-comparison.csv) · [See the recovery measurements](observations.csv) · [Check a machine](#check-a-machine)

## Why we built the architecture

We wanted to run several AI models on one machine, even when they needed different software environments or different processors. We also wanted to know which work had succeeded if a later stage failed. Rerunning half an hour of audio to fix the punctuation seemed a poor use of a GPU.

**Transcribe & Translate** was the first working application on this local AI platform. A Windows interface supervises a pipeline in Ubuntu under WSL2. Separate workers identify speakers and recognise or translate speech. A further model restores punctuation in a readable copy while preserving the original transcript.

The wider ambition is to support systems in which several agents propose, criticise and revise explanations. The transcription pipeline gave us a practical way to explore a question that such systems will face.

**How can a supervisor discover an error in the instruments it uses to judge the work?**

## A successful run with an impossible duration

The application produced both files. They passed their integrity checks. Windows measured how long it waited for the child process, and Python measured the work inside it. Had Windows simply repeated Python’s figure, the two reports would have agreed perfectly.

We had no reliable benchmark for that recording. We did know that the inner operation had to fit inside the lifetime of the process that contained it. [Comparing those records](CASE-STUDY.md#which-number-would-you-have-questioned) gave us a way to recognise an error before we knew which measurement to trust.

Three Linux timers subsequently agreed with one another while advancing about 10% faster than the Windows reference. Two Python functions consulted the very same clock. A supervisor relying on that clock could terminate healthy work early. No such timeout occurred in this run.

## What became cheaper to investigate?

One transcription took over twenty minutes. Once we suspected that the timers advanced at different rates, we could test that explanation in about 28 seconds without loading a model. Establishing that the clocks had settled after an intervention took longer. The [four-minute diagnostic](#check-a-machine) incorporates what we learnt from that second experiment.

## Beyond the clock — engineering for epistemic scalability

We can correct a clock once. How many decisions made using it should we reconsider? A benchmark may need to be rerun. A verified file copy can stand. The difference depends on what each conclusion required us to assume about time.

As a system takes on more work, can we keep down the cost of finding an error and tracing its consequences? The [case study proposes three tests](CASE-STUDY.md#would-this-approach-make-error-discovery-cheaper-at-scale).

1. Can an investigator explain a fault more cheaply with independently collected measurements tied to the same run?
2. Can a second team reuse the explanation to investigate a related problem?
3. Can the same design help that team discover a different kind of error that nobody anticipated?

These are open questions. We describe [which earlier conclusions need review](CASE-STUDY.md#which-conclusions-need-reconsideration) and [what might happen if a faulty timer could stop a worker](CASE-STUDY.md#when-a-measurement-acquires-operational-authority).

**Companion essay in ReasonVoyager** · [When Three Clocks Agree and All Three Are Wrong](https://reasonvoyager.substack.com/p/when-three-clocks-agree-and-all-three) — Can we engineer AI systems that make knowledge creation more efficient?

Earlier investigators documented the WSL issue and its workaround. We describe [their findings](CASE-STUDY.md#prior-work-and-configuration-guidance), the design decisions that exposed the discrepancy in our application, and the limits of what our observations establish.

## Check a machine

Extract this repository, open Ubuntu under WSL2 in the extracted directory and run as a regular user with Python 3.10 or later.

~~~sh
python3 -I -B -S check.py
~~~

Keep the computer awake for about four minutes. The script needs Windows interoperation and Windows PowerShell at its standard location under /mnt/c. It uses only Python's standard library. No GPU, models, administrator privileges or network service are required. It reads clock and service information and starts one temporary PowerShell process. It makes no configuration changes and writes no report files.

**Tested on one corrected WSL2 workstation.** The 27 December investigation used earlier project-specific scripts. On 28 December 2026 the standalone check passed all four limits with Python 3.12.3 and kernel 6.18.58.1-microsoft-standard-WSL2. The [validation record](CASE-STUDY.md#checking-the-standalone-diagnostic) separates this run from the original observations. Fast and slow guest clocks were tested synthetically. We did not reintroduce the fault.

| Exit | Meaning | Next step |
|---|---|---|
| 0 | PASS within the sampled limits | Keep the result with your benchmark record. |
| 1 | REVIEW because a clock comparison exceeded a limit | Compare the raw and adjusted rates and inspect the configuration. |
| 2 | INCONCLUSIVE because the comparison was unavailable or unreliable | Check interoperation, sleep interruptions and latency. |

### How to interpret the result

- **Python fast, raw close to Windows.** Investigate Linux clock adjustments. A similar pattern occurred in our case. This alone cannot identify the responsible service.
- **Both rates close, UTC offset large.** Investigate time-of-day synchronisation separately from elapsed time.
- **Both rates disagree with Windows.** Check host stability, virtualisation and measurement latency before attributing a cause.
- **PASS.** This only covers the scored window. Host and guest may share hardware. Their agreement cannot establish absolute UTC accuracy.

The script samples 25 points, choosing the shortest of three round trips at each point. It estimates guest time at the midpoint of each exchange and measures transport latency with the raw clock. Every Windows interval must be strictly between 7 and 14 seconds, including during settling. It discards the first 12 intervals when scoring. The last 12 intervals must each agree with Windows Stopwatch to within 0.1% for Python performance, monotonic and Linux raw time. Maximum sampled absolute UTC offset is 100 ms. No interval may show UTC changing relative to monotonic by more than 20 ms. Selected round trips above 10 ms in the scored window make the result inconclusive. These are screening thresholds chosen for this case. Smaller errors can matter in other applications.

## Reproduce the analysis safely

Run the synthetic tests from this directory with `python3 -B test_check.py`. They exercise normalisation after a transient, rate errors, UTC changes, timing uncertainty and the Windows response format. They require no Windows host. Reproducing the measurement method does not require deliberately recreating the fault.

For a real comparison, retain the first report, note WSL and Ubuntu versions, and repeat under comparable conditions after any independently approved configuration change. To check recovery after sleep, begin a fresh observation after waking. Avoid sleeping during a measurement.

[Initial comparison](initial-clock-comparison.csv) contains the seven elapsed totals from the original experiment. [Observations](observations.csv) contains selected totals and screening results from that experiment and the follow-up checks. The two files share the same initial observation. Blank cells mean the values were not reported. No audio, transcripts, personal paths or machine identifiers are included.

## Authorship and reuse

**Andre Elan · [ReasonVoyager](https://reasonvoyager.substack.com/)**

I set the engineering objectives, ran the Windows and Ubuntu experiments, supplied the observations and decided which changes to authorise. I used OpenAI’s ChatGPT to develop competing explanations, write diagnostic code and tests, analyse the results and draft the documentation. The workstation measurements came from my runs. The synthetic tests exercise the comparison logic with constructed inputs.

The [case study](CASE-STUDY.md#prior-work-and-configuration-guidance) credits earlier investigators. The contribution here is to show how the design of a working application exposed an error in the instruments used to assess it, and to give others a way to check their own systems.

- **Code and executable examples** use the [MIT licence](LICENSES/MIT.txt). Preserve the copyright and permission notices when redistributing copies or substantial portions.
- **Original writing and compiled observations** use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) where applicable. When adapting the writing, credit the author, link to the source and licence, and identify changes. See the [file-by-file terms](LICENSE).
- **Citation** is available in [CITATION.cff](CITATION.cff). Include the tag or commit used so that another investigator can retrieve the same diagnostic.

A suggested credit line follows.

> Andre Elan, *When the inner task outlasted the application*, ReasonVoyager (2026), CC BY 4.0.

Add the source link and describe any edits.
