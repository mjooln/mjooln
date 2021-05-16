from threading import Event
import signal


class Waiter:

    def __init__(self):
        self.__exit = Event()
        for sig in ('TERM', 'HUP', 'INT'):
            signal.signal(getattr(signal, 'SIG' + sig), self._interrupt)

    def sleep(self, seconds):
        while not self.__exit.is_set():
            print('waiting...')
            self.__exit.wait(seconds)

    def _interrupt(self, signo, _frame):
        print("Interrupted by %d, shutting down" % signo)
        self.__exit.set()

    def wake(self):
        self.__exit.set()
