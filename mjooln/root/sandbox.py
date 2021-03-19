

class A:

    __name = 'name_a'

    @classmethod
    def name(cls):
        return cls.__name

    def __init__(self):
        print(self.name())

class B(A):
    _name = 'name_b'

    def __init__(self):
        print(self.name())


    # @classmethod
    # def name(cls):
    #     return cls.__name