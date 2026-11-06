import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

const { name: alias = "guest", ...other } = { name: "Ada", age: 3 };
const [firstValue, ...remaining] = [1, 2, 3];

function after(): number { return 2; }
