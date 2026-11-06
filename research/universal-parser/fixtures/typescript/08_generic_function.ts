import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

function first<T extends { id: number }>(items: T[]): T | undefined {
    return items[0];
}

function after(): number { return 2; }
