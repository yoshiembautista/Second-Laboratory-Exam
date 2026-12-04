# CPU Scheduling Simulator + Banker's Algorithm

A console program for the Second Laboratory Exam in Operating Systems. It
simulates four CPU scheduling algorithms and implements Banker's deadlock
avoidance algorithm. Only the Python standard library is used.

## Files

| File | Description |
|------|-------------|
| `main.py` | The complete program (scheduling + Banker's Algorithm) |
| `sample_input.txt` | Values typed for each recorded sample run |
| `sample_output_fcfs.txt` | Sample run of FCFS |
| `sample_output_sjf.txt` | Sample run of non-preemptive SJF |
| `sample_output_srtf.txt` | Sample run of SRTF (preemptive SJF) |
| `sample_output_rr.txt` | Sample run of Round Robin (quantum = 3) |
| `sample_output_bankers.txt` | Sample runs of Banker's Algorithm (safe and unsafe cases) |
| `sample_results_summary.txt` | All sample results collected in one summary |
| `README.md` | This file |

## Requirements

- Python 3.8 or newer (tested with Python 3.9.13)
- No third-party packages

## How to run

Windows (either command works):

```
py main.py
```

```
python main.py
```

macOS / Linux:

```
python3 main.py
```

The program then shows a menu and asks for all input through the console.

## Menu

```
 1. FCFS            (non-preemptive)
 2. SJF             (non-preemptive)
 3. SRTF            (preemptive SJF)
 4. Round Robin     (preemptive)
 5. Banker's Algorithm
 6. Exit
```

### Scheduling input

- Number of processes
- Arrival time and burst time for each process (P1, P2, ...)
- Time quantum (only for Round Robin)

### Banker's input

- Number of processes and number of resources
- Allocation matrix
- Max matrix
- Available resources vector

Matrix rows are typed on one line and values may be separated by spaces or
commas, for example `0 1 0` or `0,1,0`. Every value is validated; the
program re-prompts when a number is missing, negative, out of range, or when
a matrix row has the wrong length.

## Output

### Scheduling

- **Gantt chart** with `idle` blocks where the CPU has nothing to run
- A table with arrival, burst, completion, turnaround and waiting time for
  every process
- **Average waiting time** and **average turnaround time**

The formulas used are:

```
Turnaround time = Completion time - Arrival time
Waiting time    = Turnaround time - Burst time
```

### Banker's Algorithm

- Available resources and the computed **Need matrix** (`Max - Allocation`)
- A step-by-step **safety trace** showing Work before, the Need of the chosen
  process, and Work after it finishes
- A verdict: **SAFE** with a safe sequence, or **UNSAFE** with the list of
  processes that could not finish

## Sample runs

Each `sample_output_*.txt` file is one complete run of the program, so it
contains the menu, the prompts, the echoed input values, and the results for
that algorithm only. `sample_input.txt` lists the values that were entered
for every run.

The scheduling samples use five processes:

| Process | Arrival | Burst |
|---------|---------|-------|
| P1 | 0 | 5 |
| P2 | 1 | 3 |
| P3 | 2 | 8 |
| P4 | 3 | 2 |
| P5 | 4 | 4 |

Results from the sample runs:

| Algorithm | Average waiting time | Average turnaround time |
|-----------|----------------------|-------------------------|
| FCFS | 7.40 | 11.80 |
| SJF | 5.20 | 9.60 |
| SRTF | 4.80 | 9.20 |
| Round Robin (quantum = 3) | 8.00 | 12.40 |

`sample_results_summary.txt` collects the averages, execution orders,
per-process waiting/turnaround times, and the Banker's results in one place.

Banker's Algorithm is demonstrated twice in `sample_output_bankers.txt`:

- A safe state using the classic 5-process / 3-resource example
  (`Available = [3, 3, 2]`). The safe sequence found is
  **P1 -> P3 -> P4 -> P0 -> P2**.
- An unsafe state with 3 processes and 2 resources, where only P0 can
  finish and **P1, P2** remain blocked.

## Implementation notes

- **FCFS** sorts processes by arrival time (ties by process id) and inserts
  an `idle` segment whenever the CPU would wait for the next arrival.
- **SJF (non-preemptive)** picks the arrived process with the smallest burst
  time. Ties are resolved by earlier arrival, then lower process id.
- **SRTF (preemptive SJF)** re-evaluates the shortest remaining time at every
  arrival and completion. Between two arrivals the running process cannot be
  preempted, so the simulation jumps directly to the next event.
- **Round Robin** uses a FIFO ready queue. A process that does not finish
  within its quantum is placed back in the queue; processes that arrive
  during a slice are queued before the preempted process (standard textbook
  convention).
- **Banker's Algorithm** computes `Need = Max - Allocation` and repeatedly
  looks for a process whose Need fits in the current Work vector. If all
  processes can finish, the state is safe. The scan continues from the last
  chosen process (circularly), which reproduces the textbook safe sequence
  for the classic example.

Time is measured in whole units and context-switch overhead is ignored.
Process ids are assigned as P1, P2, ... in the order the processes are
entered.
