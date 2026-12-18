# Round 1 inputs: summary

The system assumes you cache the prompt and schema where you host the model: tokens are the question's material; the fixed system prompt and schema are shown apart, never added in.

| id | category | question tokens | pages read | pages tried | passages | search calls | by provider | errors | seconds |
|---|---|---|---|---|---|---|---|---|---|
| gen-001 | long_tail | 2032 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.3 |
| gen-002 | long_tail | 1622 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 26.2 |
| gen-004 | near_miss | 2001 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 23.9 |
| gen-005 | false_premise | 1756 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 25.1 |
| gen-006 | explain | 1665 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 18.5 |
| gen-007 | unanswerable | 1842 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 22.1 |
| gen-008 | document | 1810 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 34.8 |
| gen-009 | comparison | 2084 | 5 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 24.7 |
| gen-010 | long_tail | 2148 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.3 |
| gen-011 | long_tail | 1579 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 30.5 |
| gen-012 | near_miss | 1682 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 24.4 |
| gen-013 | table | 1796 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 22.5 |
| gen-014 | recent | 1691 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 19.1 |
| gen-015 | false_premise | 1652 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.5 |
| gen-017 | unanswerable | 1848 | 5 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 33.1 |
| gen-018 | comparison | 2148 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 24.1 |
| gen-019 | long_tail | 1910 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 18.4 |
| gen-020 | multi_hop | 2276 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 28.2 |
| gen-021 | table | 1696 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 30.3 |
| gen-022 | near_miss | 1397 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 21.1 |
| gen-023 | document | 1745 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.6 |
| gen-024 | explain | 1751 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 31.2 |
| gen-025 | non_english_source | 2248 | 10 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 25.7 |
| gen-026 | multi_hop | 1842 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.3 |
| gen-027 | multi_hop | 2072 | 10 | 11 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 30.5 |
| gen-028 | document | 1548 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 27.2 |
| gen-029 | false_premise | 1720 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 14.3 |
| gen-030 | recent | 1791 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 21.7 |
| gen-031 | table | 1589 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 25.6 |
| gen-032 | near_miss | 1809 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 23.8 |
| gen-033 | table | 2076 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 23.4 |
| gen-034 | long_tail | 1961 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 24.9 |
| gen-035 | long_tail | 1776 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 24.6 |
| gen-036 | long_tail | 1973 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 30.5 |
| gen-037 | unanswerable | 1660 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 28.5 |
| gen-038 | unanswerable | 1919 | 5 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 23.6 |
| gen-039 | comparison | 1555 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 21.9 |
| gen-040 | explain | 1938 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 23.3 |
| gen-041 | near_miss | 1595 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 19.6 |
| gen-042 | multi_hop | 1742 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 26.1 |
| gen-043 | multi_hop | 1960 | 9 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 26.5 |
| gen-044 | document | 1808 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.4 |
| gen-045 | recent | 1895 | 4 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 31.4 |
| gen-046 | false_premise | 1896 | 9 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 32.1 |
| gen-047 | unanswerable | 1725 | 6 | 6 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.7 |
| gen-048 | explain | 1927 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 21.7 |
| gen-049 | comparison | 1876 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 27.8 |
| gen-050 | long_tail | 2142 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 21.2 |
| gen-051 | table | 2103 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 26.8 |
| gen-052 | table | 1425 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 26.7 |
| gen-053 | table | 2030 | 8 | 11 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.6 |
| gen-054 | near_miss | 2334 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 18.5 |
| gen-055 | near_miss | 1408 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 25.4 |
| gen-056 | non_english_source | 2168 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 24.8 |
| gen-057 | document | 1721 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 22.5 |
| gen-058 | recent | 2145 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 28.9 |
| gen-059 | long_tail | 1757 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 26.5 |
| gen-060 | false_premise | 1946 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 19.3 |
| gen-061 | multi_hop | 1896 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 24.0 |
| gen-062 | multi_hop | 1598 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 29.9 |
| gen-063 | multi_hop | 1611 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 28.7 |
| gen-064 | multi_hop | 1735 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.3 |
| gen-065 | document | 1617 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.9 |
| gen-066 | document | 2351 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 33.0 |
| gen-067 | long_tail | 1647 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 34.5 |
| gen-068 | long_tail | 1913 | 9 | 11 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.4 |
| gen-069 | table | 1301 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.2 |
| gen-070 | explain | 1924 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 31.4 |
| gen-071 | near_miss | 1482 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 25.8 |
| gen-072 | table | 1376 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 13.5 |
| gen-073 | table | 1616 | 5 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 22.4 |
| gen-074 | comparison | 2243 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 28.0 |
| gen-075 | non_english_source | 1869 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 27.6 |
| gen-076 | recent | 1806 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 30.6 |
| gen-077 | unanswerable | 1835 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 20.7 |
| gen-078 | long_tail | 1884 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.7 |
| gen-079 | explain | 1604 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 24.9 |
| gen-080 | false_premise | 1694 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 30.5 |
| gen-081 | long_tail | 1642 | 9 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 23.1 |
| gen-082 | long_tail | 1960 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 24.5 |
| gen-083 | long_tail | 2185 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 25.5 |
| gen-085 | table | 1729 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.8 |
| gen-086 | table | 1903 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 22.5 |
| gen-087 | document | 1914 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 23.9 |
| gen-088 | comparison | 1789 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 31.7 |
| gen-089 | multi_hop | 1907 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 23.6 |
| gen-090 | multi_hop | 1843 | 10 | 11 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 21.5 |
| gen-092 | recent | 1661 | 5 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 31.4 |
| gen-093 | false_premise | 1701 | 9 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 19.4 |
| gen-096 | unanswerable | 1601 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.4 |
| gen-097 | explain | 1999 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 21.9 |
| gen-098 | explain | 1657 | 4 | 11 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 30.8 |
| gen-099 | non_english_source | 1593 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 31.4 |
| gen-100 | near_miss | 2061 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 25.6 |
| gen-101 | long_tail | 1799 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 24.7 |
| gen-102 | long_tail | 2040 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.1 |
| gen-103 | long_tail | 1838 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 22.9 |
| gen-104 | near_miss | 2095 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 24.4 |
| gen-105 | document | 1695 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 20.2 |
| gen-106 | document | 1680 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 23.6 |
| gen-107 | multi_hop | 1742 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 18.5 |
| gen-108 | multi_hop | 1848 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 27.5 |
| gen-109 | comparison | 1576 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 25.5 |
| gen-110 | long_tail | 1743 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 26.6 |
| gen-111 | recent | 1979 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 31.3 |
| gen-113 | table | 1537 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 18.8 |
| gen-114 | table | 1543 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.0 |
| gen-115 | table | 1851 | 5 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 30.6 |
| gen-117 | false_premise | 2119 | 10 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 1 | 25.4 |
| gen-118 | unanswerable | 1514 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 15.7 |
| gen-119 | unanswerable | 1827 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 24.2 |
| gen-120 | long_tail | 1734 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 33.4 |
| gen-121 | document | 1444 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 28.0 |
| gen-122 | document | 1516 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 15.5 |
| gen-123 | document | 1614 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 19.7 |
| gen-124 | long_tail | 1785 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 23.8 |
| gen-125 | long_tail | 1860 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 26.8 |
| gen-126 | multi_hop | 1655 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 24.2 |
| gen-127 | multi_hop | 1928 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 29.9 |
| gen-128 | multi_hop | 1496 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 27.0 |
| gen-129 | explain | 1573 | 8 | 11 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 16.5 |
| gen-130 | explain | 1394 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 21.9 |
| gen-131 | table | 1864 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 23.5 |
| gen-132 | table | 1928 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 27.5 |
| gen-133 | table | 1712 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 25.0 |
| gen-134 | table | 1671 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 29.9 |
| gen-135 | comparison | 1683 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 33.9 |
| gen-136 | comparison | 2166 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 18.3 |
| gen-137 | long_tail | 1867 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 14.7 |
| gen-138 | long_tail | 1746 | 9 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 25.6 |
| gen-139 | long_tail | 1357 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 20.5 |
| gen-140 | long_tail | 1918 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 19.7 |
| gen-141 | document | 1523 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 26.7 |
| gen-142 | document | 1617 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 30.3 |
| gen-143 | multi_hop | 1597 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 33.5 |
| gen-144 | multi_hop | 1901 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 23.0 |
| gen-145 | multi_hop | 1550 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 13.9 |
| gen-147 | non_english_source | 1529 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 17.1 |
| gen-149 | long_tail | 1973 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 25.2 |
| gen-150 | false_premise | 2278 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 24.4 |
| gen-151 | recent | 2028 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 24.2 |

Questions: 141; with a round 1 prompt: 141; with errors or warnings: 33.
Question tokens: min 1301, median 1791, max 2351; under 2,000: 116 of 141 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)). Fixed apart, not in those counts: system prompt 552 + schema 1782.
Search calls a question: min 8, median 8, max 8.
Wikimedia HTTP 429 (waited out, then sent again): 0 in 0 of 141 questions.

| category | questions | min | median | max |
|---|---|---|---|---|
| comparison | 9 | 1555 | 1876 | 2243 |
| document | 15 | 1444 | 1680 | 2351 |
| explain | 10 | 1394 | 1708 | 1999 |
| false_premise | 9 | 1652 | 1756 | 2278 |
| long_tail | 28 | 1357 | 1863.5 | 2185 |
| multi_hop | 19 | 1496 | 1842 | 2276 |
| near_miss | 10 | 1397 | 1745.5 | 2334 |
| non_english_source | 5 | 1529 | 1869 | 2248 |
| recent | 8 | 1661 | 1850.5 | 2145 |
| table | 19 | 1301 | 1712 | 2103 |
| unanswerable | 9 | 1514 | 1827 | 1919 |
