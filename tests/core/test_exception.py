# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import pytest

from mjooln.core.exception import (
    AtomError,
    AtomFolderError,
    AtomStoreError,
    CipherError,
    FileError,
    FolderError,
    MjoolnException,
    PathError,
)


@pytest.mark.parametrize("exc_type", [CipherError, AtomError])
def test_value_error_exceptions_are_catchable_as_value_error(exc_type):
    with pytest.raises(ValueError):
        raise exc_type("boom")


@pytest.mark.parametrize(
    "exc_type",
    [PathError, FolderError, FileError, AtomFolderError, AtomStoreError],
)
def test_os_error_exceptions_are_catchable_as_os_error(exc_type):
    with pytest.raises(OSError):
        raise exc_type("boom")


@pytest.mark.parametrize(
    "exc_type",
    [
        CipherError,
        AtomError,
        PathError,
        FolderError,
        FileError,
        AtomFolderError,
        AtomStoreError,
    ],
)
def test_all_custom_exceptions_are_catchable_as_mjooln_exception(exc_type):
    with pytest.raises(MjoolnException):
        raise exc_type("boom")
