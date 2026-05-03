# Primitives Review: Outstanding P2 Items

Deferred design changes from REVIEW.md that require architectural decisions.

---

## 1. Atom.parts() Method Signature

### Current Issue

The method has six overlapping parameters with mixed responsibilities:

```python
def parts(self,
    strand_parts: int | slice | None = None,
    date_parts: int | slice | None = None,
    time_parts: int | slice | None = None,
    join: bool = False,
    dates_before_times: bool = True,
    strands_before_datetimes: bool = True,
):
```

The `join` flag changes the return type (list vs. str), which violates principle of least surprise. Combining multiple selection parameters in one method makes the API hard to reason about.

### Recommended Solution

Split into focused methods:

```python
# Extractors
def strand_parts(self, selector: int | slice | None = None) -> tuple[Strands]:
    """Get strand parts."""

def date_parts(self, selector: int | slice | None = None) -> tuple[int]:
    """Get date components."""

def time_parts(self, selector: int | slice | None = None) -> tuple[int]:
    """Get time components."""

def datetime_parts(self, ...):
    """Combined date/time with ordering."""

# Keep current parts() but with simpler defaults
def parts(self, join: bool = False):
    """All parts in default order."""
```

### Impact
- Would be a breaking change for any code calling `parts()` with custom parameters
- Improves API clarity significantly
- Reduces parameter explosion as future features are added

---

## Priority for Future Work

| Issue | Priority | Effort | Breaking Change |
|-------|----------|--------|-----------------|
| Operator semantics | Medium | Medium | Yes |
| Atom.parts() | Low | Medium | Yes |

Both require user communication if implemented. Consider waiting until major version bump to address.
