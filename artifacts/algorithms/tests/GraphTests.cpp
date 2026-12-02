#define COURSE_PLANNER_TEST
#include "../enhanced/CoursePlanner.cpp"
#include <chrono>
#include <iomanip>

void require(bool condition, const string& message) {
    if (!condition) throw runtime_error(message);
}

void verifyOrder(const vector<Course>& courses, const vector<string>& order) {
    require(order.size() == courses.size(), "Incorrect order size");
    unordered_map<string, size_t> positions;
    for (size_t i = 0; i < order.size(); ++i) {
        require(positions.emplace(order[i], i).second, "Repeated course");
    }
    for (const auto& course : courses) {
        require(positions.count(course.courseNumber) == 1, "Missing course");
        for (const auto& prerequisite : course.prerequisites) {
            require(positions.at(prerequisite) < positions.at(course.courseNumber),
                    "Prerequisite follows dependent");
        }
    }
}

void valid(const vector<Course>& courses) {
    verifyOrder(courses, prerequisiteOrder(courses));
}

void invalid(const vector<Course>& courses) {
    try {
        prerequisiteOrder(courses);
    } catch (const invalid_argument&) {
        return;
    }
    throw runtime_error("Invalid graph was accepted");
}

vector<Course> chain(size_t size) {
    vector<Course> courses;
    for (size_t i = 0; i < size; ++i) {
        Course course{"C" + to_string(i), "Generated course", {}};
        if (i > 0) course.prerequisites.push_back("C" + to_string(i - 1));
        courses.push_back(move(course));
    }
    return courses;
}

int main() {
    try {
        valid({});
        valid({{"A","A",{}}});
        valid(chain(20));
        valid({{"D","D",{"B","C"}},{"B","B",{"A"}},{"C","C",{"A"}},{"A","A",{}}});
        valid({{"A","A",{}},{"B","B",{}},{"C","C",{"A"}}});
        invalid({{"A","A",{"B"}},{"B","B",{"A"}}});
        invalid({{"A","A",{"A"}}});
        invalid({{"A","A",{"missing"}}});
        invalid({{"A","A",{}},{"A","Duplicate",{}}});
        invalid({{"A","A",{}},{"B","B",{"A","A"}}});
        invalid({{"A","A",{"B"}},{"B","B",{"A"}},{"C","Blocked",{"B"}},{"D","D",{}}});
        valid({{"A","A",{}},{"B","B",{"A"}},{"C","C",{"A","B"}}});
        cout << "PASS: 12 graph cases including empty, chain, diamond, disconnected, "
             << "cycle, self reference, missing reference, duplicate ID and edge.\n";
        cout << "All valid results checked for membership, uniqueness and every edge.\n";
        cout << "courses,edges,median_microseconds,repetitions\n";
        for (size_t size : {100u,1000u,10000u}) {
            const auto courses = chain(size);
            valid(courses); // Warm up and verify outside timing.
            vector<double> samples;
            for (int repeat = 0; repeat < 21; ++repeat) {
                const auto start = chrono::steady_clock::now();
                const auto order = prerequisiteOrder(courses);
                const auto finish = chrono::steady_clock::now();
                samples.push_back(chrono::duration<double, micro>(finish-start).count());
                verifyOrder(courses, order);
            }
            sort(samples.begin(), samples.end());
            cout << size << ',' << size-1 << ',' << fixed << setprecision(3)
                 << samples[samples.size()/2] << ",21\n";
        }
    } catch (const exception& error) {
        cerr << "FAIL: " << error.what() << '\n';
        return 1;
    }
}
