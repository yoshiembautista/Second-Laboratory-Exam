#!/usr/bin/env python3
"""
CPU Scheduling Simulator + Banker's Algorithm
=============================================

Second Laboratory Exam project.

This single program provides a menu with four CPU scheduling algorithms
and an implementation of Banker's deadlock avoidance algorithm:

Scheduling
----------
1. FCFS  - First Come, First Served (non-preemptive)
2. SJF   - Shortest Job First (non-preemptive)
3. SRTF  - Shortest Remaining Time First (preemptive SJF)
4. RR    - Round Robin (preemptive, user supplied time quantum)

Deadlock avoidance
------------------
5. Banker's Algorithm - decides whether the system is in a safe state
   and prints a safe sequence when one exists.

For every schedule the program prints a Gantt chart plus the per-process
completion, turnaround and waiting times, followed by the averages.

Only the Python standard library is used (Python 3.8+).
"""

import sys
from collections import deque


# ---------------------------------------------------------------------------
# Console input helpers
# ---------------------------------------------------------------------------

def _read_line(prompt):
    """Read one line of input and return it without surrounding spaces.

    When the program is run with redirected input (for example to record a
    sample transcript) the terminal does not echo what was typed, so the
    value is printed here to keep the transcript readable.  During normal
    interactive use the terminal already echoes the keys, so nothing extra
    is printed.
    """
    value = input(prompt)
    if not sys.stdin.isatty():
        print(value)
    return value.strip()


def get_int(prompt, minimum=None, maximum=None):
    """Read a whole number, re-prompting until the input is valid.

    minimum/maximum are optional inclusive bounds used for validation.
    """
    while True:
        raw = _read_line(prompt)
        try:
            value = int(raw)
        except ValueError:
            print("  Invalid input: please enter a whole number.")
            continue
        if minimum is not None and value < minimum:
            print(f"  Invalid input: the value must be at least {minimum}.")
            continue
        if maximum is not None and value > maximum:
            print(f"  Invalid input: the value must be at most {maximum}.")
            continue
        return value


def read_processes():
    """Ask for the number of processes, then each arrival and burst time.

    Processes are named P1, P2, ... in the order they are entered, so the
    process id is always unique and stable.
    """
    count = get_int("Number of processes: ", minimum=1)
    processes = []
    print("Enter the arrival time and burst time for each process.")
    for number in range(1, count + 1):
        print(f"Process P{number}:")
        arrival = get_int("  Arrival time: ", minimum=0)
        burst = get_int("  Burst time: ", minimum=1)
        processes.append({"pid": number, "arrival": arrival, "burst": burst})
    return processes


def read_matrix(name, rows, columns):
    """Read a rows x columns matrix of non-negative whole numbers.

    Each row is typed on one line; values may be separated by spaces or
    commas, for example:  0 1 0   or   0,1,0
    """
    print(f"Enter the {name} matrix ({rows} x {columns}):")
    matrix = []
    for index in range(rows):
        while True:
            raw = _read_line(f"  Row for P{index} ({columns} values): ")
            parts = raw.replace(",", " ").split()
            if len(parts) != columns:
                print(f"  Invalid input: expected exactly {columns} values.")
                continue
            try:
                row = [int(value) for value in parts]
            except ValueError:
                print("  Invalid input: every value must be a whole number.")
                continue
            if any(value < 0 for value in row):
                print("  Invalid input: values cannot be negative.")
                continue
            matrix.append(row)
            break
    return matrix


def read_vector(name, size):
    """Read one row of 'size' non-negative whole numbers."""
    unit = "value" if size == 1 else "values"
    while True:
        raw = _read_line(f"Enter the {name} resources ({size} {unit}): ")
        parts = raw.replace(",", " ").split()
        if len(parts) != size:
            print(f"  Invalid input: expected exactly {size} values.")
            continue
        try:
            vector = [int(value) for value in parts]
        except ValueError:
            print("  Invalid input: every value must be a whole number.")
            continue
        if any(value < 0 for value in vector):
            print("  Invalid input: values cannot be negative.")
            continue
        return vector


# ---------------------------------------------------------------------------
# Gantt chart and result table
# ---------------------------------------------------------------------------

