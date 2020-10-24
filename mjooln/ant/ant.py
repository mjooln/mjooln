import time
from functools import lru_cache

from mjooln import Doc, File, FileName, Ground, Name, Atom
from mjooln.ant import KEY

class ExistentialIssue(Exception):
    pass


class Ant:
    FOLDERS = [
        KEY,
        f'{KEY}/asleep',
        f'{KEY}/awake',
        f'{KEY}/dead',
    ]
    ALIVE = 1
    ASLEEP = 2
    AWAKE = 4
    DEAD = 8
    MULTIPLIER = [ALIVE, ASLEEP, AWAKE, DEAD]

    #
    # NOTHING = 0
    #
    # LIFE = {
    #     NOTHING: {
    #         LIFE:
    #     }
    # }

    @classmethod
    @lru_cache()
    def _caves(cls):
        caves = [Ground.home().cave.append(x)
                 for x in cls.FOLDERS]
        [x.touch() for x in caves]
        return caves

    @classmethod
    @lru_cache()
    def _files(cls, stub):
        name = FileName.make(stub,
                             extension=FileName.JSON)
        return [File.join(x, name) for x in cls._caves()]

    @classmethod
    def _exists(cls, atom):
        return [x.exists() for x in cls._files(atom.stub())]

    @classmethod
    def _life_index(cls, atom):
        # Return an integer representing life
        return sum([i * int(x)
                    for i, x
                    in zip(cls.MULTIPLIER, cls._exists(atom))])


    # @classmethod
    # def life(cls, atom):
    #     index = cls._life_index(atom)
    #     res = {
    #         0: 'nothing',
    #         1: 'spawned',
    #         2: 'mad',
    #         3: 'awake',
    #         4:
    #
    #     }
    #     if index == 0:
    #         return 'nothing'
    #     elif index ==

    @classmethod
    def is_alive(cls, atom):
        idx = cls._life_index(atom)
        return idx == 3 or idx == 5

    @classmethod
    def is_not(cls, atom):
        return cls._life_index(atom) == 0

    @classmethod
    def is_spawned(cls, atom):
        return cls._life_index(atom) == 1

    @classmethod
    def is_asleep(cls, atom):
        return cls._life_index(atom) == 3

    @classmethod
    def is_awake(cls, atom):
        return cls._life_index(atom) == 5

    @classmethod
    def is_dead(cls, atom):
        return cls._life_index(atom) >= 8

    @classmethod
    def _is_mad(cls, atom):
        return cls._life_index(atom) in [2, 4, 6, 7]

    @classmethod
    def is_mad(cls, atom):
        if cls._is_mad(atom):
            # Wait just a bit in case a transition is in progress
            time.sleep(0.2)
            return cls._is_mad(atom)

    @classmethod
    def spawn(cls):
        atom = Atom(cls.KEY)
        cls._files(atom.stub())[0].touch()
        return atom

    @classmethod
    def kill(cls, atom):
        cls._files(atom)[0].untouch()

    @classmethod
    def incinerate(cls, atom):
        [x.untouch() for x in cls._files(atom)]

    def __init__(self, atom: Atom):
        if atom is None:
            raise ExistentialIssue('Need an atom to call ant')
        self.atom = atom
        if self.is_not(self.atom):
            raise ExistentialIssue('Ant is nothing. Use spawn()')
        if self.is_mad(self.atom):
            raise ExistentialIssue(f'Ant gone mad. Use incinerate()')
        if self.is_spawned(self.atom):



# if __name__ == '__main__':
#     st = time.time()
#
#     et = time.time()
#     print(f'Time: {et - st:.3f}')

# atom = Ant.spawn()
# Ant._life_index(atom)
