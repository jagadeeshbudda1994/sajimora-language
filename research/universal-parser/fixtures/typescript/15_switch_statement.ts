import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

function describe(value: number): string {
    switch (value) {
        case 0: return "zero";
        default: return "other";
    }
}

function after(): number { return 2; }
