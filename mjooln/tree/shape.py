from mjooln import Leaf, Doc


class WrongShape(Exception):
    pass


class Shape(Doc):

    def __init__(self,
                 extension='csv',
                 compress_all=False,
                 encrypt_all=False,
                 element_count=3,
                 force=True,
                 ):
        self.extension = extension
        self.compress_all = compress_all
        self.encrypt_all = encrypt_all
        self.num_elements = element_count
        self.force = force

    def grow(self, leaf: Leaf):
        if leaf.extension() != self.extension:
            raise WrongShape(f'Invalid extension: {leaf.extension()}; '
                             f'Expected: {self.extension}')
