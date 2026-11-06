import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

function brokenIf(flag: boolean) {
    if flag { return 1; }
    return 0;
}

function after(): number { return 2; }
