import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

const nested = { child: { value: 4 } };
const chosen = nested?.child?.value ?? 0;

function after(): number { return 2; }
