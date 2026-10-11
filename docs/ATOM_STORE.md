# AtomStore

Stricter version of AtomFolder:

- Allows only AtomFiles to be stored.
- The registry files under .atom are toml-files with settings for the AtomStore.
- Settings can include elements such as allowed extensions, whether files should be compressed and which compression
- Another possible setting is subfolder configuration. For example, subfolders could be one or more strands, plus year, month, date. It could also be file extension (bar encryption and compression), and more detailed time elements, like seconds. Year/month/date could be separate folders, or all in one (20250402)

An AtomStore should also have the option to be a link to a blob-store, but this can be done at a later stage. It is however good to keep it in mind when it comes to design. Perhaps a blob version should be in registry, but not have a file system folder, but rather keep everything in the blob store. This last point is the reason I'm mentioning it now. 

Another feature should be encryption. Some good way to keep a master key for the whole store (should it stay in registry, for example), and some convenient way to unlock the store. Ideally with a password for simple use cases.

