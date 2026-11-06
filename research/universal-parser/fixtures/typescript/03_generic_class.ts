import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

class Box<T> {
    constructor(public value: T) {}
    get(): T { return this.value; }
}

function after(): number { return 2; }
