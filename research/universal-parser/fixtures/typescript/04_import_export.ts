import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

import type { External } from "fixture_types";
export { helper };
export const enabled = true;

function after(): number { return 2; }
