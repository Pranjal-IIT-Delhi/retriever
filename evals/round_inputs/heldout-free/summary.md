# Round 1 inputs: summary

The system assumes you cache the prompt and schema where you host the model: tokens are the question's material; the fixed system prompt and schema are shown apart, never added in.

| id | category | question tokens | pages read | pages tried | passages | search calls | by provider | errors | seconds |
|---|---|---|---|---|---|---|---|---|---|
| gen-001 | long_tail | 2155 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 68.5 |
| gen-002 | long_tail | 636 | 1 | 7 | 3 | 4 | ddgs 2, wikipedia 2 | 0 | 46.1 |
| gen-004 | near_miss | 1725 | 4 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 114.6 |
| gen-005 | false_premise | 1775 | 4 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 55.2 |
| gen-006 | explain | 1767 | 4 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 113.0 |
| gen-007 | unanswerable | 1654 | 3 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 114.0 |
| gen-008 | document | no call | 0 | 9 | 0 | 4 | ddgs 2, wikipedia 2 | 0 | 111.6 |
| gen-009 | comparison | 2177 | 5 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 118.9 |
| gen-010 | long_tail | 2402 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 111.8 |
| gen-011 | long_tail | 1853 | 4 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 115.2 |
| gen-012 | near_miss | 1743 | 4 | 6 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 61.1 |
| gen-013 | table | 440 | 1 | 8 | 3 | 4 | ddgs 2, wikipedia 2 | 0 | 104.6 |
| gen-014 | recent | 1475 | 2 | 12 | 6 | 4 | ddgs 2, wikipedia 2 | 2 | 92.8 |
| gen-015 | false_premise | 1733 | 4 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 76.2 |
| gen-017 | unanswerable | 1866 | 4 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 115.6 |
| gen-018 | comparison | 1684 | 4 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 55.0 |
| gen-019 | long_tail | 1454 | 3 | 7 | 7 | 4 | ddgs 2, wikipedia 2 | 0 | 114.6 |
| gen-020 | multi_hop | 1910 | 5 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 111.8 |
| gen-021 | table | 1784 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 54.9 |
| gen-022 | near_miss | 1397 | 2 | 10 | 6 | 4 | ddgs 2, wikipedia 2 | 0 | 52.7 |
| gen-023 | document | 1298 | 2 | 11 | 6 | 4 | ddgs 2, wikipedia 2 | 0 | 51.8 |
| gen-024 | explain | no call | 0 | 12 | 0 | 4 | ddgs 2, wikipedia 2 | 2 | 91.1 |
| gen-025 | non_english_source | 1915 | 4 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 9.6 |
| gen-026 | multi_hop | 719 | 1 | 10 | 3 | 4 | ddgs 2, wikipedia 2 | 0 | 8.4 |
| gen-027 | multi_hop | 2101 | 5 | 10 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 54.7 |
| gen-028 | document | 1633 | 4 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 48.3 |
| gen-029 | false_premise | 1764 | 3 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 113.6 |
| gen-030 | recent | 1597 | 5 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 21.8 |
| gen-031 | table | 2529 | 3 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 85.9 |
| gen-032 | near_miss | 2157 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 53.2 |
| gen-033 | table | 2362 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 53.8 |
| gen-034 | long_tail | 1749 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 55.0 |
| gen-035 | long_tail | 2017 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 53.2 |
| gen-036 | long_tail | 1843 | 5 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 55.8 |
| gen-037 | unanswerable | 1953 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 59.0 |
| gen-038 | unanswerable | 1774 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 107.8 |
| gen-039 | comparison | 2003 | 5 | 11 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 120.6 |
| gen-040 | explain | 1610 | 3 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 54.6 |
| gen-041 | near_miss | 1527 | 4 | 6 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 11.0 |
| gen-042 | multi_hop | 1545 | 4 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 36.8 |
| gen-043 | multi_hop | 1725 | 5 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 54.0 |
| gen-044 | document | 2162 | 4 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 108.0 |
| gen-045 | recent | 1779 | 4 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 56.7 |
| gen-046 | false_premise | 1490 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 59.2 |
| gen-047 | unanswerable | 1532 | 4 | 6 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 54.2 |
| gen-048 | explain | 1911 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 51.9 |
| gen-049 | comparison | 1721 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 54.3 |
| gen-050 | long_tail | 1978 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 51.8 |
| gen-051 | table | 2495 | 3 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 46.3 |
| gen-052 | table | 2376 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 64.6 |
| gen-053 | table | 1672 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 52.0 |
| gen-054 | near_miss | 2631 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 54.0 |
| gen-055 | near_miss | 1235 | 2 | 6 | 6 | 4 | ddgs 2, wikipedia 2 | 0 | 51.3 |
| gen-056 | non_english_source | 2343 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 52.4 |
| gen-057 | document | 1736 | 5 | 10 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 52.7 |
| gen-058 | recent | 2069 | 3 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 50.8 |
| gen-059 | long_tail | 1699 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 57.3 |
| gen-060 | false_premise | 1634 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 51.8 |
| gen-061 | multi_hop | 1666 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 55.8 |
| gen-062 | multi_hop | 733 | 1 | 10 | 3 | 4 | ddgs 2, wikipedia 2 | 0 | 57.2 |
| gen-063 | multi_hop | 1740 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 58.0 |
| gen-064 | multi_hop | 1997 | 5 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 56.1 |
| gen-065 | document | 1465 | 3 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 46.2 |
| gen-066 | document | 2160 | 4 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 112.8 |
| gen-067 | long_tail | 1656 | 3 | 9 | 7 | 4 | ddgs 2, wikipedia 2 | 0 | 52.7 |
| gen-068 | long_tail | 1774 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 52.4 |
| gen-069 | table | 1355 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 66.6 |
| gen-070 | explain | 1472 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 42.8 |
| gen-071 | near_miss | 603 | 1 | 9 | 3 | 4 | ddgs 2, wikipedia 2 | 0 | 53.0 |
| gen-072 | table | 1394 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 55.4 |
| gen-073 | table | 597 | 1 | 10 | 3 | 4 | ddgs 2, wikipedia 2 | 0 | 51.6 |
| gen-074 | comparison | 793 | 1 | 8 | 3 | 4 | ddgs 2, wikipedia 2 | 0 | 55.1 |
| gen-075 | non_english_source | 1549 | 4 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 66.1 |
| gen-076 | recent | 1733 | 4 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 53.4 |
| gen-077 | unanswerable | 1379 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 104.8 |
| gen-078 | long_tail | 1676 | 5 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 57.8 |
| gen-079 | explain | 1270 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 57.5 |
| gen-080 | false_premise | 1695 | 5 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 109.3 |
| gen-081 | long_tail | 1732 | 4 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 59.4 |
| gen-082 | long_tail | 1579 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 103.4 |
| gen-083 | long_tail | 1661 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 54.9 |
| gen-085 | table | 1477 | 4 | 8 | 7 | 4 | ddgs 2, wikipedia 2 | 0 | 59.1 |
| gen-086 | table | 1923 | 4 | 6 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 52.7 |
| gen-087 | document | 1448 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 53.7 |
| gen-088 | comparison | 1846 | 4 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 60.8 |
| gen-089 | multi_hop | 1584 | 4 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 53.2 |
| gen-090 | multi_hop | 2043 | 3 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 46.7 |
| gen-092 | recent | 1965 | 5 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 62.5 |
| gen-093 | false_premise | 1725 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 54.4 |
| gen-096 | unanswerable | 1385 | 4 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 58.7 |
| gen-097 | explain | 1403 | 4 | 10 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 46.7 |
| gen-098 | explain | 1820 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 43.6 |
| gen-099 | non_english_source | 1674 | 3 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 65.0 |
| gen-100 | near_miss | 1767 | 5 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 56.8 |
| gen-101 | long_tail | 1610 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 50.1 |
| gen-102 | long_tail | 1958 | 3 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 51.5 |
| gen-103 | long_tail | 1658 | 4 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 50.8 |
| gen-104 | near_miss | 1789 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 49.9 |
| gen-105 | document | 1792 | 5 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 115.6 |
| gen-106 | document | 1801 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 52.0 |
| gen-107 | multi_hop | 1750 | 4 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 114.9 |
| gen-108 | multi_hop | 1369 | 2 | 10 | 6 | 4 | ddgs 2, wikipedia 2 | 0 | 63.4 |
| gen-109 | comparison | 2260 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 105.5 |
| gen-110 | long_tail | 1981 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 51.9 |
| gen-111 | recent | 1653 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 54.7 |
| gen-113 | table | 2135 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 114.5 |
| gen-114 | table | 2002 | 4 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 57.5 |
| gen-115 | table | 1534 | 4 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 51.1 |
| gen-117 | false_premise | 1746 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 50.8 |
| gen-118 | unanswerable | 2097 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 56.2 |
| gen-119 | unanswerable | 2106 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 56.9 |
| gen-120 | long_tail | 1765 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 49.8 |
| gen-121 | document | no call | 0 | 11 | 0 | 4 | ddgs 2, wikipedia 2 | 0 | 51.4 |
| gen-122 | document | 1283 | 2 | 8 | 6 | 4 | ddgs 2, wikipedia 2 | 0 | 58.5 |
| gen-123 | document | 1497 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 53.8 |
| gen-124 | long_tail | 1623 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 112.4 |
| gen-125 | long_tail | 1717 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 57.2 |
| gen-126 | multi_hop | 1719 | 5 | 10 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 65.3 |
| gen-127 | multi_hop | 1640 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 47.2 |
| gen-128 | multi_hop | 1810 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 109.3 |
| gen-129 | explain | 1807 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 53.9 |
| gen-130 | explain | 1245 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 58.0 |
| gen-131 | table | 2228 | 3 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 49.5 |
| gen-132 | table | 1537 | 4 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 56.6 |
| gen-133 | table | 1708 | 4 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 63.7 |
| gen-134 | table | 615 | 1 | 8 | 3 | 4 | ddgs 2, wikipedia 2 | 0 | 43.6 |
| gen-135 | comparison | 1370 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 110.2 |
| gen-136 | comparison | 2290 | 4 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 54.4 |
| gen-137 | long_tail | 1719 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 9.3 |
| gen-138 | long_tail | 1826 | 3 | 9 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 45.5 |
| gen-139 | long_tail | 1344 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 52.5 |
| gen-140 | long_tail | 1899 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 53.7 |
| gen-141 | document | 1632 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 56.8 |
| gen-142 | document | 1511 | 4 | 7 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 47.5 |
| gen-143 | multi_hop | 1709 | 4 | 10 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 51.5 |
| gen-144 | multi_hop | 1950 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 55.7 |
| gen-145 | multi_hop | 828 | 1 | 9 | 3 | 4 | ddgs 2, wikipedia 2 | 0 | 51.8 |
| gen-147 | non_english_source | 1588 | 5 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 54.2 |
| gen-149 | long_tail | 1851 | 4 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 55.9 |
| gen-150 | false_premise | 1467 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 53.1 |
| gen-151 | recent | 1730 | 3 | 8 | 8 | 4 | ddgs 2, wikipedia 2 | 0 | 10.4 |

Questions: 141; with a round 1 prompt: 138; with errors or warnings: 2.
Question tokens: min 440, median 1725, max 2631; under 2,000: 114 of 138 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)). Fixed apart, not in those counts: system prompt 552 + schema 1782.
Search calls a question: min 4, median 4, max 4.
Wikimedia HTTP 429 (waited out, then sent again): 766 in 136 of 141 questions.

| category | questions | min | median | max |
|---|---|---|---|---|
| comparison | 9 | 793 | 1846 | 2290 |
| document | 13 | 1283 | 1632 | 2162 |
| explain | 9 | 1245 | 1610 | 1911 |
| false_premise | 9 | 1467 | 1725 | 1775 |
| long_tail | 28 | 636 | 1740.5 | 2402 |
| multi_hop | 19 | 719 | 1719 | 2101 |
| near_miss | 10 | 603 | 1734 | 2631 |
| non_english_source | 5 | 1549 | 1674 | 2343 |
| recent | 8 | 1475 | 1731.5 | 2069 |
| table | 19 | 440 | 1708 | 2529 |
| unanswerable | 9 | 1379 | 1774 | 2106 |
