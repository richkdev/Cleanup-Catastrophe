import time
import typing
import dataclasses

TEMPLATE_DELAY_TIME_SECONDS = 5

JobFunc = typing.Callable[[], None]
TEMPLATE_JOB_FUNC: JobFunc = lambda: print("TEST")


class Timer:
    def __init__(self, delay: float = TEMPLATE_DELAY_TIME_SECONDS) -> None:
        self.delay = delay
        self.set_time_start()

    def set_time_start(self, time: float = time.time()):
        self.time_start = time

    def time_end(self) -> float:
        return self.time_start + self.delay

    def time_left(self) -> float:
        return time.time() - self.time_end()

    def is_over(self) -> bool:
        return self.time_end() <= time.time()


@dataclasses.dataclass(frozen=True, unsafe_hash=True, order=True)
class Job:
    timer: Timer
    func: JobFunc
    repeat: bool


class JobScheduler:
    def __init__(self) -> None:
        self.jobs: dict[int, Job] = {}

    def add_job(self, func: JobFunc = TEMPLATE_JOB_FUNC, delay: float = TEMPLATE_DELAY_TIME_SECONDS, repeat: bool = False) -> int:
        timer = Timer(delay)
        job = Job(timer, func, repeat)
        job_id = hash(job)
        self.jobs.update({job_id: job})
        return job_id

    def remove_job(self, job_id: int):
        del self.jobs[job_id]

    def update(self):
        for job_id, job in self.jobs.items():
            if job.timer.is_over():
                job.func()
                if job.repeat:
                    job.timer.set_time_start(time.time())
                else:
                    self.remove_job(job_id)


sched = JobScheduler()
sched.add_job(repeat=True)

while len(sched.jobs) != 0:
    sched.update()
