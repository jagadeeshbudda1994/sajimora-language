import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

function count(items: number[]): number {
    let total = 0;
    for (const item of items) {
        if (item > 0) { total += item; } else { continue; }
    }
    while (total < 3) { total++; }
    return total;
}

function after(): number { return 2; }