def merge_segments(segments):
    """Merge adjacent slices that belong to the same process.

    The schedulers emit one segment per execution slice.  Round Robin may
    run the same process in consecutive slices (for example when it is the
    only ready process), and those should appear as a single block on the
    chart.  Idle time is represented by pid=None.
    """
    merged = []
    for pid, start, end in segments:
        if end <= start:            # ignore zero-length slices
            continue
        if merged and merged[-1][0] == pid and merged[-1][2] == start:
            merged[-1] = (pid, merged[-1][1], end)
        else:
            merged.append((pid, start, end))
    return merged


def print_gantt(segments):
    """Render the execution segments as a simple text Gantt chart.

    Example:
        | P1 | P2 | idle | P3 |
        0    5    9      11   14
    """
    merged = merge_segments(segments)
    if not merged:
        print("(no execution)")
        return

    labels = ["idle" if pid is None else f"P{pid}" for pid, _, _ in merged]
    times = [merged[0][1]] + [end for _, _, end in merged]

    # Every cell gets the same width so the time line can be aligned.
    width = max(max(len(label) for label in labels),
                max(len(str(time)) for time in times)) + 2

    bar = "|" + "|".join(f"{label:^{width}}" for label in labels) + "|"
    print(bar)

    # Place a time label under every segment boundary.
    line = [" "] * len(bar)
    for position, (_, start, _) in enumerate(merged):
        column = position * (width + 1)   # index of the '|' before the cell
        for offset, character in enumerate(str(start)):
            line[column + offset] = character
    final = str(times[-1])
    column = len(bar) - len(final)        # right-align the last time
    for offset, character in enumerate(final):
        line[column + offset] = character
    print("".join(line).rstrip())


def print_results(processes, completion):
    """Print completion/turnaround/waiting times and their averages.

    Turnaround time = completion time - arrival time
    Waiting time    = turnaround time - burst time
    """
    rows = []
    for process in processes:
        finish = completion[process["pid"]]
        turnaround = finish - process["arrival"]
        waiting = turnaround - process["burst"]
        rows.append((process, finish, turnaround, waiting))

    header = (f"{'Process':<9}{'Arrival':>8}{'Burst':>7}"
              f"{'Completion':>12}{'Turnaround':>12}{'Waiting':>9}")
    print(header)
    print("-" * len(header))
    for process, finish, turnaround, waiting in rows:
        print(f"P{process['pid']:<8}{process['arrival']:>8}"
              f"{process['burst']:>7}{finish:>12}"
              f"{turnaround:>12}{waiting:>9}")

    average_waiting = sum(row[3] for row in rows) / len(rows)
    average_turnaround = sum(row[2] for row in rows) / len(rows)
    print(f"\nAverage Waiting Time    : {average_waiting:.2f}")
    print(f"Average Turnaround Time : {average_turnaround:.2f}")


def show_schedule(title, processes, segments, completion):
    """Print a complete report for one scheduling run."""
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)
    print("Gantt Chart:")
    print_gantt(segments)
    print()
    print_results(processes, completion)
    print()


# ---------------------------------------------------------------------------
# Scheduling algorithms
# ---------------------------------------------------------------------------

def schedule_fcfs(processes):
    """First Come, First Served (non-preemptive).

    Processes are executed in arrival order (ties are broken by process id).
    If the CPU is idle before the next arrival, an 'idle' segment is added.
    """
    order = sorted(processes, key=lambda p: (p["arrival"], p["pid"]))
    segments = []
    completion = {}
    now = 0

    for process in order:
        if now < process["arrival"]:                 # CPU idle until arrival
            segments.append((None, now, process["arrival"]))
            now = process["arrival"]
        segments.append((process["pid"], now, now + process["burst"]))
        now += process["burst"]
        completion[process["pid"]] = now

    return segments, completion


def schedule_sjf(processes):
    """Shortest Job First (non-preemptive).

    Whenever the CPU becomes free, the arrived process with the smallest
    burst time is chosen.  Ties go to the earlier arrival, then lower pid.
    """
    total = len(processes)
    finished = set()
    segments = []
    completion = {}
    now = 0

    while len(finished) < total:
        ready = [p for p in processes
                 if p["pid"] not in finished and p["arrival"] <= now]

        if not ready:                                # nothing has arrived yet
            next_arrival = min(p["arrival"] for p in processes
                               if p["pid"] not in finished)
            segments.append((None, now, next_arrival))
            now = next_arrival
            continue

        chosen = min(ready, key=lambda p: (p["burst"], p["arrival"], p["pid"]))
        segments.append((chosen["pid"], now, now + chosen["burst"]))
        now += chosen["burst"]
        completion[chosen["pid"]] = now
        finished.add(chosen["pid"])

    return segments, completion


