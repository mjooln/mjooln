What is mjooln?
===============

Mjooln is a file handling toolbox for Microservice Developers and Data
Scientists working in Python.

Background
----------

Development was motivated by writing ``os.path.join()`` one time too many,
the recurring need for configuration files with compression and
encryption, structuring csv-files in reliable folder structures and
the endless issue of datetime and timezones.

Overview
--------

:class:`File` and :class:`Folder` facilitate file and folder handling,
as well as read/write -- with or without compression/encryption

:class:`Zulu` extends ``datetime.datetime`` with convenience methods, and
is timezone aware and *always* UTC

:class:`Doc` mirrors class attributes to JSON and YAML, while
:class:`Document` mirrors class attributes to a JSON or YAML file with some
builtin metadata
