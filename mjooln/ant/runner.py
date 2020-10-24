import mjooln as mj
import concurrent.futures as cfut
import time


class Exit(Exception):
    pass


class RunnerError(Exception):
    pass


class Runner(mj.Doc):
    """
    Basic terminal script executor, with multithreading
    """

    _salt = 'SAZgZC'
    _key = None
    _runfile = None

    WALK = 0
    JOG = 1
    SPRINT = 2
    PACES = [WALK, JOG, SPRINT]

    def __init__(self,
                 max_workers=6,
                 num_tasks=100,
                 min_wait_s=0.2,
                 pause_s=2.0,
                 pace=WALK,
                 **kwargs):
        if self._key is None:
            self._key = type(self).__name__.lower()
            self._runfile = mj.File.home(f'.runfile'
                                         f'__{self._key}'
                                         f'__{self._salt}.json')
        if pace in [self.WALK, self.JOG]:
            self.max_workers = 0
        else:
            self.max_workers = max_workers
        if pace == self.WALK:
            self.num_tasks = 1
        else:
            self.num_tasks = num_tasks
        self.min_wait_s = min_wait_s
        self.pause_s = pause_s
        self.pace = pace

    def walking(self):
        return self.pace == self.WALK

    def jogging(self):
        return self.pace == self.JOG

    def sprinting(self):
        return self.pace == self.SPRINT

    def start(self, message=None):
        if self._runfile.exists():
            res = input(f'Runfile for engine \'{self._key}\' exists. '
                        f'Delete and continue (yes/no)? ')
            if res != 'yes':
                raise Exit('Runfile exists and user '
                           'did not want to delete it')
        if message:
            print(message)
        self._runfile.write(self)

    def pre_task(self):
        pass

    def post_task(self):
        pass

    def execute(self, task):
        raise RunnerError('execute() must be overridden in child class')

    def tasks(self):
        raise RunnerError('tasks() must be overridden in child class')

    def next(self):
        if not self._runfile.exists():
            raise Exit('Runfile was removed')

        executor = None
        futures = []
        multithreading = self.max_workers is not None and self.max_workers > 0
        if multithreading:
            executor = cfut.ThreadPoolExecutor(max_workers=self.max_workers)

        start_time = time.time()
        tasks = self.tasks()
        continue_next = len(tasks) == self.num_tasks
        for task in tasks:
            if multithreading:
                futures.append(executor.submit(self.execute, task))
            else:
                self.execute(task)

        if multithreading:
            while len(futures) > 0:
                done, futures = cfut.wait(futures, timeout=1)
                elapsed_time_s = time.time() - start_time
                if len(futures) > 0:
                    print(f'\tElapsed time: {elapsed_time_s}, '
                          f'Remaining tasks: {len(futures)}')
                    time.sleep(self.min_wait_s)
                else:
                    avg = elapsed_time_s/len(tasks)
                    print(f'Average processing time: {avg:.3f} seconds')
        else:
            elapsed_time_s = time.time() - start_time
            print(f'Completed {len(tasks)} tasks '
                  f'in {elapsed_time_s:.3f} seconds')
        if self.pause_s > 0:
            time.sleep(self.pause_s)
        return continue_next

    def run(self, message=None):
        try:
            self.start(message=message)
            self.pre_task()
            while self.next():
                pass
        finally:
            self.post_task()
            self.stop()

    def stop(self):
        self._runfile.delete(missing_ok=True)
        print(f'Stop')

    @classmethod
    def main(cls, runner):
        try:
            print(f'Starting runner {cls.__name__}. '
                  f'Delete runfile to abort: {cls._runfile}')
            print(f'Alternatively, run {cls.__name__}.stop() '
                  f'in a python shell')
            try:
                runner.run()
            except Exit as e:
                print(e)
        except KeyboardInterrupt:
            print(f'Stopped with KeyboardInterrupt. '
                  f'Please use {cls.__name__}.stop() '
                  f'in a different python shell instead. '
                  f'Alternatively, delete runfile: {cls._runfile}')
        print('Done.')

