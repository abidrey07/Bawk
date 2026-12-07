"""Run the actual Swift selection policy without requiring an iOS simulator."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
source = (root / 'ios/PracticeStore.swift').read_text()
policy = source[source.index('enum PracticeSelection {'):source.index('struct ClientSnapshot:')]
checks = '''
assert(PracticeSelection.nextID(assignedIDs: [], lastCompletedID: nil) == nil)
assert(PracticeSelection.nextID(assignedIDs: ["a"], lastCompletedID: "a") == "a")
// Server orders by completed attempts. Do not skip its top set merely
// because it was just completed: it may still have fewer attempts.
assert(PracticeSelection.nextID(assignedIDs: ["a", "b"], lastCompletedID: "a") == "a")
assert(PracticeSelection.nextID(assignedIDs: ["b", "a", "c"], lastCompletedID: "a") == "b")
assert(PracticeSelection.nextID(assignedIDs: ["b", "c"], lastCompletedID: "a") == "b")
assert(PracticeSelection.nextID(assignedIDs: ["a", "b"], lastCompletedID: nil) == "a")
print("PASS: server priority, repeated least-practiced set, single-set fallback, and removed assignments")
'''
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / 'main.swift'
    path.write_text(policy + checks)
    subprocess.run(['swift', '-module-cache-path', directory + '/cache', str(path)], check=True)
assert 'activeSet = store.nextPracticeSet' in (root / 'ios/ContentView.swift').read_text()
assert 'UserDefaults.standard.set(set.id, forKey: lastCompletedSetKey)' in source
