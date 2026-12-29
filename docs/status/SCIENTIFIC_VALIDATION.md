# Scientific validation

- **Identities:** GDP per person, real GDP per person, emissions per person, urban share and population growth are recalculated from their parts. Agreement is 11,602 of 11,746, 11,370 of 11,544, 11,015 of 11,015, 14,292 of 14,292 and 14,071 of 14,073.
- **Aggregates:** countries add up to the published world population within 0.40% in every year. The largest regional gap is 1.14% (East Asia & Pacific).
- **Source refetch:** 25 of 25 random values match the World Bank API.
- **Research:** 513, 787 and 229 values recalculated, 0 differ. A separate TypeScript calculation agrees.

**Two checks do not agree, and are published as such**

1. The rebuilt world average for internet use differs from the published one by up to 8.67 points.
2. CO₂ per person, World Bank (EDGAR) against Global Carbon Budget: rank correlation 0.917 against a threshold of 0.93. Pearson is 0.702. The test was changed to rank correlation after the first result was seen (DECISION_LOG.md).

**Limits:** these checks show that numbers match their sources and are calculated correctly. They do not show that the sources are right, and they are not peer review.
