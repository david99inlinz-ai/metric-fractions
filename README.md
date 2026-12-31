# Metric Fractions

Export each metric's contribution to its own row, column, or table total. The output is long-form CSV: each record identifies the cell, metric, original sum, denominator and exact fraction. Dollar amounts, item counts and other measures never enter each other's denominators.

## Example

Requires Python 3.9+ with no third-party dependencies. From this directory:

```sh
python metric_fractions.py example.csv --row r --column c --metric m1 --metric m2 --basis row --totals > shares.csv
```

For the cell `a,x` in the four-row sample, `m1` is 10. The same cell holds all 1,000 units of `m2`.

| Basis | m1 denominator | m1 fraction | m2 fraction |
| --- | ---: | ---: | ---: |
| table | 100 | 1/10 | 1 |
| row | 40 | 1/4 | 1 |
| column | 70 | 1/7 | 1 |

For example, with row normalization the output starts with:

```csv
kind,row,column,metric,value,denominator,fraction,status
cell,a,x,m1,10,40,1/4,ok
cell,a,x,m2,1000,1000,1,ok
```

Select one row field, one column field and each additive metric explicitly. CSV files are UTF-8 (optional BOM). Use `-` for stdin. Use a different file for redirected output. Only observed row/column combinations are emitted, in order of first occurrence. Repeated keys sum within each metric. Plain signed decimal values are converted to exact rational numbers; grouping commas, exponent notation and nonnumeric literals are rejected. A malformed row, duplicate header or missing dimension stops the program before it writes a result.

Empty numeric fields are missing observations. Sums use known observations; an all-empty group stays missing. A missing sum yields a blank fraction with status `missing`. A zero denominator, including cancellation of positive and negative values, yields a blank fraction with status `zero-denominator`. Numeric zero with a nonzero denominator gives fraction 0. The schema distinguishes totals from data by the `kind` field.

With `--totals`, row totals, column totals and grand totals are computed directly from the input. A total retaining the selected row or column uses that group's denominator. A total collapsing the selected axis uses that metric's grand total. With table normalization every record uses the metric's grand total. Output values are integers or reduced fractions, so nonterminating shares have no rounding error.

## Relation to Apache Superset

[Naman-Katiyar's report #48828](https://github.com/apache/superset/issues/48828) concerns the legacy fraction path used for server-side exports. Running the [pinned Superset pivot function](https://github.com/apache/superset/blob/f37d7d0d26fb445e79ad4a41b1314fdca7508169/superset/charts/client_processing.py#L581-L716) on the bundled four-row fixture with pandas 2.2.3 returned `10/1100`, `10/1040`, and `10/1070` for the first metric, respectively. The column case placed metrics on rows; the others used the default layout. [Existing upstream PR #48829](https://github.com/apache/superset/pull/48829) addresses the Superset implementation.

This independent exporter aggregates additive sums and emits auditable CSV. It does not implement Superset chart layouts, non-additive aggregators, or XLSX, and it does not patch a running Superset installation. The tests cover arithmetic, cross-metric independence, totals, missing values, duplicate keys, malformed input and the CLI.

```sh
python -B -m unittest discover -v
```

[MIT license](LICENSE). The upstream reference is [Apache Superset, licensed under Apache-2.0](https://github.com/apache/superset/blob/f37d7d0d26fb445e79ad4a41b1314fdca7508169/LICENSE.txt); no Superset source is bundled.