def schedule_srtf(processes):
    """Shortest Remaining Time First (preemptive SJF).

    At every arrival or completion the process with the smallest remaining
    time is selected.  Between two arrivals no other event can change the
    choice, so the simulation can jump directly to the next arrival or to
    the completion of the running process.
    """
    total = len(processes)
    remaining = {p["pid"]: p["burst"] for p in processes}
    completion = {}
    segments = []
    now = 0
    finished = 0

    while finished < total:
        ready = [p for p in processes
                 if p["arrival"] <= now and remaining[p["pid"]] > 0]

        if not ready:                                # CPU idle
            next_arrival = min(p["arrival"] for p in processes
                               if remaining[p["pid"]] > 0)
            segments.append((None, now, next_arrival))
            now = next_arrival
            continue

        chosen = min(ready,
                     key=lambda p: (remaining[p["pid"]], p["arrival"], p["pid"]))

        # The chosen process keeps the CPU until it finishes or a new
        # process arrives (which may have a shorter remaining time).
        next_arrival = min((p["arrival"] for p in processes
                            if p["arrival"] > now), default=None)
        run_until = now + remaining[chosen["pid"]]
        if next_arrival is not None and next_arrival < run_until:
            run_until = next_arrival

        segments.append((chosen["pid"], now, run_until))
        remaining[chosen["pid"]] -= run_until - now
        now = run_until

        if remaining[chosen["pid"]] == 0:
            completion[chosen["pid"]] = now
            finished += 1

    return segments, completion


def schedule_rr(processes, quantum):
    """Round Robin (preemptive, fixed time quantum).

    The ready queue is FIFO.  A running process that does not finish inside
    its quantum goes to the back of the queue.  Processes that arrive while
    a slice is running are queued before the preempted process, which is the
    usual textbook convention.
    """
    total = len(processes)
    order = sorted(processes, key=lambda p: (p["arrival"], p["pid"]))
    remaining = {p["pid"]: p["burst"] for p in processes}
    completion = {}
    segments = []
    queue = deque()
    next_process = 0
    now = 0

    # Queue every process that has already arrived at time 0.
    while next_process < total and order[next_process]["arrival"] <= now:
        queue.append(order[next_process])
        next_process += 1

    while queue or next_process < total:
        if not queue:                                # CPU idle until next arrival
            next_arrival = order[next_process]["arrival"]
            segments.append((None, now, next_arrival))
            now = next_arrival
            while (next_process < total
                   and order[next_process]["arrival"] <= now):
                queue.append(order[next_process])
                next_process += 1
            continue

        current = queue.popleft()
        run = min(quantum, remaining[current["pid"]])
        segments.append((current["pid"], now, now + run))
        now += run
        remaining[current["pid"]] -= run

        # New arrivals join the ready queue before the preempted process.
        while next_process < total and order[next_process]["arrival"] <= now:
            queue.append(order[next_process])
            next_process += 1

        if remaining[current["pid"]] > 0:
            queue.append(current)                    # not finished: re-queue
        else:
            completion[current["pid"]] = now

    return segments, completion


# ---------------------------------------------------------------------------
# Banker's Algorithm
# ---------------------------------------------------------------------------

def format_vector(vector):
    """Format a resource vector for the trace table, e.g. [ 3  3  2]."""
    return "[" + " ".join(f"{value:>2}" for value in vector) + "]"


def print_need_matrix(need, resources):
    """Print the Need matrix (Max - Allocation)."""
    print("\nNeed Matrix (Max - Allocation):")
    header = " " * 6 + "".join(f"{'R' + str(j):>4}" for j in range(resources))
    print(header)
    for index, row in enumerate(need):
        print(f"  P{index:<4}" + "".join(f"{value:>4}" for value in row))


def print_trace(trace):
    """Print the step-by-step safety trace.

    Each row shows the Work vector before a process is granted its
    resources, the Need vector of that process, and the Work vector after
    the process finishes and releases its allocation.
    """
    print("\nSafety Trace:")
    headers = ("Step", "Process", "Work Before", "Need", "Work After")
    rows = []
    for step, (index, before, need, after) in enumerate(trace, start=1):
        rows.append((str(step), f"P{index}", format_vector(before),
                     format_vector(need), format_vector(after)))

    widths = []
    for column in range(len(headers)):
        content_width = max((len(row[column]) for row in rows), default=0)
        widths.append(max(len(headers[column]), content_width))

    line_format = "  ".join(f"{{:<{width}}}" for width in widths)
    print(line_format.format(*headers).rstrip())
    print("-" * (sum(widths) + 2 * (len(headers) - 1)))
    for row in rows:
        print(line_format.format(*row).rstrip())


