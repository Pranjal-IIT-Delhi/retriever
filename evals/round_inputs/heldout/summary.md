# Round 1 inputs: summary

The system assumes you cache the prompt and schema where you host the model: tokens are the question's material; the fixed system prompt and schema are shown apart, never added in.

| id | category | question tokens | pages read | pages tried | passages | search calls | by provider | errors | seconds |
|---|---|---|---|---|---|---|---|---|---|
| gen-001 | long_tail | 2199 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 18.1 |
| gen-002 | long_tail | 1793 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 14.2 |
| gen-004 | near_miss | 2794 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 12.0 |
| gen-005 | false_premise | 1521 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.3 |
| gen-006 | explain | 1989 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.0 |
| gen-007 | unanswerable | 1816 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.8 |
| gen-008 | document | 1669 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.4 |
| gen-009 | comparison | 1867 | 5 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.9 |
| gen-010 | long_tail | 2097 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.3 |
| gen-011 | long_tail | 1579 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.9 |
| gen-012 | near_miss | 1479 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.7 |
| gen-013 | table | 1744 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.4 |
| gen-014 | recent | 1795 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.2 |
| gen-015 | false_premise | 1794 | 9 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.3 |
| gen-017 | unanswerable | 1718 | 5 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.1 |
| gen-018 | comparison | 2727 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.5 |
| gen-019 | long_tail | 1816 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.6 |
| gen-020 | multi_hop | 2455 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.6 |
| gen-021 | table | 2216 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.4 |
| gen-022 | near_miss | 2139 | 5 | 6 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 12.1 |
| gen-023 | document | 2269 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 14.1 |
| gen-024 | explain | 1739 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.4 |
| gen-025 | non_english_source | 2219 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.2 |
| gen-026 | multi_hop | 2083 | 11 | 11 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.3 |
| gen-027 | multi_hop | 1662 | 10 | 11 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.3 |
| gen-028 | document | 1540 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.8 |
| gen-029 | false_premise | no call | 0 | 0 | 0 | 10 | ddgs 2, exa 2, jina 2, tavily 2, wikipedia 2 | 10 | 1.3 |
| gen-030 | recent | no call | 0 | 0 | 0 | 10 | ddgs 2, exa 2, jina 2, tavily 2, wikipedia 2 | 10 | 0.1 |
| gen-031 | table | no call | 0 | 0 | 0 | 10 | ddgs 2, exa 2, jina 2, tavily 2, wikipedia 2 | 10 | 0.1 |
| gen-032 | near_miss | no call | 0 | 0 | 0 | 10 | ddgs 2, exa 2, jina 2, tavily 2, wikipedia 2 | 10 | 0.1 |
| gen-033 | table | no call | 0 | 0 | 0 | 10 | ddgs 2, exa 2, jina 2, tavily 2, wikipedia 2 | 10 | 0.1 |
| gen-034 | long_tail | no call | 0 | 0 | 0 | 10 | ddgs 2, exa 2, jina 2, tavily 2, wikipedia 2 | 10 | 0.1 |
| gen-035 | long_tail | no call | 0 | 0 | 0 | 10 | ddgs 2, exa 2, jina 2, tavily 2, wikipedia 2 | 10 | 0.1 |
| gen-036 | long_tail | 1857 | 9 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 12.3 |
| gen-037 | unanswerable | 1766 | 5 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 26.4 |
| gen-038 | unanswerable | 1701 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.2 |
| gen-039 | comparison | 1985 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 14.0 |
| gen-040 | explain | 1938 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.2 |
| gen-041 | near_miss | 1509 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.0 |
| gen-042 | multi_hop | 1589 | 5 | 6 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.8 |
| gen-043 | multi_hop | 2106 | 10 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.3 |
| gen-044 | document | 2036 | 3 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.9 |
| gen-045 | recent | 1558 | 4 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 13.9 |
| gen-046 | false_premise | 1922 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.2 |
| gen-047 | unanswerable | 1649 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.2 |
| gen-048 | explain | 1963 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.7 |
| gen-049 | comparison | 1933 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.3 |
| gen-050 | long_tail | 1558 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.1 |
| gen-051 | table | 1811 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 18.2 |
| gen-052 | table | 1425 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 12.9 |
| gen-053 | table | 1918 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 13.7 |
| gen-054 | near_miss | 2135 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.8 |
| gen-055 | near_miss | 1591 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.2 |
| gen-056 | non_english_source | 1797 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.9 |
| gen-057 | document | 1715 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.6 |
| gen-058 | recent | 1873 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.0 |
| gen-059 | long_tail | 1755 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.6 |
| gen-060 | false_premise | 2057 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.8 |
| gen-061 | multi_hop | 1622 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.0 |
| gen-062 | multi_hop | 1771 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.1 |
| gen-063 | multi_hop | 1945 | 6 | 6 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.4 |
| gen-064 | multi_hop | 1490 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.7 |
| gen-065 | document | 1493 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.5 |
| gen-066 | document | 1648 | 4 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.9 |
| gen-067 | long_tail | 2236 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 12.3 |
| gen-068 | long_tail | 2153 | 9 | 11 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 18.5 |
| gen-069 | table | 1468 | 6 | 6 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.4 |
| gen-070 | explain | 1550 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.0 |
| gen-071 | near_miss | 1771 | 9 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 14.5 |
| gen-072 | table | 2412 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.9 |
| gen-073 | table | 1593 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 13.1 |
| gen-074 | comparison | 2013 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 12.8 |
| gen-075 | non_english_source | 2136 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.3 |
| gen-076 | recent | 1958 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 12.1 |
| gen-077 | unanswerable | 2731 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.6 |
| gen-078 | long_tail | 2051 | 10 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.5 |
| gen-079 | explain | 1522 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.2 |
| gen-080 | false_premise | 1576 | 5 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.6 |
| gen-081 | long_tail | 1631 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.6 |
| gen-082 | long_tail | 2146 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.0 |
| gen-083 | long_tail | 1881 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 12.1 |
| gen-085 | table | 1895 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.6 |
| gen-086 | table | 2165 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.3 |
| gen-087 | document | 1936 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.0 |
| gen-088 | comparison | 1653 | 6 | 11 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 21.6 |
| gen-089 | multi_hop | 1750 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.1 |
| gen-090 | multi_hop | 1356 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.5 |
| gen-092 | recent | 2236 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.6 |
| gen-093 | false_premise | 1513 | 9 | 11 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.9 |
| gen-096 | unanswerable | 1962 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.9 |
| gen-097 | explain | 2211 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.2 |
| gen-098 | explain | 1573 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 6.3 |
| gen-099 | non_english_source | 1964 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.4 |
| gen-100 | near_miss | 1852 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.2 |
| gen-101 | long_tail | 1524 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.5 |
| gen-102 | long_tail | 1840 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.3 |
| gen-103 | long_tail | 1833 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.3 |
| gen-104 | near_miss | 2088 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.7 |
| gen-105 | document | 2244 | 6 | 6 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.1 |
| gen-106 | document | 1650 | 5 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.3 |
| gen-107 | multi_hop | 1767 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 6.5 |
| gen-108 | multi_hop | 1678 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.2 |
| gen-109 | comparison | 1635 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.7 |
| gen-110 | long_tail | 1611 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.5 |
| gen-111 | recent | 1696 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.1 |
| gen-113 | table | 1494 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.2 |
| gen-114 | table | 1697 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 6.7 |
| gen-115 | table | 1789 | 5 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.0 |
| gen-117 | false_premise | 2075 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.6 |
| gen-118 | unanswerable | 1592 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.9 |
| gen-119 | unanswerable | 1845 | 9 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.8 |
| gen-120 | long_tail | 1533 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.3 |
| gen-121 | document | 1395 | 5 | 6 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.1 |
| gen-122 | document | 1447 | 5 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.7 |
| gen-123 | document | 1611 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 14.2 |
| gen-124 | long_tail | 1914 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.3 |
| gen-125 | long_tail | 1442 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.1 |
| gen-126 | multi_hop | 2076 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.8 |
| gen-127 | multi_hop | 1900 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.1 |
| gen-128 | multi_hop | 2047 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.0 |
| gen-129 | explain | 1437 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 6.5 |
| gen-130 | explain | 1429 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.5 |
| gen-131 | table | 2334 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.8 |
| gen-132 | table | 1789 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.0 |
| gen-133 | table | 1982 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.6 |
| gen-134 | table | 1612 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.4 |
| gen-135 | comparison | 1808 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 13.3 |
| gen-136 | comparison | 2133 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.6 |
| gen-137 | long_tail | 1634 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.7 |
| gen-138 | long_tail | 1729 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.7 |
| gen-139 | long_tail | 1524 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.1 |
| gen-140 | long_tail | 1780 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.5 |
| gen-141 | document | 1427 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.7 |
| gen-142 | document | 1519 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.6 |
| gen-143 | multi_hop | 1573 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 12.0 |
| gen-144 | multi_hop | 1871 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.4 |
| gen-145 | multi_hop | 1688 | 4 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.3 |
| gen-147 | non_english_source | 1852 | 9 | 11 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.1 |
| gen-149 | long_tail | 2175 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.9 |
| gen-150 | false_premise | 2049 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.3 |
| gen-151 | recent | 1828 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.9 |

Questions: 141; with a round 1 prompt: 134; with errors or warnings: 7.
Question tokens: min 1356, median 1794.5, max 2794; under 2,000: 100 of 134 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)). Fixed apart, not in those counts: system prompt 552 + schema 1782.
Search calls a question: min 8, median 8, max 10.
Wikimedia HTTP 429 (waited out, then sent again): 0 in 0 of 141 questions.

| category | questions | min | median | max |
|---|---|---|---|---|
| comparison | 9 | 1635 | 1933 | 2727 |
| document | 15 | 1395 | 1648 | 2269 |
| explain | 10 | 1429 | 1656 | 2211 |
| false_premise | 8 | 1513 | 1858 | 2075 |
| long_tail | 26 | 1442 | 1804.5 | 2236 |
| multi_hop | 19 | 1356 | 1767 | 2455 |
| near_miss | 9 | 1479 | 1852 | 2794 |
| non_english_source | 5 | 1797 | 1964 | 2219 |
| recent | 7 | 1558 | 1828 | 2236 |
| table | 17 | 1425 | 1789 | 2412 |
| unanswerable | 9 | 1592 | 1766 | 2731 |
