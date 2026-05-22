import random
import string

import pytest

import mjooln as mj


@pytest.fixture()
def error():
    class TestError(Exception):
        pass

    return TestError


@pytest.fixture()
def random_string(num_chars=1000):
    yield "".join(
        random.choices(
            string.ascii_uppercase + string.digits + "\n", k=num_chars
        )
    )


@pytest.fixture()
def dic():
    return {
        "zulu": mj.Zulu(),
        "text": "Some very good text",
        "number": 34,
        "float": 3333.3333,
    }


def dev_create_test_files(files, num_chars=1000):
    import random
    import string

    for file in files:
        text = "".join(
            random.choices(
                string.ascii_uppercase + string.digits + "\n", k=num_chars
            )
        )
        file.write(text)
    return files


@pytest.fixture()
def tmp_folder():
    folder = mj.Folder.home().append(".mjooln_tmp_test_2SgTkk")
    folder.touch()
    folder.empty()
    yield folder
    folder.empty()
    folder.remove()


@pytest.fixture()
def tmp_files(tmp_folder):
    files = [tmp_folder.file(f"test_{i}.txt") for i in range(3)]
    dev_create_test_files(files)
    yield files
    for file in files:
        file.delete(missing_ok=True)


@pytest.fixture()
def several_tmp_files(tmp_folder):
    files = [tmp_folder.file(f"test_{i}.txt") for i in range(30)]
    dev_create_test_files(files)
    yield files
    for file in files:
        file.delete(missing_ok=True)


@pytest.fixture()
def several_atoms():
    base = mj.Zulu(2020, 1, 1)
    zulus = [base.add(days=i) for i in range(30)]
    return [mj.Atom("test_files__lots", zulu=x) for x in zulus]
