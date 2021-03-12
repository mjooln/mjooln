class MjoolnException(Exception):
    # Core exception
    pass


class PixieInPipeline(MjoolnException):
    pass


class AngryElf(MjoolnException):
    # Raised when elf() is unable to figure out what you are trying to do
    pass


class DicError(MjoolnException):
    pass


class PathError(MjoolnException):
    pass