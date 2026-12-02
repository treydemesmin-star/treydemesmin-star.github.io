CS 499 Milestone Three — Algorithms and Data Structures

Build and run
Requires a C++17 compiler. Windows verification used Visual Studio 2022 MSVC
with /EHsc /std:c++17 /W4 /O2, x64, on an AMD Ryzen 7 8700F.
Open a Visual Studio x64 Native Tools Command Prompt, enter this folder and run:
build_and_test.cmd
python tests/IntegrationTests.py
build\CoursePlanner.exe

Choose 1 and enter data/sample_courses.csv. Choices 2 and 3 preserve the
original alphabetic listing and course lookup. Choice 4 prints a prerequisite
order. For the cycle demonstration load data/cycle_courses.csv and choose 4.

Other C++17 environments may build with:
g++ -std=c++17 -O2 -Wall -Wextra enhanced/CoursePlanner.cpp -o CoursePlanner
g++ -std=c++17 -O2 -Wall -Wextra tests/GraphTests.cpp -o GraphTests
These alternative commands were not executed in this Windows verification.

Input format
One course per line: ID,title,prerequisite1,prerequisite2
IDs are normalized to uppercase. Empty trailing prerequisite fields are allowed.
The existing simple parser splits on commas; embedded commas and CSV escaping
are outside the format supported by this program.

Design and requirements
The existing binary search tree remains responsible for listing and lookup.
An iterative traversal produces records for the graph operation. A hash map
maps course IDs to vertex indices, adjacency lists store prerequisite-to-dependent
edges, indegree counts track unmet prerequisites, and a FIFO queue holds ready
courses. Each course is emitted once after all its prerequisites.
A cycle causes an error before the menu prints any order. Unprocessed courses
may be blocked by a cycle without being members of it. Cyclic data remains
available for course inspection; failed file validation preserves the old catalog.
Duplicate IDs, duplicate prerequisites and missing references remain rejected.
Self references are newly rejected. The original code review specified preserving
duplicate rejection, refining the earlier Module One deduplication proposal.

Complexity and scope
Graph construction and traversal have expected O(V+E) time and O(V+E) space
with bounded-length IDs and average constant-time hashing. Hash collisions and
long input strings increase costs. Graph timing excludes file loading, tree
construction and extraction. Original sort and tree construction still contribute
O(V log V) work. Extracting records copies O(V+E) data. FIFO order is deterministic
for a given record order but does not promise globally alphabetical ties.
The existing menu label 'sample schedule' belongs to its alphabetic list.
The new prerequisite order excludes credits, availability and term constraints.

Verification
evidence/ contains actual baseline output, graph cases and 21-run timing medians,
and menu integration results. Twelve graph cases test ordering and rejection.
Eleven integration scenarios exercise normal and invalid input through the menu.
Every successful graph result is checked for membership, uniqueness and edges.
The benchmark is a sparse chain with E=V-1 and one warm-up per size.
Timings include graph allocation and traversal. Generation, checking and I/O
are outside the measured interval. Results are observations from one machine.

Traceability
FIFO ordering, empty/single/chain/diamond/disconnected/dense-edge cases:
tests/GraphTests.cpp
Cycles, self references, duplicate IDs/edges and missing prerequisites:
tests/GraphTests.cpp
Original menu, normalization, BOM, trailing fields, error handling, reload state:
tests/IntegrationTests.py

Original source remains byte-identical to the supplied CS 300 file.
Enhanced source and tests were developed with OpenAI ChatGPT assistance.
See the separate AI acknowledgment accompanying this artifact.
