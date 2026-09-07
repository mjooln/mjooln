# Review

## New functionality

AtomFolder must have the option of having a name separate from the folder name. The default can be folder name, and this is an option, but there must also be an optional keyword (strand) which will be used as folder name if supplied. This is useful for tagging for example hidden folders. It is also useful for tagging a folder which is a data source for the future atomstore. Such a folder should not be required to have a set naming, since this will take away some of the usability. 

The restriction on folder name could be more relevant for atomstore itself. (to be decided)

## For discussion

Atom constructor does not have keyword arguments as of now. In the use case where the user wants to add a different space, this could cause an issue. The idea is that time will later have more specialized elements, and the problem is if this starts to crash at some point. That may be early yet, though. If time is to be more advanced, this would probably have to be a sub class in any case, so this might not be a problem after all.

