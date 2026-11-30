from concurrent.futures import ThreadPoolExecutor
from queue import Empty, Queue


class Tasks:
    def __init__(self, root, show_error):
        self.root = root
        self.show_error = show_error
        self.executor = ThreadPoolExecutor(max_workers=3, thread_name_prefix="remotegpu")
        self.finished = Queue()
        self.timer = root.after(80, self.poll)

    def submit(self, work, finish, fail=None):
        future = self.executor.submit(work)
        future.add_done_callback(
            lambda completed: self.finished.put((completed, finish, fail or self.show_error))
        )

    def poll(self):
        while True:
            try:
                future, finish, fail = self.finished.get_nowait()
            except Empty:
                break
            try:
                result = future.result()
            except Exception as error:
                fail(str(error))
            else:
                finish(result)
        self.timer = self.root.after(80, self.poll)

    def close(self):
        self.root.after_cancel(self.timer)
        self.executor.shutdown(wait=False, cancel_futures=True)
