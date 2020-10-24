from mjooln import Doc, Atom


class Head(Doc):

    def __init__(self,
                 atom: Atom):
        self.atom = atom