def run_bankers():
    """Run Banker's safety algorithm on a user supplied system state."""
    print()
    print("=" * 60)
    print("BANKER'S ALGORITHM - DEADLOCK AVOIDANCE")
    print("=" * 60)

    process_count = get_int("Number of processes: ", minimum=1)
    resource_count = get_int("Number of resources: ", minimum=1)

    allocation = read_matrix("Allocation", process_count, resource_count)
    maximum = read_matrix("Max", process_count, resource_count)
    available = read_vector("Available", resource_count)

    # Need = Max - Allocation.  A negative entry means the input is invalid
    # because a process cannot need fewer resources than it already holds.
    need = [[maximum[i][j] - allocation[i][j] for j in range(resource_count)]
            for i in range(process_count)]
    if any(need[i][j] < 0 for i in range(process_count)
           for j in range(resource_count)):
        print("\nError: Max must be greater than or equal to Allocation "
              "for every process and resource.")
        return

    print("\nAvailable resources:", format_vector(available))
    print_need_matrix(need, resource_count)

    # Safety algorithm: repeatedly find a process whose Need can be met by
    # the current Work vector, pretend it finishes (releasing its resources)
    # and record it in the safe sequence.
    work = available[:]
    finished = [False] * process_count
    sequence = []
    trace = []
    start = 0                               # where the next scan begins

    while len(sequence) < process_count:
        found = False
        # Scan every process once, wrapping around at the end of the list.
        for offset in range(process_count):
            index = (start + offset) % process_count
            if finished[index]:
                continue
            if all(need[index][j] <= work[j] for j in range(resource_count)):
                after = [work[j] + allocation[index][j]
                         for j in range(resource_count)]
                trace.append((index, work[:], need[index][:], after))
                work = after
                finished[index] = True
                sequence.append(index)
                start = (index + 1) % process_count
                found = True
                break
        if not found:
            break                           # no process can finish: unsafe

    print_trace(trace)

    print()
    if len(sequence) == process_count:
        print("System is in a SAFE state.")
        print("Safe sequence: " + " -> ".join(f"P{i}" for i in sequence))
    else:
        blocked = [f"P{i}" for i in range(process_count) if not finished[i]]
        print("System is in an UNSAFE state (deadlock is possible).")
        print("Processes that could not finish: " + ", ".join(blocked))
    print()


# ---------------------------------------------------------------------------
# Menu / program entry point
# ---------------------------------------------------------------------------

def print_menu():
    print()
    print("=" * 60)
    print(" CPU SCHEDULING AND DEADLOCK AVOIDANCE SIMULATOR")
    print("=" * 60)
    print(" 1. FCFS            (non-preemptive)")
    print(" 2. SJF             (non-preemptive)")
    print(" 3. SRTF            (preemptive SJF)")
    print(" 4. Round Robin     (preemptive)")
    print(" 5. Banker's Algorithm")
    print(" 6. Exit")
    print("=" * 60)


def main():
    """Show the menu until the user chooses to exit."""
    while True:
        print_menu()
        choice = get_int("Select an option [1-6]: ", minimum=1, maximum=6)

        if choice == 1:
            processes = read_processes()
            segments, completion = schedule_fcfs(processes)
            show_schedule("FCFS (Non-Preemptive)", processes,
                          segments, completion)
        elif choice == 2:
            processes = read_processes()
            segments, completion = schedule_sjf(processes)
            show_schedule("SJF (Non-Preemptive)", processes,
                          segments, completion)
        elif choice == 3:
            processes = read_processes()
            segments, completion = schedule_srtf(processes)
            show_schedule("SRTF (Preemptive SJF)", processes,
                          segments, completion)
        elif choice == 4:
            processes = read_processes()
            quantum = get_int("Time quantum: ", minimum=1)
            segments, completion = schedule_rr(processes, quantum)
            show_schedule(f"Round Robin (Time Quantum = {quantum})",
                          processes, segments, completion)
        elif choice == 5:
            run_bankers()
        else:
            print("\nGoodbye!")
            break


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nProgram terminated.")
