## Bug in tax: "split: intra even" fails

Something in `shopkart/tax.py` produces the wrong result in the scenario below.

### Steps to reproduce

```python
def test_intra_even(self):
    assert split_gst(1000, True) == {"cgst": 500, "sgst": 500, "igst": 0}
```

### Actual result

```
AssertionError: assert {'cgst': 1500...00, 'igst': 0} == {'cgst': 500,...00, 'igst': 0}
  Omitting 2 identical items, use -vv to show
  Differing items:
  {'cgst': 1500} != {'cgst': 500}
  Use -v to get more diff
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- place order: place
- split: intra odd paisa to cgst
