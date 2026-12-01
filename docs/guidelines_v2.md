\# Image Classification Guidelines - v2

Project: Image Classification - 5 Classes



\## 1. Goal

Give each image ONE label for its main subject.

The labels will train a 5-class image classifier.



\## 2. Labels

| Label    | Use when the main subject is...      |

|----------|--------------------------------------|

| Person   | one or more people                   |

| Car      | a car (any type, moving or parked)   |

| Food     | food or a meal                       |

| Animal   | one or more animals                  |

| Building | a building, facade, or structure     |



\## 3. Decision order (follow in this order)

1\. Label what fills MOST of the image.

2\. Label what you SEE, not what the place is used for.

&#x20;  (A restaurant building = Building, not Food.)

3\. If a person and an animal are both clear and about

&#x20;  the same size, choose Person.

4\. If still unsure: make your best guess and flag it

&#x20;  for the QC lead. Never skip.



\## 4. Edge cases found in QC

| Image  | Problem             | Rule   | Label under v2 |

|--------|---------------------|--------|----------------|

| img\_14 | girl hugging a dog  | Rule 3 | Person         |

| img\_09 | restaurant building | Rule 2 | Building       |



\## 5. Quality rules

\- Look at every image properly. Answers under 1.5 s are flagged.

\- Targets: 95%+ accuracy on gold tasks, kappa 0.81+ with teammates.



\## 6. Change log

\- v1 (25 Nov 2026): "Choose the main subject." (one line only)

\- v2 (27 Nov 2026): added decision order, rules for img\_14 and img\_09,

&#x20; and the speed rule. img\_14 gold label changes: Animal -> Person.

