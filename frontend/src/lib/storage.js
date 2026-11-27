// Failure-tolerant wrappers around localStorage for editor drafts and preferences.
export function load(key, fallback = null) {
  try {
    const v = localStorage.getItem(`algolab:${key}`)
    return v === null ? fallback : JSON.parse(v)
  } catch {
    return fallback
  }
}

export function save(key, value) {
  try {
    if (value === null || value === undefined) localStorage.removeItem(`algolab:${key}`)
    else localStorage.setItem(`algolab:${key}`, JSON.stringify(value))
  } catch { /* storage full or unavailable */ }
}

export const TEMPLATES = {
  python: `import sys


def main():
    data = sys.stdin.read().split()
    # Yechimingizni shu yerda yozing


if __name__ == "__main__":
    main()
`,
  cpp: `#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    // Yechimingizni shu yerda yozing

    return 0;
}
`,
}
