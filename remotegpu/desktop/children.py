import subprocess
from queue import Empty, Queue
from threading import Thread

from remotegpu.paths import PROJECT
from remotegpu.processes import stop_process


class Children:
    def __init__(self, root, output, changed):
        self.root = root
        self.output = output
        self.changed = changed
        self.processes = {}
        self.events = Queue()
        self.timer = root.after(80, self.poll)

    def start(self, label, arguments, cwd=None):
        if self.running(label):
            return
        process = subprocess.Popen(
            [str(PROJECT / "scripts" / "remotegpu-control"), *arguments],
            cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, text=True, errors="replace", start_new_session=True,
        )
        self.processes[label] = process
        Thread(target=self.capture, args=(label, process), daemon=True).start()
        self.changed()

    def capture(self, label, process):
        with process.stdout:
            for line in process.stdout:
                self.events.put((label, process, line))
        process.wait()
        self.events.put((label, process, None))

    def poll(self):
        try:
            for _ in range(120):
                label, process, line = self.events.get_nowait()
                if line is None:
                    self.output(f"{label} exited with status {process.returncode}.\n")
                    if self.processes.get(label) is process:
                        del self.processes[label]
                    self.changed()
                else:
                    self.output(f"[{label}] {line}")
        except Empty:
            pass
        self.timer = self.root.after(80, self.poll)

    def running(self, label):
        process = self.processes.get(label)
        return process is not None and process.poll() is None

    def stop(self, label):
        if self.running(label):
            Thread(target=stop_process, args=(self.processes[label],), daemon=True).start()

    def close(self):
        self.root.after_cancel(self.timer)
        for process in tuple(self.processes.values()):
            stop_process(process)
