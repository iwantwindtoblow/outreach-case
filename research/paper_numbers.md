# Output of research/scripts/paper_numbers.py

```
## Segment data

 km            segment  reachable  role_pct  gmail_pct  ukrnet_pct  about_pct  booking_gap_pct_of_scanned
  3             Dental         79      27.8       44.3        13.9       84.8                        53.0
 10    Private clinics        338      37.6       37.3        14.2       74.3                        50.7
 20            Tourism        184      31.0       37.5        14.1       61.4                        21.6
  0        Real estate        203      38.9       36.9        15.3       66.5                         1.9
 12             Retail        249      47.0       16.9         5.6       45.8                         5.5
 19      B2B wholesale        416      53.6       16.3        10.8       41.6                         0.9
  2 Legal & accounting        214      57.0       22.0         8.9       45.8                         4.9
 22          Insurance         88      58.0       10.2         3.4       44.3                         1.4

## Expected reply rates (per recipient, 3-email sequence)

           segment  reachable  low_%  base_%  high_%  replies_low  replies_base  replies_high
            Dental         79   0.60    3.05    10.7          0.5           2.4           8.5
   Private clinics        338   0.59    3.02    10.7          2.0          10.2          36.2
           Tourism        184   0.60    3.04    10.7          1.1           5.6          19.7
       Real estate        203   0.59    3.01    10.7          1.2           6.1          21.7
            Retail        249   0.58    2.99    10.7          1.4           7.4          26.6
     B2B wholesale        416   0.57    2.97    10.7          2.4          12.3          44.5
Legal & accounting        214   0.56    2.96    10.7          1.2           6.3          22.9
         Insurance         88   0.56    2.95    10.7          0.5           2.6           9.4

Total replies over all focus segments: low 10, base 53, high 190 (of 1771 reachable)

## Power (80%, alpha 5%, two arms) [S54]

p=0.010: +25% -> n/arm 25,344, +50% -> n/arm 6,336, +100% -> n/arm 1,584
p=0.028: +25% -> n/arm 8,887, +50% -> n/arm 2,222, +100% -> n/arm 555
p=0.050: +25% -> n/arm 4,864, +50% -> n/arm 1,216, +100% -> n/arm 304

## Unit economics

LLM per recipient, writer=sonnet: $0.0066 (batch), $0.0132 (no batch)
LLM per recipient, writer=haiku: $0.0008 (batch), $0.0016 (no batch)
Mailbox: 350 new recipients/month/mailbox -> EUR 0.0194 per recipient
cost/recipient with 0.0 min review at $10/h (EUR~USD parity ASSUMPTION): $0.040
cost/recipient with 0.5 min review at $10/h (EUR~USD parity ASSUMPTION): $0.124
cost/recipient with 1.0 min review at $10/h (EUR~USD parity ASSUMPTION): $0.207
cost/recipient with 2.0 min review at $10/h (EUR~USD parity ASSUMPTION): $0.374
  break-even reply rate, review 1 min, conv 2%, V $100: 10.35%
  break-even reply rate, review 1 min, conv 2%, V $500: 2.07%
  break-even reply rate, review 1 min, conv 2%, V $1100: 0.94%
  break-even reply rate, review 1 min, conv 5%, V $100: 4.14%
  break-even reply rate, review 1 min, conv 5%, V $500: 0.83%
  break-even reply rate, review 1 min, conv 5%, V $1100: 0.38%
  break-even reply rate, review 1 min, conv 10%, V $100: 2.07%
  break-even reply rate, review 1 min, conv 10%, V $500: 0.41%
  break-even reply rate, review 1 min, conv 10%, V $1100: 0.19%

## Rollout and fixed costs

1 mailbox(es): 16.7 new recipients/workday -> 106 workdays for all 1771 focus companies; fixed EUR 6.80/month mailboxes + USD 5.00 hosting [S74]
2 mailbox(es): 33.3 new recipients/workday -> 53 workdays for all 1771 focus companies; fixed EUR 13.60/month mailboxes + USD 5.00 hosting [S74]
3 mailbox(es): 50.0 new recipients/workday -> 35 workdays for all 1771 focus companies; fixed EUR 20.40/month mailboxes + USD 5.00 hosting [S74]
Hosting USD 5/month spread over 350 recipients/month (1 mailbox): USD 0.0143 per recipient
Warm-up overhead, 4-6 weeks per mailbox [S5]: EUR 6.80-10.20 per mailbox
Review hours for all 1771 recipients at 0.5 min each: 14.8 h
Review hours for all 1771 recipients at 1.0 min each: 29.5 h
Review hours for all 1771 recipients at 2.0 min each: 59.0 h
```
