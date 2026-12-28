# local-ai-wsl-clock-integrity

**Detecting and diagnosing clock distortion in cross-platform AI infrastructure — a reproducible engineering investigation.**

[Andre Elan](https://github.com/reasonvoyager) · ReasonVoyager · [Authorship and reuse](#authorship-and-reuse)

A Windows application finished in **1,300.900 seconds**. Inside it, a Python process reported **1,414.419 seconds** of work. How could a part take longer than the whole?

A transcription pipeline gave us a way to test its own timing. We could do it without knowing how fast the GPU should have been.

[Read the case study](CASE-STUDY.md) · [See the evidence](observations.csv) · [Check a machine](#check-a-machine)

## A question for the reader

Which measurement would you trust? [Start with the three numbers available to the Windows operator](CASE-STUDY.md#which-number-would-you-have-questioned). Then open the record from inside the process.

## Why it matters

A supervisor uses time to decide whether to wait, retry or terminate work. A timer can move steadily forward at the wrong rate. Two processes that consult the same adjusted clock can agree on the wrong answer.

Our contribution is a worked investigation and a small way to check elapsed time across the Windows–Linux boundary. Earlier investigators documented the WSL issue and its workaround. [Prior work and configuration guidance](CASE-STUDY.md#prior-work-and-configuration-guidance) explain the overlap.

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

The historical observations are selected summaries. No audio, transcripts, personal paths or machine identifiers are included.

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
