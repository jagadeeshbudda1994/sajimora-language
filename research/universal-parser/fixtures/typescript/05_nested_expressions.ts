import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

const result = (true ? (2 + 3) * 4 : 5) + Math.max(6, 7);

function after(): number { return 2; }
