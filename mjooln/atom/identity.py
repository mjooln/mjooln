import uuid
import re

from mjooln.core.docstr import DocStr


class IdentityError(Exception):
    pass


class Identity(str, DocStr):
    """ UUID string generator with convenience functions

    Inherits str, and is therefore an immutable string, with a fixed format
    as illustrated below.

    Examples::

        Identity()
            'BD8E446D_3EB9_4396_8173_FA1CF146203C'

        Identity.is_in('Has BD8E446D_3EB9_4396_8173_FA1CF146203C within')
            True

        Identity.find_one('Has BD8E446D_3EB9_4396_8173_FA1CF146203C within')
            'BD8E446D_3EB9_4396_8173_FA1CF146203C'

    """

    _REGEX = r'[0-9A-F]{8}\_[0-9A-F]{4}\_[0-9A-F]{4}\_[0-9A-F]{4}' \
                    r'\_[0-9A-F]{12}'
    # _REGEX_STRING_EXACT = r'^' + _REGEX_STRING + r'$'
    # _REGEX = re.compile(_REGEX_STRING)
    # _REGEX_EXCACT = re.compile(_REGEX_STRING_EXACT)


    #
    #
    # @classmethod
    # def _verify_string(cls, identity_string):
    #     if cls._REGEX.match(identity_string) is None:
    #         raise IdentityError(f'String is not a valid identity: '
    #                             f'{identity_string}')

    @classmethod
    def from_stub(cls,
                  stub: str):
        return cls(stub)

    @classmethod
    def is_stub(cls, str_: str):
        return cls.is_docstr(str_)

    def stub(self):
        return str(self)

    @classmethod
    def from_docstr(cls, str_: str):
        return cls(str_)

    def __new__(cls,
                identity: str = None):
        if not identity:
            identity = str(uuid.uuid4()).replace('-', '_').upper()
        elif not cls.is_docstr(identity):
            raise IdentityError(f'String is not valid identity: {identity}')
        instance = super(Identity, cls).__new__(cls, identity)
        return instance

    def __repr__(self):
        return f'Identity(\'{self}\')'

    @classmethod
    def elf(cls, identity):
        """ Returns new or existing identity

        None will create a new Identity, a string will be parsed as Identity,
        and an existing Identity will be returned as itself.

        :type identity: None, str or Identity
        :return: Identity
        """
        if isinstance(identity, Identity):
            return identity
        else:
            return cls(identity)
